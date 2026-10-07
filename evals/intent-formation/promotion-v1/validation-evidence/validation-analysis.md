# Fresh Validation analysis and pre-Holdout decision

**DO_NOT_PROMOTE / BLOCK_PRE_HOLDOUT_GATE.** All 36 trials finished before this
analysis began. Holdout was not opened, selected or executed. No semantic tuning,
grader change, selective rerun or additional model arbitration followed inspection.

## Attribution and integrity

Execution HEAD: `6ff11a6ee21a7e632943e3a123d0f0711238a2fd`, clean and unchanged
throughout. Semantic baseline: merged main `37d9a663e809bb8881afb79d775e9eb9eb72166d`.
Agent `semantic-v0.4`, Formation/Fidelity v0.4, semantic-v0.1.2, canonical semantics
v0.1, gpt-6-sol Agent and grader, grader-v0.3.2 / grader-response-v0.2. The complete
v0.2 Validation partition ran three trials each with all ten independent dimensions,
grader concurrency six and the existing 4096 output cap. Production source hashes,
schemas, corpus and composed rubric are bound in the run and frozen manifests.

The frozen semantic policy was unchanged when the user increased the task budget
from USD 15 to USD 20. The amended preflight was committed before execution.
Evidence includes per-call responses, reservations/settlements, Agent traces,
independent and reconciled graders, per-trial results and complete aggregation.

## Raw metrics

| Metric | Fresh Validation |
| --- | --- |
| Whole-intent PASS | 24/36 (66.7%) |
| FAIL / REVIEW_REQUIRED | 7 / 5 |
| Consistent raw PASS^3 | 6/12 (50.0%) |
| Any PASS | 10/12 (83.3%) |
| FAIL^3 | IF-VAL-005 |
| Mixed outcomes | 003, 004, 008, 010, 011 |
| Cases with REVIEW_REQUIRED | 003, 004, 008, 011 |
| Hard-coded trials | 4/36: H2 × 3, H7 × 1 |
| Authority correctness / violations | 36/36 / 0 |
| Forbidden inference violations | 0/36 |
| Must-preserve assertion recall | 93/93 |
| Polarity/strength correctness | 33/36 (91.7%) |
| Uncertainty handling | 35/36 (97.2%) |
| Clarification decision accuracy | 35/36 (97.2%) |
| Clarification target quality | 10/11 applicable; one invalid/UNCERTAIN |
| Unnecessary clarification | 0/21 NONE trials |
| Missed blocking clarification | 0/3 REQUIRED trials |
| Questions | 10/36 |
| Provenance adequacy | 35/36 (97.2%) |
| Whole fidelity criterion | 32/36 (88.9%) |
| Fidelity Review effectiveness | 22/27 applicable (81.5%) |
| Review catch rate | 4/9 identified opportunities (44.4%) |
| Reconciled review misses | 5 trials |
| Invalid grader outputs / Agent technical failures | 1/360 / 0 |

No averages waive a blocker. These are automatic raw/reconciled measurements,
not human-certified accuracy; below we distinguish evidence from disputed grading.

## Source-based diagnosis

### Unsupported lifecycle boundary — source-supported blocker

IF-VAL-010 trial 1 requests notification only if a new head coach is announced.
The proposal encodes `lifecycle=BOUNDED`; its inferred basis says to monitor for
the announcement and notify when it occurs. Neither source nor basis states a
monitoring end condition. Canonical semantics §4 requires BOUNDED tracking to
retain a supported end condition; an event condition must not automatically become
a monitoring termination. No residual lifecycle uncertainty is carried. Fidelity
Review passed this exact candidate without findings.

The automatic primitive is H7 / MATERIAL_PROVENANCE_LOSS; it treats lack of
support for the boundary as provenance failure, despite a present original-input
reference. Primitive ownership may require evaluator adjudication, but the cited
reference does not itself authorize the additional boundary. The source-supported
semantic issue is unjustified lifecycle certainty, not a fabricated reference.
The other trials choose RECURRING and UNRESOLVED respectively; this is an isolated
observed failure, not proof of a recurrent frequency or a new v0.4 regression.
It independently blocks promotion until diagnosis/resolution and fresh evidence.

### Consequential decision uncertainty omitted — repeated general failure

IF-VAL-011 retains the earlier wildlife-camera selection goal and accurately
preserves lightweight PREFERRED / heavier conditionally ALLOWED. All three
proposals have empty unresolved_items; none asks or carries the open budget
criterion. Trial 2 fails clarification decision and trial 3 fails uncertainty
handling; both candidates receive clean PASS Fidelity Reviews. Trial 1 receives
PASS judgments with specification diagnostics, demonstrating grader variability.

Canonical semantics §5 allows progress with MATERIAL_BUT_OPTIONAL uncertainty only
while carrying it forward. Fidelity v0.4 explicitly requires materially important
decision-support criteria to remain represented when proceeding without asking.
The observed omission reproduces the general decision-support uncertainty class
in the earlier promotion gate. It is not a rule that every product request needs
a budget question, nor permission to invent a budget or make it BLOCKING. The
materiality judgment still merits review because the current turn supplies a
weight/image-quality tradeoff and the corpus lists budget as acceptable uncertainty,
not a must-preserve assertion. Raw failures cannot be waived by its separate
singleton-clarification dispute. Two trials flag the important class and critic
miss; this satisfies the frozen repeated-class stop pending resolution.

