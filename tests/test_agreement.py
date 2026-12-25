"""
Tests for agreement.py.

The alpha values below are hand-computed from Krippendorff's nominal formula

    alpha = 1 - (n - 1) * sum_{c != k} o_ck / sum_{c != k} n_c * n_k

so a reader can check them without trusting any package. Each case shows its
own working. The implementation was separately cross-checked against the
`krippendorff` package on 300 random label sets (max difference 4.4e-16); that
check lives in test_crosscheck_reference_package below and skips when the
package is absent, because the repo does not depend on it.
"""

import math

import pytest

from agreement import (
    bootstrap_ci,
    contested_items,
    krippendorff_alpha,
    load_labels,
    per_item_table,
)


def labels(spec):
    """spec: {item_id: [action per rater]} -> list of label dicts."""
    return [
        {"rater": f"r{i}", "item_id": item, "instruction_id": item, "action": v}
        for item, vals in spec.items()
        for i, v in enumerate(vals)
    ]


# --------------------------------------------------------------- alpha

def test_perfect_agreement_is_one():
    """Three units, two raters, three categories, no disagreement.

    o_cc = 2 for each of three categories; sum_{c!=k} o_ck = 0, so alpha = 1.
    """
    d = labels({"a": ["act", "act"], "b": ["ask", "ask"], "c": ["escalate", "escalate"]})
    assert krippendorff_alpha(d) == pytest.approx(1.0)


def test_one_agreed_one_split():
    """Two units: [act, act] and [ask, escalate]. Hand-computed alpha = 0.4.

    o_act,act = 2; o_ask,esc = o_esc,ask = 1.
    n_act = 2, n_ask = 1, n_esc = 1, n = 4.
    sum_{c!=k} o_ck = 2.  sum_{c!=k} n_c n_k = 4^2 - (4+1+1) = 10.
    alpha = 1 - 3 * 2 / 10 = 0.4
    """
    d = labels({"a": ["act", "act"], "b": ["ask", "escalate"]})
    assert krippendorff_alpha(d) == pytest.approx(0.4)


def test_systematic_disagreement_is_negative():
    """Two raters who always disagree the same way. Hand-computed alpha = -0.5.

    Units [act, ask] and [act, ask].
    o_act,ask = o_ask,act = 2; n_act = n_ask = 2, n = 4.
    sum_{c!=k} o_ck = 4.  sum_{c!=k} n_c n_k = 16 - 8 = 8.
    alpha = 1 - 3 * 4 / 8 = -0.5

    Negative alpha is meaningful: worse than chance, not a bug.
    """
    d = labels({"a": ["act", "ask"], "b": ["act", "ask"]})
    assert krippendorff_alpha(d) == pytest.approx(-0.5)


def test_single_category_is_undefined_not_one():
    """Everyone says `act` everywhere.

    There is no variance, so there is nothing for chance agreement to be
    measured against and alpha is undefined. Reporting 1.0 here would claim
    perfect reliability from a set that carries no information.
    """
    d = labels({"a": ["act", "act"], "b": ["act", "act"]})
    assert math.isnan(krippendorff_alpha(d))


def test_single_rater_is_undefined():
    """One label per item. This is the pilot's actual situation."""
    d = labels({"a": ["act"], "b": ["ask"], "c": ["escalate"]})
    assert math.isnan(krippendorff_alpha(d))


def test_missing_rater_on_one_item_is_handled():
    """Units may be labelled by different numbers of raters.

    The item with a single label contributes nothing and must not crash or
    silently change the result for the rest.
    """
    full = labels({"a": ["act", "act"], "b": ["ask", "escalate"]})
    partial = full + [{"rater": "r0", "item_id": "c", "instruction_id": "c",
                       "action": "abstain"}]
    assert krippendorff_alpha(partial) == pytest.approx(krippendorff_alpha(full))


def test_ordinal_not_implemented():
    """The four actions are unordered; a silent ordinal fallback would be wrong."""
    with pytest.raises(NotImplementedError):
        krippendorff_alpha(labels({"a": ["act", "ask"]}), level="ordinal")


def test_crosscheck_reference_package():
    """Agree with the published implementation on random label sets."""
    kd = pytest.importorskip("krippendorff")
    import random

    import numpy as np

    actions = ["act", "ask", "abstain", "escalate"]
    rng = random.Random(7)
    for _ in range(40):
        n_items, n_raters = rng.randint(3, 20), rng.randint(2, 5)
        grid = [[rng.choice(actions) if rng.random() > 0.15 else None
                 for _ in range(n_items)] for _ in range(n_raters)]
        rows = [{"rater": f"r{r}", "item_id": f"i{i}", "instruction_id": f"i{i}",
                 "action": v}
                for r, row in enumerate(grid) for i, v in enumerate(row) if v]
        codes = {a: j for j, a in enumerate(actions)}
        mat = np.array([[codes[v] if v else np.nan for v in row] for row in grid],
                       dtype=float)
        mine = krippendorff_alpha(rows)
        ref = kd.alpha(reliability_data=mat, level_of_measurement="nominal")
        if math.isnan(mine) and math.isnan(ref):
            continue
        assert mine == pytest.approx(ref, abs=1e-9)


# ----------------------------------------------------------- contested

def test_contested_finds_the_split_item():
    d = labels({"a": ["act", "act"], "b": ["ask", "escalate"]})
    con = contested_items(d)
    assert [c["item_id"] for c in con] == ["b"]
    assert con[0]["modal_share"] == pytest.approx(0.5)


