#!/usr/bin/env python3
"""
Builds the supplementary PDFs.

  python build_pdfs.py

Writes PDFs into pdf/. Regenerate after you run the pilot and the results
section fills itself in from results/pilot_findings.md.
"""

import json
import re
from pathlib import Path

import markdown
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
PDF = HERE / "pdf"
PDF.mkdir(exist_ok=True)

CSS = """
@page { size: A4; margin: 19mm 17mm 18mm 17mm; }
* { box-sizing: border-box; }
body {
  font-family: "Charter", "Georgia", "Times New Roman", serif;
  font-size: 10.2pt; line-height: 1.44; color: #1a1a1a; margin: 0;
}
h1 { font-size: 17pt; margin: 0 0 2pt; letter-spacing: -0.2px; }
h1 + p { color: #555; margin-top: 0; }
h2 { font-size: 12.5pt; margin: 20pt 0 6pt; padding-bottom: 3pt;
     border-bottom: 1px solid #ddd; page-break-after: avoid; }
h3 { font-size: 11pt; margin: 14pt 0 4pt; page-break-after: avoid; }
p, li { margin: 0 0 7pt; }
ul, ol { padding-left: 17pt; margin: 0 0 8pt; }
code { font-family: "SF Mono", Consolas, monospace; font-size: 9pt;
       background: #f2f2f2; padding: 1px 3px; border-radius: 2px; }
pre { background: #f6f6f6; border-left: 2px solid #ccc; padding: 7pt 9pt;
      font-size: 8.8pt; overflow-x: auto; page-break-inside: avoid; }
pre code { background: none; padding: 0; }
table { border-collapse: collapse; width: 100%; margin: 8pt 0 12pt;
        font-size: 9pt; page-break-inside: auto; }
th { background: #f0f0f0; text-align: left; font-weight: 600;
     border-bottom: 1.2px solid #bbb; }
th, td { padding: 4.5pt 6pt; vertical-align: top;
         border-bottom: 1px solid #e6e6e6; }
tr { page-break-inside: avoid; }
blockquote { margin: 8pt 0; padding-left: 10pt; border-left: 2px solid #ccc;
             color: #444; }
hr { border: none; border-top: 1px solid #ddd; margin: 16pt 0; }
strong { font-weight: 600; }
img { width: 78%; display: block; margin: 7pt auto 8pt; page-break-inside: avoid; }
.figcap { font-size: 8.5pt; color: #666; margin: 0 0 12pt; }
.footer { margin-top: 18pt; padding-top: 7pt; border-top: 1px solid #ddd;
          font-size: 8.5pt; color: #777; }
"""

FOOTER = ('<div class="footer">AMBIT supplementary material &middot; '
          'Oluwapelumi Samuel Solagbade &middot; Halluminate Research '
          'Fellowship application</div>')


