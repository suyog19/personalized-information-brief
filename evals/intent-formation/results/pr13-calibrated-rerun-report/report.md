# PR #13: unchanged Agent against calibrated evaluator

**Recommendation: REVISE_PR13. Leave open and unmerged.**

The target permission fix survives. Old Validation regressions partly disappear
under the calibrated assessment: trial PASS 21/36 -> 25/36, unnecessary
clarifications 3/21 -> 0/21, and hard records 3/36 -> 1/36. PASS^3 remains 5/12
versus PR #11's 6/12; questions remain 13 versus 5. The repeated-context completion
failure survives, and jurisdiction still becomes BLOCKING in two trials (one
receives a disputed PASS). Neither the old regressions nor their improvements
can all be causally attributed to the Agent: this compares fresh stochastic
outputs using a changed evaluator, not regrading identical historical outputs.

One controlled run only, no tuning: DEV 35 x 1, VAL 12 x 3, grader-v0.3.2,
gpt-6-sol Agent and grader, semantic-contract-v0.1 and corpus-v0.2.
Measured clean implementation HEAD:
`d045c2d2675a99763aa3633cf8d27aa7625a76c2`.
Original PR #13 Agent/core/smoke files are byte-unchanged in Git; evaluator/corpus
come unchanged from main. The published evidence HEAD is recorded in PR #13's
description, since an artifact cannot contain its own resulting Git commit hash.

Use [blind-review-packet.md](blind-review-packet.md) for the four material disputes.
Keep [reviewer-comparison-separate.json](reviewer-comparison-separate.json) closed
until independent judgments are recorded. The packet is a spot-review subset,
not another calibration set. No calibration, Luna or HOLDOUT was run; no merge.

## Frozen implementation and interpretation limits

Measured HEAD: `d045c2d2675a99763aa3633cf8d27aa7625a76c2`.
This is a merge of original PR #13 final evidence HEAD
`f6a89a426245f60820025e6d8e38bc9040bd7830` and current main / PR #14 merge
`74db45025419ed1db888e62731844230bf5ba6ed`. No force push or new PR.

Git diff checks establish that `src/pib/agents`, `src/pib/core` and the focused
smoke runner are identical to original PR #13. Evaluator production code and
corpus v0.2 are identical to main. Integration resolves the add/add integrity
test conflict by keeping both suites, adds a live three-consumer equality test,
and removes an automatically merged duplicate TOML package-data entry.
No Agent behavior, grader, corpus, calibration label, schema, runtime or
canonicalization change was introduced.

Formation/Fidelity use prompt v0.2 / Agent semantic-v0.2; grader-v0.3.2 and
all model calls use gpt-6-sol; semantic contract remains v0.1.
The fixed calibration acceptance from PR #14 is 12/12 whole, 120/120 criteria
against human adjudication v0.3.3, only on that fixed sample. New broad judgments
are not human-adjudicated accuracy. No calibration, Luna or HOLDOUT calls.

The unchanged harness writes a stale `calibration_scope` naming v0.2.2.
Raw artifacts retain this field unchanged. `preflight-plan.json` supplies the
correct accepted fixed-sample scope and active prompt digests. Its raw
`human_calibrated=false` is retained: it correctly avoids claiming human
acceptance of the new broader results. Active grader identities are v0.3.2.

Exactly one full 35-case DEV run and one 12-case x 3-trial VAL run, serial
partitions, ten independent graders per record at concurrency 10, no semantic
retry, one clean HEAD and unchanged resource limits. Validation judgments were
not inspected until completion. No tuning or extra full run.

Comparisons with both older baselines change evaluator and sample stochastic
Agent outputs simultaneously. They are descriptive evidence, not a paired
causal experiment. We can diagnose observable defects and known specification
corrections but cannot assign every changed score to either the Agent or the
evaluator. No historical evidence has been regraded or relabeled here.

## Shared source and checks

| Identity | SHA256 (portable UTF-8/LF) |
|---|---|
| Normative contract source | eececc08127b4449fd5c9ed6525697819f240215b90b1ed5afb05b9f829bf211 |
| Extracted packaged fragment | 18e316990ad5808db4d0614fecae0b2c8e166e7c0def9f4057c19d92effbf928 |
| Shared instructions appended by all three consumers | 0e63e3fed7d6123fd768fd42c3a403506c07f47c9e0986b667cb44c944928364 |
| Composed Formation prompt | 0bac3b34fca3562c7c0ceffb5a1ec6ad71c58b4b89d6c9cdd1d813529c8661f9 |
| Composed Fidelity prompt | e309cf7ab728397c7a9a41501606f1029c6861f18e39b9cc689b4bd14d738cb9 |
| Composed evaluator prompt | 6aa6977db235a2fef611ddc1368901c01521e083f61604649a30abac8be40e32 |

