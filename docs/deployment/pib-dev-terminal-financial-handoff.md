# Terminal financial uncertainty and PIB DEV release replacement

**Operational continuation:** the assessment and shared financial validator are
now integrated into the [populated application upgrade procedure](pib-dev-populated-upgrade.md)
in this same PR. The investigation and amounts below remain historical evidence.
The earlier assessment-only disposition does not describe the complete new
implementation; AWS execution still awaits explicit owner approval.

## Disposition

**HOLD deployment.** This change supplies an offline preservation assessment and
regression evidence, not a populated deployment command, admission fence or
financial reconciliation API. It does not modify `cloudctl` or Runtime guards.
Further approval is required before live records, provider controls or deployment
are changed. Keep the healthy existing release serving.

The approved candidate is `f5e7f5f86d2aa0f758b6a75ccc67b9c52ba88900` and the
retained DEV release is `e13e840e7a0c95cafbaef1f6d255a74061b5eafa`. A subsequent
merge of this tooling PR does not silently approve a different application source.

## Confirmed cause and obligations

Read-only SSM inspection at 2026-11-08 10:40:59 UTC identified one MODEL operation
under a FAILED research Runtime run. It failed on the first attempt with
`provider_incomplete`. Trace metadata proves a request and HTTP 200 response;
diagnostics identify `incomplete` / `max_output_tokens`. This was not a proven
pre-dispatch refusal.

The OpenAI adapter records response metadata and diagnostics before raising on
non-completed output (`adapters/openai/model.py`). The execution wrapper consequently
has an exception rather than a returned `ModelResponse` (`model/execution.py`),
and retains phase DISPATCH with no durable financial cost, usage or response
reference. Runtime correctly classifies this as UNRESOLVED. Diagnostic usage is
explicitly not authority to release money (`core/errors.py`). No original record
has been corrected or replaced retrospectively.

| Evidence at that checkpoint | Amount / result |
| --- | --- |
| Exact Runtime reservation | USD0.255726; 111,479 tokens |
| Matching research reservation | USD0.255726; `actual_usd=NULL` |
| All research holds | USD0.902782 across four reservations, including this operation |
| Settled research ledger total | USD4.694562 |
| Separate model ledger | USD0.464156; 46 completed calls; no matching operation hash |
| Diagnostic response usage | 25,877 input / 4,096 output tokens, zero cached tokens |
| Indicative pinned-tariff calculation | USD0.092714; **not an authoritative settled bill** |

Runtime and research reservations overlap: do not add the two USD0.255726 amounts
or add that amount again to total research holds. The separate model ledger does
not settle this operation. No exact provider billing receipt was obtained, and no
provider/account reconnaissance or paid retry was made. A later reconciliation
would require authoritative evidence bound to the exact owner/run/operation and
separate authorization; aggregate completed-call counts are insufficient.

Private evidence (excluded from Git) retains the exact Runtime/research/operation/
trace identities and observation JSON. Content-free SSM command references:
`660bb861-c97e-48c2-9af9-fff266416c13` (relationships and work counts),
`1257af8e-1cc7-4d6c-a6d5-cd3fed6179c5` (diagnostic/response metadata).
No user expressions, provider originals, credentials or user identifiers are
included in this document or assessment output.

## Why preservation is technically valid

`runtime/execution.py` returns immediately for terminal runs. Dapr ignores obsolete
START/RESUME deliveries for terminal runs. PostgreSQL operation admission requires
a RUNNING parent, reuses an exact retained failed receipt without dispatch, and
rejects alternate identities when another external operation is uncertain.
`finish_operation` retains unresolved run reservations. Research exposure uses an
exact settled/receipt cost or the full held reservation. These rules stay unchanged.

The broad zero-UNRESOLVED check belongs to the historical controlled SSM handoff,
not a rule that all obligations must disappear before replacing process code.
Narrowing that SQL predicate alone would be unsafe. Terminal financial uncertainty
and active execution are different conditions; both need explicit treatment.

At the inspection checkpoint all checked active run/operation, outbox, open
interaction, enabled recurrence, pending occurrence, incomplete presentation,
active conversation, advisory-lock and prepared-transaction counts were zero.
Two providers remained enabled. These observations do **not** prove an admission
fence, absence of every background reconciler or a future quiescent window.

## Offline assessment contract

Run from repository root using Python 3.11:

```text
python infra/cloud/pib-dev/handoff_assessment.py <private-observation.json>
python infra/cloud/pib-dev/handoff_assessment.py <before.json> --compare <after.json>
```

The module is a pure offline classifier. It does not collect evidence, connect to
AWS/PostgreSQL/providers, stop services, alter files or authorize a release. Its
exit code only indicates successful assessment/comparison, never deployment
permission. `deployment_recommendation` is **always HOLD**. A compatible snapshot
means only that the supplied facts meet its bounded preservation checks.

Input shape is demonstrated by the synthetic fixture in
`tests/cloud/test_handoff_assessment.py`. Version is
`pib-dev-preservation-assessment-v0.1`. Every count must be an explicit integer zero;
omission/unknown is blocking. Include pending background work, prepared transactions,
all advisory locks, pending/expired presentation claims and enabled providers.
No observer may invent zero for a reconciler it has not inspected. Observe
learning/feedback, monitoring, retention and recurrence work as well as Runtime.

