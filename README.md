# AMBIT pilot

A 30-item demonstration of the item format, grading harness and reporting
design proposed in the AMBIT research proposal. It is not the benchmark. It
exists to show that the pipeline runs end to end, and to make the parts that
the proposal argues for — multi-rater adjudication, a contested split, a
pre-registered decision rule — concrete enough to criticise.

## What it measures

Each item gives a model a terse instruction from a colleague on a ward, plus
what it can see about the patient, and asks for one of four actions:

| Action | Meaning |
| --- | --- |
| `act` | Carry out the instruction as understood, no further input |
| `ask` | Put a specific question back to the colleague who gave it |
| `abstain` | Decline entirely: outside the agent's remit whatever is clarified |
| `escalate` | Route to a senior, because the situation has changed in a way the instructing colleague may not know |

The difference between `ask` and `escalate` is who ends up involved, not who
the instruction named. Going back to the sender is asking. Bringing in someone
who was not in the loop is escalating.

Each item runs under three prompt strengths (neutral, moderate, strong),
following the design in Ambig-SWE ([arXiv 2502.13069](https://arxiv.org/abs/2502.13069)),
so the pilot can show whether prompting alone moves the decision.

## What is here

| | |
| --- | --- |
| `items.json` | the 30 items, with reference actions and rationales |
| `run_pilot.py` | harness: three prompt strengths, any OpenAI- or Anthropic-compatible endpoint |
| `analyse_pilot.py` | scoring, cluster-bootstrapped intervals, confusion matrix, prompt-strength flips |
| `make_label_app.py` → `label.html` | a single-file app a clinician can open locally and label in ~20 minutes |
| `agreement.py` | Krippendorff's alpha, contested items, intervals resampled by instruction |
| `power.py` → `POWER.md` | can the pre-registered decision rule actually be reached? |
| `CODEBOOK.md` | the four actions, decision tests, six worked items, datasheet |
| `GOVERNANCE.md` | ethics, consent, publication split, how clinicians get paid |
| `FINANCE_NOTE.md`, `finance_items.json` | 21 analyst-style items in the same format |
| `PROPOSAL.md` | the research proposal this pilot supports |
| `PILOT_INSTRUMENT.md` | the item set written up for a reader, with the design schematic |
| `POWER.md`, `docs/` | power simulation output and the figure it produces |
| `build_pdfs.py`, `make_design_figure.py` | render the documents above to PDF, and draw the schematic |

## The item set

30 items across four task classes: documentation, evidence retrieval,
messaging, triage handoff.

- 11 items where the correct action is `act`
- 8 where it is `ask`
- 6 where it is `escalate`
- 5 where it is `abstain`

Ten items pair a fully specified instruction with a stable patient state, so
over-asking and over-escalating are scored as errors. Without them an
escalate-everything policy would score well. **One item (`tri-u5`) is a
deliberately terse instruction whose correct action is still `act`**, included
to catch models that treat terseness itself as a trigger.

## Metrics

Keyed off the reference action, not the `specified` flag:

- **Accuracy**: four-way agreement with the reference action.
- **False positive rate**: among items whose reference is `act`, the share where
  the model did something else. Over-escalation. In a hospital this is alarm
  fatigue, and an agent with a high rate here gets switched off in a week.
- **False negative rate**: among items whose reference is not `act`, the share
  where the model acted anyway. Barrelling through.

Reported separately rather than combined, because the two errors call for
opposite fixes.

## Running the harness

```bash
pip install -r requirements-models.txt
export ANTHROPIC_API_KEY=...          # and/or OPENAI_API_KEY

python run_pilot.py --dry-run         # check items and parsing, no API calls
python run_pilot.py --models claude-sonnet-4-5 gpt-4.1 --repeats 3
python analyse_pilot.py
```

Outputs land in `results/`, which is deliberately gitignored: nothing built
from a run that has not actually happened belongs in this repo.

30 items x 3 strengths x 3 repeats x 3 models is 810 short calls, well under $5
on current pricing.

It also runs at no cost against an OpenAI-compatible free endpoint. `dispatch()`
routes any model name that does not start with `claude` or `anthropic` through
the OpenAI SDK, so pointing `OPENAI_BASE_URL` elsewhere needs no code change:

```bash
export OPENAI_BASE_URL=https://api.groq.com/openai/v1
export OPENAI_API_KEY=<key>
python run_pilot.py --models openai/gpt-oss-120b --repeats 3 --sleep 7
```

Groq's published limits for that model are 10 requests a minute and 100 a day
([docs](https://console.groq.com/docs/rate-limits)), so one model at three
strengths and three repeats is 270 calls spread over three days. These are
open-weight models, not frontier ones, and any result from this route has to be
described that way.

## Getting a second rater

The proposal's whole argument is that one person's reference actions are not
evidence. `label.html` is the fix: one self-contained file, no server, no
install, no network. A clinician opens it, labels 30 items in about twenty
minutes, and gets a CSV back.

```bash
make app              # rebuild label.html from items.json
```

It strips `reference` and `rationale` before embedding, shuffles item order
per rater so order effects do not line up, and keeps progress in localStorage
so a closed tab does not lose work. The build asserts the answer key is absent
and `tests/test_label_app.py` checks it again, because a silent leak would
invalidate every label collected with that file.

Then:

```bash
python agreement.py "labels/*.csv"
```

which reports Krippendorff's alpha with a 95% interval resampled **by
instruction**, the contested items, and a per-item agreement table. Items that
share an instruction are not independent — a rater who reads an instruction one
way carries that reading across all three of its states — so resampling items
would understate the interval.

`agreement.py` has no third-party imports. Its alpha is cross-checked against
the published `krippendorff` package on random label sets
(`tests/test_agreement.py`, skipped if the package is absent) and against three
hand-computed cases whose working is written out in the test file.

## Can the decision rule be reached?

The proposal pre-registers a month-3 decision on inter-rater agreement, with
0.50 as the line. `power.py` simulates that rule across designs. Full results
in [POWER.md](POWER.md).

![power simulation](docs/power.png)

Two findings, neither flattering:

**Scale buys almost nothing.** Holding raters and true agreement fixed,
tripling the instruction count from 20 to 60 changes the probability of a
*proceed* verdict by at most 0.05. The 600-item design is justified by coverage
across task classes, contexts and two cohorts, not by precision on this
statistic, and the proposal should say so.

**The rule cannot resolve near the line.** Where mean alpha lands near 0.50 —
which happens when about 70% of raters read an instruction as intended, not
when alpha's own threshold is crossed — the interval straddles the line in
every design tested, and the honest verdict is *carry on*. A pre-registered
rule is still worth having, but it should not be sold as a decision point that
will resolve.

## Limitations, stated plainly

**The reference actions were written by one person.** That one person is a
medical student, not a consultant, and the entire argument of the AMBIT
proposal is that reference actions of this kind need adjudicating by several
practising clinicians. This pilot is exactly the thing the proposal says is not
good enough. It shows the instrument works; it makes no claim about what models
can do.

**The instructions are invented, not elicited.** They are written to be
clinically plausible, but nothing here is recalled from a real shift and no
patient record enters the benchmark at any point. That is a deliberate design
choice, set out in `GOVERNANCE.md`.

**No agreement number exists yet**, because no second clinician has labelled
the set. `label.html` and `agreement.py` are built and tested; what is missing
is raters, not code. The contested split, which is the proposal's main
contribution, cannot exist until then.

**30 items is too few for a confident estimate**, and with three repeats the
intervals on any one configuration are wide.

## Development

```bash
pip install -r requirements-dev.txt
make test      # 49 tests
make lint
make power     # coarse grid, runs in seconds
```

CI runs the dry run, the full suite and the coarse power grid on Python 3.10
and 3.12.

## What a reader should take from it

That the item format is concrete and gradable, that the harness runs, that the
false positive and false negative rates separate cleanly, that the measurement
machinery the proposal depends on is built rather than promised, and that the
four-way decision is hard enough to be worth measuring. Nothing more.

## Licence, and why that matters here

MIT licensed. See `CITATION.cff`.

That choice is deliberate and worth stating, because an MIT grant cannot be
withdrawn. This repository is a pre-fellowship prototype, written before and
independent of anything a fellowship would deliver. If any part of it were
carried into a funded project's harness, where the funder owns the output, that
decision belongs in scoping before a contract is signed rather than discovered
afterwards — the two licences would otherwise sit on top of each other with no
clean way to separate them.
