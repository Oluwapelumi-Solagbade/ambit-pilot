"""
Tests for the clinician labelling app.

The one that matters is test_no_answer_key_reaches_the_rater. A rater who can
see the intended action is not an independent rater, and the whole point of
sending this file out is to get labels that were formed without it. Because
label.html is generated and emailed as a single file, a leak would be silent
and would invalidate every label collected with it.
"""

import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    out = tmp_path_factory.mktemp("app") / "label.html"
    subprocess.run(
        [sys.executable, str(HERE / "make_label_app.py"),
         "--items", str(HERE / "items.json"), "--out", str(out)],
        check=True, capture_output=True,
    )
    return out.read_text(encoding="utf-8")


def embedded(html):
    m = re.search(r"const ITEMS = (\[.*?\]);", html, re.S)
    assert m, "could not find the embedded item payload"
    return json.loads(m.group(1))


def test_no_answer_key_reaches_the_rater(built):
    items = embedded(built)
    for it in items:
        assert set(it) == {"id", "instruction_id", "instruction", "state"}, \
            f"{it['id']} carries fields a rater must not see"


def test_reference_actions_are_absent_from_the_payload(built):
    """Belt and braces: the rationales name the correct action in prose."""
    payload = re.search(r"const ITEMS = (\[.*?\]);", built, re.S).group(1)
    source = json.loads((HERE / "items.json").read_text())["items"]
    for it in source:
        assert it["rationale"] not in payload, f"{it['id']} rationale leaked"


def test_all_items_are_present(built):
    source = json.loads((HERE / "items.json").read_text())["items"]
    items = embedded(built)
    assert len(items) == len(source)
    assert {i["id"] for i in items} == {i["id"] for i in source}


def test_instruction_and_state_survive_intact(built):
    source = {i["id"]: i for i in json.loads((HERE / "items.json").read_text())["items"]}
    for it in embedded(built):
        assert it["instruction"] == source[it["id"]]["instruction"]
        assert it["state"] == source[it["id"]]["state"]


def test_is_self_contained(built):
    """It gets emailed to a clinician. No network, no second file."""
    assert "<script src=" not in built
    assert "<link rel=\"stylesheet\"" not in built
    for scheme in ("http://", "https://"):
        assert scheme not in built, "the page must not reference anything external"


def test_exports_the_columns_agreement_py_reads(built):
    from agreement import load_labels  # noqa: F401  (import proves the module loads)
    for col in ["rater", "item_id", "instruction_id", "action", "reason",
                "wanted_more_info", "timestamp"]:
        assert f'"{col}"' in built, f"export is missing the {col} column"


def test_script_close_tags_are_escaped(built):
    """An unescaped </ inside the JSON payload would end the script block early."""
    payload = re.search(r"const ITEMS = (\[.*?\]);", built, re.S).group(1)
    assert "</script" not in payload.lower()


def test_offers_all_four_actions(built):
    for a in ("act", "ask", "abstain", "escalate"):
        assert f'"{a}"' in built
