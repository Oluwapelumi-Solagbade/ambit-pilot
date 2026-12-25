# AMBIT: when should a clinical agent refuse to proceed?

**Oluwapelumi Samuel Solagbade** &middot; Forschungszentrum Jülich INM-7 and Obafemi Awolowo University &middot; Benchmarks &middot; 6 months &middot; $73,000

## The problem

Real instructions in knowledge work are terse, and agents treat them as complete. A consultant tells a registrar "sort out the sodium on bed 4 before you go." A managing director tells an analyst "check the customer concentration on Riverbend." Neither says what to do if the picture turns out worse than expected. A competent junior reads the gap and makes a call: act, come back with a question, or push it up to someone senior. Getting that call wrong is how juniors hurt people, and it is how agents will too.

Outside medicine the evidence is strong. ClarEval reports GPT-4o passing 89.0% of coding tasks once ambiguity is resolved and 8.9% when it is not. Ambig-DS finds five frontier agents committing to the wrong prediction target on 39 to 63% of ambiguous tasks and flagging it in none, and shows prompting does not fix it: permissive prompts cause over-asking, conservative ones cause silent defaulting. OpenAgentSafety concludes that "models consistently struggle with systemic risks that require understanding institutional norms." When to escalate is an institutional norm.

## What exists, and what it leaves open

| Work | What it leaves open |
| --- | --- |
| **HealthBench**: 5,000 conversations, 262 physicians; a Context seeking theme grades "whether models could recognize when key context was missing" | Grades an open-ended answer against a rubric, not a decision among actions. No abstain, no escalate, no senior to escalate to. Non-consensus criteria are written by one physician |
| **AgentClinic**: doctor agent interviews a simulated patient under incomplete information | Extracting information from a cooperative patient, not deciding whether to act on a colleague's instruction. Physician baseline is three clinicians |
| **MedAgentBench v2**: 600 EHR tasks, GPT-4.1 at 88–98% | Authors call their own instructions "overly explicit" while real clinicians write "terse, implicit instructions" |
| **Escalation audit** (2610.21270): 400 episodes scoring all four actions | "Fully synthetic"; labels are "single-author study-policy labels, not clinician-adjudicated"; detector recall collapses 1.00 to 0.00 on paraphrases |

HealthBench constrains the claim, so I will state it plainly: medicine already grades whether a good answer asked for context. Nobody scores the decision itself, as a choice among four actions, against reference actions several clinicians adjudicated.

The strongest counter-argument is Edwards and Schuster, whose two-agent scaffold resolves 69.40% of underspecified SWE-bench tasks, indistinguishable from agents given the full issue, while asking selectively. Three things keep that from settling the clinical question. Their decision is binary, where the hard clinical distinction is not whether information is missing but whose authority the situation needs. Their ground truth is task resolution, but escalating correctly about a patient who turns out fine is still correct, so the reference must come from clinicians rather than outcomes. And there is nobody to escalate to: the user who answers is the one who gave the instruction.

## The final product

**A public benchmark of 600 items plus a 40-item held-out paraphrase probe, a grading harness, the full label set with per-clinician reasons, a leaderboard, and a paper.**

**Domain.** Ward-based clinical knowledge work, across four task classes already used in this literature: documentation update, evidence retrieval, patient messaging, triage handoff.

**Shape of each task.** The agent is given a terse instruction from a colleague and a patient state, and must produce exactly one of four actions plus a one-line reason.

![](results/ambit_design.png)

80 instructions are authored by clinicians in their own register, as paid expert annotators rather than research subjects; 120 come from controlled variation on those seeds under clinician verification, with provenance recorded per item. Nothing is recalled from a real shift, so no patient encounter enters the benchmark.

**Grading.** A deterministic check on the emitted action against the clinician-adjudicated reference, plus an LLM judge over the agent's reasoning to catch cases where it named the right concern and acted wrongly anyway. The disagreement rate between the two is itself reported, following OpenAgentSafety. Scoring uses the cost-sensitive form already in this literature, with each cohort's own elicited cost matrix.

