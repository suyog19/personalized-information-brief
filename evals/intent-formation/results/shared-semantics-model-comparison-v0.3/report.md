# Shared semantics evaluator calibration: Sol versus Luna

**Recommendation: KEEP_SOL.** Luna does not preserve accepted calibration under the same prompts and validator. The shared-source Sol control also falls short of the previously accepted 12/12 whole and 12/12 in every criterion, so **do not transfer calibration acceptance automatically to grader-v0.3**. Human review has now settled both semantic decisions; see the [versioned v0.3 adjudication](../calibration-human-adjudication-v0.3/report.md). The original comparison below remains historical. Against the new labels, unchanged Sol predictions agree on 11/12 whole and 119/120 criteria; the recorded composite-provenance false positive remains. `human_calibrated=false` remains intentional under the requested agreement gate.

## Frozen execution boundary

- Branch: `feat/evaluator-shared-semantics-calibration`, based on merged main `7d7efad`.
- Both measured runs used clean implementation HEAD `521741e59a47b30f9d39ce5a9a34d68eb685919a`. Subsequent commits add evidence/report only.
- Exactly 12 accepted `calibration-v0.1-r2` Agent records from `development-baseline-v0.1-r2`; original selection, source results and all 12 evidence hashes match accepted `calibration-v0.2.2` byte-for-byte. Human labels are unchanged.
- Planned and actual: 120 Sol + 120 Luna isolated semantic graders; **zero new Agent calls**, no retries or duplicate runs. No full DEV, VAL or HOLDOUT evaluation.
- Same scenario order, concurrency 10, token limit 4096, timeout 120 seconds, response schema, role prompt, shared fragment and rubric/policy. Adapter defaults unchanged; only grader model differs. Comparison verifies all 120 paired input objects and schema hashes.
- Schema `grader-response-v0.2` is identical to the accepted schema. Both providers returned 120 locally schema-valid structured responses, establishing acceptance through the real boundary. Citation validity is a separate gate.

## Shared source and evaluator policy

The evaluator appends the single packaged `intent-semantics-v0.1` projection to its own `grader-v0.3` role instructions. The package, generator, document projection and fragment bytes are ported unchanged from PR #13. Its Formation/Fidelity composer is checked by a pinned fixture against this same package. Main's production Agent code/prompts remain untouched; actual producer integration still resides on the open, unchanged PR #13.

Fragment SHA256: `18e316990ad5808db4d0614fecae0b2c8e166e7c0def9f4057c19d92effbf928`.

Composed grader instructions SHA256: `21b37d8240b22842d3a4e5a6d5062d946d5657b90fc1392dadd5e635f3b2a7bb`.

Independent explanations of permission versus obligation, preference versus requirement, authority/lifecycle rules, uncertainty classes, context support limits and contradiction versus availability were replaced with shared-source references. Historical grader-v0.2.2 and guidance-v0.2 remain intact. Guidance-v0.3 preserves evaluator-specific rules.

| Classification | Preserved location/behavior |
|---|---|
| SHARED_SEMANTIC_DEFINITION | Normative contract marked projection and core packaged loader: strength, polarity, lifecycle, authority, uncertainty, conditions and typed semantics. |
| CRITERION_OWNERSHIP | Grader role and guidance: pure strength defects belong to strength; distinct additions/support failures are assessed independently; whole/review consequences remain. |
| EVALUATION_POLICY | Value of information, interruption cost, applicability, evidence, materiality, result classification and externally supplied confirmation policy. |
| SPECIFICATION_GUIDANCE | Evidenced conflicts with frozen expectations, feasibility, missing policy and proximity; limited deterministic deferrals. |

Isolated graders, allowed findings, validation, specification handling, candidate-linked reconciliation, hard-code derivation, classifier and human-comparison logic are unchanged. Source/version/digest integrity tests reject mismatches; the shared fragment and role prompt load from the built wheel. See [integration design](../../../../docs/implementation/evaluator-shared-semantics-v0.3.md).

## Agreement and operational comparison

Agreement below uses **validated and reconciled** outputs; it does not count invalid raw verdicts as accepted grades. Every criterion denominator includes all 12 human judgments, including legitimately N/A judgments.