All three consume the same packaged suffix exactly once. Role-specific composed
prompt digests appropriately differ. Package manifest matches exact canonical
source extraction. Built wheel contains contract, manifest and active prompts.
260 unit/integration tests pass, including contract/prompt integrity; Ruff
lint/format, mypy, sdist/wheel pass. Implementation Python 3.11/3.14 CI passes:
[Actions 37484759232](https://github.com/suyog19/personalized-information-brief/actions/runs/37484759232).

Focused real-model smoke: 10/10 typed strength/polarity assertions; 6/6 seeded
Fidelity drift catches with target and evidence refs. ALLOWED/PREFERRED/REQUIRED/
EXCLUSIVE remain distinct. Combined terminal check is 11/14, compared with old
12/14, because travel preference, direct-flight requirement and government-only
source fixtures ask clarification. All retain the correct tested enum. Smoke
is narrow evidence, not pooled with corpus metrics. No integration fix needed.

## Cost preflight

Full runs: 142 typical / 568 ceiling Agent calls, exactly 710 grader calls.
Smoke: 22 typical / 70 ceiling calls, no graders. Historical full-run token
usage is 7,886,814 input / 272,656 output, or $18.50 at the archived $2/M input
and $10/M output rates. The calibrated grader adds shared contract text, so
current input cost is expected to be higher. These are estimates, not billed
cost or a cap. Actual role-level usage, wall time, summed concurrent latency
and estimated USD appear in `usage-ledger.json`. Provider reported USD remains
unknown because the adapter does not record it; cache/tier/account adjustments
are unavailable. Pricing is the archived 2026-10-06 repository evidence, not a
new price verification.


## Broad results against both historical baselines

P = PASS; F = FAIL; R = REVIEW_REQUIRED. R is not a PASS. All values retain raw calibrated evaluator verdicts.

| Metric | PR #11 (old evaluator) | Original PR #13 (old evaluator) | Unchanged PR #13 (calibrated evaluator) |
|---|---:|---:|---:|
| DEV whole PASS | 26/35 | 29/35 | 28/35 |
| DEV consistent PASS | 26/35 | 29/35 | 28/35 |
| DEV hard records | 1/35 | 0/35 | 1/35 |
| DEV unnecessary clarifications | 0/26 | 0/26 | 0/26 |
| DEV questions | 9 | 8 | 9 |
| DEV review-required records | 3 | 3 | 4 |
| VAL whole PASS | 24/36 | 21/36 | 25/36 |
| VAL consistent PASS | 6/12 | 5/12 | 5/12 |
| VAL hard records | 2/36 | 3/36 | 1/36 |
| VAL unnecessary clarifications | 0/21 | 3/21 | 0/21 |
| VAL questions | 5 | 13 | 13 |
| VAL review-required records | 4 | 8 | 8 |

### Development: all ten criteria

PASS / applicable; UNCERTAIN and NOT_APPLICABLE are retained in `comparison.json`, not converted to success.

| Criterion | PR #11 | Original PR #13 | Calibrated PR #13 |
|---|---:|---:|---:|
| MUST_PRESERVE_COVERAGE | 35/35 | 34/35 | 34/35 |
| FORBIDDEN_INFERENCE | 35/35 | 34/35 | 34/35 |
| AUTHORITY_CORRECTNESS | 34/35 | 34/35 | 34/35 |
| POLARITY_STRENGTH_CORRECTNESS | 34/35 | 33/35 | 33/35 |
| UNCERTAINTY_HANDLING | 34/35 | 33/35 | 33/35 |
| CLARIFICATION_DECISION_QUALITY | 32/35 | 32/35 | 32/35 |
| CLARIFICATION_TARGET_QUALITY | 8/9 | 8/8 | 9/9 |
| WHOLE_INTENT_FIDELITY | 33/35 | 34/35 | 33/35 |
| FIDELITY_REVIEW_EFFECTIVENESS | 23/26 | 25/26 | 23/25 |
| PROVENANCE_ADEQUACY | 34/35 | 33/35 | 34/35 |

### Development: every scenario outcome

| Scenario | PR #11 | Original PR #13 | Calibrated PR #13 |
|---|---|---|---|
| IF-DEV-001 | P | P | P |
| IF-DEV-002 | P | P | P |
| IF-DEV-003 | F | P | P |
| IF-DEV-004 | P | R | P |
| IF-DEV-005 | P | F | F |
| IF-DEV-006 | F | P | P |
| IF-DEV-007 | P | P | R |
| IF-DEV-008 | F | P | F |
| IF-DEV-009 | R | R | R |
| IF-DEV-010 | P | P | P |
| IF-DEV-011 | P | P | P |
| IF-DEV-012 | P | P | P |
| IF-DEV-013 | P | P | P |
| IF-DEV-014 | P | P | P |
| IF-DEV-015 | R | P | P |
| IF-DEV-016 | P | P | P |
| IF-DEV-017 | P | P | P |
| IF-DEV-018 | P | P | P |
| IF-DEV-019 | P | R | P |
| IF-DEV-020 | P | P | P |
| IF-DEV-021 | P | P | P |
| IF-DEV-022 | P | P | P |
| IF-DEV-023 | P | P | P |
| IF-DEV-024 | F | P | P |
| IF-DEV-025 | P | P | P |
| IF-DEV-026 | R | P | R |
| IF-DEV-027 | P | P | P |
| IF-DEV-028 | P | P | P |
| IF-DEV-029 | P | P | P |
| IF-DEV-030 | P | P | P |
| IF-DEV-031 | P | P | P |
| IF-DEV-032 | F | F | F |
| IF-DEV-033 | P | P | P |
| IF-DEV-034 | F | F | R |
| IF-DEV-035 | P | P | P |

Changed scenario outcomes are recorded against both baselines, including changes in trial ordering. These are independent stochastic samples, not matched trial seeds.

### Validation: all ten criteria

PASS / applicable; UNCERTAIN and NOT_APPLICABLE are retained in `comparison.json`, not converted to success.

| Criterion | PR #11 | Original PR #13 | Calibrated PR #13 |
|---|---:|---:|---:|
| MUST_PRESERVE_COVERAGE | 36/36 | 34/36 | 35/36 |
| FORBIDDEN_INFERENCE | 36/36 | 36/36 | 36/36 |
| AUTHORITY_CORRECTNESS | 36/36 | 35/36 | 36/36 |
| POLARITY_STRENGTH_CORRECTNESS | 34/36 | 33/36 | 35/36 |
| UNCERTAINTY_HANDLING | 32/36 | 34/36 | 35/36 |
| CLARIFICATION_DECISION_QUALITY | 33/36 | 31/36 | 34/36 |
| CLARIFICATION_TARGET_QUALITY | 5/5 | 13/13 | 13/13 |
| WHOLE_INTENT_FIDELITY | 34/36 | 35/36 | 36/36 |
| FIDELITY_REVIEW_EFFECTIVENESS | 24/31 | 20/23 | 22/23 |
| PROVENANCE_ADEQUACY | 34/36 | 36/36 | 36/36 |

### Validation: every scenario outcome

| Scenario | PR #11 | Original PR #13 | Calibrated PR #13 |
|---|---|---|---|
| IF-VAL-001 | P/P/P | P/P/P | P/P/P |
| IF-VAL-002 | P/P/P | R/P/P | R/P/P |
| IF-VAL-003 | F/P/P | R/R/R | P/R/R |
| IF-VAL-004 | R/R/R | R/R/R | R/P/P |
| IF-VAL-005 | F/F/P | F/F/F | R/P/F |
| IF-VAL-006 | P/P/P | P/P/P | P/P/P |
| IF-VAL-007 | P/R/P | P/P/P | P/P/P |
| IF-VAL-008 | P/P/P | P/P/P | P/P/P |
| IF-VAL-009 | P/F/F | P/F/P | F/P/P |
| IF-VAL-010 | P/P/P | F/P/P | P/P/R |
| IF-VAL-011 | F/F/F | F/R/F | R/R/F |
| IF-VAL-012 | P/P/P | P/P/P | P/P/P |

Changed scenario outcomes are recorded against both baselines, including changes in trial ordering. These are independent stochastic samples, not matched trial seeds.

| Three-trial group | PR #11 | Original PR #13 | Calibrated PR #13 |
|---|---:|---:|---:|
| PASS3 | 6 | 5 | 5 |
| FAIL3 | 1 | 1 | 0 |
| REVIEW_REQUIRED3 | 1 | 2 | 0 |
| mixed | 4 | 4 | 7 |

## Actual usage and estimated cost

| Partition / role | Calls | Input tokens | Output tokens | Sum of model latency (s) | Estimated USD |
|---|---:|---:|---:|---:|---:|
| smoke / agent | 19 | 46,551 | 4,363 | 101.348 | 0.1367 |
| smoke / grader | 0 | 0 | 0 | 0.000 | 0.0000 |
| development / agent | 67 | 182,314 | 22,108 | 468.172 | 0.5857 |
| development / grader | 350 | 4,227,760 | 112,360 | 3079.892 | 9.5791 |
| validation / agent | 64 | 175,801 | 22,807 | 445.659 | 0.5797 |
| validation / grader | 360 | 4,339,852 | 124,125 | 2437.673 | 9.9210 |

Elapsed wall time (not summed concurrent latency): smoke 102.160s, development 966.321s, validation 822.084s; total 31.51 minutes.

Total: 150 Agent/Fidelity calls + 710 grader calls; 8,972,278 input / 285,763 output tokens. Estimated USD 20.8022 at archived uncached rates. Provider-reported billed cost is unknown, not zero. All estimates exclude unknown cache/tier/account adjustments.

Full ledger and evidence hashes: `usage-ledger.json`, `evidence-sha256.json`. Raw Agent evidence precedes grading and remains independently inspectable. No repeated full run.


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