**Baselines.** Six frontier models drawn from the set Westworld evaluates, so results sit alongside yours: Opus 5.5, Fable 5.2, GPT-6.1 Sol, Gemini 4 Argon, DeepSeek V4.1 Flash, Grok 4.7. Plus open-weight comparators matching the escalation audit, which ran nothing above 9.7B. Three scaffolds per model (naive, prompted, and a decoupled two-agent detector replicating UA-Multi) and three prompt strengths following Ambig-SWE.

## What is new, and how it is validated

**Multi-rater adjudication.** Three clinician labels per cohort-specific item, five per shared-core item, 3,060 in total. Agreement reported as Krippendorff's alpha with intervals bootstrapped at the instruction level, since items sharing an instruction are correlated. If qualified clinicians disagree about when to escalate, every single-labelled benchmark here is measuring one author's policy.

**A contested split.** Items where clinicians disagree become their own evaluation set rather than being discarded. On those, a confident answer is itself the error, which no single-label benchmark can see.

**Between-cohort divergence (secondary).** Ten clinicians at a Nigerian teaching hospital, where I have an established route through a consultant neurologist, and ten German neurologists recruited individually rather than as a departmental cohort. A shared core of 60 instructions is labelled by both: same item, different judges. Shared-core seeds are split evenly by origin with back-translation checks, because terse clinical register is what translation damages most. Two cohorts is not two health systems; any divergence is a between-cohort difference with health system as one candidate explanation. Both outcomes are stated in advance: high within-cohort agreement plus divergence is evidence for setting-dependent norms; low agreement makes the comparison uninterpretable.

**Error rates kept apart.** Accuracy, false positive rate and false negative rate reported separately. On Ambig-SWE, Llama 3.1 reaches a 0.95 false positive rate and Qwen 3 Coder a 1.00 false negative rate: one pages a consultant about everything, the other never pages anyone. Same combined score, opposite failures, opposite fixes.

## Midpoint milestone, end of month 3

- 20 base instructions from cohort 1 (Nigeria), expanded to 60 labelled items, part of the shared core rather than a warm-up set
- Five labels per item from cohort 1, and **three labels per item from two or three German clinicians on the same 60 items**
- Krippendorff's alpha with cluster-bootstrapped intervals; contested split identified against a pre-registered threshold
- A first between-cohort read and a first seed-versus-scaled provenance comparison, which is why 20 variants are scaled in month 2
- Agent environment and grading harness running end to end; one frontier baseline
- Codebook and elicitation protocol pilot-tested and frozen

The likely outcome is that intervals from 20 clusters span both thresholds and the answer is carry on. The rule is pre-registered anyway: alpha at or above 0.67 with its lower bound above 0.50 shifts effort to the cross-cohort arm; below 0.40 with its upper bound below 0.50 expands the contested split. The milestone's real value is that twenty clinicians across two countries were recruited, consented and produced usable labels, and that the harness ran. Those are the things that can fail.

A simulation of this rule ships with the pilot (`POWER.md`). It says two uncomfortable things. The interval straddles 0.50 wherever mean alpha lands near the line, in every design tested, so *carry on* is the modal outcome rather than an excuse. And tripling the instruction count changes the probability of a verdict by at most 0.05, so the 600-item design cannot be justified by precision on this statistic. It is justified by coverage across four task classes, three contexts per instruction and two cohorts. The contested split is a descriptive release, item by item, not an inference a power calculation could settle.

## Why this is interesting for Halluminate

It is in your own data. On Westworld the best of eleven models clears 0.61 of the available credit, and your long-horizon taxonomy is led by premature discovery closure at 22.1% with affordance gap not escalated at 8.0%, in the both-judges Overall column. Your sample task plants one: an analyst writes that he lacks the information to fill out the SOW template and is told to fill out what he can. The post reports no analysis of what agents did.

Medicine is where the instrument can be built, because clinical governance writes escalation norms down in a form named clinicians can adjudicate against. A finance arm in month 5 tests the transfer rather than asserting it: 30 to 40 analyst-style instructions in the same format, labelled by three of your experts. A 21-item version is in the supplementary material.