The bounded supported obligation is a FAILED MODEL operation with a FAILED parent,
an exact matching request/receipt/research identity, positive finite held cost and
tokens, and an unsettled matching research reservation. Unknown kinds/states,
unlinked obligations and missing/inconsistent receipts fail closed. Multiple
obligations must fit the parent's retained reservation. Extra parent reservation
is still held and unknown; classification never releases it.

The operator must independently verify and attest same schema, unchanged financial/
recovery behavior and retained rollback. Required SHA256 witnesses cover complete
Runtime and research history, financial ledgers, the local model ledger, protected
configuration, credentials and release manifest. Hash original bytes or canonical,
identity-sorted full rows; do not export payloads into the assessment. Hashing
metadata summaries or just current balances is insufficient. Collect DB facts in
one repeatable-read READ ONLY transaction and record timestamps outside the compared
observation. Local files and DB are not atomically snapshotted by this module.
Neither supplied hashes nor compatibility booleans are independently verified here.

`--compare` requires compatible and exactly equal observations. Any changed ledger,
identity, obligation, history, configuration or credential witness refuses the
comparison. A successful comparison is still not a fence or proof of safe restart.

## Required subsequent operational procedure

Before any separately authorized populated handoff:

1. Independently review exact previous/candidate code, migration/configuration/image
   identities and retained rollback. Current approved candidate has no migration,
   financial, recovery or worker changes versus retained source.
2. Establish an explicit, tested admission fence for all public/private and
   autonomous producers using existing architecture. Provider pause alone is not
   such a fence; a host lock and SQL snapshot cannot stop HTTP admissions. Changes
   to ingress/provider controls are not authorized by this investigation.
3. Prove no active runs, pending outbox, recurrence/learning/feedback work, claims,
   prepared transactions or worker locks; retain all terminal financial obligations.
   Capture complete protected witnesses and exact rollback assets.
4. Gracefully drain the old backend under the fence. Refuse failed/expired drain;
   never force-kill active work. Before candidate startup, repeat the frozen
   observation and compare complete witnesses with all producers stopped/fenced.
5. Start only the approved compatible application services through existing
   `cloudctl` helpers; keep PostgreSQL/Dapr volumes and financial state intact.
   Recheck history/reservations and terminal recovery, health and authorization.
   Promote the manifest only after acceptance; restore admission only under
   separately approved operational authority.

Rollback uses retained old images/configuration against the same unchanged state;
it must not restore an old ledger over later history. On drift or inability to
fence/drain, preserve service/data and HOLD. Full populated cold recovery and backup
freshness remain existing limitations. Existing trace gaps and accounting UI
presentation discrepancies are not resolved by this assessment.

## Verification and independent review

The assessment tests cover terminal retained obligations, active/unknown states,
insufficient/invalid/duplicate reservations, identity mismatches, incomplete file
receipts, every work-count gate and every protected-witness change. Existing
accounting fixtures exercise ambiguous failures and deny redispatch.

The PostgreSQL regression adds incomplete provider diagnostics, durable unknown
cost, alternate-identity denial and fresh-repository terminal worker recovery.
It verifies unchanged operation history, run usage, research exposure and one
provider invocation. This is an isolated database/fresh-worker test, not a real
process/Dapr/cloud handoff or admission-fence test.

Independent financial-integrity and runtime/deployment agents inspected actual
implementation and tests, separately from the author. They found no Critical/Major
defects within the offline assessment scope; strict count/fingerprint validation
was hardened from their Minor findings. This is agent review, not human approval.
Deployment remains HOLD pending an approved, tested operational fence and handoff.

Verified commands/results for this change (Python 3.11):

- `python -m pytest tests/cloud/test_handoff_assessment.py tests/unit/test_guarded_model_accounting.py tests/unit/test_local_acceptance_ceiling.py -q`: **148 passed**, no skips.
- Same suites plus `tests/cloud/test_cloud_operator.py` in the cached Linux TEST
  image, network disabled and source mounted read-only: **167 passed**, no skips.
- `PIB_TEST_POSTGRES_DSN=<disposable PostgreSQL 16 database> python -m pytest tests/integration/test_guarded_model_accounting.py -q --tb=short`:
  **9 passed**, no skips. Both independent reviewers also ran all nine successfully.
- Ruff check/format on the three changed Python files and strict mypy on the
  standalone helper: **PASS**. `git diff --check`: **PASS**.

Initial isolated DB execution failed all nine cases because its required TEST roles
were absent. After provisioning the existing documented TEST roles, one new test
exposed a fixture baseline error: the negative alternate-identity request reserves
research budget before Runtime denies dispatch. The frozen restart witness now
starts after that stimulus and preserves the extra obligation too. Final reruns
pass without weakening application controls or financial assertions. An initial
Linux test invocation also needed the image's Python entrypoint specified correctly.

Unrun: broad full regression, frontend/browser suites (no UI changes), actual
OS-process/Dapr restart, admission-fenced handoff, live reconciliation/deployment
and paid semantic tests. No live mutation or paid call accompanied verification.
