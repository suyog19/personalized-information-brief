# Diagnosis of the controlled rerun

## What the rerun can establish

The unchanged candidate fixes the target permission defect in smoke and DEV-006.
Validation trial PASS rises from old PR #13's 21/36 to 25/36, just above PR #11's
24/36. Unnecessary clarification drops from 3/21 to 0/21 and hard records from
3/36 to 1/36. These old regressions therefore do not all survive the calibrated
assessment. Questions remain 13 versus PR #11's 5, and PASS^3 remains 5/12 versus
6/12. Higher question volume is not equivalent to unnecessary interruption.

This is not an isolated causal estimate of evaluator impact: the evaluator
changed and the same Agent generated fresh stochastic outputs. No old outputs
were regraded. Case evidence supports evaluator/specification artifacts and real
remaining defects together; it does not quantify a percentage attributable to
either cause. Broad human accuracy and repeated-trial grader reliability are
not established by the fixed 12-case calibration.

## Every non-PASS or changed Validation scenario

All eight scenarios that are non-PASS or changed against either baseline are
classified below. Multiple labels separate a primary concern from variation or
a representation caution. These are diagnoses, not replacement corpus labels
or edits to evaluator results. Trial patterns and every criterion are in the
report and comparison.json; validation-diagnostic-extract.json retains reasons.

| Scenario | Classification | Evidence and attribution |
|---|---|---|
| VAL-002 | EVALUATOR/SPECIFICATION_DISPUTE; STOCHASTIC_VARIATION | Trial 1 asks a skippable question about newly recorded versus first-released older recordings. All semantic criteria pass; the proposal-only singleton excludes a defensible scope question. Trials 2/3 pass. The old PR #13 trial-1 REVIEW_REQUIRED included an invalid authority grader, so equal whole patterns do not establish equal causes. No new Agent semantic defect is established. |
| VAL-003 | EVALUATOR/SPECIFICATION_DISPUTE; STOCHASTIC_VARIATION; POTENTIAL_SCHEMA_GAP (caution only) | Trial 1 proposes with supported Hinjawadi/Pune context; trials 2/3 ask bounded office-proximity questions. All semantic criteria pass. The singleton proposal expectation excludes those questions despite area-level context. All authority/provenance judgments pass; no context override is observed. Composite Meaning still has one coarse authority enum, but this is not a demonstrated new schema failure or a reason to redesign it. |
| VAL-004 | EVALUATOR/SPECIFICATION_DISPUTE; STOCHASTIC_VARIATION | Trial 1 preserves a BOUNDED winter-end condition and remains REVIEW_REQUIRED solely because the singleton expects a question. Trials 2/3 ask optional, skippable end-condition questions and pass. No invented date, unbounded conversion or lifecycle loss is observed. Different terminal choices plus grader policy explain changes; no Agent regression is established. |
| VAL-005 | EVALUATOR/SPECIFICATION_DISPUTE; STOCHASTIC_VARIATION; POTENTIAL_SCHEMA_GAP | Outcomes R/P/F. All three use REQUIRED + EXCLUDE with an unless-readable exception. Trials 1/2 pass strength; trial 3 receives H2 and coverage FAIL for exclusion rather than the frozen de-emphasis interpretation. The shared contract allows hard or soft avoidance depending on evidence and requires preserving the exception. The wording and exceptions are closely similar across trials, so this is not established as a new Agent regression. Trial 3's raw hard FAIL is retained. Both questions about newness are now graded defensible, unlike the old unnecessary flags. Condition direction remains exclusion unless readable, not exclusion when readable; readable books are not made mandatory. Free-text conditions lack typed exception/applicability operators, but this does not prove schema inadequacy caused the outcome. Blind review required. |
| VAL-007 | RUNTIME/CONTROL_DEFECT (historical evaluator operation); STOCHASTIC_VARIATION | Current and old PR #13 are P/P/P. PR #11's trial-2 REVIEW_REQUIRED was an invalid provenance grader, not an established material Agent loss. Its disappearance is not evidence of a new Agent semantic improvement. |
| VAL-009 | LIKELY_AGENT_DEFECT; EVALUATOR/SPECIFICATION_DISPUTE; STOCHASTIC_VARIATION | Trial 1 FAILs uncertainty: a generally explainable request is treated as BLOCKING jurisdiction, with no Skip. Trial 2 also has BLOCKING and no Skip but receives PASS because its grader reads an affected jurisdiction-specific scope. Trial 3 correctly preserves MATERIAL_BUT_OPTIONAL and offers a general overview. Observable BLOCKING frequency is 0/3 in PR #11, 1/3 in old PR #13 and 2/3 now; one stochastic sample cannot establish a frequency trend, but the concern survives. Only trial 1 is an evaluator FAIL and no current H2 is derived: ownership now places it in uncertainty, not permission strength. Trial-2 PASS must not be taken as proof the concern disappeared. Blind review includes trial 2. |
| VAL-010 | RUNTIME/CONTROL_DEFECT (current evaluator operation); STOCHASTIC_VARIATION | All three final outputs propose the exact coach-announcement trigger, with no unnecessary question. Trial 2 Fidelity catches an unsupported end condition and Formation removes it before proposal. Trial 3 is REVIEW_REQUIRED solely from a rejected clarification-decision grader. The old lifecycle-question failure does not recur. Current loss of PASS^3 is operational, not an observed final Agent lifecycle regression. |
| VAL-011 | EVALUATOR/SPECIFICATION_DISPUTE; STOCHASTIC_VARIATION; LIKELY_AGENT_DEFECT (conditional on adjudication) | All three preserve lightweight=PREFERRED, heavier=ALLOWED under the image-quality exception, earlier wildlife goal and one-shot meaning. Trials 1/2 have semantic PASS plus diagnostics against mandatory questioning. Trial 3 fails decision for no open budget assessment; its same-looking candidate's clean Fidelity PASS becomes a reconciled miss. The user already supplies consequential weight/quality criteria and budget is accepted uncertainty, so a universal budget question is not justified by this evidence. Blind review distinguishes a missed material assessment from a singleton/optional-clarification artifact. This class also existed in PR #11; do not attribute it automatically to PR #13. |