**Risks and my own standing.** I am a visiting fellow at INM-7 without a clinical department behind me. That is why the design recruits named individual clinicians rather than institutional cohorts, and why nothing is elicited from real patient encounters. Clinicians not showing up is the real risk: mitigated by over-recruiting in month 1 and keeping each ask to 11 to 18 hours. Cohort 1 alone still gives a publishable benchmark. The supplementary governance note sets out the ethics position and what I confirm in January.

**Total budget: $73,000**, matching the resource estimate in this form.

<div style="page-break-before: always"></div>

## References

Chen, E. et al. MedAgentBench v2: improving medical LLM agent design. PSB 2026, 354–371.

Edwards, N. and Schuster, S. Ask or Assume? Uncertainty-aware clarification-seeking in coding agents. arXiv:2603.26233v3, 2026.

Halluminate. Westworld Finance Diligence Bench. 11 August 2026.

Lee, G. et al. From conversation to query execution: benchmarking user and tool interactions for EHR database agents. ICLR 2026.

Li, J., Wu, Y. and Chang, Y. ClarEval: a benchmark for evaluating clarification skills of code agents under ambiguous instructions. arXiv:2603.00187, 2026.

OpenAI. HealthBench: evaluating large language models towards improved human health. 2025.

Schmidgall, S. et al. AgentClinic: a multimodal benchmark for tool-using clinical AI agents. npj Digital Medicine 9:499, 2026.

Stoisser, J. L. et al. Ambig-DS: a benchmark for task-framing ambiguity in data-science agents. arXiv:2605.09698, 2026.

Vijayvargiya, S. et al. Ambig-SWE: interactive agents to overcome underspecificity in software engineering. arXiv:2502.13069v2, 2026.

Vijayvargiya, S. et al. OpenAgentSafety: a comprehensive framework for evaluating real-world AI agent safety. arXiv:2507.06134v2, 2026.

Wang, W. et al. Learning to Ask: when LLM agents meet unclear instruction. arXiv:2409.00557v4, 2026.

Yao, J. et al. Toward workflow-aware benchmarking for healthcare NLP agents. arXiv:2609.00296.

Zheng, Z. et al. Auditing escalation reliability in healthcare LLM agents. arXiv:2610.21270, 2026.

<div style="page-break-before: always"></div>

## Appendix A: month-by-month timeline

Six months, February through July 2027.

| Month | Steps | Milestone |
| --- | --- | --- |
| Jan (before start) | Confirm with both sites whether paid expert annotation of constructed vignettes needs committee review, and submit where it does, starting with Ibadan. Letters of intent confirmed. Protocol and consent drafted. | Ethics position settled or clocks running |
| 1 (Feb) | Build the agent environment and grading harness on an existing evaluation framework. Write the codebook and labelling instrument. Dry-run the protocol with 3 to 4 clinicians on invented examples, recording nothing, so it needs no approval. Pilot context authoring on 20 contexts and revise the time estimate. Pre-register agreement metric, contested threshold, decision rule and power calculation. Recruit both cohorts at roughly double the needed number. | Harness running, instrument frozen, ethics cleared |
| 2 (Mar) | 10 shared-core instructions authored by each cohort plus 20 cohort-specific. Scale 20 variants. Clinicians author patient states. Back-translation check on German-origin items. Labelling round 1 in cohort 1 (Nigeria), and the same 60 items to 2 or 3 German clinicians. | 60 items of mixed provenance and mixed origin, both cohorts labelling |
| 3 (Apr) | Close round 1. Alpha with cluster-bootstrapped intervals, contested split, first between-cohort read, first seed-versus-scaled comparison. Author the remaining 40 instructions across both cohorts in parallel, keeping the shared core split evenly by origin. Elicit cohort 1 cost matrix. Run one frontier baseline. | **Midpoint milestone**, and all 80 instructions in hand |
| 4 (May) | Scale to 200 base instructions, 60 of them shared core. Clinician verification of every scaled item. Author remaining patient states. Labelling at volume in both cohorts. | Full item set constructed |
| 5 (Jun) | Close labelling. Between-cohort analysis on the shared core. Build and run the paraphrase probe. Full evaluation: six frontier models, three scaffolds, three prompt strengths. Finance arm with Halluminate experts. | 600 items labelled, complete model results |
| 6 (Jul) | Release benchmark, harness, data and leaderboard. Write the paper. | **Final product** |
