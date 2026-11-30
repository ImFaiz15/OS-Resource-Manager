"""Integrated front end: menu, command line and module runners."""
import argparse
import sys
from pathlib import Path

from . import deadlock, memory, reporting, scheduling, storage
from .logger import ROOT, get_logger
from .validation import ValidationError, integer, load_json, section

log = get_logger()
DEFAULT_INPUT = ROOT / "data" / "sample_input.json"
DEFAULT_OUT = ROOT / "outputs"
DATASETS = ["sample_input.json", "dataset_cpu_heavy.json", "dataset_light_load.json"]


def title(text):
    return f"\n=== {text} ===\n"


def run_scheduling(data, out):
    cfg = section(data, "scheduling", ["processes", "quantum"])
    procs = scheduling.parse_processes(cfg["processes"])
    quantum = integer(cfg["quantum"], "quantum", 1)
    results = scheduling.run_all(procs, quantum)
    text = [title("CPU SCHEDULING"), reporting.table(
        ["PID", "Arrival", "Burst", "Priority"],
        [[p.pid, p.arrival, p.burst, p.priority] for p in procs])]
    for name, res in results.items():
        text.append(f"\n{name} Gantt chart:\n{reporting.gantt_text(res['gantt'])}")
        text.append(reporting.table(
            ["PID", "Start", "Finish", "Turnaround", "Waiting", "Response"],
            [[r["pid"], r["start"], r["finish"], r["turnaround"], r["waiting"],
              r["response"]] for r in res["rows"]]))
    headers = ["Algorithm", "Avg Wait", "Avg TAT", "Avg Resp", "CPU %",
               "Throughput", "Switches"]
    rows = [[n, f"{s['avg_waiting']:.2f}", f"{s['avg_turnaround']:.2f}",
             f"{s['avg_response']:.2f}", f"{s['cpu_util']:.1f}",
             f"{s['throughput']:.3f}", s["switches"]]
            for n, s in ((n, r["summary"]) for n, r in results.items())]
    text += ["\nComparison:", reporting.table(headers, rows)]
    reporting.save_csv(out / "scheduling.csv", headers, rows)
    reporting.bar_chart(
        out / "chart_scheduling.png", "CPU scheduling comparison", "Time units",
        list(results),
        {label: [round(r["summary"][key], 2) for r in results.values()]
         for label, key in (("Avg waiting", "avg_waiting"),
                            ("Avg turnaround", "avg_turnaround"),
                            ("Avg response", "avg_response"))})
    return "\n".join(text)


def run_memory(data, out):
    cfg = section(data, "memory", ["blocks", "requests", "reference", "frames"])
    fits = {s: memory.allocate(cfg["blocks"], cfg["requests"], s) for s in memory.FITS}
    text = [title("MEMORY MANAGEMENT"),
            f"Blocks  (KB): {cfg['blocks']}", f"Requests(KB): {cfg['requests']}"]
    for name, res in fits.items():
        text.append(f"\n{name}:")
        text.append(reporting.table(
            ["Request", "Block", "Left in block"],
            [[s, "FAILED" if b is None else f"B{b + 1}", "-" if left is None else left]
             for s, b, left in res["placed"]]))
    headers = ["Strategy", "Allocated", "Failed", "Utilisation %", "Ext. frag %"]
    rows = [[n, r["allocated"], r["failed"], f"{r['utilisation']:.1f}",
             f"{r['ext_frag']:.1f}"] for n, r in fits.items()]
    text += ["\nAllocation comparison:", reporting.table(headers, rows)]
    reporting.save_csv(out / "allocation.csv", headers, rows)

    policies = {p: memory.paging(cfg["reference"], cfg["frames"], p)
                for p in ("FIFO", "LRU", "Optimal")}
    text.append(f"\nPage reference string: {cfg['reference']}  frames={cfg['frames']}")
    text.append("\nLRU trace:")
    text.append(reporting.table(
        ["Step", "Page", "Frames", "Result"],
        [[i + 1, page, " ".join(map(str, frames)), "hit" if hit else "FAULT"]
         for i, (page, frames, hit) in enumerate(policies["LRU"]["trace"])]))
    headers = ["Policy", "Faults", "Hits", "Hit ratio %"]
    rows = [[n, r["faults"], r["hits"], f"{r['hit_ratio']:.1f}"] for n, r in policies.items()]
    text += ["\nPage replacement comparison:", reporting.table(headers, rows)]
    reporting.save_csv(out / "paging.csv", headers, rows)

    top = min(8, max(len(set(cfg["reference"])) + 1, cfg["frames"]))
    counts = list(range(1, top + 1))
    reporting.bar_chart(
        out / "chart_paging.png", "Page faults against number of frames", "Page faults",
        [str(c) for c in counts],
        {p: [memory.paging(cfg["reference"], c, p)["faults"] for c in counts]
         for p in policies})
    return "\n".join(text)


