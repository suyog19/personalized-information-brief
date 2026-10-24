# Epic #117 continuation: World, Attention, personalization and feedback

24 October 2026. **In progress; no completed checkpoint claimed.**
Branch `feat/epic117-admin-capability-controls`; verified starting HEAD
`1ccfba58cf6588045ebd7686c0cfabdd3d12b41f`, based on main `158224d`.
Owner authorized local #121–#124 implementation in the conversation. The planning
issues still contain older authorization disclaimers; this explicit continuation
supersedes those disclaimers without authorizing deployment, paid calls or a PR.
Latest Epic #117 and stories #121–#124 were read through the GitHub connector;
all have owner behavior updates dated 24 October 2026 and no issue comments.

## Scope and state matrix

Extend the existing singleton, immutable audit, partial-update API, optimistic
version, Admin UI and current reader. Preserve migrations 0045–0047. No new
configuration architecture, feature approval, agent or orchestration pipeline.

| Capability | ON | OFF | Required independent controls |
|---|---|---|---|
| Existing fetch/inspect/store | Existing #118 behavior | Existing Source Rights fallback | Source safety, explicit denial, retention, no passage display grant |
| Existing composition | New eligible execution | No new composition, retain research/history | Funding, independent Fidelity, no backfill |
| Existing recurring | Ordinary valid scheduler | No new schedule/dispatch | Accepted plan, user lifecycle, idempotency, bounded recovery, funding |
| World Knowledge #121 | Supported update/retrieval/context | Ordinary research, no new world use/update | Independent review, owner/source/version/retention; historical validation stays available |
| Attention #122 | Supported legacy selection/communication | Ordinary research and standard composition | Independent Attention/Composer/Fidelity; experimental meaning v0.1 stays quarantined |
| Personalized research #123 | Eligible advisory context with user consent | Ordinary research, preserve knowledge/preferences | Shared funded model/privacy authority, generation/restore, current consent and source rights |
| Feedback adaptation #124 | Supported bounded, independently reviewed adaptation | Capture/corrections/history remain, no new adaptation | Capture-era eligibility, consent, privacy, source dependencies, actual configuration/ledger ceilings |

All four new flags default OFF. Enabling alone starts no model call, historical
rebuild, rerun, backlog processing or deletion. If disabled before context admission,
use ordinary research. If context has already been consumed, reject stale
consequential work rather than silently dropping context and reusing derived results
or operation identities. Financial receipts and historical attribution remain intact.

## Architecture challenge and readiness

Independent read-only agent review inspected actual contracts, application,
PostgreSQL, bootstrap and Runtime consumers before production changes. It confirmed:

- Current Cluster 3 owner closure supports bounded development World pathways.
- Legacy Attention remains supported, while `ResearchProgram.execution_supported`
  quarantines experimental `communication_meaning_version="v0.1"`. The unresolved
  historical finding-reference and prompt-attribution defects are not fixed or
  bypassed by a switch. No new semantic acceptance is claimed.
- Personalization's approval reference still binds exact funded model/privacy
  authority, prices and ceiling; paid discovery remains unsupported. Preserve
  financial semantics while replacing feature-only use. Gate Attention's separate
  relevance personalization, not just research context.
- Cluster 5's latest bounded development closure supersedes older merge-pending
  text. There is no additional execution quarantine to invent. Existing governed
  adaptation may be controlled by the flag, but Gate C/D limitations, unestablished
  C5-BM and undemonstrated C5-BE remain. Configuration/ledger authority stays mandatory.
- Feedback capture eligibility must be durable: current-only dispatch checks would
  process OFF-era feedback on enable. Reuse settings version/audit attribution on
  the existing origin, without rewriting historical origins. Cover interpretation,
  effect reconciliation, conversation handoff and feedback-derived learning.
- Do not globally gate historical World revalidation or feedback source loading:
  these also protect ordinary historical access. Instantiate adapters independently
  of current availability so OFF cannot accidentally disable feedback capture.

This is agent architecture review, not human functional or semantic acceptance.
Critical scenario coverage must include all Admin/user-consent combinations,
cross-owner denial, historical reads OFF, no-backfill enable, in-flight disable,
immutable receipts, funding failures, publication veto and preserved quarantine.

## Initial verification before extending controls

The original five flags, 0045–0047 and prior engineering evidence were inspected.
The unrelated integrity-file modification is preserved and excluded from staging.
All integration resources are labelled task-owned and isolated from owner DEV.

- Fresh and pre-epic migration tests: **2 PASS**. Upgrade fixtures retain actual
  synthetic source observations, SourcePermit rights metadata and programme
  fingerprint/body across 0045–0047. Five defaults OFF, version/audit protections,
  application-login privileges and reopening/reapplying migrations are checked.
- Existing Admin PostgreSQL/API suite: **3 PASS** (authorization, strict Boolean
  patch, version conflict, audit rollback/immutability, application-role privileges).
- One initial upgrade fixture failed because current bootstrap reapplies 0046 even
  against an intentionally pre-epic directory. Corrected fixture uses the original
  migration mechanism for the old schema; no production migration was changed.
- Real Dapr 1.18.4 targeted recurrence/recovery check: **1 PASS**, 32.63 seconds. Test-only
  composition reads actual Admin settings; models and licensed source data remain
  synthetic. Initial fixture mistakes (missing imported pytest fixture, invalid
  one-minute recurrence, incorrect expectation of backlog before admission) were
  retained and corrected without changing the hourly contract or production policy.
  The final test advances only the application scheduler clock, while Dapr, database
  authority, accepted plan, dispatch identities and financial records remain real.
- Actual task-owned PostgreSQL server restart: **PASS**; the complete settings and
  immutable audit snapshots were byte-equal before and after restart. Owner DEV
  was not involved. Initial results are retained in
  `evidence/epic117-remaining-20261024/initial-verification.json`.

Native tests use Python 3.11. Task PostgreSQL 16 uses loopback port 55417. Dapr
placement/scheduler/sidecar and runner use a new labelled network with an explicit
non-overlapping subnet because Docker's default address pools were exhausted.
Existing cached images are reused; a task-only runner image adds the repository's
existing pytest/jsonschema test versions. No owner container, network, volume,
database, credential or financial ledger is used or altered.

## Restrictions and outstanding work

No PR/draft, PR-preflight, push, merge/rebase, hosted Actions or paid provider/model
call. Do not inspect Holdout or fabricate semantic readiness. Preserve all earlier
commits and evidence. Initial verification is complete. Remaining work: extend the four
flags and backend use/mutation boundaries, focused cross-capability tests and real
browser behavior, independent cross-boundary review, exact results and final SHA.
