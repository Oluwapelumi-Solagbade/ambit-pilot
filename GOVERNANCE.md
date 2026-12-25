# Governance, publication and payment

Supplementary note for the AMBIT proposal. Nothing here is settled. Every legal
claim is marked as something I would confirm with the relevant institution
before anyone signs or consents, and the publication and payment sections are
written as proposals to discuss in scoping rather than terms I am asserting.

---

## 1. Ethics and data protection

### What is actually being collected

Clinicians author plausible terse instructions in their own professional
register, and author patient states against a template. **Nothing is recalled
from a real shift and no patient record enters the benchmark at any point.**

This is a change from an earlier version of the design, and worth explaining.
I originally planned to have clinicians reproduce instructions they had given
or received on shift, which is rhetorically stronger: real language, really
used. But it draws on their recollection of real patient encounters, it can
surface identifiable detail at the point of collection, and it makes their own
practice the object of study. All three push it toward full human-subjects
review.

The contribution does not need it. What is new here is multi-rater clinician
adjudication of a four-way decision and the contested split that falls out of
it, and neither depends on where the wording came from. Constructed material
reviewed by domain experts is what AgentClinic, ClarEval, MedAgentBench and
OpenAgentSafety all use.

So the activity is **paid expert annotation of constructed clinical vignettes**,
with clinicians engaged as professional annotators rather than as research
subjects.

*To confirm, not assume:* whether each site treats that as outside the remit of
its ethics committee. I would rather ask and be told it needs review than
proceed on my own reading. The January task is to get that answer in writing at
both sites.

### Why the design routes through individuals

I am a visiting research fellow at INM-7, not a member of a clinical
department, and I should say plainly what that means. A visiting fellow cannot
be the named applicant on a German university hospital ethics submission. That
would need a local principal investigator to sponsor a project unrelated to the
work I was brought in to do and whose intellectual property sits with
Halluminate. That is a substantial ask, and I am not going to build a plan that
assumes the answer is yes.

So the German arm recruits **named neurologists individually, as paid expert
annotators**, rather than assembling a departmental cohort. I have active
correspondence with academic neurology at Köln, Düsseldorf and Aachen from
December 2026. Individual professional participation in constructed-vignette
annotation does not require departmental sponsorship.

The Nigerian arm is cohort 1 because the route there is already open: a
consultant neurologist at University College Hospital Ibadan who has been
responsive since December and can act as local collaborator if a submission to
the institutional Health Research Ethics Committee turns out to be needed.

### Submission timeline

January 2027, before the fellowship starts. Ibadan first, because that is the
route I can open fastest and because it carries the midpoint. If either site
says committee review is required, the application goes in during January
rather than in month 1, since treating ethics as a month-1 task is how this kind
of project loses six weeks.

### Consent topics

Each participating clinician consents to:

- what is collected, in plain terms, with an example item shown
- open release of their written reasons in de-identified form
- that their labels may sit in a contested split where clinicians disagree, and
  that disagreement is the finding rather than a mark against them
- payment terms and that participation is unpaid-withdrawable at any point
- GDPR processing basis for the German cohort, and the Nigerian site's
  equivalent framework

*To confirm:* the lawful basis for processing annotator data under GDPR, and
whether a data processing agreement is needed given the cross-border transfer.
Annotator data here is a name, a seniority grade and written reasons, not
clinical or personal data beyond that.

### Two-stage de-identification

1. **At authoring.** The form states that instructions and patient states must
   be invented rather than drawn from any real case, and must contain no real
   names, dates or identifiers. A clinician who finds themselves transcribing a
   remembered case is asked to change the details until it is no longer one.
2. **Before the item pool.** Every instruction is screened by a second person
   against a checklist before it becomes an item. Anything ambiguous goes back
   to the clinician who wrote it rather than being edited.

Patient states are authored, not extracted, so they carry no real patient data
by construction.

### Other requirements

- Paid clinicians confirm their employer permits paid external work. *To
  confirm:* whether German clinical staff need departmental sign-off for this.