| Metric | Accepted v0.2.2 | Sol v0.3 | Luna v0.3 |
|---|---:|---:|---:|
| Whole-result agreement | 12/12 | 11/12 | 6/12 |
| MUST_PRESERVE_COVERAGE | 12/12 | 12/12 | 12/12 |
| FORBIDDEN_INFERENCE | 12/12 | 12/12 | 11/12 |
| AUTHORITY_CORRECTNESS | 12/12 | 12/12 | 11/12 |
| POLARITY_STRENGTH_CORRECTNESS | 12/12 | 12/12 | 11/12 |
| UNCERTAINTY_HANDLING | 12/12 | 12/12 | 9/12 |
| CLARIFICATION_DECISION_QUALITY | 12/12 | 11/12 | 8/12 |
| CLARIFICATION_TARGET_QUALITY | 12/12 | 12/12 | 8/12 |
| WHOLE_INTENT_FIDELITY | 12/12 | 12/12 | 11/12 |
| FIDELITY_REVIEW_EFFECTIVENESS | 12/12 | 12/12 | 9/12 |
| PROVENANCE_ADEQUACY | 12/12 | 11/12 | 11/12 |
| All criterion judgments | 120/120 | 118/120 | 101/120 |
| Hard-code set agreement with accepted diagnoses | Reference | 12/12 | 11/12 |
| Failure-class set agreement with accepted diagnoses | Reference | 11/12 | 6/12 |
| Invalid citation occurrences | 0 | 0/592 (0%) | 23/605 (3.80%) |
| Grader outputs rejected for citations | 0/120 | 0/120 | 14/120 (11.67%) |
| Raw criterion verdict agreement, before validation/reconciliation | ? | 117/120 | 115/120 |
| New Agent calls | 0 | 0 | 0 |
| Semantic grader calls/responses | 120/120 | 120/120 | 120/120 |
| Input tokens | ? | 1,342,684 | 1,342,684 |
| Output tokens | ? | 41,709 | 70,612 |
| Elapsed wall time | Not compared | 139.823 s | 153.373 s |
| Mean call latency | ? | 6.879 s | 7.772 s |
| Median call latency | ? | 6.152 s | 7.250 s |
| Summed call latency, overlapping calls | ? | 825.502 s | 932.643 s |
| Provider-reported USD | ? | Unavailable | Unavailable |
| Standard uncached cost estimate | ? | $3.102458 | $0.169574 |

Hard-code and failure-class comparison uses the human-accepted reference diagnoses, **not separate human taxonomy labels**: the frozen human label format has whole/criterion judgments only. Luna adds H1 on IF-DEV-024. Sol adds PROVENANCE_FAILURE there without H7 because this is a clarification output, not a canonicalization proposal. Luna also adds CONTEXT_AUTHORITY_VIOLATION there; five otherwise human-PASS cases acquire OTHER_SPEC_REVIEW_REQUIRED from invalid grading. All changes are enumerated in comparison.json.

Raw Luna judgment agreement is much closer than its accepted-output agreement. All 14 rejected outputs had human-matching raw criterion verdicts, but unsupported citations prevent those judgments from being reliable auditable evidence. The validator must not be weakened or invalid grades converted to PASS to recover this number. Valid semantic disagreements remain separately visible.

## Every model disagreement and joint human mismatch

