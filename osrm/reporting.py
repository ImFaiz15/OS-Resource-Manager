"""Tables, CSV export and comparison charts."""
import csv


def table(headers, rows):
    cells = [[str(h) for h in headers]] + [[str(c) for c in r] for r in rows]
    widths = [max(len(r[i]) for r in cells) for i in range(len(headers))]
    line = "+" + "+".join("-" * (w + 2) for w in widths) + "+"
    fmt = lambda r: "| " + " | ".join(c.ljust(w) for c, w in zip(r, widths)) + " |"
    return "\n".join([line, fmt(cells[0]), line] + [fmt(r) for r in cells[1:]] + [line])


def gantt_text(gantt, per_line=6):
    parts, previous = [], 0
    for pid, start, end in gantt:
        if start > previous:
            parts.append(f"[idle {previous}-{start}]")
        parts.append(f"[{pid} {start}-{end}]")
        previous = end
    return "\n".join("  " + " ".join(parts[i:i + per_line])
                     for i in range(0, len(parts), per_line))


def save_csv(path, headers, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(headers)
        writer.writerows(rows)


def bar_chart(path, title, ylabel, groups, series):
    """Grouped bar chart. series = {label: [one value per group]}.

    Returns False (and draws nothing) if matplotlib is not installed.
    """
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    colours = ["#2a78d6", "#eb6834", "#1baa7a"]
    fig, ax = plt.subplots(figsize=(8.5, 4.4))
    width = 0.8 / len(series)
    for i, (label, values) in enumerate(series.items()):
        xs = [g + (i - (len(series) - 1) / 2) * width for g in range(len(groups))]
        bars = ax.bar(xs, values, width * 0.92, label=label, color=colours[i % 3])
        ax.bar_label(bars, fmt="%g", fontsize=7.5, padding=2)
    ax.set_xticks(range(len(groups)), groups)
    ax.set_title(title, pad=28)
    ax.set_ylabel(ylabel)
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", alpha=0.25)
    ax.set_axisbelow(True)
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=len(series), frameon=False)
    fig.tight_layout()
    fig.savefig(path, dpi=180)
    plt.close(fig)
    return True
