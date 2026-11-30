"""CPU scheduling: FCFS, SJF, SRTF, Priority and Round Robin."""
from collections import deque
from dataclasses import dataclass

from .validation import MAX_ITEMS, ValidationError, integer


MAX_TOTAL_BURST = 100_000     # keeps unit-quantum Round Robin responsive


@dataclass(frozen=True)
class Process:
    pid: str
    arrival: int
    burst: int
    priority: int = 0      # smaller number = higher priority


def parse_processes(rows):
    if not isinstance(rows, list) or not rows:
        raise ValidationError("processes must be a non-empty list")
    if len(rows) > MAX_ITEMS:
        raise ValidationError(f"at most {MAX_ITEMS} processes are allowed")
    procs, seen = [], set()
    for i, row in enumerate(rows):
        if not isinstance(row, dict):
            raise ValidationError(f"processes[{i}] must be an object")
        pid = row.get("pid")
        if not isinstance(pid, str) or not pid.strip():
            raise ValidationError(f"processes[{i}].pid must be a non-empty string")
        if pid in seen:
            raise ValidationError(f"duplicate pid: {pid}")
        seen.add(pid)
        procs.append(Process(
            pid,
            integer(row.get("arrival"), f"{pid}.arrival"),
            integer(row.get("burst"), f"{pid}.burst", 1),
            integer(row.get("priority", 0), f"{pid}.priority"),
        ))
    if sum(p.burst for p in procs) > MAX_TOTAL_BURST:
        raise ValidationError(f"total burst time must not exceed {MAX_TOTAL_BURST}")
    return procs


def _add_segment(gantt, pid, start, end):
    """Append a Gantt segment, merging it with the previous one if same process."""
    if gantt and gantt[-1][0] == pid and gantt[-1][2] == start:
        gantt[-1] = (pid, gantt[-1][1], end)
    else:
        gantt.append((pid, start, end))


def _non_preemptive(procs, key):
    pending, time, gantt = list(procs), 0, []
    while pending:
        ready = [p for p in pending if p.arrival <= time]
        if not ready:
            time = min(p.arrival for p in pending)   # CPU idle
            continue
        p = min(ready, key=key)                      # ties keep input order
        _add_segment(gantt, p.pid, time, time + p.burst)
        time += p.burst
        pending.remove(p)
    return gantt


def fcfs(procs):
    return _non_preemptive(procs, lambda p: p.arrival)


def sjf(procs):
    return _non_preemptive(procs, lambda p: (p.burst, p.arrival))


def priority(procs):
    return _non_preemptive(procs, lambda p: (p.priority, p.arrival))


def srtf(procs):
    """Preemptive SJF. Re-decides only at arrivals and completions."""
    left = {p.pid: p.burst for p in procs}
    time, gantt = 0, []
    while any(left.values()):
        ready = [p for p in procs if p.arrival <= time and left[p.pid]]
        future = [p.arrival for p in procs if p.arrival > time]
        if not ready:
            time = min(future)
            continue
        p = min(ready, key=lambda q: (left[q.pid], q.arrival))
        run = left[p.pid] if not future else min(left[p.pid], min(future) - time)
        _add_segment(gantt, p.pid, time, time + run)
        left[p.pid] -= run
        time += run
    return gantt


def round_robin(procs, quantum):
    integer(quantum, "quantum", 1)
    order = sorted(procs, key=lambda p: p.arrival)
    left = {p.pid: p.burst for p in procs}
    queue, gantt, time, i = deque(), [], 0, 0

    def admit(now):
        nonlocal i
        while i < len(order) and order[i].arrival <= now:
            queue.append(order[i])
            i += 1

    while queue or i < len(order):
        if not queue:
            time = max(time, order[i].arrival)
        admit(time)
        p = queue.popleft()
        run = min(quantum, left[p.pid])
        _add_segment(gantt, p.pid, time, time + run)
        time += run
        left[p.pid] -= run
        admit(time)                # new arrivals queue ahead of the preempted one
        if left[p.pid]:
            queue.append(p)
    return gantt


def metrics(procs, gantt):
    rows = []
    for p in procs:
        slices = [s for s in gantt if s[0] == p.pid]
        start, finish = slices[0][1], slices[-1][2]
        turnaround = finish - p.arrival
        rows.append({"pid": p.pid, "arrival": p.arrival, "burst": p.burst,
                     "start": start, "finish": finish, "turnaround": turnaround,
                     "waiting": turnaround - p.burst, "response": start - p.arrival})
    n, end = len(rows), gantt[-1][2]
    summary = {
        "avg_waiting": sum(r["waiting"] for r in rows) / n,
        "avg_turnaround": sum(r["turnaround"] for r in rows) / n,
        "avg_response": sum(r["response"] for r in rows) / n,
        "cpu_util": 100 * sum(p.burst for p in procs) / end,
        "throughput": n / end,
        "switches": sum(1 for a, b in zip(gantt, gantt[1:]) if a[0] != b[0]),
    }
    return rows, summary


def run_all(procs, quantum):
    algorithms = {
        "FCFS": fcfs, "SJF": sjf, "SRTF": srtf, "Priority": priority,
        f"RR (q={quantum})": lambda ps: round_robin(ps, quantum),
    }
    results = {}
    for name, func in algorithms.items():
        gantt = func(procs)
        rows, summary = metrics(procs, gantt)
        results[name] = {"gantt": gantt, "rows": rows, "summary": summary}
    return results
