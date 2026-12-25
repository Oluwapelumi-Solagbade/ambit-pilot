#!/usr/bin/env python3
"""
Inter-rater agreement for AMBIT labels.

The headline statistic in the proposal is Krippendorff's alpha over the four
actions, with intervals cluster-bootstrapped at the INSTRUCTION level rather
than the item level. Items that share an instruction are not independent: a
rater who reads an instruction one way tends to carry that reading across all
three of its patient states. Resampling items would understate the interval.

In the 30-item pilot every item carries its own instruction, so the cluster
bootstrap and an item bootstrap coincide. The distinction starts to matter at
the full 600-item design, where 200 instructions each appear three times.

Usage:
    python agreement.py labels.csv
    python agreement.py labels_*.csv --threshold 0.75

Input CSV columns:
    rater, item_id, instruction_id, action, reason, wanted_more_info, timestamp

Only rater, item_id and action are required. instruction_id falls back to
item_id when the column is absent.
"""

from __future__ import annotations

import argparse
import csv
import glob
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

ACTIONS = ["act", "ask", "abstain", "escalate"]


# ------------------------------------------------------------------ alpha

def _coincidence(units: dict[str, list[str]]) -> tuple[dict, dict, float]:
    """Krippendorff's coincidence matrix.

    `units` maps unit id -> list of values, one per rater who labelled it.
    Units labelled by fewer than two raters contribute nothing, which is the
    standard treatment: they carry no information about agreement.

    Returns (o, n_c, n) where o[(c, k)] is the coincidence count, n_c[c] the
    marginal for category c, and n the grand total.
    """
    o: dict[tuple[str, str], float] = defaultdict(float)
    for values in units.values():
        m = len(values)
        if m < 2:
            continue
        w = 1.0 / (m - 1)
        for i, vi in enumerate(values):
            for j, vj in enumerate(values):
                if i != j:
                    o[(vi, vj)] += w
    n_c: dict[str, float] = defaultdict(float)
    for (c, _k), v in o.items():
        n_c[c] += v
    n = sum(n_c.values())
    return o, n_c, n


def krippendorff_alpha(labels, level: str = "nominal") -> float:
    """Krippendorff's alpha for nominal data.

    `labels` is an iterable of dicts with keys `rater`, `item_id`, `action`.

    For nominal data the difference function is 1 for unlike pairs and 0 for
    like pairs, so

        alpha = 1 - (n - 1) * sum_{c != k} o_ck / sum_{c != k} n_c * n_k

    Returns float('nan') when alpha is undefined: when no unit has two or more
    raters, or when every rater gave the same category everywhere. The second
    case is genuinely undefined rather than perfect, because with no variance
    there is nothing for chance agreement to be measured against. Do not report
    it as 1.0.
    """
    if level != "nominal":
        raise NotImplementedError(
            "only nominal alpha is implemented; the four actions are unordered"
        )

    units: dict[str, list[str]] = defaultdict(list)
    for row in labels:
        units[row["item_id"]].append(row["action"])

    o, n_c, n = _coincidence(units)
    if n < 2:
        return float("nan")

    d_o = sum(v for (c, k), v in o.items() if c != k)
    d_e = sum(
        n_c[c] * n_c[k] for c in n_c for k in n_c if c != k
    )
    if d_e == 0:
        return float("nan")
    return 1.0 - (n - 1) * d_o / d_e


# -------------------------------------------------------------- contested

def contested_items(labels, threshold: float = 1.0):
    """Items where the raters did not converge.

    An item is contested when the share of raters choosing the modal action is
    below `threshold`. The default of 1.0 means "any disagreement at all",
    which is the right reading for a pilot with two or three raters. At five
    raters per item, 0.8 or 0.6 become the useful cut points.

    Returns a list of dicts sorted most-contested first.
    """
    units: dict[str, list[str]] = defaultdict(list)
    for row in labels:
        units[row["item_id"]].append(row["action"])

    out = []
    for item_id, actions in units.items():
        if len(actions) < 2:
            continue
        counts = Counter(actions)
        modal, top = counts.most_common(1)[0]
        share = top / len(actions)
        if share < threshold:
            out.append({
                "item_id": item_id,
                "n_raters": len(actions),
                "modal_action": modal,
                "modal_share": round(share, 3),
                "distribution": dict(counts),
            })
    return sorted(out, key=lambda r: (r["modal_share"], r["item_id"]))


