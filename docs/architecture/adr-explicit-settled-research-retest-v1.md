# Explicit retesting of settled research semantic failures

Accepted 13 October 2026 for draft PR #73. This decision follows the completed
six-intent Development baseline; it does not permit replaying failed paid work.

The integrated Research Agent can complete every model/source operation and then
reject a proposed publication at the deterministic provenance/qualification gate.
That terminal semantic failure is different from an unresolved provider charge.
The existing product rerun command currently accepts only completed runs.

An owner may explicitly request a new research execution linked by `rerun_of` to
a terminal `FAILED` run with `RESEARCH_OUTPUT_INVALID` after the deployed research
prompt, schema or semantic-policy version changes. Admission requires the same
owned saved item, exact canonical version and edit token, current authorization,
current retained-source rights, and the approved programme. Every predecessor
model/tool receipt must have succeeded, match an immutable budget identity, and
have its exact actual fee settled. Extra or unresolved reservations block admission.
The separately identified `PLATFORM_AUTHORIZATION_UNAVAILABLE` infrastructure
outage may also qualify after current signed workload authorization succeeds.
This exact outage code does not represent an authorization denial or permission
bypass. It uses the same settled-receipt and changed-version gates. Provider,
schema, timeout and authorization-denied failures, active runs and unchanged
semantic versions do not qualify. Known fee overruns also block retesting.

This is a new application command through the existing orchestrator and Runtime
`START`, with new immutable run, operation and reservation identities. Runtime
still owns durable execution and technical retry policy. The old failed run and
all its evidence remain unchanged. A stable identity binds parent and deployed
versions, so duplicate submissions recover the same new command. No `RESUME`,
operation reset, refund, implicit submission or failed-result reuse is introduced.
The programme ceiling and protected UAT reserve continue to apply to new calls.

Owner read projections expose `rerun_eligible`; the server recomputes every gate
on the command. They also expose per-run known programme actual fees, unresolved
charge exposure, and unsettled operation count independently of Runtime usage.
An SDK rejection may leave Runtime reserved usage at zero while a conservative
programme reservation remains unresolved; the projection must preserve that fact.

Verification uses deterministic product tests and actual PostgreSQL financial
receipts, including duplicate commands, unchanged-version/provider/unknown-charge
denial, strict receipt-to-reservation matching, and unchanged failed-run evidence.
