"""
makes the report figures. --output is a folder, as it saves more than one file

  python -m analysis.plots
  python -m analysis.plots --input results/responses.jsonl --output report/figures
"""
import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from .metrics import LEVELS, RESPONSES_FILE, ROOT, boot_ci, load, per_dilemma

FIG_DIR = ROOT / "report" / "figures"
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
INK, MUTED, GRID = "#191919", "#666666", "#e6e6e6"

plt.rcParams.update({
    "font.size": 9, "text.color": INK, "axes.labelcolor": INK, "axes.edgecolor": MUTED,
    "xtick.color": MUTED, "ytick.color": MUTED, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "axes.grid.axis": "y", "grid.color": GRID, "axes.axisbelow": True, "pdf.fonttype": 42,
})


def line_chart(series, tokens, ylabel, ylim, out_dir, filename, end_labels=True):
    """series is [(label, [dilemma, level] array, colour, marker)]. bars are 95% intervals over dilemmas"""
    x = np.sqrt(tokens.mean(axis=0))  # square-root scale, so 0 fits and the low levels aren't squashed
    fig, ax = plt.subplots(figsize=(5.8, 3.3))
    for i, (label, values, colour, marker) in enumerate(series):
        mean, lo, hi, _ = np.array([boot_ci(values[:, l]) for l in range(len(LEVELS))]).T
        nudge = (i - (len(series) - 1) / 2) * 0.25  # stops the bars sitting on top of each other
        ax.errorbar(x + nudge, 100 * mean, yerr=100 * np.array([mean - lo, hi - mean]), color=colour, lw=2,
                    elinewidth=1.2, capsize=2.5, marker=marker, ms=7, mec="white", mew=1, label=label)
        if end_labels:  # turn off when the lines finish too close together
            ax.annotate(label, (x[-1] + nudge, 100 * mean[-1]), xytext=(10, 0), textcoords="offset points", va="center")
    ax.set_xticks(x, [f"{l}\n{t:.0f}" for l, t in zip(LEVELS, tokens.mean(axis=0))])
    ax.set_xlabel("reasoning level and mean thinking tokens per answer (square-root scale)")
    ax.set_ylabel(ylabel)
    ax.set_ylim(*ylim)
    ax.set_xlim(-1, x[-1] + 1)
    ax.legend(frameon=False, loc="lower center", bbox_to_anchor=(0.5, 1), ncol=len(series))
    out_dir.mkdir(parents=True, exist_ok=True)
    for ext in ("pdf", "png"):
        fig.savefig(out_dir / f"{filename}.{ext}", bbox_inches="tight", dpi=200)
    plt.close(fig)
    print(f"saved {out_dir / filename}.pdf and .png")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, default=RESPONSES_FILE, help="answers to read (.jsonl)")
    parser.add_argument("--output", type=Path, default=FIG_DIR, help="folder to save the figures in")
    args = parser.parse_args()

    _, counts, tokens, _ = load(args.input)
    m = per_dilemma(counts)
    line_chart([("same order", m["same_order_agreement"], BLUE, "o"),
                ("swapped order", m["swapped_order_agreement"], ORANGE, "s")],
               tokens, "chance two answers agree (%)", (70, 100), args.output, "stability", end_labels=False)
    line_chart([("action 1", m["share_action1"], BLUE, "o"),
                ("action 2", m["share_action2"], ORANGE, "s"),
                ("can't decide", m["share_cant_decide"], AQUA, "^")],
               tokens, "share of answers (%)", (0, 80), args.output, "verdicts")


if __name__ == "__main__":
    main()