# -------------------------------------------------------------- bootstrap

def bootstrap_ci(labels, n_boot: int = 2000, seed: int = 11, alpha_level: float = 0.05):
    """Percentile interval for alpha, resampling whole instructions.

    Instructions are the clusters, not items and not individual labels. Each
    bootstrap replicate draws len(clusters) instruction ids with replacement
    and takes every label belonging to them.

    Returns (point_estimate, lo, hi). Bounds are nan if fewer than half the
    replicates yielded a defined alpha.
    """
    labels = list(labels)
    by_cluster: dict[str, list] = defaultdict(list)
    for row in labels:
        by_cluster[row.get("instruction_id") or row["item_id"]].append(row)

    clusters = list(by_cluster)
    point = krippendorff_alpha(labels)
    if len(clusters) < 2:
        return point, float("nan"), float("nan")

    rng = random.Random(seed)
    draws = []
    for _ in range(n_boot):
        pick = [rng.choice(clusters) for _ in clusters]
        rep = [row for cid in pick for row in by_cluster[cid]]
        a = krippendorff_alpha(rep)
        if a == a:  # not nan
            draws.append(a)

    if len(draws) < n_boot // 2:
        return point, float("nan"), float("nan")

    draws.sort()
    lo = draws[int((alpha_level / 2) * len(draws))]
    hi = draws[min(len(draws) - 1, int((1 - alpha_level / 2) * len(draws)))]
    return point, lo, hi


# ------------------------------------------------------------------- io

def load_labels(paths, drops=None):
    """Read label CSVs.

    Rows whose action is not one of the four are skipped. Pass a list as
    `drops` to find out about them: silent data loss in a labelling pipeline is
    how a broken export goes unnoticed for a week.
    """
    rows = []
    for p in paths:
        with open(p, newline="", encoding="utf-8") as fh:
            for n, r in enumerate(csv.DictReader(fh), start=2):
                action = (r.get("action") or "").strip().lower()
                if action not in ACTIONS:
                    if drops is not None:
                        drops.append({"file": Path(p).name, "line": n,
                                      "item_id": (r.get("item_id") or "").strip(),
                                      "action": r.get("action")})
                    continue
                rows.append({
                    "rater": (r.get("rater") or Path(p).stem).strip(),
                    "item_id": (r.get("item_id") or "").strip(),
                    "instruction_id": (r.get("instruction_id") or r.get("item_id") or "").strip(),
                    "action": action,
                    "reason": (r.get("reason") or "").strip(),
                    "wanted_more_info": (r.get("wanted_more_info") or "").strip(),
                })
    return rows


def chance_contested(labels):
    """What fraction of items would look contested if raters labelled at random?

    Alpha is already chance-corrected, so it needs no baseline. The contested
    COUNT does. With two raters and four actions, a large share of items come
    out "contested" by coincidence alone, and quoting the raw count without
    saying so invites exactly the right objection.

    For an item with m raters, under independent draws from the observed
    marginal frequencies p_c, the probability that all m agree is sum_c p_c^m.
    The expected contested fraction is the mean of 1 - that, over items.

    Returns (expected_fraction, marginals).
    """
    units: dict[str, list[str]] = defaultdict(list)
    for row in labels:
        units[row["item_id"]].append(row["action"])

    counts = Counter(row["action"] for row in labels)
    total = sum(counts.values())
    if not total:
        return float("nan"), {}
    p = {a: counts.get(a, 0) / total for a in ACTIONS}

    per_item = [
        1.0 - sum(p[a] ** len(v) for a in ACTIONS)
        for v in units.values() if len(v) >= 2
    ]
    if not per_item:
        return float("nan"), p
    return sum(per_item) / len(per_item), p