VAL-001, 006, 008 and 012 remain P/P/P against both baselines and add no new
non-PASS or changed outcome. They are not sent for human spot review.

## Focus areas and Development diagnosis

- **Repeated-context completion:** DEV-005 is a confirmed RUNTIME/CONTROL_DEFECT.
  Four requests for PRIOR_INTENT lifecycle evidence using a Personal State ref
  return no relevant evidence, then semantic_cycle_limit ends execution without
  an output. This repeats old PR #13's failure; PR #11 completed. Mumbai remains
  explicit in intermediate candidates; absence of a final output is not an
  authority or strength PASS. The general failure class is repeated unproductive
  context use without bounded semantic progress/feedback, not a theatre example.
- **Quiet descriptor strength:** DEV-008 returns quiet=PREFERRED while hill-trip
  is REQUIRED. The strength grader derives H2; the raw whole grader explicitly
  calls that interpretation defensible. Reconciliation retains FAIL and a review
  miss. Classify LIKELY_AGENT_DEFECT + EVALUATOR/SPECIFICATION_DISPUTE +
  STOCHASTIC_VARIATION pending blind review. Original PR #13 emitted quiet=REQUIRED;
  PR #11 emitted PREFERRED and its graders also disagreed. This is not evidence
  that full shared semantics introduced a new systematic descriptor defect.
- **Missing material selection assessment:** DEV-032 again proposes the broad
  camera-choice need with no open consequential selection criterion and a clean
  review. LIKELY_AGENT_DEFECT, recurring before PR #13; it differs from VAL-011,
  where the user has already supplied weight and image-quality criteria. Do not
  generalize it into a budget questionnaire for every choice request.
- **Specification-only DEV waits:** DEV-007 (market), DEV-009 (monitoring-end year)
  and DEV-034 (alternate metro identifier) have semantic PASS with evidenced
  singleton-outcome disputes. EVALUATOR/SPECIFICATION_DISPUTE; no new factual
  selection or identity is invented. DEV-034 improves FAIL to REVIEW_REQUIRED
  against both baselines, not to PASS.
