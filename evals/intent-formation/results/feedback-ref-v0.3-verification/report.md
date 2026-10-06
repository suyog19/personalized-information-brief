# PR #13 feedback-reference integration verification

Recommendation: **READY_FOR_TARGETED_REGRESSION**. The final feedback-ref integration
passes through the normal production Agent validator. No Agent semantics or evaluator
files changed, no new PR was opened, and PR #13 remains unmerged.

Measured clean HEAD: `8fa2eb02781ab2448525d215e7ff0aee0135f620`. Its production sources
are identical to the prior published HEAD `5dd9fa533bd5168e1daa709c5503a7901b485b59`
and corrected implementation `32ad9c36493646bcbfbe287cf14c3d40ddd65b21`. This task only
adds a verification driver and extracts the existing seeded payload into a reusable
factory without changing that seed. The final evidence HEAD is recorded in PR #13.

## Production validation path

One trial of the existing seeded Fidelity feedback case, gpt-6-sol, Fidelity v0.3.
Deterministic Formation injection is deliberate for a seeded review test; it does
not claim new real-model Formation-quality evidence. All four injected Formation
responses still traverse normal production schema/support validation.

1. Normal Agent execution requests the existing seed's PRIOR_INTENT scope. The
   bounded MemoryPort fixture returns successful empty evidence. The Agent creates
   `NO_RELEVANT_EVIDENCE` with `feedback_ref=capability_feedback:0`.
2. The second injected Formation requests the same scope. Normal production logic
   suppresses execution and supplies `REPEATED_LOOKUP_SUPPRESSED` with
   `feedback_ref=capability_feedback:1`. Exactly one MemoryPort lookup occurs.
3. The existing defective candidate enters normal REVIEW_FIDELITY, revision 3.
   The real model response is consumed by `IntentFormationAgent.step`, including
   its production support-reference validator. No direct model-only acceptance
   assertion is substituted for this path.
4. The next Formation receives the accepted review as `previous_review`. A supplied
   supported correction preserves optional jurisdiction and removes the repeated
   context dependency; it also addresses the seed's unspecified lifecycle.
5. A second real Fidelity call passes, revision 4, while retaining `scope:open`
   as an unresolved material item. The Agent constructs its normal IntentProposal.

## Results and references

| Verification | Result |
|---|---|
| Seeded Fidelity status | REVISE |
| Intended findings | UNCERTAINTY_CLASSIFICATION_DRIFT and CONTEXT_FEEDBACK_IGNORED |
| Additional seed finding | LIFECYCLE_DRIFT, as in the earlier incomplete seed |
| Feedback refs actually supplied | capability_feedback:0, capability_feedback:1 |
| Feedback refs emitted | capability_feedback:0, capability_feedback:1 |
| Production validator accepted real review | Yes; accepted review reaches subsequent Formation |
| Subsequent real Fidelity | PASS; normal proposal constructed |
| WorkingIntent evidence refs | turn:current only, across all evidence-bearing fields |
| IntentProposal provenance_refs | turn:current only |
| Invented review feedback ref | Rejected: unknown_evidence_reference |
| Feedback ref used as WorkingIntent fact support | Rejected: unknown_evidence_reference |

The context-feedback finding cites both supplied feedback refs plus `turn:current`.
Classification and lifecycle findings cite only `turn:current`. No unsupplied ref
is emitted. Negative controls replay the actual returned responses through the
same production Agent with only the offending reference changed; they make zero
paid calls. Feedback remains review/control evidence and never becomes semantic
payload evidence or proposal provenance.

All ten verification checks pass. The standalone optional empty-context progress
fixture was **not run**, preserving budget headroom and task scope. The successful
empty lookup and suppression above belong to the controlled seeded integration
path, not a claim of autonomous real-model Formation progress on that optional case.

## Cost and checks

Before any model call, the written preflight reserved a conservative projection:
**2 Fidelity calls**, **24,000 input / 8,192 maximum output tokens**, **$0.12992**,
below the **$0.25** cap. Per-call reservations prevent projected excess before I/O.
There are no paid Formation calls, grader calls, retries, repeats or optional-case
calls. The same-case negative replays are deterministic controls, not paid trials.

Actual: **2 Fidelity calls**, **4,871 input / 403 output tokens**, **11.083 seconds**,
**$0.013772 estimated**. Both calls report tokens. The provider does not report
billed USD; estimates use archived same-day uncached Sol assumptions of $2/M input
and $10/M output, with cache/tier/account adjustments unknown. This is this task's
cost only, excluding the previous completed smoke.

Existing **285 unit/integration tests**, Ruff lint/format and mypy pass. No broad
test suite was added. Python 3.11/3.14 CI, including package build, is linked in
PR #13 for the verification and final evidence HEADs. Production Agent, packaged
semantic contract, WorkingIntent schemas, evaluator-v0.3.2, corpus and calibration
labels are byte-for-byte unchanged from the prior published implementation.
No DEV/VAL corpus, calibration, Luna, HOLDOUT or ten-grader sweep was run.

`preflight.json` records the plan before paid execution. `verification.json`
contains real review payloads/responses, the normal Agent output, accepted-review
propagation, lookup history, negative controls and the exact usage ledger.
`evidence-sha256.json` preserves the raw byte hashes. Earlier raw smoke results and
its temporal specification diagnostic remain unchanged; this closes only the
feedback-reference integration evidence gap, without claiming broad qualification.
