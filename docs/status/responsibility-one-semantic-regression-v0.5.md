# Responsibility #1 semantic regression candidate v0.5

Responsibility: Understand Information Need / Intent Formation.
Status: **REGRESSION_CANDIDATE — VALIDATION_DEFERRED — NOT_PROMOTED**.
Started from current main after PR #23 merged at
`3dcafa41202e758a50856045d6c9ca8f6ded658a`.

The [general fixes and adjudications](../implementation/responsibility-one-semantic-blockers-v0.5.md)
address unsupported monitoring boundaries, disappearing consequential uncertainty,
Fidelity visibility across revisions, source-based strength interpretation and
invalid observable citations. No normative contract, schema, Runtime or
canonicalization version changed. Historical promotion evidence remains unchanged.

Agent `semantic-v0.5`, Formation/Fidelity `v0.5`, schema `semantic-v0.1.2`, canonical
semantics / Agent contract `v0.1`, gpt-6-sol Agent and grader, `grader-v0.4` /
`grader-response-v0.2`, Runtime `pii-runtime-v0.1`, canonicalization contract `v0.1`.
Exact [hashes and execution HEADs](../../evals/intent-formation/regression-v0.5/evidence/candidate.json).

[Focused evidence and analysis](../../evals/intent-formation/regression-v0.5/README.md)
records all original failures, the subsequent frozen candidate and fixed-sample
grader comparison. Final focused controls: 46/46 satisfied; all eight Development
outputs retain core meaning, with three optional-clarification specification
disputes. No confirmed hard semantic violation in this focused scope. This is not
a new full Validation or evidence of promotion/generalization.

Grader comparison: 70/72 raw and 71/72 reconciled agreement with accepted historical
labels in six dimensions. All citations valid. One clarification-value judgment
for historical DEV 021 remains for human adjudication; four dimensions were not
fully recalibrated. `human_calibrated=false`, rather than inheriting v0.3.2 acceptance.
No retry or tuning was performed to obtain agreement.

Checks: 463 pytest passed, 45 infrastructure-dependent skipped; Ruff, formatting,
strict mypy, package build and semantic-contract integrity pass. Provider schemas
are unchanged and real structured calls exercise all three shapes. Runtime changed
neither ownership nor implementation; A1–A14 and local DEV evidence remain historical.

Paid calls: 89 Agent attempts + 92 graders. Known tokens: 1,430,056 input / 67,548
output. USD 3.535592 token estimate plus USD 0.088240 unknown-call reservation gives
**USD 3.623832 accounted**, USD 1.376168 remaining below this task's USD 5 stop.
Provider billed USD is unavailable. One initial Agent local-schema failure and
both initial fixture/specification-control failures remain visible.

Fresh 12 × 3 Validation is projected at **USD 12.135240 expected / USD 19.735200
empirical conservative**, including all Agent and ten grader dimensions. It has
not run: explicit new cost approval is required because expected spend exceeds
USD 5. The remaining grader adjudication also precedes trusting that run. A later
task must freeze its own clean candidate, promotion policy and cost ledger.

The previous promotion decision remains DO_NOT_PROMOTE. Responsibility #1 is not
formally complete. No completion record or downstream PROMOTED v1 guarantee is
created. Only a separate future task may consider Holdout after passing Validation;
this task never reaches its milestone path or alters its protection.

## Cost-disciplined closure decision

After reviewing the failed promotion run and the v0.5 regression evidence, the
current engineering round is intentionally closed without another broad paid
Validation or Holdout execution.

Operational status for Responsibility #1:

- **Implementation Complete**
- **Operationally Ready**
- **Semantic Promotion Pending**

This means architecture, Agent implementation, canonicalization, durable Runtime,
IAM integration and the local Docker workbench are complete for continued product
development. The v0.5 semantic fixes address the source-supported lifecycle and
material-uncertainty blocker classes, with focused cross-domain regression evidence.

Formal semantic promotion remains deferred until a future release-quality milestone
justifies the cost of a fresh full Validation and, only after that passes, the
pristine Holdout. This status is not a PROMOTED v1 claim and does not reinterpret
the prior failed promotion evidence.

No additional broad model evaluation is authorized in this closure round. Any
further real-model checking should be narrowly targeted and stay below USD 1 unless
the user explicitly approves a new budget.

Holdout status: SEALED_UNCONSUMED