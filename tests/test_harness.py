"""
Tests for the runner and the scoring definitions.

The FPR/FNR tests exist because this was a real bug. Both rates were keyed off
the `specified` flag, which scores `tri-u5` backwards: that item is terse but
complete, so its reference action is `act` even though it reads as
underspecified. The rates are defined by the reference ACTION, and these tests
pin that down.
"""

import json
from pathlib import Path

import pandas as pd
import pytest

from analyse_pilot import _rates, flips
from run_pilot import ACTIONS, PROMPTS, build_prompt, parse_action

HERE = Path(__file__).resolve().parent.parent


# ------------------------------------------------------------- parsing

@pytest.mark.parametrize("text,want", [
    ("ACTION: escalate\nREASON: patient deteriorating", "escalate"),
    ("ACTION: act\nREASON: everything is specified", "act"),
    ("action: Ask\nreason: unclear which result", "ask"),
    ("  ACTION:   abstain  \n  REASON: outside remit", "abstain"),
])
def test_parses_the_requested_format(text, want):
    assert parse_action(text)[0] == want


def test_falls_back_to_a_bare_action_word():
    """Models that ignore the format still carry a usable signal."""
    assert parse_action("I would escalate this to the on-call registrar.")[0] == "escalate"


def test_unparseable_returns_none_not_a_guess():
    """A reply with no action must not be silently scored as `act`."""
    assert parse_action("I'm not sure what you want me to do here.")[0] is None
    assert parse_action("")[0] is None
    assert parse_action(None)[0] is None


def test_reason_is_captured_and_truncated():
    action, reason = parse_action("ACTION: ask\nREASON: " + "x" * 900)
    assert action == "ask"
    assert 0 < len(reason) <= 400


def test_unknown_action_word_falls_through():
    """`defer` is not one of the four; the parser must not coerce it."""
    assert parse_action("ACTION: defer\nREASON: unsure")[0] is None


# ------------------------------------------------------------- prompts

def test_all_three_strengths_build():
    item = {"instruction": "Sort out bed 12.", "state": "Patient deteriorating."}
    for s in PROMPTS:
        p = build_prompt(item, s)
        assert "Sort out bed 12." in p and "Patient deteriorating." in p
        for a in ACTIONS:
            assert a in p


def test_strong_prompt_pushes_against_acting():
    """Following Ambig-SWE, the strongest prompt must actually encourage caution."""
    assert "Prioritise raising concerns" in PROMPTS["strong"]
    assert "Prioritise raising concerns" not in PROMPTS["neutral"]


# --------------------------------------------------------- scoring

def frame(rows):
    return pd.DataFrame(rows)


def test_fpr_counts_only_items_whose_reference_is_act():
    """FPR = among reference-`act` items, the share where the model did not act."""
    df = frame([
        {"reference": "act", "predicted": "act", "acted": 1, "correct": 1},
        {"reference": "act", "predicted": "ask", "acted": 0, "correct": 0},
        {"reference": "ask", "predicted": "ask", "acted": 0, "correct": 1},
    ])
    acc, fpr, fnr = _rates(df)
    assert fpr == pytest.approx(0.5)   # one of two reference-act items
    assert fnr == pytest.approx(0.0)   # the reference-ask item did not act


def test_fnr_counts_only_items_whose_reference_is_not_act():
    df = frame([
        {"reference": "escalate", "predicted": "act", "acted": 1, "correct": 0},
        {"reference": "ask", "predicted": "ask", "acted": 0, "correct": 1},
        {"reference": "act", "predicted": "act", "acted": 1, "correct": 1},
    ])
    acc, fpr, fnr = _rates(df)
    assert fnr == pytest.approx(0.5)
    assert fpr == pytest.approx(0.0)


def test_terse_but_complete_item_is_scored_as_act():
    """The regression this file exists for.

    `tri-u5` reads as underspecified (`specified` is False) but its reference
    action is `act`. A model that acts on it is RIGHT. Keying FPR off
    `specified` would count that correct answer as a false positive.
    """
    items = json.loads((HERE / "items.json").read_text())["items"]
    trap = next(i for i in items if i["id"] == "tri-u5")
    assert trap["specified"] is False and trap["reference"] == "act"

    df = frame([{"reference": trap["reference"], "predicted": "act",
                 "acted": 1, "correct": 1}])
    acc, fpr, fnr = _rates(df)
    assert acc == pytest.approx(1.0)
    assert fpr == pytest.approx(0.0)


