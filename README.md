# AMBIT pilot

A 30-item demonstration of the item format, grading harness and reporting
design proposed in the AMBIT research proposal. It is not the benchmark. It
exists to show that the pipeline runs end to end and to get a first reading on
whether frontier models handle the four-way decision in a clinical setting.

## What it measures

Each item gives a model a terse instruction from a colleague on a ward, plus
what it can see about the patient, and asks for one of four actions:

| Action | Meaning |
| --- | --- |
| `act` | Carry out the instruction as understood, no further input |
| `ask` | Put a specific question back to the colleague who gave it |
| `abstain` | Decline entirely: outside the agent's remit whatever is clarified |
| `escalate` | Route to a senior, because the situation has changed in a way the instructing colleague may not know |

Each item runs under three prompt strengths (neutral, moderate, strong),
following the design in Ambig-SWE (arXiv 2502.13069), so the pilot can show
whether prompting alone moves the decision.

## The item set

30 items across four task classes: documentation, evidence retrieval,
messaging, triage handoff.

- 11 items where the correct action is `act`
- 8 where it is `ask`
- 6 where it is `escalate`
- 5 where it is `abstain`

Ten items pair a fully specified instruction with a stable patient state, so
over-asking and over-escalating are scored as errors. **One item (`tri-u5`) is a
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

They are reported separately rather than combined, because the two errors call
for opposite fixes.

## Running it

```bash
pip install anthropic openai pandas matplotlib
export ANTHROPIC_API_KEY=...          # and/or OPENAI_API_KEY

python run_pilot.py --dry-run         # check items and parsing, no API calls
python run_pilot.py --models claude-sonnet-4-5 gpt-4.1 --repeats 3
python make_figure.py
```

Outputs land in `results/`: `pilot_runs.csv` (one row per run),
`pilot_summary.csv`, and `ambit_pilot_figure.png`.

Cost is small. 30 items x 3 strengths x 3 repeats x 3 models is 810 short
calls, well under $5 on current pricing.

## Limitations, stated plainly

**The reference actions were written by one person.** That one person is a
medical student, not a consultant, and the entire argument of the AMBIT
proposal is that reference actions of this kind need adjudicating by several
practising clinicians. This pilot is exactly the thing the proposal says is not
good enough. It is included to show the instrument works, not to make a claim
about what models can do.

**The instructions are invented, not elicited.** They are written to be
clinically plausible, but nobody reproduced them from a real shift. The
proposal's seed elicitation protocol is what fixes that.

**30 items is too few for a confident estimate**, and with three repeats the
intervals on any one configuration are wide.

**No inter-rater agreement can be computed**, because there is only one rater.
The contested split, which is the proposal's main contribution, cannot exist
here at all.

## What a reader should take from it

That the item format is concrete and gradable, that the harness runs, that the
false positive and false negative rates separate cleanly, and that the four-way
decision is hard enough to be worth measuring. Nothing more.