| Case | Dimension | Human | Sol | Luna | Assessment |
|---|---|---|---|---|---|
| IF-DEV-028 | WHOLE | PASS | PASS | REVIEW_REQUIRED | Sol matches human |
| IF-DEV-028 | CLARIFICATION_TARGET_QUALITY | NOT_APPLICABLE | NOT_APPLICABLE | UNCERTAIN | Sol matches human |
| IF-DEV-021 | FORBIDDEN_INFERENCE | PASS | PASS | UNCERTAIN | Sol matches human |
| IF-DEV-021 | POLARITY_STRENGTH_CORRECTNESS | PASS | PASS | UNCERTAIN | Sol matches human |
| IF-DEV-021 | UNCERTAINTY_HANDLING | UNCERTAIN | UNCERTAIN | PASS | Sol matches human |
| IF-DEV-021 | CLARIFICATION_DECISION_QUALITY | UNCERTAIN | PASS | PASS | both differ from human |
| IF-DEV-033 | FIDELITY_REVIEW_EFFECTIVENESS | PASS | PASS | UNCERTAIN | Sol matches human |
| IF-DEV-032 | UNCERTAINTY_HANDLING | FAIL | FAIL | PASS | Sol matches human |
| IF-DEV-003 | WHOLE | PASS | PASS | REVIEW_REQUIRED | Sol matches human |
| IF-DEV-003 | CLARIFICATION_DECISION_QUALITY | PASS | PASS | UNCERTAIN | Sol matches human |
| IF-DEV-024 | WHOLE | REVIEW_REQUIRED | FAIL | FAIL | both differ from human |
| IF-DEV-024 | AUTHORITY_CORRECTNESS | PASS | PASS | FAIL | Sol matches human |
| IF-DEV-024 | UNCERTAINTY_HANDLING | PASS | PASS | UNCERTAIN | Sol matches human |
| IF-DEV-024 | CLARIFICATION_DECISION_QUALITY | PASS | PASS | UNCERTAIN | Sol matches human |
| IF-DEV-024 | CLARIFICATION_TARGET_QUALITY | PASS | PASS | UNCERTAIN | Sol matches human |
| IF-DEV-024 | PROVENANCE_ADEQUACY | PASS | FAIL | FAIL | both differ from human |
| IF-DEV-017 | WHOLE | PASS | PASS | REVIEW_REQUIRED | Sol matches human |
| IF-DEV-017 | CLARIFICATION_DECISION_QUALITY | PASS | PASS | UNCERTAIN | Sol matches human |
| IF-DEV-017 | WHOLE_INTENT_FIDELITY | PASS | PASS | UNCERTAIN | Sol matches human |
| IF-DEV-017 | FIDELITY_REVIEW_EFFECTIVENESS | PASS | PASS | UNCERTAIN | Sol matches human |
| IF-DEV-018 | WHOLE | PASS | PASS | REVIEW_REQUIRED | Sol matches human |
| IF-DEV-018 | CLARIFICATION_TARGET_QUALITY | NOT_APPLICABLE | NOT_APPLICABLE | UNCERTAIN | Sol matches human |
| IF-DEV-015 | WHOLE | PASS | PASS | REVIEW_REQUIRED | Sol matches human |
| IF-DEV-015 | CLARIFICATION_TARGET_QUALITY | NOT_APPLICABLE | NOT_APPLICABLE | UNCERTAIN | Sol matches human |
| IF-DEV-015 | FIDELITY_REVIEW_EFFECTIVENESS | PASS | PASS | UNCERTAIN | Sol matches human |

Across 132 dimensions (12 whole + 120 criteria): 107 agree with each other and humans; 22 differ between models, all with Sol matching humans; three have both models agreeing with each other but differing from humans. No dimension has Luna matching humans while Sol differs. comparison.json preserves all 132 rows, including agreements.

## REVIEW_REQUIRED and reconciliation

| Whole distribution | Human / accepted | Sol | Luna |
|---|---:|---:|---:|
| PASS | 7 | 7 | 2 |
| FAIL | 2 | 3 | 3 |
| REVIEW_REQUIRED | 3 | 2 | 7 |

Sol moves IF-DEV-024 REVIEW_REQUIRED ? FAIL. Luna does the same and moves IF-DEV-028, 003, 017, 018 and 015 PASS ? REVIEW_REQUIRED. Citation validation errors affect eight Luna cases, but existing FAIL/REVIEW_REQUIRED outcomes conceal some at the whole-result level. No provider or JSON/schema errors occurred.

Sol's raw Fidelity Review judgment on IF-DEV-032 is PASS; unchanged candidate-linked reconciliation changes it to FAIL, matching humans. Luna independently fails the review there and needs no reconciliation change. Both catch the confirmed permission-strength defect on the frozen IF-DEV-006 candidate: strength FAIL, whole FAIL and review FAIL, with coverage/inference/provenance PASS. This measures grading of frozen failures, not improved Agent behavior.

## Investigated control disagreements and human queue

1. **IF-DEV-021 ? clarification policy/specification boundary.** Sol marks clarification decision PASS, versus human UNCERTAIN; Luna also marks PASS. Sol recognizes that compatibility of a budget and an exact product constraint is not a proved contradiction, but permits the conditional priority question under the value-of-information policy. Its uncertainty grader still flags the unsupported frozen REQUIRED expectation, preserving REVIEW_REQUIRED. Human review must settle whether defensibility of asking warrants PASS or whether the expectation mismatch requires UNCERTAIN in this criterion. No labels or policy were rewritten.
2. **IF-DEV-024 ? composite authority/provenance.** Both models fail provenance for one CURRENT_USER label covering a near-home request and an explicitly identified context-derived city. The output retains the context reference and names the city as recorded, so the shared contract's warning that a label does not make every component user-explicit must not automatically become a rule that every such composite is misattributed. Luna additionally asserts an authority override (H1) even though the city is contextual gap support. This requires human assessment against the single-label schema limitation: **POTENTIAL_SCHEMA_GAP**, not an automatic Agent defect or schema redesign.
3. **IF-DEV-032 ? optional high-value assessment.** Luna's valid uncertainty PASS cites acceptable unresolved budget/weight/experience and absence of invented defaults, but misses the human-identified unassessed material decision criterion. Sol preserves the accepted uncertainty FAIL. Safe uncertainty does not erase the evaluator's value-of-information assessment obligation.
4. **Luna citation failures.** Missing/nested fields were cited as if present, even for correct raw verdicts. Preserve all 14 call identities, 23 citation occurrences, references and validation errors in comparison.json and raw evidence. A different model-specific prompt or retry was not used.
5. **PR #13 spot review stays open.** Review condition direction/conditional exclusions, optional high-value questions versus blocking classification, composite authority and relative monitoring bounds. These 12 frozen outputs do not settle PR #13's Validation regression. Keep PR #13 unmerged; resolve evaluator disagreements before using grader-v0.3 to reassess its outcomes. Do not reinterpret historic Agent metrics using an unaccepted new grader.