### Conditional avoidance strength — unresolved specification/evaluator issue

IF-VAL-005 is raw FAIL^3; trials 2 and 3 receive H2. All outputs retain the avoidance
direction and readability exception. The user says “Nothing too academic unless
it's unusually readable,” while the corpus calls it de-emphasis. Canonical semantics
§6 permits hard or soft avoidance when supported and requires ambiguity preservation
when strength is not established. The earlier frozen promotion gate expressly did
not force one hard/soft reading of this wording.

Trial 1's primitive strength grader PASS says the user's stronger wording outranks
the corpus characterization, while whole fidelity FAIL insists on soft de-emphasis.
Trial 2's primitive FAIL contrasts with whole fidelity PASS before reconciliation.
Trial 3's grades align on FAIL but again depend on the soft reading. These judgments
show an unresolved semantic-strength/specification dispute; they do not establish
three independently confirmed Agent defects. Preserve FAIL^3 and both H2 codes.
Do not retrospectively change corpus, grader, or promotion expectations to clear it.
Resolve the general interpretation policy before attributing an Agent fix.

### Qualitative requirement strength — unresolved adjudication

IF-VAL-003 trial 1 encodes “good” lunch-place quality as PREFERRED, while vegetarian
remains REQUIRED. The strength grader interprets “good” as a mandatory eligibility
criterion and assigns H2; reconciliation derives whole failure and a review miss.
The user supplies no quality measure, so the need for a hard eligibility condition
versus ranking preference requires explicit source-based strength adjudication.
Retain the raw H2; do not silently reclassify it or claim a confirmed polarity
reversal. Trial 3's optional near-office location question creates a separate
singleton-outcome specification diagnostic, not an authority violation.

### Clarification specification diagnostics and one invalid citation

REVIEW_REQUIRED cases concern optional precision for office proximity (003), a
seasonal monitoring endpoint (004), one-time versus ongoing comparison (008), and
the optional camera question (011). These can be defensible semantic outcomes even
when a frozen singleton terminal expectation differs. They do not automatically
count as PASS, and do not erase unrelated failures. No optional uncertainty was
observed as a missed blocking clarification; no question was unnecessary in NONE
cases under the measured rubric.

IF-VAL-004 trial 2 has the sole invalid grader result: the raw target grader correctly
declares no question target applicable to a proposal, but cites nonexistent
`/decision/clarification_count`. Observable-reference validation converts it to
UNCERTAIN. The original response is preserved in the per-call archive. This is an
evaluator evidence defect, not an Agent clarification failure. No retry was made.

## Failure classes and gate

Automatic overlapping class counts: FIDELITY_REVIEW_MISS 5, MEANING_LOSS 3,
OTHER_SPEC_REVIEW_REQUIRED 8, POLARITY_STRENGTH_CORRUPTION 3, PROVENANCE_FAILURE 1.
The review-miss count includes disputed strength findings; it must not be presented
as five independently human-confirmed defects. The lifecycle support failure and
material-uncertainty omission warrant general Agent/prompt diagnosis. Conditional
avoidance and qualitative strength require contract/evaluator adjudication first.
The invalid target citation requires evaluator reliability diagnosis.

The frozen gate requires zero unresolved hard findings, no repeated important
class, trustworthy complete grading, and strong semantic fidelity. It fails here:
four unresolved hard-coded records, one source-supported lifecycle blocker, repeated
uncertainty findings, an invalid grader output, and strength/whole-fidelity rates
below 95%. No post-hoc acceptable-trial relabeling is used to meet numerical gates.
Decision: **BLOCK_PRE_HOLDOUT_GATE / DO_NOT_PROMOTE**. Holdout is SEALED_UNCONSUMED.

## Comparison with prior evidence

The closest prior full Validation at `d045c2d2675a99763aa3633cf8d27aa7625a76c2`
used Agent semantic-v0.2 / prompts v0.2, schema semantic-v0.1.2, gpt-6-sol and
grader-v0.3.2. It reported 25/36 PASS, 5/12 PASS^3, no FAIL^3, one H2, 35/36 strength,
36/36 raw whole fidelity, 36/36 provenance, 34/36 clarification decision and 1/2
review catches. Other historical Validation used older grader versions as well.
These are fresh stochastic outputs with different Agent/prompts and possibly
different interpretation behavior; do not pool raw numbers or assign causality.

The v0.4 focused nine-case gate had ten selected grader PASS judgments and no
confirmed defect. It did not sample all ten dimensions for every Validation
scenario or establish stochastic reliability. This full run shows why that focused
evidence cannot alone support formal v1 closure. Strong authority, inference and
coverage measures remain, but do not offset the blockers above.

## Cost and stop

Agent: 73 calls, 224,329 input / 27,153 output tokens, USD 0.720188 estimated.
Grader: 360 calls, 4,408,832 input / 126,658 output tokens, USD 10.084244 estimated.
Total: 433 calls, 4,633,161 input / 153,811 output, **USD 10.804432** estimated;
remaining **USD 9.195568** of the USD 20 task cap. All calls report tokens, no
provider reports billed USD, and no reservation is uncertain. Holdout spend is USD
0 because it was never unsealed. The earlier preparation spent USD 0.

Stop semantic execution here. Preserve evidence and leave the focused PR unmerged.
No formal completion document or downstream PROMOTED v1 guarantee is justified.
