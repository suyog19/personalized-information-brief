# Cluster 2 retained-history read correction

Base: `sj-integrated` merge `d2045eea7965aea2c581fd098c86c8dfb3eb9928`.
Local branch: `fix/cluster2-retained-history-read`. Prepared for a focused PR;
no push, hosted CI, merge or DEV deployment of this correction is authorized.

## Problem and exact boundary change

The real-IAM automatic investigation successfully published a qualified brief.
After monitoring was paused, the same completed investigation could not be opened
in Workbench. `ResearchApplicationService.read` used `live_record`, source-rights
revalidation also used `live_record`, and several read repositories called
`locked_run`. That shared guard required an ACTIVE schedule. A valid retained
published run was consequently projected as REVOKED and selected history failed
with a conflict, although its persisted revocation was null and its brief existed.

`retained_run` now owns the existing locked owner/current canonical version/edit
token, tracking removal, run revocation and storage expiry checks. `locked_run`
calls it and adds the original execution schedule/plan fence. The internal session
port exposes `retained_record` alongside unchanged execution-only `live_record`;
it keeps source-permit expiry checks. Evidence, events, completion and composition
reads use retained authority, as do rights revalidation and historical assembly.
Reads still validate current source grants and original programme expiry.

Product reads require context-read authorization. Execute permission affects
execution availability/retry eligibility, not whether retained results can be
read. Mutations, operation reservation, Runtime admission and final publication
continue using the execution guard. A read cannot write a schedule, invoke an
orchestrator or spend a budget. Paused unpublished runs remain revoked and
unreadable. Removed, edited, expired, rights-denied or purged records do not become
available. No new IAM action/grant, migration, retention extension, agent, prompt,
publication authority or semantic-intent change is introduced.

## Focused unpaid verification

- Product/Workbench unit tests: 66 passed.
- Source/tool/brief-product unit tests: 67 passed.
- Affected PostgreSQL research storage/final-brief/history compatibility tests:
  32 passed; six new owner/tenant/revocation/removal/edit/source-expiry cases passed.
- Existing natural run-expiry test now checks retained-record denial: passed.
- Exact recurring `[edit]` PostgreSQL/Dapr fixture: passed in 30.43 seconds. Added
  checks exercise active -> paused -> selected Workbench history, HTTP 200 with
  evaluation, composition/events/observations, unchanged PAUSED state, and denied
  live admission/new budget reservation. Actual production retention cleanup,
  same-plan resume and synthetic automatic publication/edit fencing also pass.
- Ruff lint/format, mypy (185 source files) and documentation/diff checks pass.

Commands used focused pytest modules/nodes only; no FAST/FULL blanket regression
or hosted run. Initial new-test fixture assumptions were corrected: ordinary inbox
items do not expose run IDs, immutable research expiry cannot be rewritten, and
the synthetic rights adapter needed the same retained-read port as production.
Natural expiry is tested with the existing short initial-admission fixture; no
trigger or assertion was disabled. Failed local receipts remain under `.git`.

Receipts: `.git/cluster2-retained-read-postgres-dapr.log` (compatibility and initial
new tests), `.git/cluster2-retained-read-targeted-final.log` (negative/expiry cases),
and `.git/cluster2-retained-read-http-final.log` (final exact HTTP/Dapr case).
No new browser regression was run: frontend code is unchanged and the selected
Workbench HTTP route is checked against real PostgreSQL/Dapr with synthetic IAM.
This is deterministic control-path evidence, not new real-model quality evidence.

## Preservation and integration limits

Normal DEV remains on integrated `d2045ee` and schema 21. The disposable need is
paused, the second real occurrence was not run, and both original needs/config
were restored. The actual completed investigation, immutable brief, original
failures and all financial rows are preserved; normal retention remains enabled.
Read-only preservation receipt confirms 269 indexed evidence files, 121 DEV
financial rows, programme declarations, original tracking records and ledger
hashes unchanged. The published brief fingerprint is unchanged and its run is
not revoked. Receipt: `.git/cluster2-retained-read-preservation.json`.
The original raw diagnostic/brief deadline is unchanged: 15:48:13 IST on
15 October 2026. This correction cannot resurrect records after their authorized
expiry or reverse a legitimate revocation. Financial/control proofs retain their
own policies.

No additional model/search calls occurred. Prior acceptance accounting remains
20 calls, US$0.455292 conservatively accounted, plus the separate US$0.105736
unresolved reservation: US$0.561028 total exposure. Original financial uncertainty
is not settled by tests. The PR #85 hosted 180-second first-brief timeout remains
an open reliability concern. No acceptance/workbook status is promoted.

Independent cross-boundary review and authorized hosted verification/merge are
pending. A later approved deployment can verify the existing real-IAM history
without new research only while its original authorization/retention still permits
it. No additional paid investigation or wider testing programme is proposed.