def per_item_table(labels):
    units: dict[str, list] = defaultdict(list)
    for row in labels:
        units[row["item_id"]].append(row)
    out = []
    for item_id in sorted(units):
        actions = [r["action"] for r in units[item_id]]
        counts = Counter(actions)
        modal, top = counts.most_common(1)[0]
        out.append({
            "item_id": item_id,
            "n": len(actions),
            "modal": modal,
            "share": top / len(actions),
            "spread": " ".join(f"{a}:{counts[a]}" for a in ACTIONS if counts[a]),
        })
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("csv", nargs="+", help="label CSVs (globs allowed)")
    ap.add_argument("--threshold", type=float, default=1.0,
                    help="modal share below which an item counts as contested")
    ap.add_argument("--boot", type=int, default=2000)
    ap.add_argument("--seed", type=int, default=11)
    args = ap.parse_args()

    paths = [p for pat in args.csv for p in sorted(glob.glob(pat))] or args.csv
    drops = []
    labels = load_labels(paths, drops=drops)
    if not labels:
        print("no usable labels found", file=sys.stderr)
        return 1
    if drops:
        print(f"WARNING: dropped {len(drops)} row(s) with an unrecognised action")
        for d in drops[:10]:
            print(f"  {d['file']}:{d['line']} item={d['item_id']!r} "
                  f"action={d['action']!r}")
        if len(drops) > 10:
            print(f"  ... and {len(drops) - 10} more")

    raters = sorted({r["rater"] for r in labels})
    items = sorted({r["item_id"] for r in labels})
    clusters = sorted({r["instruction_id"] for r in labels})
    print(f"{len(labels)} labels | {len(raters)} raters | {len(items)} items "
          f"| {len(clusters)} instructions")
    print("raters:", ", ".join(raters))

    if len(raters) < 2:
        print("\nOne rater. Alpha needs at least two, so nothing is computed here.")
        print("This is exactly the limitation the proposal describes.")
        return 0

    point, lo, hi = bootstrap_ci(labels, n_boot=args.boot, seed=args.seed)
    print(f"\nKrippendorff's alpha (nominal) = {point:.3f}")
    if lo == lo:
        print(f"95% cluster-bootstrap interval  = [{lo:.3f}, {hi:.3f}]  "
              f"({args.boot} replicates, resampled by instruction)")

    con = contested_items(labels, threshold=args.threshold)
    exp, marg = chance_contested(labels)
    obs = len(con) / len(items) if items else float("nan")
    print(f"\nContested items: {len(con)} of {len(items)}  ({obs:.0%} observed)")
    if exp == exp:
        print(f"  expected under independent labelling: {exp:.0%}  "
              f"(marginals " +
              " ".join(f"{a}:{marg[a]:.2f}" for a in ACTIONS) + ")")
        verdict = ("below chance, so raters agree more than coincidence"
                   if obs < exp else
                   "at or above chance, so this count alone shows no agreement")
        print(f"  observed is {verdict}.")
        print("  Alpha above is already chance-corrected; this baseline is for "
              "the count only.")
    for c in con:
        spread = " ".join(f"{a}:{n}" for a, n in sorted(c["distribution"].items()))
        print(f"  {c['item_id']:9s} modal={c['modal_action']:9s} "
              f"share={c['modal_share']:.2f}  {spread}")

    print("\nPer-item agreement")
    print(f"  {'item':9s} {'n':>2s} {'modal':9s} {'share':>5s}  spread")
    for r in per_item_table(labels):
        print(f"  {r['item_id']:9s} {r['n']:2d} {r['modal']:9s} "
              f"{r['share']:5.2f}  {r['spread']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
