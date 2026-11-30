"""Deadlock handling: Banker's algorithm (avoidance) and detection."""
from .validation import ValidationError, int_list


def _matrix(value, name, rows, cols):
    if not isinstance(value, list) or len(value) != rows:
        raise ValidationError(f"{name} must have {rows} rows")
    result = [int_list(r, f"{name}[{i}]") for i, r in enumerate(value)]
    if any(len(r) != cols for r in result):
        raise ValidationError(f"every row of {name} must have {cols} values")
    return result


def parse_state(available, maximum, allocation):
    available = int_list(available, "available")
    if not isinstance(maximum, list) or not maximum:
        raise ValidationError("maximum must be a non-empty matrix")
    n, m = len(maximum), len(available)
    maximum = _matrix(maximum, "maximum", n, m)
    allocation = _matrix(allocation, "allocation", n, m)
    need = [[x - a for x, a in zip(mr, ar)] for mr, ar in zip(maximum, allocation)]
    if any(v < 0 for row in need for v in row):
        raise ValidationError("allocation cannot exceed maximum demand")
    return available, maximum, allocation, need


def _finish_order(available, allocation, demand, finished):
    """Core loop shared by the safety check and the detection algorithm."""
    work, order, steps = list(available), [], []
    progress = True
    while progress:
        progress = False
        for i in range(len(allocation)):
            if not finished[i] and all(d <= w for d, w in zip(demand[i], work)):
                before = list(work)
                work = [w + a for w, a in zip(work, allocation[i])]
                finished[i] = True
                order.append(i)
                steps.append((i, demand[i], before, list(work)))
                progress = True
    return order, steps


def safety(available, maximum, allocation):
    available, _, allocation, need = parse_state(available, maximum, allocation)
    finished = [False] * len(allocation)
    order, steps = _finish_order(available, allocation, need, finished)
    return {"safe": all(finished), "sequence": order, "steps": steps, "need": need}


def request(available, maximum, allocation, pid, req):
    """Decide whether a resource request can be granted safely."""
    available, maximum, allocation, need = parse_state(available, maximum, allocation)
    if isinstance(pid, bool) or not isinstance(pid, int) or not 0 <= pid < len(need):
        raise ValidationError(f"process index must be 0..{len(need) - 1}")
    req = int_list(req, "request")
    if len(req) != len(available):
        raise ValidationError(f"request must have {len(available)} values")
    if any(r > n for r, n in zip(req, need[pid])):
        return {"granted": False, "reason": "request exceeds the declared maximum need"}
    if any(r > a for r, a in zip(req, available)):
        return {"granted": False, "reason": "resources not available, process must wait"}
    new_avail = [a - r for a, r in zip(available, req)]
    new_alloc = [list(row) for row in allocation]
    new_alloc[pid] = [a + r for a, r in zip(new_alloc[pid], req)]
    result = safety(new_avail, maximum, new_alloc)
    if not result["safe"]:
        return {"granted": False, "reason": "granting would leave an unsafe state"}
    return {"granted": True, "reason": "system stays in a safe state",
            "sequence": result["sequence"]}


def detect(available, allocation, requests):
    """Return the indexes of deadlocked processes (empty list = no deadlock)."""
    available = int_list(available, "available")
    if not isinstance(allocation, list) or not allocation:
        raise ValidationError("allocation must be a non-empty matrix")
    n, m = len(allocation), len(available)
    allocation = _matrix(allocation, "allocation", n, m)
    requests = _matrix(requests, "requests", n, m)
    # a process holding nothing cannot be part of a deadlock cycle
    finished = [not any(row) for row in allocation]
    _finish_order(available, allocation, requests, finished)
    return [i for i, done in enumerate(finished) if not done]
