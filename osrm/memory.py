"""Memory management: contiguous allocation and page replacement."""
from .validation import ValidationError, int_list, integer

FITS = ("First Fit", "Best Fit", "Worst Fit")


def allocate(blocks, requests, strategy):
    """Variable partitioning: the unused part of a block stays available."""
    blocks = int_list(blocks, "blocks", 1)
    requests = int_list(requests, "requests", 1)
    if strategy not in FITS:
        raise ValidationError(f"unknown strategy: {strategy}")
    free, placed = list(blocks), []
    for size in requests:
        options = [i for i, space in enumerate(free) if space >= size]
        if not options:
            placed.append((size, None, None))
            continue
        if strategy == "First Fit":
            choice = options[0]
        elif strategy == "Best Fit":
            choice = min(options, key=lambda i: free[i])
        else:
            choice = max(options, key=lambda i: free[i])
        free[choice] -= size
        placed.append((size, choice, free[choice]))
    used = sum(s for s, b, _ in placed if b is not None)
    total_free = sum(free)
    return {
        "placed": placed, "free": free,
        "allocated": sum(1 for _, b, _ in placed if b is not None),
        "failed": sum(1 for _, b, _ in placed if b is None),
        "utilisation": 100 * used / sum(blocks),
        # share of free memory that is outside the largest free hole
        "ext_frag": 100 * (1 - max(free) / total_free) if total_free else 0.0,
    }


def paging(reference, frames, policy):
    """Page replacement with FIFO, LRU or Optimal."""
    reference = int_list(reference, "reference", 0)
    integer(frames, "frames", 1, 1000)
    if policy not in ("FIFO", "LRU", "Optimal"):
        raise ValidationError(f"unknown policy: {policy}")
    memory, loaded, used, trace, faults = [], {}, {}, [], 0
    for t, page in enumerate(reference):
        hit = page in memory
        if not hit:
            faults += 1
            if len(memory) < frames:
                memory.append(page)
            else:
                if policy == "FIFO":
                    victim = min(memory, key=lambda p: loaded[p])
                elif policy == "LRU":
                    victim = min(memory, key=lambda p: used[p])
                else:
                    future = reference[t + 1:]
                    victim = max(memory, key=lambda p: future.index(p)
                                 if p in future else len(future) + 1)
                memory[memory.index(victim)] = page
            loaded[page] = t
        used[page] = t
        trace.append((page, list(memory), hit))
    return {"faults": faults, "hits": len(reference) - faults,
            "hit_ratio": 100 * (len(reference) - faults) / len(reference),
            "trace": trace}
