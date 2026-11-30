"""Storage: disk-head scheduling and a Bash-backed file report."""
import subprocess

from .logger import ROOT
from .validation import ValidationError, int_list, integer

ALGORITHMS = ("FCFS", "SSTF", "SCAN", "C-SCAN", "LOOK", "C-LOOK")


def disk_schedule(requests, head, size, direction, algorithm):
    """Return the head path and total movement.

    C-SCAN and C-LOOK include the return jump in the total.
    SCAN and C-SCAN travel to the disk edge only if requests remain
    on the other side.
    """
    integer(size, "disk_size", 1)
    integer(head, "head", 0, size - 1)
    requests = int_list(requests, "requests", 0, size - 1, allow_empty=True)
    if direction not in ("up", "down"):
        raise ValidationError("direction must be 'up' or 'down'")
    if algorithm not in ALGORITHMS:
        raise ValidationError(f"unknown disk algorithm: {algorithm}")

    if algorithm == "FCFS":
        path = list(requests)
    elif algorithm == "SSTF":
        pending, pos, path = list(requests), head, []
        while pending:
            pos = min(pending, key=lambda r: (abs(r - pos), r))
            pending.remove(pos)
            path.append(pos)
    else:
        up = direction == "up"
        ahead = sorted((r for r in requests if (r >= head if up else r <= head)),
                       reverse=not up)
        behind = [r for r in requests if (r < head if up else r > head)]
        circular = algorithm.startswith("C-")
        # circular policies keep the same direction; others reverse
        behind.sort(reverse=(not up) if circular else up)
        path = list(ahead)
        if behind and algorithm in ("SCAN", "C-SCAN"):
            edge, other = (size - 1, 0) if up else (0, size - 1)
            if not path or path[-1] != edge:
                path.append(edge)
            if circular and behind[0] != other:
                path.append(other)
        path += behind

    full = [head] + path
    movement = sum(abs(b - a) for a, b in zip(full, full[1:]))
    return {"path": full, "movement": movement,
            "avg_seek": movement / len(requests) if requests else 0.0}


def file_report(directory):
    """Run scripts/file_report.sh and parse its 'path | timestamp' lines."""
    script = ROOT / "scripts" / "file_report.sh"
    try:
        done = subprocess.run(["bash", str(script), str(directory)],
                              capture_output=True, text=True, timeout=30)
    except FileNotFoundError as exc:
        raise ValidationError("bash is not installed on this system") from exc
    except subprocess.TimeoutExpired as exc:
        raise ValidationError("file report timed out after 30 seconds") from exc
    if done.returncode != 0:
        raise ValidationError(done.stderr.strip() or "file report script failed")
    rows = []
    for line in done.stdout.splitlines():
        parts = line.rsplit(" | ", 2)
        if len(parts) == 3:
            rows.append({"path": parts[0], "modified": parts[1], "bytes": int(parts[2])})
    return rows