def run_deadlock(data, out):
    cfg = section(data, "deadlock", ["available", "maximum", "allocation",
                                     "requests_to_test", "detection"])
    res = deadlock.safety(cfg["available"], cfg["maximum"], cfg["allocation"])
    name = lambda i: f"P{i}"
    vec = lambda v: " ".join(map(str, v))
    text = [title("DEADLOCK MANAGEMENT"), f"Available: {vec(cfg['available'])}",
            reporting.table(["Process", "Allocation", "Maximum", "Need"],
                            [[name(i), vec(a), vec(m), vec(res["need"][i])]
                             for i, (a, m) in enumerate(zip(cfg["allocation"], cfg["maximum"]))]),
            "\nSafety algorithm steps:",
            reporting.table(["Process", "Need", "Work before", "Work after"],
                            [[name(i), vec(n), vec(b), vec(a)] for i, n, b, a in res["steps"]])]
    if res["safe"]:
        text.append("State is SAFE. Sequence: " + " -> ".join(map(name, res["sequence"])))
    else:
        text.append("State is UNSAFE.")
    if not isinstance(cfg["requests_to_test"], list):
        raise ValidationError("requests_to_test must be a list")
    text.append("\nResource requests (each tested against the initial state):")
    rows = []
    for item in cfg["requests_to_test"]:
        if not isinstance(item, dict) or "process" not in item or "request" not in item:
            raise ValidationError("each test request needs 'process' and 'request'")
        answer = deadlock.request(cfg["available"], cfg["maximum"], cfg["allocation"],
                                  item["process"], item["request"])
        rows.append([name(item["process"]), vec(item["request"]),
                     "GRANTED" if answer["granted"] else "DENIED", answer["reason"]])
    text.append(reporting.table(["Process", "Request", "Decision", "Reason"], rows))
    reporting.save_csv(out / "deadlock_requests.csv",
                       ["Process", "Request", "Decision", "Reason"], rows)
    det = section(cfg, "detection", ["available", "allocation", "requests"])
    stuck = deadlock.detect(det["available"], det["allocation"], det["requests"])
    text.append("\nDeadlock detection on second state: " +
                ("DEADLOCK among " + ", ".join(map(name, stuck)) if stuck else "no deadlock"))
    return "\n".join(text)


def run_storage(data, out):
    cfg = section(data, "storage", ["requests", "head", "disk_size", "direction"])
    results = {a: storage.disk_schedule(cfg["requests"], cfg["head"], cfg["disk_size"],
                                        cfg["direction"], a) for a in storage.ALGORITHMS}
    text = [title("STORAGE: DISK SCHEDULING"),
            f"Requests: {cfg['requests']}",
            f"Head: {cfg['head']}  Disk size: {cfg['disk_size']}  Direction: {cfg['direction']}"]
    for name, res in results.items():
        text.append(f"\n{name} path:\n  " + " -> ".join(map(str, res["path"])))
    headers = ["Algorithm", "Total movement", "Avg seek"]
    rows = [[n, r["movement"], f"{r['avg_seek']:.2f}"] for n, r in results.items()]
    text += ["\nComparison:", reporting.table(headers, rows)]
    reporting.save_csv(out / "disk.csv", headers, rows)
    reporting.bar_chart(out / "chart_disk.png", "Disk scheduling: total head movement",
                        "Cylinders", list(results),
                        {"Total head movement": [r["movement"] for r in results.values()]})
    return "\n".join(text)


def run_files(directory, out):
    rows = storage.file_report(directory)
    table_rows = [[r["path"], r["modified"], r["bytes"]] for r in rows]
    headers = ["File", "Last modified", "Bytes"]
    reporting.save_csv(out / "file_report.csv", headers, table_rows)
    body = reporting.table(headers, table_rows) if rows else "No regular files found."
    total = sum(r["bytes"] for r in rows)
    return "\n".join([title("STORAGE: FILE REPORT (via Bash)"), f"Directory: {directory}",
                      body, f"Files: {len(rows)}   Total size: {total} bytes"])