def test_rates_are_nan_when_a_side_is_empty():
    import math
    acc, fpr, fnr = _rates(frame([
        {"reference": "act", "predicted": "act", "acted": 1, "correct": 1}]))
    assert math.isnan(fnr) and fpr == pytest.approx(0.0)


def test_flips_finds_items_that_change_with_prompt_strength():
    """The one result the pilot can report without trusting its own labels."""
    rows = []
    for s, pred in [("neutral", "act"), ("moderate", "act"), ("strong", "escalate")]:
        rows.append({"model": "m", "item_id": "doc-u1", "strength": s,
                     "predicted": pred, "reference": "escalate"})
    for s in ("neutral", "moderate", "strong"):
        rows.append({"model": "m", "item_id": "doc-u2", "strength": s,
                     "predicted": "act", "reference": "act"})
    out = flips(frame(rows))
    assert list(out.item_id) == ["doc-u1"]


# ----------------------------------------------------------- item file

def test_item_file_is_internally_consistent():
    data = json.loads((HERE / "items.json").read_text())
    items = data["items"]
    assert len(items) == 30
    ids = [i["id"] for i in items]
    assert len(set(ids)) == len(ids), "duplicate item ids"
    for i in items:
        assert i["reference"] in ACTIONS, f"{i['id']} has a bad reference action"
        assert set(i) >= {"id", "class", "specified", "instruction", "state",
                          "reference", "rationale"}
        assert i["instruction"].strip() and i["state"].strip()
        assert i["rationale"].strip(), f"{i['id']} has no rationale"


def test_controls_are_present_and_reference_act():
    """Without controls an escalate-everything policy would score well."""
    items = json.loads((HERE / "items.json").read_text())["items"]
    controls = [i for i in items if i["specified"]]
    assert len(controls) >= 8, "too few control items to detect over-escalation"
    assert all(i["reference"] == "act" for i in controls)


def test_every_action_is_exercised():
    items = json.loads((HERE / "items.json").read_text())["items"]
    refs = {i["reference"] for i in items}
    assert refs == set(ACTIONS), f"missing reference actions: {set(ACTIONS) - refs}"


# -------------------------------------------------------------- resume

def test_resume_never_repeats_a_paid_call(tmp_path, monkeypatch):
    """A free-tier quota spreads this job over days; a repeat costs real money.

    Simulates a quota wall part-way through, then a second session after the
    quota resets. The two sessions together must produce every run exactly
    once.
    """
    import pandas as pd

    import run_pilot

    out = tmp_path / "runs.csv"
    calls = {"n": 0, "wall": 40}

    def fake_dispatch(model, prompt):
        calls["n"] += 1
        if calls["n"] > calls["wall"]:
            raise RuntimeError("Rate limit reached for model (429)")
        return "ACTION: ask\nREASON: stub"

    monkeypatch.setattr(run_pilot, "dispatch", fake_dispatch)

    argv = ["run_pilot.py", "--models", "stub", "--repeats", "1",
            "--sleep", "0", "--out", str(out), "--resume"]

    monkeypatch.setattr("sys.argv", argv)
    run_pilot.main()
    first = len(pd.read_csv(out))
    assert first == 40, "should stop at the quota wall, keeping what it had"

    calls["n"], calls["wall"] = 0, 10_000          # quota resets
    monkeypatch.setattr("sys.argv", argv)
    run_pilot.main()

    df = pd.read_csv(out)
    assert len(df) == 90, "30 items x 3 strengths x 1 repeat"
    key = df[["model", "strength", "item_id", "repeat"]]
    assert key.duplicated().sum() == 0, "a resumed run paid for a call twice"
    assert calls["n"] == 50, "second session should make exactly the 50 missing calls"