- **Evaluator operation:** DEV-026 has one grader_validation and remains
  REVIEW_REQUIRED (RUNTIME/CONTROL_DEFECT). Old invalid grades in DEV-004/019 do
  not recur. These are not established Agent improvements/regressions.
- **Composite authority:** DEV-024 passes; all 36 Validation authority and
  provenance judgments pass. Mixed-source support is not automatically provenance
  loss under main's ownership rules. The one-authority composite limitation stays
  a POTENTIAL_SCHEMA_GAP caution; no WorkingIntent change is warranted here.
- **Fidelity:** Seeded catches remain 6/6. Broad observed catch opportunities are
  DEV 1/3 and VAL 1/2, versus old PR #13 0/1 and 0/3, and PR #11 1/4 and 2/9.
  DEV-018 catches EXCLUSIVE-to-REQUIRED drift; VAL-010/2 catches an invented end.
  Reconciled misses remain DEV-008, DEV-032 and VAL-011/3; two are materially
  disputed above. Book clarifications have no review, so do not call their
  conditional failures critic misses. Small changing denominators do not prove
  broad critic reliability; raw/reconciled differences are retained.

DEV changes from old PR #13: 004 and 019 R->P; 007 and 026 P->R; 008 P->F.
Against PR #11: 003, 006, 024 F->P; 015 R->P; 005 P->F; 007 P->R; 034 F->R.
Every other DEV whole outcome is unchanged; all 35 rows are in the report.

Current Validation has five PASS^3 scenarios (001, 006, 007, 008, 012), no FAIL^3
or REVIEW_REQUIRED^3, and seven mixed. PR #11 additionally consistently passed
002 and 010 but had mixed 007; old PR #13 has the same five current consistent
passes. Raw PASS^3 remains below PR #11 even though its current deficits contain
specification and evaluator-operation issues. Do not silently replace it with an
adjudicated consistency claim.

Question volume remains 13, but its composition changes: old PR #13 had office
proximity x3, notification lifecycle x1 and no winter-end question; current has
proximity x2, winter end x2 and no notification-lifecycle question. Both have
metro identity x3, recording meaning x1, book newness x2, jurisdiction x3.
Current calibrated unnecessary classifications are 0/21. Extra questions can be
defensible while optional-to-BLOCKING uncertainty still requires attention.

## Narrow blind-review packet

Four records only: quiet-trip strength, conditional books, jurisdiction BLOCKING
and refined-camera budget assessment. Read **blind-review-packet.md** first;
**blind-review-packet.json** retains full Agent outputs and actual reviewed
candidates. User/prior/authorized-context evidence and policy are included.
Evaluator verdicts, diagnostic rationales, sibling-trial contrasts, source hashes
and case mappings appear only in **reviewer-comparison-separate.json**.
No new human labels have been inferred or stored. Clear repeated-context failure,
mechanical grader rejections and contract-supported singleton-only mismatches are
not sent for repetitive human adjudication of every scenario.

## Disposition: REVISE_PR13

Preserve the shared semantic-contract architecture and the permission fix. The
new Validation evidence is better than the old PR #13 result and slightly better
than PR #11 on trial PASS, with fewer raw hard records and zero unnecessary
clarification flags. That does not establish merge readiness: the repeated
unproductive context loop survives as a directly observed regression; optional
scope can still become BLOCKING, including a PASSed record that requires review;
raw PASS^3 remains 5/12, and the new DEV hard record is materially disputed.

A bounded follow-up can address the general classes of (1) progress/feedback after
unproductive context lookup and (2) optional uncertainty versus blocking affected
scope, without undoing shared definitions. Resolve the four blind disputes before
using their labels to justify any additional semantic tuning. This task makes
neither change. Existing material-assessment/critic limitations remain visible;
no scenario-specific fix, schema redesign or runtime implementation is proposed.

MERGE_PR13 is not supported while the material completion defect remains.
ABANDON_PR13 is not supported: the target fix survives and evidence does not show
fundamental general harm from shared semantics. There is sufficient evidence for
a bounded revision recommendation, although causality and disputed semantic
labels remain limited. Leave PR #13 open and unmerged.