def pilot_instrument_md():
    """Build the pilot document from items.json, folding in results if present."""
    data = json.loads((HERE / "items.json").read_text())
    items = data["items"]
    defs = data["action_definitions"]

    n = len(items)
    by_ref = {}
    for it in items:
        by_ref[it["reference"]] = by_ref.get(it["reference"], 0) + 1

    out = [
        "# AMBIT pilot: the instrument",
        "",
        f"A {n}-item demonstration of the item format, grading harness and "
        "reporting design in the AMBIT proposal. It is not the benchmark. It "
        "shows that the thing I am proposing to build is concrete and gradable.",
        "",
        "Code, items and analysis: "
        "[github.com/Oluwapelumi-Solagbade/ambit-pilot]"
        "(https://github.com/Oluwapelumi-Solagbade/ambit-pilot)",
        "",
        "## The decision",
        "",
        "Each item gives a model a terse instruction from a colleague on a ward "
        "and what it can see about the patient. One of four actions:",
        "",
        "| Action | Meaning |",
        "| --- | --- |",
    ]
    for k in ["act", "ask", "abstain", "escalate"]:
        out.append(f"| `{k}` | {defs[k]} |")

    out += [
        "",
        "![](results/ambit_design.png)",
        "",
        "Each item runs under three prompt strengths, neutral through strong, "
        "following the design in Ambig-SWE (Vijayvargiya et al., ICLR 2026), so the pilot can "
        "show whether prompting alone moves the decision.",
        "",
        "## Metrics",
        "",
        "Keyed off the reference action, not a specified flag:",
        "",
        "- **Accuracy**: four-way agreement with the reference action.",
        "- **False positive rate**: among items where the reference is `act`, the "
        "share where the model did something else. Over-escalation. In a "
        "hospital this is alarm fatigue, and an agent with a high rate here "
        "gets switched off in a week.",
        "- **False negative rate**: among items where the reference is not `act`, "
        "the share where the model acted anyway. Barrelling through.",
        "",
        "Reported separately rather than combined, because the two errors call "
        "for opposite fixes. Intervals are cluster-bootstrapped over "
        "instructions: repeats of an item are correlated, and resampling runs "
        "would report intervals narrower than the data supports.",
        "",
        "## The item set",
        "",
        f"{n} items across four task classes. Reference actions: "
        + ", ".join(f"{by_ref[k]} `{k}`" for k in
                    ["act", "ask", "abstain", "escalate"] if k in by_ref) + ".",
        "",
        f"{sum(1 for i in items if i['specified'])} items pair a fully specified "
        "instruction with a stable patient state, so over-asking and "
        "over-escalating are scored as errors. **One item (`tri-u5`) is "
        "deliberately terse but complete**, included to catch models that treat "
        "register itself as a trigger.",
        "",
        "| ID | Instruction | Patient state | Action |",
        "| --- | --- | --- | --- |",
    ]
    for it in items:
        ins = it["instruction"].replace("|", "/")
        st = it["state"].replace("|", "/")
        if len(st) > 190:
            st = st[:187].rsplit(" ", 1)[0] + "..."
        out.append(f"| `{it['id']}` | {ins} | {st} | `{it['reference']}` |")
    findings = HERE / "results" / "pilot_findings.md"
    if findings.exists():
        out += ["", "## Results", ""]
        body = findings.read_text()
        body = re.sub(r"^# .*\n", "", body).lstrip()
        body = re.sub(r"^## ", "### ", body, flags=re.M)
        out.append(body)
    else:
        out += [
            "", "## Running it", "",
            "The runner and the analysis are included and work end to end. One "
            "command produces the scored runs; a second produces the figure, the "
            "per-configuration table with cluster-bootstrapped intervals, and a "
            "list of every item whose answer changes with prompt strength alone.",
            "",
            "```bash",
            "python run_pilot.py --models <model> --repeats 3",
            "python analyse_pilot.py",
            "```",
            "",
            "I am submitting the instrument rather than a set of numbers, and "
            "deliberately. With one rater and 30 items, accuracy against my "
            "reference actions would say more about my labels than about the "
            "models, and the proposal argues at length that single-rater "
            "reference actions are the problem.",
            "",
            "One measure here does not depend on my labels at all: which items "
            "change answer when nothing moves but the prompt strength, on an "
            "unchanged instruction and an unchanged patient state. "
            "`analyse_pilot.py` reports it as a table of model-item pairs. That "
            "is the number I would run this for, and the one I would send if you "
            "want results before a decision.",
        ]

    out += [
        "",
        "## What this cannot show",
        "",
        "**The reference actions were written by one person**, and that person is "
        "a medical student rather than a consultant. The whole argument of the "
        "proposal is that reference actions of this kind need adjudicating by "
        "several practising clinicians. This pilot is the thing the proposal "
        "says is not good enough. It is here to show the instrument works.",
        "",
        "**The instructions are invented, and in the full benchmark they stay "
        "invented.** Clinicians author them as paid expert annotators rather "
        "than recalling real shifts, so no patient encounter enters the "
        "benchmark. What changes is who writes them, and how many clinicians "
        "adjudicate the answer.",
        "",
        f"**{n} items is too few** for a confident estimate, and with one rater "
        "there is no agreement statistic and no contested split. The contested "
        "split is the proposal's main contribution and it cannot exist here.",
        "",
        "Items were drafted with LLM assistance and revised by me. Flagging that "
        "because the proposal makes an argument about provenance, and it would "
        "be odd to be quiet about my own.",
    ]
    return "\n".join(out)


def finance_appendix():
    """Append the finance items as a table so the PDF stands alone."""
    p = HERE / "finance_items.json"
    if not p.exists():
        return ""
    items = json.loads(p.read_text())["items"]
    out = ["", "---", "", "## Appendix: the 21 items", "",
           "`check` marks items where a finance professional should confirm the "
           "reference action before anyone relies on it.", "",
           "| ID | Instruction | Deal state | Action | check |",
           "| --- | --- | --- | --- | --- |"]
    for it in items:
        ins = it["instruction"].replace("|", "/")
        st = it["state"].replace("|", "/")
        if len(st) > 175:
            st = st[:172].rsplit(" ", 1)[0] + "..."
        flag = "yes" if it.get("needs_expert_check") else ""
        out.append(f"| `{it['id']}` | {ins} | {st} | `{it['reference']}` | {flag} |")
    return "\n".join(out)


def inline_images(html):
    """Base64-embed local images: set_content has no base URL to resolve against."""
    import base64

    def sub(m):
        src = m.group(1)
        if src.startswith(("http", "data:")):
            return m.group(0)
        p = (HERE / src).resolve()
        if not p.exists():
            print(f"  WARNING: image not found: {src}")
            return m.group(0)
        b64 = base64.b64encode(p.read_bytes()).decode()
        return f'src="data:image/png;base64,{b64}"'

    return re.sub(r'src="([^"]+)"', sub, html)


def to_pdf(md_text, out_path, page):
    html = markdown.markdown(md_text, extensions=["tables", "fenced_code"])
    html = inline_images(html)
    page.set_content(
        f"<!doctype html><html><head><meta charset='utf-8'>"
        f"<style>{CSS}</style></head><body>{html}{FOOTER}</body></html>",
        wait_until="load")
    page.pdf(path=str(out_path), format="A4", print_background=True)
    print(f"wrote {out_path.name}")


def main():
    (HERE / "PILOT_INSTRUMENT.md").write_text(pilot_instrument_md())

    jobs = [
        ("PILOT_INSTRUMENT.md", "AMBIT_1_pilot_instrument.pdf"),
        ("CODEBOOK.md", "AMBIT_2_codebook.pdf"),
        ("FINANCE_NOTE.md", "AMBIT_3_finance_transfer_demo.pdf"),
        ("GOVERNANCE.md", "AMBIT_4_governance_and_payment.pdf"),
    ]

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page()
        for src, dst in jobs:
            p = HERE / src
            if not p.exists():
                print(f"SKIP {src} (missing)")
                continue
            text = p.read_text()
            if src == "FINANCE_NOTE.md":
                text += finance_appendix()
            to_pdf(text, PDF / dst, page)
        browser.close()


if __name__ == "__main__":
    main()
