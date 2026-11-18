# PR #228: resource-event privacy classification and fixture overhead

This correction starts at reviewed rebased head
`fd804faa41e822fef92e5291cf8fd2be1a3bef06`. It changes no provider, prompt, semantic
privacy policy, financial authority, admission limit or publication rule. Merge and
deployment are expressly outside this follow-up's authorization.

## Privacy diagnosis and narrow correction

An unchanged, unpaid PostgreSQL journey reproduced `RESEARCH_EVENT_PRIVACY_DENIED`
while persisting `research.correction.admission`. Observational diagnostics passed
the original event unchanged to the original guard. The rejected leaf was
`$.data.envelope.scope_fingerprint`, type `str`; the diagnostic recorded only its
field path, type and a further fingerprint, never its value or underlying inputs.

`sequence_scope` computes this SHA-256 from owner/run/limit/version bindings. It is
not narrative or payment information. Some digest digit sequences satisfy the
conservative Luhn detector. The new admission event exposed the complete
RemainingSequence, unlike the older feasibility event's explicitly typed digest
projection. Its integrity field was therefore scanned as prose.

The same failure class applies to `plan_fingerprint`, `funding_fingerprint` and
`capacity_policy_ref`: ResearchSequence, immutable programme fingerprinting and
OutputCapacityPolicy compute these SHA-256 values. The correction adds exactly
these four field names to the existing complete-SHA-256 integrity classification.
Only a whole lowercase 64-character hexadecimal value is structural. Malformed
values, credential assignments, literal card strings/numbers, private-key headers,
URLs, unknown fields and narrative remain subject to the original strict guard.

`timeline_data` and the independent event-persistence guard remain enabled and
unchanged. Full-content checking still precedes timeline truncation. Task privacy,
consent/owner/source checks, semantic review, financial holds and publication vetoes
are unchanged. Prompt/schema/capacity versions and historical requests are unchanged;
the corrective source revision provides reproducible implementation attribution.

Deterministic regressions compute a digest from a public synthetic seed until it
has the relevant detector collision. The old classifier at `fd804fa` rejects it in
each of the four structural fields; the corrected classifier preserves it unchanged.
The tests do not pin a failed run ID, rewrite model output or accept a real secret.
Unit negative controls and real PostgreSQL event persistence verify that unsafe
content remains rejected even alongside valid metadata and when projection is
omitted by a caller. Existing privacy DENY, unknown-charge, stale-authority, replay,
resource-refusal and independent-publication tests remain required.

## Separate timeout diagnosis and fixture correction

Foundation run `44291019190`, attempts 1 and 2, cancelled PostgreSQL shard 2 at
the existing eight-minute job limit. Its plan selected 144 cases with a 459.2-second
estimate, leaving inadequate margin for setup/cleanup. Attempt 2 also showed a test
failure before cancellation; passing samples did not establish a correction. Those
run attempts and logs remain retained.

Profiling the funded-call refusal journey found 1,101 database transactions using
1,101 physical connections. About one second was migration work; connection churn
dominated the remaining elapsed time. Removing migration/authority checks would
not address the main cost and would weaken the evidence.

The affected new journey fixtures now use the existing production bounded pool,
within an explicit per-test asynchronous resource scope. Canonical setup still
executes every migration check; application transactions still perform their
ordinary SQL, ownership, source, privacy, accounting and publication checks. The
pool retains the existing session-reset and timeout behavior. An exit stack closes
each pool on its owning loop after success, assertion failure or cancellation.
Native Dapr activities on different loops retain the adapter's ordinary separate
connection behavior. Other fixtures retain their original defaults.

A paired run on the same isolated database, using the reviewed fixture versus the
pooled fixture with the same corrected classifier, retained all **1,130
transactions**, eight scripted ledger calls, four model calls and two tool calls.
Both completed WITHHELD with correction refused. Physical connections fell from
**1,130 to five**, and elapsed time from **8.548 to 2.238 seconds**. This measures
connection setup removal rather than omitted work. Host timing is not a CI SLA.

No production database/pool behavior, CI timeout, partition count, collection rule,
assertion, skip condition or scheduling estimate is changed. Tests remain serial
within each isolated PostgreSQL/Dapr stack. Exact before/after transaction,
connection and elapsed-time measurements and final CI results are recorded in the PR.

## Verification and scope

Focused unit and isolated PostgreSQL controls pass, including deterministic event
persistence, full original correction cases, independent PARTIAL publication/veto
and production pool isolation controls. Real Dapr and latest-head Foundation /
Onboarding remain required before the independent-review handoff. Exact commands,
counts, revisions and any remaining failures are recorded in the PR.

No running demo, existing credential, protected record or financial ledger is
modified. All transports are scripted and unpaid; their outcomes are control-path
evidence, not real-model semantic-quality acceptance. The separate
[credential-output exposure note](../security/local-diagnostic-exposure-2026-11-18.md)
contains no credential value.
