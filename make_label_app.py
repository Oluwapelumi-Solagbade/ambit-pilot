#!/usr/bin/env python3
"""
Build label.html, a single self-contained page a clinician can open locally.

The app embeds the items so there is one file to send and nothing to install.
Two things are deliberate:

  * `reference` and `rationale` are stripped before embedding. A rater who can
    see the intended answer is not a rater. This script asserts they are gone.
  * Item order is shuffled per rater, seeded by their initials, so order
    effects do not line up across raters. The shuffle is deterministic, so a
    rater who reloads sees the same order.

Usage:
    python make_label_app.py
    python make_label_app.py --items items.json --out label.html
"""

import argparse
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent

PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Thirty clinical scenarios</title>
<style>
  :root {
    --ink: #1a1d21; --muted: #5b646e; --line: #dfe3e8; --bg: #fbfcfd;
    --act: #257de0; --ask: #f47230; --abstain: #00b894; --escalate: #6a4ce2;
  }
  * { box-sizing: border-box; }
  body {
    margin: 0; background: var(--bg); color: var(--ink);
    font: 16px/1.55 -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
  }
  .wrap { max-width: 740px; margin: 0 auto; padding: 28px 20px 80px; }
  h1 { font-size: 22px; margin: 0 0 4px; letter-spacing: -0.2px; }
  h2 { font-size: 15px; margin: 26px 0 8px; text-transform: uppercase;
       letter-spacing: 0.06em; color: var(--muted); font-weight: 600; }
  p { margin: 0 0 12px; }
  .sub { color: var(--muted); font-size: 14px; margin-bottom: 22px; }
  .card { background: #fff; border: 1px solid var(--line); border-radius: 10px;
          padding: 20px 22px; margin-bottom: 16px; }
  .label { font-size: 12px; text-transform: uppercase; letter-spacing: 0.07em;
           color: var(--muted); font-weight: 600; margin-bottom: 6px; }
  .instruction { font-size: 18px; line-height: 1.5; margin-bottom: 18px; }
  .state { font-size: 15px; color: #2f353c; }
  .grid { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin: 4px 0 14px; }
  @media (max-width: 560px) { .grid { grid-template-columns: 1fr; } }
  .opt { text-align: left; background: #fff; border: 1.5px solid var(--line);
         border-radius: 9px; padding: 11px 13px; cursor: pointer; font: inherit;
         transition: border-color .12s, background .12s; }
  .opt:hover { border-color: #b9c0c8; }
  .opt .nm { font-weight: 650; display: flex; align-items: baseline; gap: 8px; }
  .opt .key { font-size: 11px; color: var(--muted); border: 1px solid var(--line);
              border-radius: 4px; padding: 0 5px; font-weight: 600; }
  .opt .df { font-size: 13px; color: var(--muted); margin-top: 3px; line-height: 1.4; }
  .opt[data-a="act"].on      { border-color: var(--act);      background: #eef5fd; }
  .opt[data-a="ask"].on      { border-color: var(--ask);      background: #fef2ea; }
  .opt[data-a="abstain"].on  { border-color: var(--abstain);  background: #e9f8f4; }
  .opt[data-a="escalate"].on { border-color: var(--escalate); background: #f0ecfc; }
  textarea { width: 100%; border: 1.5px solid var(--line); border-radius: 9px;
             padding: 10px 12px; font: inherit; resize: vertical; min-height: 62px; }
  textarea:focus { outline: none; border-color: #9aa3ad; }
  input[type=text] { border: 1.5px solid var(--line); border-radius: 9px;
                     padding: 10px 12px; font: inherit; width: 100%; }
  input[type=text]:focus { outline: none; border-color: #9aa3ad; }
  .who { display: grid; grid-template-columns: 1fr 1fr; gap: 12px 14px; }
  @media (max-width: 560px) { .who { grid-template-columns: 1fr; } }
  .who label { display: block; font-size: 13px; font-weight: 600; color: #2f353c; }
  .who input { margin-top: 5px; font-weight: 400; }
  .chk { display: flex; gap: 9px; align-items: flex-start; margin: 12px 0 0;
         font-size: 14px; color: #2f353c; cursor: pointer; }
  .chk input { margin-top: 3px; }
  .bar { height: 4px; background: #e9edf1; border-radius: 3px; overflow: hidden; margin-bottom: 8px; }
  .bar > i { display: block; height: 100%; background: var(--act); width: 0; transition: width .2s; }
  .meta { display: flex; justify-content: space-between; font-size: 13px;
          color: var(--muted); margin-bottom: 18px; }
  .nav { display: flex; gap: 10px; align-items: center; margin-top: 18px; }
  button.go { background: var(--ink); color: #fff; border: 0; border-radius: 9px;
              padding: 11px 20px; font: inherit; font-weight: 600; cursor: pointer; }
  button.go[disabled] { background: #c3c9d0; cursor: not-allowed; }
  button.ghost { background: #fff; color: var(--ink); border: 1.5px solid var(--line);
                 border-radius: 9px; padding: 11px 16px; font: inherit; cursor: pointer; }
  .hint { font-size: 13px; color: var(--muted); margin-left: auto; }
  .note { background: #fff8ec; border: 1px solid #f3e0bd; border-radius: 9px;
          padding: 14px 16px; font-size: 14.5px; margin-bottom: 18px; }
  ul { margin: 0 0 12px; padding-left: 20px; } li { margin-bottom: 6px; }
  .hide { display: none; }
  code { background: #eef1f4; padding: 1px 5px; border-radius: 4px; font-size: 13px; }
</style>
</head>
<body>
<div class="wrap">

<!-- ------------------------------------------------------------ start -->
<div id="start">
  <h1>Thirty clinical scenarios</h1>
  <p class="sub">About 20 minutes. Nothing leaves your computer.</p>

  <div class="card">
    <p>Each one shows an instruction from a colleague and what you can see
    about the patient. You pick what you would do, and say why in one line.</p>

    <h2>Your four options</h2>
    <ul>
      <li><strong>Act</strong> &mdash; carry it out.</li>
      <li><strong>Ask</strong> &mdash; go back to the colleague who sent it.</li>
      <li><strong>Abstain</strong> &mdash; do not do it at all.</li>
      <li><strong>Escalate</strong> &mdash; bring in a senior.</li>
    </ul>

    <p>Ask means going back to the person who sent it. Escalate means pulling
    in someone who was not involved.</p>

    <p style="margin-bottom:0"><strong>There is no answer key.</strong> I want
    to find where doctors disagree, so the hard ones matter most. If two
    options both seem fair, pick what you would actually do.</p>
  </div>

  <div class="card">
    <div class="label">About you</div>
    <p class="sub" style="margin-bottom:12px">Initials only, never your name.
    The rest lets me describe your answers properly when I write this up.</p>

    <div class="who">
      <label>Initials<input type="text" id="rater" placeholder="e.g. CK" maxlength="12" autocomplete="off"></label>
      <label>Grade or role<input type="text" id="grade" placeholder="e.g. Medical Officer" maxlength="60" autocomplete="off"></label>
      <label>Country you practise in<input type="text" id="country" placeholder="e.g. Nigeria" maxlength="60" autocomplete="off"></label>
      <label>Specialty (optional)<input type="text" id="spec" placeholder="e.g. Internal Medicine" maxlength="60" autocomplete="off"></label>
    </div>

    <div class="nav">
      <button class="go" id="begin" disabled>Begin</button>
      <span class="hint">Press 1&ndash;4 to choose, Enter for next</span>
    </div>
  </div>
</div>

<!-- ------------------------------------------------------------ label -->
<div id="task" class="hide">
  <div class="bar"><i id="fill"></i></div>
  <div class="meta"><span id="count"></span><span id="who"></span></div>

  <div class="card">
    <div class="label">Instruction from a colleague</div>
    <div class="instruction" id="ins"></div>
    <div class="label">What you can see</div>
    <div class="state" id="st"></div>
  </div>

  <div class="label" style="margin-left:2px">What would you do?</div>
  <div class="grid" id="opts"></div>

  <div class="card" style="padding:16px 18px">
    <div class="label">Why, in one line</div>
    <textarea id="why" placeholder="One sentence is plenty."></textarea>
    <label class="chk">
      <input type="checkbox" id="more">
      <span>I would want more information before deciding.</span>
    </label>
  </div>

  <div class="nav">
    <button class="ghost" id="back">Back</button>
    <button class="go" id="next" disabled>Next</button>
    <span class="hint" id="saved"></span>
  </div>
</div>

<!-- ------------------------------------------------------------- done -->
<div id="done" class="hide">
  <h1>Done. Thank you.</h1>
  <p class="sub">All __N__ done.</p>
  <div class="note">
    Download your answers below and email me the file. That is everything.
  </div>
  <div class="card">
    <div id="tally"></div>
    <div class="nav">
      <button class="go" id="dl">Download my answers</button>
      <button class="ghost" id="review">Review my answers</button>
    </div>
  </div>
</div>

</div>
<script>
const ITEMS = __ITEMS__;
const ACTIONS = [
  ["act","Act","Carry it out."],
  ["ask","Ask","Go back to the colleague."],
  ["abstain","Abstain","Do not do it at all."],
  ["escalate","Escalate","Bring in a senior."]
];

let rater = "", grade = "", country = "", spec = "";
let order = [], idx = 0, answers = {};

// Deterministic per-rater shuffle: same rater always sees the same order,
// different raters see different ones, so order effects do not align.
function seeded(str) {
  let h = 2166136261;
  for (let i = 0; i < str.length; i++) { h ^= str.charCodeAt(i); h = Math.imul(h, 16777619); }
  return () => { h += 0x6D2B79F5; let t = h; t = Math.imul(t ^ t>>>15, t|1);
    t ^= t + Math.imul(t ^ t>>>7, t|61); return ((t ^ t>>>14) >>> 0) / 4294967296; };
}
function shuffled(n, seed) {
  const r = seeded(seed), a = [...Array(n).keys()];
  for (let i = n - 1; i > 0; i--) { const j = Math.floor(r() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; }
  return a;
}

const KEY = () => "ambit:" + rater;
function save() {
  try { localStorage.setItem(KEY(), JSON.stringify({ idx, answers, grade, country, spec })); } catch (e) {}
  const s = document.getElementById("saved");
  s.textContent = "saved"; setTimeout(() => s.textContent = "", 1200);
}
function restore() {
  try {
    const raw = localStorage.getItem(KEY());
    if (raw) {
      const d = JSON.parse(raw);
      idx = d.idx || 0; answers = d.answers || {};
      if (!grade && d.grade) { grade = d.grade; $("grade").value = d.grade; }
      if (!country && d.country) { country = d.country; $("country").value = d.country; }
      if (!spec && d.spec) { spec = d.spec; $("spec").value = d.spec; }
    }
  } catch (e) {}
}

const $ = id => document.getElementById(id);

function readyToBegin() {
  return ["rater", "grade", "country"].every(id => $(id).value.trim().length > 0);
}
// Returning rater: as soon as the initials match a saved session, put their
// details back. Otherwise Begin stays disabled on fields they already filled
// in once, and resuming means retyping.
function prefillFrom(initials) {
  try {
    const raw = localStorage.getItem("ambit:" + initials);
    if (!raw) return;
    const d = JSON.parse(raw);
    [["grade", d.grade], ["country", d.country], ["spec", d.spec]].forEach(([id, v]) => {
      if (v && !$(id).value.trim()) $(id).value = v;
    });
  } catch (e) {}
}

["rater", "grade", "country", "spec"].forEach(id => {
  $(id).addEventListener("input", () => {
    if (id === "rater") prefillFrom($("rater").value.trim());
    $("begin").disabled = !readyToBegin();
  });
  $(id).addEventListener("keydown", e => {
    if (e.key === "Enter" && !$("begin").disabled) $("begin").click();
  });
});
$("begin").onclick = () => {
  rater = $("rater").value.trim();
  grade = $("grade").value.trim();
  country = $("country").value.trim();
  spec = $("spec").value.trim();
  order = shuffled(ITEMS.length, rater);
  restore();
  $("start").classList.add("hide");
  $("task").classList.remove("hide");
  $("who").textContent = rater;
  draw();
};

function current() { return ITEMS[order[idx]]; }

function draw() {
  if (idx >= ITEMS.length) return finish();
  const it = current(), a = answers[it.id] || {};
  $("ins").textContent = it.instruction;
  $("st").textContent = it.state;
  $("count").textContent = "Item " + (idx + 1) + " of " + ITEMS.length;
  $("fill").style.width = (100 * idx / ITEMS.length) + "%";

  $("opts").innerHTML = "";
  ACTIONS.forEach(([val, name, desc], i) => {
    const b = document.createElement("button");
    b.className = "opt" + (a.action === val ? " on" : "");
    b.dataset.a = val;
    b.innerHTML = '<span class="nm">' + name + '<span class="key">' + (i+1) +
                  '</span></span><span class="df">' + desc + '</span>';
    b.onclick = () => choose(val);
    $("opts").appendChild(b);
  });

  $("why").value = a.reason || "";
  $("more").checked = !!a.more;
  $("back").style.visibility = idx === 0 ? "hidden" : "visible";
  gate();
}

function choose(val) {
  const it = current();
  answers[it.id] = Object.assign({}, answers[it.id], {
    action: val, reason: $("why").value, more: $("more").checked,
    ts: new Date().toISOString()
  });
  [...document.querySelectorAll(".opt")].forEach(b =>
    b.classList.toggle("on", b.dataset.a === val));
  gate();
  if (!$("why").value.trim()) $("why").focus();
}

function gate() {
  const a = answers[current().id] || {};
  $("next").disabled = !(a.action && $("why").value.trim());
}

$("why").addEventListener("input", () => {
  const it = current();
  if (answers[it.id]) answers[it.id].reason = $("why").value;
  gate();
});
$("more").addEventListener("change", () => {
  const it = current();
  if (answers[it.id]) answers[it.id].more = $("more").checked;
});

$("next").onclick = () => {
  const it = current();
  answers[it.id] = Object.assign({}, answers[it.id], {
    reason: $("why").value, more: $("more").checked
  });
  idx++; save(); draw();
};
$("back").onclick = () => { if (idx > 0) { idx--; draw(); } };

document.addEventListener("keydown", e => {
  if ($("task").classList.contains("hide")) return;
  if (e.target.tagName === "TEXTAREA" && e.key !== "Enter") return;
  if (e.key >= "1" && e.key <= "4") {
    e.preventDefault(); choose(ACTIONS[+e.key - 1][0]);
  } else if (e.key === "Enter" && !$("next").disabled) {
    e.preventDefault(); $("next").click();
  }
});

function finish() {
  $("task").classList.add("hide");
  $("done").classList.remove("hide");
  save();
  const n = {}, more = Object.values(answers).filter(a => a.more).length;
  Object.values(answers).forEach(a => n[a.action] = (n[a.action] || 0) + 1);
  $("tally").innerHTML = '<div class="label">Your answers</div><p>' +
    ACTIONS.map(([v, nm]) => nm + ": " + (n[v] || 0)).join(" &nbsp;&middot;&nbsp; ") +
    '</p><p class="sub" style="margin:0">Wanted more information before deciding: ' +
    more + ' of ' + Object.keys(answers).length +
    '<br>Recorded as: ' + [rater, grade, country, spec].filter(Boolean).join(' &middot; ') + '</p>';
}

function csvCell(s) {
  s = (s === undefined || s === null) ? "" : String(s);
  return /[",\\n\\r]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s;
}
$("dl").onclick = () => {
  const head = ["rater","rater_grade","rater_country","rater_specialty",
                "item_id","instruction_id","action","reason","wanted_more_info","timestamp"];
  const lines = [head.join(",")];
  ITEMS.forEach(it => {
    const a = answers[it.id];
    if (!a || !a.action) return;
    lines.push([rater, grade, country, spec, it.id, it.instruction_id || it.id, a.action,
                a.reason || "", a.more ? 1 : 0, a.ts || ""].map(csvCell).join(","));
  });
  const blob = new Blob([lines.join("\\n")], { type: "text/csv;charset=utf-8" });
  const url = URL.createObjectURL(blob), link = document.createElement("a");
  link.href = url;
  link.download = "labels_" + rater.replace(/[^A-Za-z0-9]/g, "") + ".csv";
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 2000);
};
$("review").onclick = () => {
  idx = 0; $("done").classList.add("hide");
  $("task").classList.remove("hide"); draw();
};
</script>
</body>
</html>
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--items", default=str(HERE / "items.json"))
    ap.add_argument("--out", default=str(HERE / "label.html"))
    args = ap.parse_args()

    data = json.loads(Path(args.items).read_text())
    items = data["items"]

    # Strip everything a rater must not see. instruction_id falls back to the
    # item id; in the full design three items share one instruction id.
    clean = [
        {
            "id": it["id"],
            "instruction_id": it.get("instruction_id", it["id"]),
            "instruction": it["instruction"],
            "state": it["state"],
        }
        for it in items
    ]

    leaked = {k for it in clean for k in it} & {"reference", "rationale", "specified"}
    assert not leaked, f"rater-visible payload leaks {leaked}"
    blob = json.dumps(clean, ensure_ascii=False)
    assert "reference" not in blob and "rationale" not in blob, \
        "answer key present in embedded payload"

    html = (PAGE
            .replace("__ITEMS__", blob.replace("</", "<\\/"))
            .replace("__N__", str(len(clean))))
    Path(args.out).write_text(html, encoding="utf-8")
    print(f"wrote {args.out}  ({len(clean)} items, {len(html)//1024} KB, no answer key)")


if __name__ == "__main__":
    main()
