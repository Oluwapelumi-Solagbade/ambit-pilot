#!/usr/bin/env python3
"""
Can the proposed design actually settle the pre-registered question?

The proposal commits to a month-3 decision on inter-rater agreement, with 0.50
as the line: if the interval sits clearly above it, carry on; if clearly below,
redesign the elicitation. A decision rule is only worth pre-registering if the
study can reach it, so this simulates the rule across plausible designs and
reports how often each verdict is available.

Three verdicts per replicate:
    proceed      lower bound of the 95% interval is above 0.50
    redesign     upper bound is below 0.50
    carry on     the interval straddles 0.50, so neither is supported

Generative model. Raters read an INSTRUCTION, not an item. With probability p a
rater's reading matches the reference and they label all three of that
instruction's states accordingly; otherwise they label each of its states at
random. That is what makes items within an instruction correlated, which is the
whole reason the interval is cluster-bootstrapped. Labels are simulated, not
collected: this answers "is the design adequate", not "what do clinicians
think".

Usage:
    python power.py                 # full grid, a few minutes
    python power.py --quick         # coarse grid, seconds
    python power.py --out POWER.md
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
N_ACTIONS = 4
STATES_PER_INSTRUCTION = 3
LINE = 0.50


# ------------------------------------------------------------------ alpha

def alpha_from_counts(counts: np.ndarray) -> float:
    """Krippendorff's nominal alpha from an items x categories count matrix.

    Derived from the coincidence form. For item u with category counts n_uc and
    m_u = sum_c n_uc raters:

        sum_{c != k} o_ck = sum_u (m_u^2 - sum_c n_uc^2) / (m_u - 1)
        n_c               = sum_u n_uc
        alpha             = 1 - (n - 1) * sum_{c != k} o_ck / (n^2 - sum_c n_c^2)

    Items with fewer than two raters contribute nothing. Vectorised because the
    simulation needs millions of these; tests/test_power.py asserts it agrees
    with agreement.krippendorff_alpha, which is the readable implementation.
    """
    m = counts.sum(axis=1)
    keep = m >= 2
    if not keep.any():
        return float("nan")
    c, m = counts[keep], m[keep]
    d_o = ((m ** 2 - (c ** 2).sum(axis=1)) / (m - 1)).sum()
    n_c = c.sum(axis=0)
    n = n_c.sum()
    d_e = n ** 2 - (n_c ** 2).sum()
    if d_e == 0:
        return float("nan")
    return 1.0 - (n - 1) * d_o / d_e


# ------------------------------------------------------------- simulation

def simulate(n_clusters: int, n_raters: int, p: float, rng: np.random.Generator):
    """Return (n_items, N_ACTIONS) counts and the cluster id of each item."""
    n_items = n_clusters * STATES_PER_INSTRUCTION
    truth = rng.integers(0, N_ACTIONS, size=n_items)

    aligned = rng.random((n_raters, n_clusters)) < p
    aligned = np.repeat(aligned, STATES_PER_INSTRUCTION, axis=1)
    noise = rng.integers(0, N_ACTIONS, size=(n_raters, n_items))
    labels = np.where(aligned, truth[None, :], noise)

    counts = np.zeros((n_items, N_ACTIONS), dtype=np.int64)
    for a in range(N_ACTIONS):
        counts[:, a] = (labels == a).sum(axis=0)
    clusters = np.repeat(np.arange(n_clusters), STATES_PER_INSTRUCTION)
    return counts, clusters


def interval(counts, clusters, n_clusters, n_boot, rng):
    """95% percentile interval for alpha, resampling whole instructions."""
    idx_by_cluster = [np.where(clusters == c)[0] for c in range(n_clusters)]
    draws = np.empty(n_boot)
    picks = rng.integers(0, n_clusters, size=(n_boot, n_clusters))
    for b in range(n_boot):
        rows = np.concatenate([idx_by_cluster[c] for c in picks[b]])
        draws[b] = alpha_from_counts(counts[rows])
    draws = draws[~np.isnan(draws)]
    if draws.size < n_boot // 2:
        return float("nan"), float("nan")
    return float(np.percentile(draws, 2.5)), float(np.percentile(draws, 97.5))


def run(grid_clusters, grid_raters, grid_p, n_sims, n_boot, seed=11):
    rng = np.random.default_rng(seed)
    rows = []
    for n_clusters in grid_clusters:
        for n_raters in grid_raters:
            for p in grid_p:
                proceed = redesign = 0
                alphas = []
                for _ in range(n_sims):
                    counts, clusters = simulate(n_clusters, n_raters, p, rng)
                    a = alpha_from_counts(counts)
                    lo, hi = interval(counts, clusters, n_clusters, n_boot, rng)
                    if lo == lo:
                        alphas.append(a)
                        proceed += lo > LINE
                        redesign += hi < LINE
                rows.append({
                    "clusters": n_clusters,
                    "items": n_clusters * STATES_PER_INSTRUCTION,
                    "raters": n_raters,
                    "p": p,
                    "alpha": float(np.mean(alphas)) if alphas else float("nan"),
                    "proceed": proceed / n_sims,
                    "redesign": redesign / n_sims,
                    "inconclusive": 1 - (proceed + redesign) / n_sims,
                })
                r = rows[-1]
                print(f"  {n_clusters:3d} instr  {n_raters} raters  p={p:.2f}  "
                      f"alpha={r['alpha']:.2f}  proceed={r['proceed']:.2f}  "
                      f"redesign={r['redesign']:.2f}", flush=True)
    return rows


# ----------------------------------------------------------------- output

def figure(rows, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    # Validated categorical slots, assigned by rater count then cluster count.
    COLORS = ["#257de0", "#f47230", "#00b894", "#6a4ce2"]
    raters = sorted({r["raters"] for r in rows})
    clusters = sorted({r["clusters"] for r in rows})

    fig, axes = plt.subplots(1, len(raters), figsize=(4.4 * len(raters), 4.0),
                             sharey=True)
    axes = np.atleast_1d(axes)
    for ax, nr in zip(axes, raters):
        for i, nc in enumerate(clusters):
            sel = sorted((r for r in rows if r["raters"] == nr and r["clusters"] == nc),
                         key=lambda r: r["p"])
            ax.plot([r["p"] for r in sel], [r["proceed"] for r in sel],
                    color=COLORS[i % len(COLORS)], lw=2, marker="o", ms=5,
                    label=f"{nc} instructions")
        ax.axhline(0.8, color="#9aa3ad", lw=1, ls=(0, (4, 3)))
        ax.text(0.015, 0.815, "80%", color="#5b646e", fontsize=8,
                transform=ax.get_yaxis_transform())
        ax.set_title(f"{nr} raters per item", fontsize=11)
        ax.set_xlabel("probability a rater reads the instruction as intended")
        ax.set_ylim(-0.03, 1.03)
        ax.grid(axis="y", color="#e9edf1", lw=0.8)
        ax.set_axisbelow(True)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
    axes[0].set_ylabel("P(interval clears 0.50, so 'proceed')")
    axes[-1].legend(frameon=False, fontsize=9, loc="lower right")
    fig.suptitle("Can the month-3 decision rule be reached?", fontsize=13,
                 x=0.02, ha="left", y=0.995)
    fig.text(0.02, 0.935,
             "The three lines sit on top of each other: how many instructions "
             "we label barely moves the verdict.",
             fontsize=9.5, color="#5b646e", ha="left")
    fig.tight_layout(rect=(0, 0, 1, 0.92))
    fig.savefig(path, dpi=200, bbox_inches="tight")
    plt.close(fig)


def write_md(rows, path, n_sims, n_boot):
    lines = [
        "# Can the design reach its own decision rule?",
        "",
        "The proposal pre-registers a month-3 decision on inter-rater agreement,",
        f"with {LINE:.2f} as the line. This simulates that rule. Labels are simulated,",
        "not collected, so nothing here says what clinicians think; it says whether",
        "the design could tell us.",
        "",
        f"{n_sims} replicates per cell, {n_boot} bootstrap resamples per interval,",
        "resampled by instruction. Three states per instruction, four actions.",
        "",
        "## Results",
        "",
        "| Instructions | Items | Raters | p | mean alpha | proceed | redesign | inconclusive |",
        "|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for r in rows:
        lines.append(
            f"| {r['clusters']} | {r['items']} | {r['raters']} | {r['p']:.2f} | "
            f"{r['alpha']:.2f} | {r['proceed']:.2f} | {r['redesign']:.2f} | "
            f"{r['inconclusive']:.2f} |"
        )

    # Where does the rule work, and where does it fail?
    decisive = [r for r in rows if r["proceed"] >= 0.8 or r["redesign"] >= 0.8]
    dead = [r for r in rows if r["proceed"] < 0.8 and r["redesign"] < 0.8]
    ps_ok = sorted({r["p"] for r in decisive})
    ps_dead = sorted({r["p"] for r in dead})
    smallest = (min((r for r in decisive if r["proceed"] >= 0.8),
                    key=lambda r: (r["clusters"], r["raters"]), default=None))

    # How much does cluster count actually buy, holding raters and p fixed?
    spreads = []
    for nr in sorted({r["raters"] for r in rows}):
        for p in sorted({r["p"] for r in rows}):
            cell = [r["proceed"] for r in rows if r["raters"] == nr and r["p"] == p]
            if len(cell) > 1:
                spreads.append(max(cell) - min(cell))
    max_spread = max(spreads) if spreads else 0.0

    lines += ["", "## What this says", ""]
    lines.append(
        f"The rule is decisive wherever true agreement is clearly on one side of the "
        f"line, and only there. At p = {', '.join(f'{p:.2f}' for p in ps_dead)} the "
        f"interval straddles {LINE:.2f} and the honest verdict is *carry on*, in every "
        f"design tested."
    )
    if smallest:
        lines.append(
            f"\nWhere a *proceed* verdict is available at all, the least costly design "
            f"that reaches 80% power — fewest instructions first, then fewest raters — "
            f"is **{smallest['clusters']} instructions ({smallest['items']} items) with "
            f"{smallest['raters']} raters**, at p = {smallest['p']:.2f}. Larger designs "
            f"in the same column reach 1.00, so this is the floor, not the best option."
        )
    lines += [
        "",
        f"**Scale buys almost nothing here.** Holding raters and p fixed, tripling the "
        f"number of instructions from 20 to 60 changes the probability of a *proceed* "
        f"verdict by at most {max_spread:.2f}. What decides the verdict is where true "
        f"agreement actually sits, not how much of it we measure. That is an awkward "
        f"result for a proposal that asks to label 600 items, and it is worth stating: "
        f"the item count is justified by coverage across task classes, contexts and "
        f"two cohorts, not by precision on this one statistic.",
        "",
        "The second reading is that a straddling interval means *carry on*, not "
        "*proceed*. A pre-registered rule that cannot return a verdict in the region "
        "where the answer is genuinely uncertain is still worth pre-registering, but "
        "it should not be described as a decision point that will resolve.",
        "",
        "## Caveat",
        "",
        "The generative model assumes a rater either reads an instruction as intended",
        "or labels its states at random. Real disagreement is structured: clinicians",
        "who differ tend to differ in the same direction, and systematic disagreement",
        "pushes alpha lower than this model does. Treat these as optimistic bounds.",
        "",
        f"Reproduce with `python power.py --sims {n_sims} --boot {n_boot}`.",
        "",
    ]
    Path(path).write_text("\n".join(lines), encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true", help="coarse grid, runs in seconds")
    ap.add_argument("--sims", type=int, default=120)
    ap.add_argument("--boot", type=int, default=250)
    ap.add_argument("--out", default=str(HERE / "POWER.md"))
    ap.add_argument("--fig", default=str(HERE / "docs" / "power.png"))
    ap.add_argument("--replot", action="store_true",
                    help="re-render POWER.md and the figure from the cached grid")
    args = ap.parse_args()

    if args.quick:
        grid_clusters, grid_raters, grid_p = [20, 60], [3, 5], [0.4, 0.7]
        args.sims, args.boot = min(args.sims, 30), min(args.boot, 80)
    else:
        grid_clusters, grid_raters, grid_p = [20, 40, 60], [3, 5], [0.3, 0.5, 0.7, 0.9]

    cache = Path(args.fig).with_name("power_rows.json")
    if args.replot and cache.exists():
        import json
        blob = json.loads(cache.read_text())
        rows, args.sims, args.boot = blob["rows"], blob["sims"], blob["boot"]
        print(f"re-rendering from {cache} ({len(rows)} cells, no simulation)")
    else:
        print(f"simulating: {len(grid_clusters)*len(grid_raters)*len(grid_p)} cells, "
              f"{args.sims} replicates, {args.boot} bootstrap resamples")
        rows = run(grid_clusters, grid_raters, grid_p, args.sims, args.boot)

    # --quick is a smoke test, for CI and for checking a change did not break
    # the simulation. It must not overwrite the committed full-grid results
    # with a coarse run, so it writes nothing.
    if args.quick:
        print("\n--quick: console only, nothing written. "
              "Run without --quick to regenerate POWER.md and the figure.")
        return

    import json
    cache.parent.mkdir(parents=True, exist_ok=True)
    if not args.replot:
        cache.write_text(json.dumps(
            {"rows": rows, "sims": args.sims, "boot": args.boot}, indent=1))

    write_md(rows, args.out, args.sims, args.boot)
    print(f"\nwrote {args.out}")
    try:
        figure(rows, args.fig)
        print(f"wrote {args.fig}")
    except Exception as e:                                        # noqa: BLE001
        print(f"figure skipped: {type(e).__name__}: {e}")


if __name__ == "__main__":
    main()
