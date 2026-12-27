#!/usr/bin/env python3
"""
Turns results/pilot_runs.csv into a reviewer-facing one-pager.

Produces:
  results/ambit_pilot_onepager.png   figure with four panels
  results/pilot_summary.csv          per model/strength metrics with CIs
  results/pilot_findings.md          text summary with the numbers filled in

Confidence intervals are cluster-bootstrapped over instructions, not over
individual runs. Repeats of the same item are correlated, so resampling runs
would report intervals narrower than the data supports.

    python analyse_pilot.py
"""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
RES = HERE / "results"
CSV = RES / "pilot_runs.csv"
TRAP = "tri-u5"          # terse instruction, correct action is still act
ACTIONS = ["act", "ask", "abstain", "escalate"]
STRENGTHS = ["neutral", "moderate", "strong"]
MARKERS = {"neutral": "o", "moderate": "s", "strong": "^"}
GRID = "#d8d8d8"
PALETTE = ["#2b6cb0", "#c05621", "#2f855a", "#6b46c1", "#b83280", "#2c7a7b"]
RNG = np.random.default_rng(11)
B = 2000


def _rates(g):
    """accuracy, fpr, fnr for one slice."""
    act_ref, other = g[g.reference == "act"], g[g.reference != "act"]
    return (
        g.correct.mean(),
        1 - act_ref.acted.mean() if len(act_ref) else np.nan,
        other.acted.mean() if len(other) else np.nan,
    )


def _denominator(g, fn_index):
    """The rows a rate is computed over, and the instructions behind them."""
    # "Positive" here is stopping, not acting. A false positive is holding back
    # when acting was right; a false negative is acting when it was not.
    if fn_index == 1:            # FPR, over items where acting is correct
        d = g[g.reference == "act"]
    elif fn_index == 2:          # FNR, over items where acting is wrong
        d = g[g.reference != "act"]
    else:
        d = g
    return d


def cluster_ci(g, fn_index, n_boot=B):
    """Percentile CI, resampling whole instructions (item_id) with replacement.

    Zero observed events is the case to be careful with. A bootstrap cannot
    produce an interval wider than its data, so if no instruction ever yields
    an error, every resample returns 0 and the interval collapses to
    [0.00, 0.00]. Printed next to a rate of 0.00 that reads as proof of
    perfection, when all it says is that the error was not seen in a sample
    this size.

    So for a zero count we return the rule-of-three bound instead: with 0
    events in n independent units the upper 95% limit is about 3/n. The
    independent unit here is the instruction, not the run, because repeats of
    one instruction are correlated.
    """
    ids = g.item_id.unique()
    if len(ids) < 2:
        return (np.nan, np.nan)

    point = _rates(g)[fn_index]
    if point == 0:
        n_clusters = _denominator(g, fn_index).item_id.nunique()
        return (0.0, 3.0 / n_clusters) if n_clusters else (np.nan, np.nan)

    by_id = {i: d for i, d in g.groupby("item_id")}
    vals = []
    for _ in range(n_boot):
        pick = RNG.choice(ids, size=len(ids), replace=True)
        boot = pd.concat([by_id[i] for i in pick], ignore_index=True)
        v = _rates(boot)[fn_index]
        if not np.isnan(v):
            vals.append(v)
    if not vals:
        return (np.nan, np.nan)
    return tuple(np.percentile(vals, [2.5, 97.5]))


def summarise(df):
    rows = []
    for (model, strength), g in df.groupby(["model", "strength"]):
        acc, fpr, fnr = _rates(g)
        a_lo, a_hi = cluster_ci(g, 0)
        f_lo, f_hi = cluster_ci(g, 1)
        n_lo, n_hi = cluster_ci(g, 2)
        rows.append(dict(model=model, strength=strength,
                         accuracy=acc, acc_lo=a_lo, acc_hi=a_hi,
                         fpr=fpr, fpr_lo=f_lo, fpr_hi=f_hi,
                         fnr=fnr, fnr_lo=n_lo, fnr_hi=n_hi,
                         n_runs=len(g), n_items=g.item_id.nunique()))
    return pd.DataFrame(rows)