def run_compare(out):
    """Run every algorithm on the common datasets and tabulate the key metric."""
    cpu, paging, disk, names = {}, {}, {}, []
    for file in DATASETS:
        data = load_json(ROOT / "data" / file)
        names.append(file.replace(".json", "").replace("dataset_", ""))
        cfg = section(data, "scheduling", ["processes", "quantum"])
        procs = scheduling.parse_processes(cfg["processes"])
        for algo, res in scheduling.run_all(procs, cfg["quantum"]).items():
            key = "RR" if algo.startswith("RR") else algo
            cpu.setdefault(key, []).append(round(res["summary"]["avg_waiting"], 2))
        mem = section(data, "memory", ["reference", "frames"])
        for policy in ("FIFO", "LRU", "Optimal"):
            paging.setdefault(policy, []).append(
                memory.paging(mem["reference"], mem["frames"], policy)["faults"])
        sto = section(data, "storage", ["requests", "head", "disk_size", "direction"])
        for algo in storage.ALGORITHMS:
            disk.setdefault(algo, []).append(storage.disk_schedule(
                sto["requests"], sto["head"], sto["disk_size"], sto["direction"], algo)["movement"])
    text = [title("CROSS-DATASET COMPARISON")]
    for label, values, filename in (
            ("Average waiting time (CPU scheduling)", cpu, "compare_cpu.csv"),
            ("Page faults (page replacement)", paging, "compare_paging.csv"),
            ("Total head movement (disk scheduling)", disk, "compare_disk.csv")):
        headers = ["Algorithm"] + names
        rows = [[a] + v for a, v in values.items()]
        text += [f"\n{label}:", reporting.table(headers, rows)]
        reporting.save_csv(out / filename, headers, rows)
    # transpose so each dataset is one bar colour
    reporting.bar_chart(out / "chart_compare_cpu.png", "Average waiting time by dataset",
                        "Time units", list(cpu),
                        {n: [v[i] for v in cpu.values()] for i, n in enumerate(names)})
    return "\n".join(text)


MODULES = {"schedule": run_scheduling, "memory": run_memory,
           "deadlock": run_deadlock, "disk": run_storage}


def execute(command, input_path, out, directory=None):
    """Run one command with logging. Returns (exit_code, text)."""
    log.info("start command=%s input=%s", command, input_path)
    try:
        out.mkdir(parents=True, exist_ok=True)
        if command == "files":
            text = run_files(directory, out)
        elif command == "compare":
            text = run_compare(out)
        else:
            data = load_json(input_path)
            names = list(MODULES) if command == "all" else [command]
            text = "\n".join(MODULES[n](data, out) for n in names)
        (out / f"trace_{command}.txt").write_text(text + "\n", encoding="utf-8")
        log.info("success command=%s", command)
        return 0, text
    except ValidationError as exc:
        log.warning("invalid input command=%s: %s", command, exc)
        return 2, f"Input error: {exc}"
    except OSError as exc:
        log.error("system error command=%s: %s", command, exc)
        return 3, f"System error: {exc}"
    except Exception as exc:                      # last line of defence
        log.exception("unexpected error command=%s", command)
        return 1, f"Unexpected error: {exc} (details in logs/activity.log)"


MENU = """
==============================================
      INTEGRATED OS RESOURCE MANAGER
==============================================
 1. CPU scheduling
 2. Memory management
 3. Deadlock management
 4. Disk scheduling
 5. File report (Bash)
 6. Run all modules
 7. Compare common datasets
 0. Exit
"""
CHOICES = {"1": "schedule", "2": "memory", "3": "deadlock", "4": "disk",
           "5": "files", "6": "all", "7": "compare"}


def menu(out):
    try:
        while True:
            print(MENU)
            choice = input("Enter choice: ").strip()
            if choice == "0":
                print("Goodbye.")
                return 0
            command = CHOICES.get(choice)
            if not command:
                print("Invalid choice. Enter a number from 0 to 7.")
                log.warning("invalid menu choice: %r", choice)
                continue
            path, directory = DEFAULT_INPUT, None
            if command == "files":
                directory = input("Directory [/tmp/osrm_test]: ").strip() or "/tmp/osrm_test"
            elif command != "compare":
                path = input("Input file [data/sample_input.json]: ").strip() or DEFAULT_INPUT
            print(execute(command, path, out, directory)[1])
    except (EOFError, KeyboardInterrupt):
        print("\nExiting.")
        return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description="Integrated OS Resource Manager")
    parser.add_argument("command", nargs="?", choices=list(CHOICES.values()),
                        help="omit to open the interactive menu")
    parser.add_argument("-i", "--input", default=DEFAULT_INPUT, help="JSON input file")
    parser.add_argument("-d", "--dir", default="/tmp/osrm_test", help="directory for 'files'")
    parser.add_argument("-o", "--out", default=DEFAULT_OUT, type=Path, help="output folder")
    args = parser.parse_args(argv)
    if args.command is None:
        return menu(args.out)
    code, text = execute(args.command, args.input, args.out, args.dir)
    print(text, file=sys.stdout if code == 0 else sys.stderr)
    return code
