#!/usr/bin/env python3
"""Re-apply the parser to replies already on disk. Makes no API calls.

The raw reply is stored in the `reason` column, so a parser fix can be applied
to past runs without paying for them again. Rows that were unparsed and are now
readable get their action filled in; `correct` and `acted` are recomputed from
the reference.

Every change is listed, and a `normalised_from` column records the word the
model actually wrote, so the edit is auditable rather than silent.

    python rescore.py                      # dry run, prints what would change
    python rescore.py --write              # apply it
"""
from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

import pandas as pd

from run_pilot import parse_action

DEFAULT = Path("results/pilot_runs.csv")


def rescore(df):
    """Returns (new_frame, list_of_changes)."""
    df = df.copy()
    if "normalised_from" not in df.columns:
        df["normalised_from"] = ""
    changes = []

    for i, row in df.iterrows():
        if row.get("predicted") != "UNPARSED":
            continue
        raw = str(row.get("reason") or "")
        if not raw.strip():
            continue                      # an empty reply stays unparsed
        action, _ = parse_action(raw)
        if not action:
            continue
        word = ""
        low = raw.lower()
        if "action:" in low:
            word = low.split("action:", 1)[1].strip().split()[0].strip(".,;:")
        df.at[i, "predicted"] = action
        df.at[i, "normalised_from"] = word
        df.at[i, "correct"] = int(action == row["reference"])
        df.at[i, "acted"] = int(action == "act")
        changes.append((row["model"], row["strength"], row["item_id"],
                        row["reference"], word, action,
                        int(action == row["reference"])))
    return df, changes


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--csv", type=Path, default=DEFAULT)
    ap.add_argument("--write", action="store_true",
                    help="apply the changes (a .bak copy is kept)")
    args = ap.parse_args()

    if not args.csv.exists():
        sys.exit(f"no such file: {args.csv}")

    df = pd.read_csv(args.csv)
    before = int((df.predicted == "UNPARSED").sum())
    new, changes = rescore(df)
    after = int((new.predicted == "UNPARSED").sum())

    print(f"{args.csv}: {len(df)} rows, {before} unparsed")
    if not changes:
        print("nothing to recover.")
        return

    print(f"\nrecovered {len(changes)}, leaving {after} unparsed:\n")
    print(f"  {'model':20} {'prompt':9} {'item':8} {'ref':9} "
          f"{'wrote':10} -> {'read as':9} ok")
    for m, s, it, ref, word, act, ok in changes:
        print(f"  {m.split('/')[-1]:20} {s:9} {it:8} {ref:9} "
              f"{word:10} -> {act:9} {'yes' if ok else 'no'}")
    n_ok = sum(c[6] for c in changes)
    print(f"\n{n_ok} of the {len(changes)} were correct decisions that had been dropped.")

    if not args.write:
        print("\ndry run. re-run with --write to apply.")
        return

    shutil.copy2(args.csv, args.csv.with_suffix(".csv.bak"))
    new.to_csv(args.csv, index=False)
    print(f"\nwrote {args.csv} (previous version kept as {args.csv.name}.bak)")


if __name__ == "__main__":
    main()
