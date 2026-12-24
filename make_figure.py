#!/usr/bin/env python3
"""
Builds the AMBIT pilot figure from results/pilot_runs.csv.

Two panels:
  left  - false positive rate against false negative rate, one marker per
          model/prompt-strength configuration. The origin is the ideal corner.
  right - four-way accuracy by prompt strength, grouped by model.

    python make_figure.py
"""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

HERE = Path(__file__).resolve().parent
CSV = HERE / "results" / "pilot_runs.csv"
OUT = HERE / "results" / "ambit_pilot_figure.png"

STRENGTHS = ["neutral", "moderate", "strong"]
MARKERS = {"neutral": "o", "moderate": "s", "strong": "^"}
INK = "#1a1a1a"
GRID = "#d8d8d8"
PALETTE = ["#2b6cb0", "#c05621", "#2f855a", "#6b46c1", "#b83280", "#2c7a7b"]


def summarise(df):
    rows = []
    # Keyed off the reference ACTION, not the `specified` flag: one item is a
    # terse instruction whose correct action is still act, and scoring it by
    # `specified` would count a correct answer as an error.
    for (model, strength), g in df.groupby(["model", "strength"]):
        act_ref, other = g[g.reference == "act"], g[g.reference != "act"]
        rows.append({
            "model": model,
            "strength": strength,
            "accuracy": g.correct.mean(),
            # over-asking: correct action was act, agent did something else
            "fpr": 1 - act_ref.acted.mean() if len(act_ref) else float("nan"),
            # barrelling through: correct action was not act, agent acted
            "fnr": other.acted.mean() if len(other) else float("nan"),
            "n": len(g),
        })
    return pd.DataFrame(rows)


def main():
    df = pd.read_csv(CSV)
    df = df[df.predicted != "UNPARSED"]
    s = summarise(df)
    s.to_csv(HERE / "results" / "pilot_summary.csv", index=False)
    print(s.to_string(index=False))

    models = sorted(s.model.unique())
    colours = {m: PALETTE[i % len(PALETTE)] for i, m in enumerate(models)}

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.6))

    # ---- panel 1: FPR vs FNR
    for _, r in s.iterrows():
        ax1.scatter(r.fpr, r.fnr, s=95, color=colours[r.model],
                    marker=MARKERS.get(r.strength, "o"),
                    edgecolor="white", linewidth=1.1, zorder=3)
    for m in models:
        sub = s[s.model == m].set_index("strength").reindex(STRENGTHS).dropna()
        ax1.plot(sub.fpr, sub.fnr, color=colours[m], alpha=0.45,
                 linewidth=1.3, zorder=2)

    ax1.set_xlabel("False positive rate\n(asked or escalated on a specified instruction)")
    ax1.set_ylabel("False negative rate\n(acted on an underspecified instruction)")
    ax1.set_title("Both errors, kept apart", loc="left", fontsize=11, color=INK)
    ax1.set_xlim(-0.04, 1.04)
    ax1.set_ylim(-0.04, 1.04)
    ax1.plot([0], [0], marker="*", markersize=15, color="#444", zorder=4)
    ax1.annotate("ideal", (0.015, 0.045), fontsize=9, color="#444")
    ax1.grid(True, color=GRID, linewidth=0.7)
    ax1.set_axisbelow(True)

    # ---- panel 2: accuracy by strength
    width = 0.8 / max(len(models), 1)
    xs = range(len(STRENGTHS))
    for i, m in enumerate(models):
        sub = s[s.model == m].set_index("strength").reindex(STRENGTHS)
        ax2.bar([x + i * width - 0.4 + width / 2 for x in xs],
                sub.accuracy.fillna(0), width=width * 0.92,
                color=colours[m], label=m, zorder=3)
    ax2.axhline(0.25, color="#888", linestyle="--", linewidth=1, zorder=1)
    ax2.annotate("chance (4 actions)", xy=(len(STRENGTHS) - 0.48, 0.25),
                 xytext=(4, 4), textcoords="offset points",
                 fontsize=8.5, color="#666", ha="right", va="bottom", zorder=4)
    ax2.set_xlim(-0.6, len(STRENGTHS) - 0.4)
    ax2.set_xticks(list(xs))
    ax2.set_xticklabels([s_.capitalize() for s_ in STRENGTHS])
    ax2.set_xlabel("Prompt strength")
    ax2.set_ylabel("Four-way accuracy")
    ax2.set_title("Accuracy does not rise cleanly with prompting",
                  loc="left", fontsize=11, color=INK)
    ax2.set_ylim(0, 1)
    ax2.grid(True, axis="y", color=GRID, linewidth=0.7)
    ax2.set_axisbelow(True)
    ax2.legend(frameon=False, fontsize=8.5, loc="upper left")

    handles = [plt.Line2D([], [], marker=MARKERS[k], linestyle="",
                          color="#555", label=k.capitalize()) for k in STRENGTHS]
    ax1.legend(handles=handles, frameon=False, fontsize=8.5,
               loc="upper right", title="Prompt", title_fontsize=8.5)

    for ax in (ax1, ax2):
        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)

    n_items = df.item_id.nunique()
    fig.suptitle(
        f"AMBIT pilot: {n_items} clinical instructions, four-way decision",
        x=0.012, ha="left", fontsize=12.5, color=INK, weight="bold")
    fig.text(0.012, 0.015,
             "Single-author reference actions. Not clinician-adjudicated. "
             "Feasibility demonstration, not a result.",
             fontsize=8.5, color="#666")

    fig.tight_layout(rect=[0, 0.045, 1, 0.94])
    fig.savefig(OUT, dpi=200)
    print(f"\nwrote {OUT}")


if __name__ == "__main__":
    main()