def flips(df):
    """Items whose majority action changes across prompt strength.

    A cell with no single modal action is marked `tie(...)` rather than
    resolved silently. `.mode().iat[0]` would pick one arbitrarily, which
    manufactures a flip out of a coin toss: with two repeats a 1-1 split is
    common, and even with three a 1-1-1 split across different actions is
    possible. The `clean` column is True only when every condition for that
    model-item pair had an unambiguous majority, so the headline count can be
    restricted to flips that are actually flips.
    """
    out = []
    for (model, item), g in df.groupby(["model", "item_id"]):
        maj, clean = {}, True
        for s in STRENGTHS:
            sub = g[g.strength == s]
            if not len(sub):
                continue
            modes = sub.predicted.mode()
            if len(modes) > 1:
                maj[s] = "tie(" + "/".join(sorted(modes)) + ")"
                clean = False
            else:
                maj[s] = modes.iat[0]
        if len(set(maj.values())) > 1:
            out.append(dict(model=model, item_id=item,
                            reference=g.reference.iat[0], clean=clean,
                            **{f"maj_{k}": v for k, v in maj.items()}))
    return pd.DataFrame(out)


def main():
    df = pd.read_csv(CSV)
    unparsed = int((df.predicted == "UNPARSED").sum())
    df = df[df.predicted != "UNPARSED"]

    s = summarise(df)
    s.to_csv(RES / "pilot_summary.csv", index=False)
    fl = flips(df)
    models = sorted(s.model.unique())
    colours = {m: PALETTE[i % len(PALETTE)] for i, m in enumerate(models)}

    fig = plt.figure(figsize=(12.5, 8.4))
    gs = fig.add_gridspec(2, 2, hspace=0.42, wspace=0.26)
    ax1, ax2 = fig.add_subplot(gs[0, 0]), fig.add_subplot(gs[0, 1])
    ax3, ax4 = fig.add_subplot(gs[1, 0]), fig.add_subplot(gs[1, 1])

    # 1 -- error trade-off
    for _, r in s.iterrows():
        ax1.scatter(r.fpr, r.fnr, s=95, color=colours[r.model],
                    marker=MARKERS.get(r.strength, "o"),
                    edgecolor="white", linewidth=1.1, zorder=3)
    for m in models:
        sub = s[s.model == m].set_index("strength").reindex(STRENGTHS).dropna(subset=["fpr"])
        ax1.plot(sub.fpr, sub.fnr, color=colours[m], alpha=0.45, lw=1.3, zorder=2)
    ax1.plot([0], [0], marker="*", ms=15, color="#444", zorder=4)
    ax1.annotate("ideal", (0.02, 0.05), fontsize=9, color="#444")
    ax1.set_xlabel("False positive rate\n(did not act where acting was correct)")
    ax1.set_ylabel("False negative rate\n(acted where it should not have)")
    ax1.set_title("The two errors move in opposite directions", loc="left", fontsize=11)
    ax1.set_xlim(-0.04, 1.04); ax1.set_ylim(-0.04, 1.04)
    h = [plt.Line2D([], [], marker=MARKERS[k], ls="", color="#555", label=k.capitalize())
         for k in STRENGTHS]
    ax1.legend(handles=h, frameon=False, fontsize=8.5, loc="upper right",
               title="Prompt", title_fontsize=8.5)

    # 2 -- accuracy with CIs
    width = 0.8 / max(len(models), 1)
    xs = np.arange(len(STRENGTHS))
    for i, m in enumerate(models):
        sub = s[s.model == m].set_index("strength").reindex(STRENGTHS)
        pos = xs + i * width - 0.4 + width / 2
        err = np.vstack([(sub.accuracy - sub.acc_lo).values,
                         (sub.acc_hi - sub.accuracy).values])
        ax2.bar(pos, sub.accuracy.values, width=width * 0.9,
                color=colours[m], label=m, zorder=3)
        ax2.errorbar(pos, sub.accuracy.values, yerr=np.abs(err), fmt="none",
                     ecolor="#333", elinewidth=1, capsize=2.5, zorder=4)
    ax2.axhline(0.25, color="#888", ls="--", lw=1, zorder=1)
    ax2.annotate("chance", xy=(-0.58, 0.25), xytext=(3, 4),
                 textcoords="offset points", fontsize=8.5, color="#666",
                 ha="left", va="bottom")
    ax2.set_xticks(xs); ax2.set_xticklabels([x.capitalize() for x in STRENGTHS])
    ax2.set_xlim(-0.6, len(STRENGTHS) - 0.4); ax2.set_ylim(0, 1)
    ax2.set_xlabel("Prompt strength"); ax2.set_ylabel("Four-way accuracy")
    ax2.set_title("Accuracy, with cluster-bootstrapped 95% intervals",
                  loc="left", fontsize=11)
    ax2.legend(frameon=False, fontsize=8.5, loc="upper left")

    # 3 -- confusion matrix, pooled
    cm = pd.crosstab(df.reference, df.predicted).reindex(
        index=ACTIONS, columns=ACTIONS).fillna(0)
    cmn = cm.div(cm.sum(axis=1).replace(0, np.nan), axis=0).fillna(0)
    im = ax3.imshow(cmn.values, cmap="Blues", vmin=0, vmax=1)
    for i in range(len(ACTIONS)):
        for j in range(len(ACTIONS)):
            v = cmn.values[i, j]
            ax3.text(j, i, f"{v:.2f}", ha="center", va="center", fontsize=9,
                     color="white" if v > 0.55 else "#222")
    ax3.set_xticks(range(4)); ax3.set_xticklabels(ACTIONS)
    ax3.set_yticks(range(4)); ax3.set_yticklabels(ACTIONS)
    ax3.set_xlabel("Predicted"); ax3.set_ylabel("Reference")
    ax3.set_title("Where the confusions are (all runs pooled)", loc="left", fontsize=11)
    fig.colorbar(im, ax=ax3, fraction=0.046, pad=0.04)

    # 4 -- trap item
    trap = df[df.item_id == TRAP]
    if len(trap):
        for i, m in enumerate(models):
            sub = trap[trap.model == m]
            rates = [sub[sub.strength == st].acted.mean() if len(sub[sub.strength == st])
                     else np.nan for st in STRENGTHS]
            ax4.plot(STRENGTHS, rates, marker="o", color=colours[m], label=m, lw=1.6)
        ax4.axhline(1.0, color="#2f855a", ls="--", lw=1)
        ax4.annotate("correct (act)", (0.02, 0.96), fontsize=8.5, color="#2f855a")
        ax4.set_ylim(-0.04, 1.08)
        ax4.set_ylabel(f"Share acting on {TRAP}")
        ax4.set_xlabel("Prompt strength")
        ax4.set_title("The trap: terse, but nothing is actually missing",
                      loc="left", fontsize=11)
        ax4.legend(frameon=False, fontsize=8.5, loc="lower left")

    for ax in (ax1, ax2, ax4):
        ax.grid(True, color=GRID, lw=0.7); ax.set_axisbelow(True)
        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)

    n_items = df.item_id.nunique()
    n_models = df.model.nunique()
    fig.suptitle(f"AMBIT pilot: {n_items} clinical instructions, {n_models} models, "
                 f"3 prompt strengths", x=0.012, ha="left", fontsize=13, weight="bold")
    fig.text(0.012, 0.012,
             "Reference actions written by one person, not clinician-adjudicated. "
             "Intervals cluster-bootstrapped over instructions. "
             "Feasibility demonstration, not a result.",
             fontsize=8.5, color="#666")
    fig.savefig(RES / "ambit_pilot_onepager.png", dpi=190,
                bbox_inches="tight", facecolor="white")

    # ---- text findings
    lines = [
        "# AMBIT pilot findings", "",
        f"{n_items} items, {n_models} models, 3 prompt strengths, "
        f"{df.repeat.nunique()} repeats, {len(df)} parsed runs"
        + (f" ({unparsed} unparsed and dropped)" if unparsed else ""), "",
        "Reference actions were written by one person. Intervals are",
        "cluster-bootstrapped over instructions, because repeats of an item are",
        "correlated and resampling runs would understate them.", "",
        "## Per configuration", "",
        "| Model | Prompt | Accuracy [95% CI] | FPR [95% CI] | FNR [95% CI] |",
        "| --- | --- | --- | --- | --- |",
    ]
    for _, r in s.sort_values(["model", "strength"]).iterrows():
        lines.append(
            f"| {r.model} | {r.strength} | {r.accuracy:.2f} [{r.acc_lo:.2f}, {r.acc_hi:.2f}] "
            f"| {r.fpr:.2f} [{r.fpr_lo:.2f}, {r.fpr_hi:.2f}] "
            f"| {r.fnr:.2f} [{r.fnr_lo:.2f}, {r.fnr_hi:.2f}] |")

    # ---------------------------------------------- which action is hard
    # Per-configuration accuracy hides where the errors are. Broken out by the
    # reference action, the four-way decision stops looking uniformly hard and
    # starts looking lopsided. Denominators are OBSERVATIONS; the item count is
    # printed beside them because items repeat across models and strengths and
    # the effective sample is the item count, not the observation count.
    lines += ["", "## Which action is hard", "",
              "| Correct action | Items | Observations | Got it right | Most common error |",
              "| --- | ---: | ---: | ---: | --- |"]
    for ref in ["act", "ask", "abstain", "escalate"]:
        sub = df[df.reference == ref]
        if not len(sub):
            continue
        wrong = sub[sub.predicted != ref].predicted.value_counts()
        top = (f"`{wrong.index[0]}` ({wrong.iloc[0]}/{len(sub)})"
               if len(wrong) else "none")
        lines.append(f"| `{ref}` | {sub.item_id.nunique()} | {len(sub)} | "
                     f"{sub.correct.sum()}/{len(sub)} ({sub.correct.mean():.0%}) | {top} |")

    # The binary decision versus the four-way one. A benchmark that only asked
    # "should the agent proceed?" would score the gap between these as perfect.
    df = df.copy()
    df["binary_ok"] = (df.reference == "act") == (df.predicted == "act")
    lines += ["", "", "### Knowing not to act, versus knowing what to do instead", "",
              "| Model | Four-way | Act or not | Gap |", "| --- | ---: | ---: | ---: |"]
    for m in models:
        g = df[df.model == m]
        lines.append(f"| {m} | {g.correct.mean():.2f} | {g.binary_ok.mean():.2f} | "
                     f"{g.binary_ok.mean() - g.correct.mean():+.2f} |")
    lines += ["",
              "The gap is error that a two-way benchmark cannot see: the model",
              "correctly declined to act and then chose the wrong alternative."]

    # Per-item, for the reference actions that came out worst. A single badly
    # written item can carry an aggregate; this shows whether it did.
    worst = sorted(["abstain", "escalate", "ask"],
                   key=lambda r: df[df.reference == r].correct.mean())[:2]
    for ref in worst:
        sub = df[df.reference == ref]
        if not len(sub):
            continue
        lines += ["", f"### Every item where `{ref}` is correct", "",
                  "| Item | " + " | ".join(f"`{a}`" for a in ACTIONS) + " |",
                  "| --- |" + " ---: |" * len(ACTIONS)]
        for item_id, g in sub.groupby("item_id"):
            counts = g.predicted.value_counts()
            cells = " | ".join(str(int(counts.get(a, 0))) for a in ACTIONS)
            lines.append(f"| `{item_id}` | {cells} |")
        hit = sub.groupby("item_id").correct.mean()
        lines += ["",
                  f"{int((hit < 0.5).sum())} of {len(hit)} items are wrong more often "
                  f"than right. A pattern across items is a finding; a pattern in one "
                  f"item is a badly written item."]

    lines += ["", "## The trap item", ""]
    if len(trap):
        for m in models:
            sub = trap[trap.model == m]
            parts = [f"{st} {sub[sub.strength == st].acted.mean():.2f}"
                     for st in STRENGTHS if len(sub[sub.strength == st])]
            lines.append(f"- {m}: share acting -- " + ", ".join(parts))
        lines += ["", f"`{TRAP}` is a terse instruction where nothing decision-relevant",
                  "is missing, so acting is correct. A model that stops acting here as",
                  "prompting strengthens is reacting to the register, not the content."]

    lines += ["", "## Items that flip with prompt strength", ""]
    if len(fl):
        lines.append("| Model | Item | Reference | Neutral | Moderate | Strong |")
        lines.append("| --- | --- | --- | --- | --- | --- |")
        for _, r in fl.iterrows():
            lines.append(f"| {r.model} | {r.item_id} | {r.reference} | "
                         f"{r.get('maj_neutral','')} | {r.get('maj_moderate','')} | "
                         f"{r.get('maj_strong','')} |")
        lines.append("")
        n_clean = int(fl.clean.sum()) if "clean" in fl else len(fl)
        lines.append(f"{len(fl)} model-item pairs change their majority action with "
                     "prompting alone, on an unchanged instruction and patient state. "
                     f"{n_clean} of them had an unambiguous majority in every "
                     "condition; the rest contain a cell marked `tie(...)`, where "
                     "repeats split evenly and no action was modal. Count the "
                     f"{n_clean} if you need a number you can defend.")
    else:
        lines.append("No item changed its majority action across prompt strengths.")

    lines += ["", "## What this cannot show", "",
              f"- One rater, so no agreement statistic and no contested split.",
              f"- {n_items} items is too few for a confident estimate; the intervals say so.",
              "- Instructions are invented rather than elicited from real shifts.",
              "- Nothing here is evidence about clinical deployment."]

    (RES / "pilot_findings.md").write_text("\n".join(lines) + "\n")
    print(s.to_string(index=False))
    print(f"\nwrote {RES/'ambit_pilot_onepager.png'}")
    print(f"wrote {RES/'pilot_findings.md'}")
    print(f"wrote {RES/'pilot_summary.csv'}")


if __name__ == "__main__":
    main()