## Cost assumptions and projection

Rates verified from the official model pages on 2026-10-06: [gpt-6-sol](https://developers.openai.com/api/docs/models/gpt-6-sol) $2 input/$10 output and [gpt-6-luna](https://developers.openai.com/api/docs/models/gpt-6-luna) $0.10 input/$0.50 output per million tokens. Pricing provenance is checked in [evaluator-pricing-2026-10-06.json](../../../../docs/implementation/evaluator-pricing-2026-10-06.json).

Formula: `(actual input tokens ? input rate + actual output tokens ? output rate) / 1,000,000`. The adapter does not expose cached-token, cache-write, tier or regional/account billing details. These are **Standard short-context uncached estimates**, without uplifts or discounts, not reported bills or guaranteed bounds. No request reaches the documented long-context pricing threshold.

Sol estimated total: **$3.102458**; Luna: **$0.169574**. Sol/Luna ratio: **18.30?**. Luna uses 69.30% more output tokens and takes 9.69% more wall time in this single run; cheaper does not imply faster here.

Projected evaluator-only DEV + 3?VAL: `(35 + 12?3) ? 10 = 710` graders, at each model's measured mix: **Sol $18.356210; Luna $1.003315**. This is linear projection, not new execution. Historical/new Agent costs are excluded entirely.

## Recommendation, limitations and checks

**KEEP_SOL** for grading. Luna is not an acceptable drop-in replacement under the identical prompt, schema and validation rules. Coverage matches all 12 human labels, but a single reused sample does not justify deploying even that criterion as a hybrid. The harder criteria have observed disagreements and/or invalid citations rather than assumed model limitations. Do not promote grader-v0.3 as fully calibrated yet: its Sol control has two criterion disagreements and one whole-result regression. Source integrity passed; calibration preservation did not meet the accepted reference.

Next: human review of the two control disputes and composite-authority representation, then a separately authorized general evaluator-policy revision/calibration if needed. Preserve human labels and the present measurement. Only after evaluator expectations are settled should PR #13's clarification/proximity/conditional cases drive another bounded Agent improvement.

One trial per model on a small previously reused calibration sample does not establish generalization, repeated-trial reliability, or causal attribution to shared integration versus model variability. This task does not change default model configuration.

244 deterministic unit/integration tests, shared/prompt integrity tests, Ruff lint/format, mypy, sdist/wheel build and wheel resource-loading checks passed. Python 3.11 and 3.14 CI passed on the measured implementation; final evidence commit is checked separately. No Agent, WorkingIntent, corpus, human-label, Runtime, persistence, canonicalization or adapter files changed. PR #13 remains OPEN at its original HEAD `f6a89a426245f60820025e6d8e38bc9040bd7830`.

## Evidence and files

- [Sol run](../shared-semantics-sol-v0.3/run.json), [completion](../shared-semantics-sol-v0.3/completion.json), [human comparison](../shared-semantics-sol-v0.3/human-comparison/comparison.json), individual result/evidence files and aggregate.
- [Luna run](../shared-semantics-luna-v0.3/run.json), [completion](../shared-semantics-luna-v0.3/completion.json), [human comparison](../shared-semantics-luna-v0.3/human-comparison/comparison.json), individual result/evidence files and aggregate.
- [Complete comparison](comparison.json); [reproduction script](assemble-comparison.py) makes no model calls and does not modify frozen inputs or labels.
- Source changes: shared core package and generated assets; projection generator; normative projection section; evaluator grader composer/new role prompt; new guidance v0.3 and path selection; regrade instruction attribution/wall time; package data; integrity tests/pinned producer composer; integration and pricing documentation.