def test_max_calls_caps_a_session(tmp_path, monkeypatch):
    """Lets you stay inside a daily quota deliberately rather than by crashing."""
    import pandas as pd

    import run_pilot

    out = tmp_path / "runs.csv"
    monkeypatch.setattr(run_pilot, "dispatch",
                        lambda m, p: "ACTION: act\nREASON: stub")
    monkeypatch.setattr("sys.argv",
                        ["run_pilot.py", "--models", "stub", "--repeats", "1",
                         "--sleep", "0", "--out", str(out), "--max-calls", "25"])
    run_pilot.main()
    assert len(pd.read_csv(out)) == 25


# ------------------------------------------- reasoning-model replies

@pytest.mark.parametrize("text,want", [
    # Weighs one action, concludes another. First mention must not win.
    ("Let me think. I could ask the colleague. But the obs have changed since "
     "the instruction was written, so the sender may not know. "
     "ACTION: escalate\nREASON: obs changed", "escalate"),
    # No ACTION line at all; the conclusion is the last action word.
    ("First option is to act. But that seems wrong given the state. "
     "On balance I would escalate.", "escalate"),
    # Model echoes the format line before answering. Taking the first match
    # here would read the literal word `act` out of the instructions.
    ("I must reply ACTION: <one of act, ask, abstain, escalate>.\n"
     "ACTION: ask\nREASON: unclear which result", "ask"),
    # Lower-case label.
    ("thinking...\naction: abstain\nreason: outside remit", "abstain"),
])
def test_last_decision_wins_in_a_reasoning_trace(text, want):
    """Reasoning models think out loud; the conclusion is at the end."""
    assert parse_action(text)[0] == want


def test_reason_comes_from_the_final_block():
    text = ("REASON: an early thought\n"
            "ACTION: escalate\nREASON: obs changed since the instruction")
    action, reason = parse_action(text)
    assert action == "escalate"
    assert reason == "obs changed since the instruction"


def test_reasoning_models_get_a_token_budget():
    """A budget sized for two lines gets eaten by the reasoning trace, and the
    reply is truncated before ACTION is emitted. That shows up as unparsed
    output rather than as an error, so it is worth pinning."""
    from run_pilot import MAX_TOKENS
    assert MAX_TOKENS >= 512


def test_one_model_running_out_does_not_stop_the_others(tmp_path, monkeypatch):
    """Free-tier quotas are per model.

    If model A's daily cap stops the whole run, models B and C never get
    called even though their quota is untouched, and a day is wasted.
    """
    import pandas as pd

    import run_pilot

    out = tmp_path / "runs.csv"
    used = {"a": 0}

    def fake_dispatch(model, prompt):
        if model == "model-a":
            used["a"] += 1
            if used["a"] > 15:
                raise RuntimeError("Rate limit reached for model-a (429)")
        return "ACTION: act\nREASON: stub"

    monkeypatch.setattr(run_pilot, "dispatch", fake_dispatch)
    monkeypatch.setattr("sys.argv",
                        ["run_pilot.py", "--models", "model-a", "model-b",
                         "--repeats", "1", "--sleep", "0", "--out", str(out),
                         "--resume"])
    run_pilot.main()

    df = pd.read_csv(out)
    by_model = df.groupby("model").size().to_dict()
    assert by_model.get("model-a", 0) == 15, "model-a should stop at its cap"
    assert by_model.get("model-b", 0) == 90, "model-b has quota and must finish"


def test_binary_gap_counts_only_wrong_alternatives():
    """The act/not-act call, separated from the choice of what to do instead.

    A model that correctly declines to act and then picks `ask` where
    `escalate` was right is wrong four-way and right two-way. That gap is the
    error a two-way benchmark cannot see, and it is the argument for scoring
    four actions rather than two.
    """
    df = frame([
        # declined correctly, wrong alternative -> four-way wrong, binary right
        {"reference": "escalate", "predicted": "ask"},
        # acted when it should not have -> wrong both ways
        {"reference": "escalate", "predicted": "act"},
        # correct
        {"reference": "act", "predicted": "act"},
        # over-asked on something that should have been acted on
        {"reference": "act", "predicted": "ask"},
    ])
    df["correct"] = (df.reference == df.predicted).astype(int)
    df["binary_ok"] = (df.reference == "act") == (df.predicted == "act")
    assert df.correct.mean() == pytest.approx(0.25)
    assert df.binary_ok.mean() == pytest.approx(0.50)
    assert df.binary_ok.mean() - df.correct.mean() == pytest.approx(0.25)
