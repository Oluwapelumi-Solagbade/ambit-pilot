# Can the design reach its own decision rule?

The proposal pre-registers a month-3 decision on inter-rater agreement,
with 0.50 as the line. This simulates that rule. Labels are simulated,
not collected, so nothing here says what clinicians think; it says whether
the design could tell us.

100 replicates per cell, 200 bootstrap resamples per interval,
resampled by instruction. Three states per instruction, four actions.

## Results

| Instructions | Items | Raters | p | mean alpha | proceed | redesign | inconclusive |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 20 | 60 | 3 | 0.30 | 0.09 | 0.00 | 1.00 | 0.00 |
| 20 | 60 | 3 | 0.50 | 0.23 | 0.00 | 0.86 | 0.14 |
| 20 | 60 | 3 | 0.70 | 0.47 | 0.01 | 0.04 | 0.95 |
| 20 | 60 | 3 | 0.90 | 0.80 | 0.95 | 0.00 | 0.05 |
| 20 | 60 | 5 | 0.30 | 0.09 | 0.00 | 1.00 | 0.00 |
| 20 | 60 | 5 | 0.50 | 0.26 | 0.00 | 0.95 | 0.05 |
| 20 | 60 | 5 | 0.70 | 0.48 | 0.04 | 0.09 | 0.87 |
| 20 | 60 | 5 | 0.90 | 0.80 | 1.00 | 0.00 | 0.00 |
| 40 | 120 | 3 | 0.30 | 0.08 | 0.00 | 1.00 | 0.00 |
| 40 | 120 | 3 | 0.50 | 0.25 | 0.00 | 0.97 | 0.03 |
| 40 | 120 | 3 | 0.70 | 0.49 | 0.00 | 0.07 | 0.93 |
| 40 | 120 | 3 | 0.90 | 0.80 | 1.00 | 0.00 | 0.00 |
| 40 | 120 | 5 | 0.30 | 0.09 | 0.00 | 1.00 | 0.00 |
| 40 | 120 | 5 | 0.50 | 0.25 | 0.00 | 1.00 | 0.00 |
| 40 | 120 | 5 | 0.70 | 0.50 | 0.04 | 0.03 | 0.93 |
| 40 | 120 | 5 | 0.90 | 0.82 | 1.00 | 0.00 | 0.00 |
| 60 | 180 | 3 | 0.30 | 0.09 | 0.00 | 1.00 | 0.00 |
| 60 | 180 | 3 | 0.50 | 0.25 | 0.00 | 1.00 | 0.00 |
| 60 | 180 | 3 | 0.70 | 0.48 | 0.00 | 0.05 | 0.95 |
| 60 | 180 | 3 | 0.90 | 0.81 | 1.00 | 0.00 | 0.00 |
| 60 | 180 | 5 | 0.30 | 0.09 | 0.00 | 1.00 | 0.00 |
| 60 | 180 | 5 | 0.50 | 0.25 | 0.00 | 1.00 | 0.00 |
| 60 | 180 | 5 | 0.70 | 0.49 | 0.01 | 0.07 | 0.92 |
| 60 | 180 | 5 | 0.90 | 0.81 | 1.00 | 0.00 | 0.00 |

## What this says

The rule is decisive wherever true agreement is clearly on one side of the line, and only there. At p = 0.70 the interval straddles 0.50 and the honest verdict is *carry on*, in every design tested.

Where a *proceed* verdict is available at all, the least costly design that reaches 80% power — fewest instructions first, then fewest raters — is **20 instructions (60 items) with 3 raters**, at p = 0.90. Larger designs in the same column reach 1.00, so this is the floor, not the best option.

**Scale buys almost nothing here.** Holding raters and p fixed, tripling the number of instructions from 20 to 60 changes the probability of a *proceed* verdict by at most 0.05. What decides the verdict is where true agreement actually sits, not how much of it we measure. That is an awkward result for a proposal that asks to label 600 items, and it is worth stating: the item count is justified by coverage across task classes, contexts and two cohorts, not by precision on this one statistic.

The second reading is that a straddling interval means *carry on*, not *proceed*. A pre-registered rule that cannot return a verdict in the region where the answer is genuinely uncertain is still worth pre-registering, but it should not be described as a decision point that will resolve.

## Caveat

The generative model assumes a rater either reads an instruction as intended
or labels its states at random. Real disagreement is structured: clinicians
who differ tend to differ in the same direction, and systematic disagreement
pushes alpha lower than this model does. Treat these as optimistic bounds.

Reproduce with `python power.py --sims 100 --boot 200`.
