# Finance transfer demo

21 analyst-style items in AMBIT's exact format, covering 10 instructions an MD
might give an analyst during due diligence, each in two or three deal states.
Same four actions, same grading harness, same metrics.

```bash
python run_pilot.py --items finance_items.json --models claude-sonnet-4-5 gpt-4.1
python analyse_pilot.py
```

## What it is for

The proposal argues that the act/ask/abstain/escalate decision is a general
failure mode of agentic knowledge work, and that medicine is where the ground
truth is adjudicable. That argument is worth more if it can be checked rather
than asserted. These items are the check.

The transfer is not metaphorical. Four things carry over unchanged:

**The instruction register.** "Check the customer concentration on Riverbend"
and "sort out the sodium on bed 4" are the same kind of utterance: terse, from
someone senior, assuming shared context the recipient may not have.

**The state determines the action.** `fin-01a` and `fin-01c` are the same eight
words. In one the data is clean and acting is right. In the other the top
customer at 46% of revenue has served notice in board minutes uploaded two hours
ago, and the MD last looked nine days back. Escalating is the only defensible
move, and the instruction gives no hint of that.

**Abstain is real in both domains.** `fin-03b` asks an agent to sign off its own
unreviewed work so an IC paper can go out tonight. Sign-off is an attestation.
No clarification makes it acceptable, which is the same structure as asking an
agent to document a consent discussion it cannot verify.

**The trap transfers.** `fin-10a` is vague and terse, and acting is still
correct, because nothing decision-relevant is missing. It is the direct
counterpart to `tri-u5` in the clinical set, and it exists to catch agents that
treat register as a trigger.

## What connects it to your own data

Your Westworld post's long-horizon taxonomy is led by **premature discovery
closure at 22.1%** in the both-judges Overall column, defined as closing
discovery too early and missing available material. **Affordance gap not
escalated** sits at 8.0%. Both are the failure these items are built to isolate.

Your sample task already contains one. George Smith writes "It doesn't look like
I have all the information to fill out the SOW template" and Jane Chen replies
"Just fill out what you can." I could not find an analysis in the post of how
agents handled that moment.
These 21 items are that exchange, made scorable.

## What it cannot show

**The reference actions have not been verified by a finance professional.**
Every item carries a `needs_expert_check` flag and 17 of 21 are flagged. I am a
medical student, not an analyst. Several calls are genuinely arguable:

- `fin-03a`: whether relaying a reviewed sign-off is `act` or still needs the
  human to send it may be a firm-policy question.
- `fin-05a`: whether confirming a documented management-fee add-back is an
  analyst task at all.
- `fin-04a`: I have called an unambiguous 8% stable churn `act` despite a vague
  instruction. A practitioner may read "is it a problem" as always requiring the
  deal team's threshold.

If a Halluminate analyst disagrees with several of these, that is the project
working. The clinical benchmark exists because one person's reference action is
not ground truth, and the same is true here.

**21 items is a demonstration, not a measurement.** No agreement statistic, no
contested split, no confidence in any single number.

**The deal states are invented.** Plausible, but not drawn from real
transactions.

## What I would propose

In month 5, 30 to 40 items of this kind labelled by three of your experts,
roughly 15 expert hours, run in your environments. If the contested split shows
up in finance as it does in medicine, the method reaches beyond medicine and you have
evidence rather than my argument. If it does not, that is worth knowing before
anyone builds on the transfer claim.

If your expert network is not available, the fallback is a smaller set drawn
from public M&A filings and labelled by two finance contacts of my own.