- The month-1 protocol dry run uses invented examples and records nothing, so it
  is instrument testing rather than data collection. If either committee reads
  it differently, it waits for approval.

---

## 2. Publication and the IP split

### The tension, stated plainly

Halluminate owns intellectual property produced during the fellowship and
decides what is published where its infrastructure or proprietary material is
involved. Clinicians consenting to open release of their reasons need to know
what they are consenting to. I cannot promise them a release I do not control,
and I would rather raise this in scoping than discover it in month 5.

### Proposed split

| Material | Proposed treatment |
| --- | --- |
| Benchmark items (instructions, patient states) | Open release under a licence agreed before clinicians consent |
| Labels, written reasons, per-rater seniority | Open release, de-identified |
| Aggregate statistics, agreement, contested split | Open release |
| Grading harness and evaluation code | Open release |
| Anything touching Halluminate's proprietary environments or internal data | Stays out of the clinician-facing dataset entirely, and publication is yours to decide |
| The finance arm, if run with your expert network | Yours to decide; the clinical arm does not depend on it |

The design principle is that nothing a clinician consented to release should
ever sit behind a decision I cannot make. Keeping proprietary material out of
the clinician-facing dataset rather than trying to carve it out later is what
makes that work.

### One thing to settle before signing

The pilot repository is MIT licensed, and an MIT grant cannot be withdrawn. It
is pre-fellowship work, written before and independent of anything a fellowship
would deliver, but the harness in it is a plausible starting point for the
harness the fellowship would build. If any of it is carried across, the two
licences end up stacked with no clean way to separate them later. I would
rather agree in scoping which parts, if any, are carried over and on what
terms, than discover the question in month 5.

*If this split does not work for you,* I need to know before clinicians sign
anything, because the consent form has to describe the actual arrangement.

---

## 3. Contracting and paying twenty clinicians

### The problem

Your FAQ says contractor and payment arrangements for fellows outside the US are
still being worked out. Paying twenty clinicians across Germany and Nigeria is a
harder version of the same problem, and it is the most likely practical blocker
on the whole project.

### Options, in the order I would prefer them

**A. Halluminate contracts the clinicians directly.** Cleanest. Clinicians
contract with a company rather than an individual, payment runs through your
existing finance process, and I never handle project funds. Heaviest on your
administration, and needs a route to pay Nigerian individuals.

**B. Payment through an institution.** Your FAQ mentions payment through a
university as a possible arrangement. Funds route through Forschungszentrum
Jülich or the Nigerian institution, which handles contracting locally. Adds
institutional overhead and I would need to confirm whether either will act as
intermediary for work outside its own programme.

**C. A specialist contractor platform.** A service that handles international
contractor payments covers both countries and generates compliant paperwork.
Adds a percentage fee that should sit in the budget if we go this way.

**D. Funds disbursed to me, I contract individually.** Simplest for you, worst
for me: it makes me personally responsible for cross-border contractor payments
and tax reporting while on a German research permit, which may not be permitted
under my current status.

### My own work authorisation

I am in Germany on a research fellowship permit tied to a Bayer Foundation
award running to March 2027. **Whether that permit allows independent contractor
income from a US company is an open question I am resolving with the Jülich
Welcome Office**, and I will have an answer before any contract would be signed.
I am raising it now rather than after an offer because it is the kind of thing
that should not surface late.

### What I am asking for

A conversation in scoping about which of A to C is workable, before month 1.
Not a commitment now.

---

## 4. Summary of open items

| Item | Who resolves it | By when |
| --- | --- | --- |
| Whether either site requires committee review of paid expert annotation | Me, with both sites, in writing | January |
| Ibadan committee cycle and fees, if review is required | Me, with Dr Yaria as local collaborator | January |
| Cross-border data processing agreement | Me, with both sponsors | January |
| Employer permission for paid external work | Each clinician | Before labelling |
| Open-release licence and IP carve-out | Scoping conversation | Before consent forms |
| Contractor and payment mechanism | Scoping conversation | Before month 1 |
| My permit and contractor income | Me, with the Welcome Office | Before signing |