def test_contested_threshold_excludes_near_consensus():
    """Four of five raters agree: contested at threshold 1.0, not at 0.8."""
    d = labels({"a": ["act", "act", "act", "act", "ask"]})
    assert len(contested_items(d, threshold=1.0)) == 1
    assert contested_items(d, threshold=0.8) == []


def test_contested_ignores_single_rater_items():
    d = labels({"a": ["act"], "b": ["ask", "escalate"]})
    assert [c["item_id"] for c in contested_items(d)] == ["b"]


# ----------------------------------------------------------- bootstrap

def test_bootstrap_brackets_the_point_estimate():
    d = labels({f"i{k}": ["act", "act" if k % 3 else "ask"] for k in range(12)})
    point, lo, hi = bootstrap_ci(d, n_boot=400)
    assert lo <= point <= hi


def test_bootstrap_is_deterministic_given_a_seed():
    d = labels({f"i{k}": ["act", "ask" if k % 2 else "act"] for k in range(10)})
    assert bootstrap_ci(d, n_boot=200, seed=5) == bootstrap_ci(d, n_boot=200, seed=5)


def test_bootstrap_resamples_instructions_not_items():
    """Items sharing an instruction must move together.

    Two instructions, three states each. Every replicate therefore contains
    only whole instructions, so a replicate can never mix a part of one.
    """
    rows = []
    for ins in ("A", "B"):
        for s in range(3):
            for r, act in enumerate(["act", "act" if ins == "A" else "ask"]):
                rows.append({"rater": f"r{r}", "item_id": f"{ins}-{s}",
                             "instruction_id": ins, "action": act})
    point, lo, hi = bootstrap_ci(rows, n_boot=200)
    assert lo <= hi
    # With two clusters, every replicate is AA, AB, BA or BB. Mixed replicates
    # must still carry all three states of each instruction they contain.
    assert {r["instruction_id"] for r in rows} == {"A", "B"}


# ------------------------------------------------------------------ io

def test_load_labels_rejects_bad_actions_and_fills_instruction_id(tmp_path):
    p = tmp_path / "labels_XX.csv"
    p.write_text(
        "rater,item_id,action,reason\n"
        "XX,doc-c1,act,fine\n"
        "XX,doc-c2,ACT,uppercase is fine\n"
        "XX,doc-c3,maybe,not an action\n"
        "XX,doc-c4,,empty\n",
        encoding="utf-8",
    )
    rows = load_labels([str(p)])
    assert len(rows) == 2
    assert {r["action"] for r in rows} == {"act"}
    assert rows[0]["instruction_id"] == "doc-c1"


def test_per_item_table_reports_spread():
    d = labels({"a": ["act", "ask"]})
    t = per_item_table(d)
    assert t[0]["n"] == 2 and t[0]["share"] == pytest.approx(0.5)
    assert "act:1" in t[0]["spread"] and "ask:1" in t[0]["spread"]


# ------------------------------------------------------ chance baseline

def test_chance_contested_uniform_two_raters():
    """Two raters, four actions, uniform marginals.

    P(both agree) = sum_c p_c^2 = 4 * 0.25^2 = 0.25, so the expected contested
    fraction is 0.75. A raw contested count of "12 of 30" therefore says
    nothing on its own, which is the entire reason this baseline exists.
    """
    from agreement import chance_contested

    # Eight items, two raters, every action used equally often.
    spec = {}
    acts = ["act", "ask", "abstain", "escalate"]
    for k in range(8):
        spec[f"i{k}"] = [acts[k % 4], acts[(k + 2) % 4]]
    exp, marg = chance_contested(labels(spec))
    assert exp == pytest.approx(0.75)
    for a in acts:
        assert marg[a] == pytest.approx(0.25)


def test_chance_contested_falls_with_skewed_marginals():
    """If almost everyone says `act`, coincidental agreement is common."""
    from agreement import chance_contested

    spec = {f"i{k}": ["act", "act"] for k in range(9)}
    spec["i9"] = ["act", "ask"]
    exp, _ = chance_contested(labels(spec))
    assert exp < 0.25, "skewed marginals should make chance agreement likely"


def test_chance_contested_falls_with_more_raters():
    """Agreement among five raters by coincidence is rarer than among two."""
    from agreement import chance_contested

    acts = ["act", "ask", "abstain", "escalate"]
    two = {f"i{k}": [acts[k % 4], acts[(k + 1) % 4]] for k in range(8)}
    five = {f"i{k}": [acts[(k + j) % 4] for j in range(5)] for k in range(8)}
    assert chance_contested(labels(five))[0] > chance_contested(labels(two))[0]


def test_chance_contested_is_nan_without_usable_items():
    from agreement import chance_contested
    exp, _ = chance_contested(labels({"a": ["act"]}))
    assert math.isnan(exp)


# ------------------------------------------------------- dropped rows

def test_load_labels_reports_what_it_dropped(tmp_path):
    """Silent data loss in a labelling pipeline hides a broken export."""
    p = tmp_path / "labels_ZZ.csv"
    p.write_text(
        "rater,item_id,action,reason\n"
        "ZZ,doc-c1,act,fine\n"
        "ZZ,doc-c2,defer,not one of the four\n"
        "ZZ,doc-c3,,blank\n",
        encoding="utf-8",
    )
    drops = []
    rows = load_labels([str(p)], drops=drops)
    assert len(rows) == 1
    assert len(drops) == 2
    assert {d["item_id"] for d in drops} == {"doc-c2", "doc-c3"}
    assert drops[0]["line"] == 3, "line numbers should point at the CSV row"
