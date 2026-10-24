# Epic #117 continuation: World, Attention, personalization and feedback

24 October 2026. **Local engineering checkpoint complete; owner review pending.**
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

## Delivered local checkpoint

Branch: `feat/epic117-admin-capability-controls`.
Initial verification commit: `0da5891c1736d7f1179557a6131d3962ff809998`.
Implementation commit: `ff244e102802744b70f79c866a26797ed5be435f`.
The final report/evidence increment is HEAD on this branch; its exact SHA is supplied
in the checkpoint response. That increment also normalizes the new, unpublished
0048 migration to LF; SQL behavior is unchanged. Original migrations 0001-0047,
pre-existing commits, historical evidence and the unrelated integrity-file edit
remain intact.

| Setting | Local implementation status |
|---|---|
| `allow_fetch_all_public` | Existing current admission/source-safety checks preserved |
| `allow_inspect_all_public` | Existing inspection/rights controls preserved |
| `allow_store_all_public` | Existing durable-content/financial fences preserved |
| `enable_brief_composition` | Independent composition availability preserved |
| `enable_recurring_monitoring` | Current admission/dispatch, restart/recovery and owner-state preservation verified |
| `enable_world_knowledge` | New supported update/retrieve/context admission and consequential-write enforcement |
| `enable_attention_intelligence` | New supported legacy selection/review availability; experimental meaning v0.1 remains quarantined |
| `enable_personalized_research` | New research/relevance availability, still subject to user consent and actual funded privacy/model authority |
| `enable_feedback_adaptation` | New capture-era eligible adaptation; capture/history stay available OFF; no historical backlog on ON |

All nine use the same current authenticated ADMIN check, strict Boolean patch,
PostgreSQL singleton, optimistic version and immutable audit. They default OFF and
persist without restart. No additional Admin flag, approval reference, configuration
service, feature framework or orchestration pipeline was introduced.

Migrations 0048-0049 add the four fields/column privileges, capture-era settings
attribution on existing feedback origins, and Attention's consumed-capability
metadata. They correct World dependency admission and the personal completion
trigger additively. A financial personalization reference alone no longer forces
new unpersonalized research to fabricate a personal-context binding. Historical
launches keep their original binding/review requirements. Bootstrap reapplies 0049
after the existing 0046 privilege baseline. API routes remain unchanged.

New research pins supported component versions in immutable Start input. Shared
execution/publication validation resolves the same admitted components. The
programme and Runtime envelopes, fingerprints, schedule identities and recovery
idempotency remain stable. Existing financial personalization configuration and
FeedbackConfiguration ceilings/ledger requirements remain mandatory. Unsupported
paid personalized discovery is not enabled.

Current flags are rechecked before optional use and at consequential SQL writes,
including in-flight disablement. Known model costs and ambiguous attempts retain
content-free financial evidence; disablement cannot zero-settle an uncertain claim.
Exact committed research can recover after a crash and Admin OFF with unchanged
semantic working state, source/owner/retention checks and no new provider call.
Feedback interpretation, learning, inherited feedback dependencies, evidence
append, effect dispatch and final mutation obey current capture-era eligibility.
Historical effect receipts/reconciliation and ordinary feedback capture remain
available; active/unknown dispatches remain pending rather than losing exposure.

## Final verification results

Final focused commands below have **0 FAIL and 0 SKIP**. Deselected cases in the
single targeted follow-up are not skipped tests. The additional Attention case was
added after the main SQL collection and run separately; these commands cover 78
distinct PostgreSQL/API cases. Counts are not accumulated across repeated attempts.

| Command / affected boundary | PASS | FAIL | SKIP |
|---|---:|---:|---:|
| Focused Python unit command below | 278 | 0 | 0 |
| Main PostgreSQL/API command below | 69 | 0 | 0 |
| Additional new Attention/no-feature-reference case | 1 | 0 | 0 |
| Existing source storage/public-permission SQL suites | 8 | 0 | 0 |
| Vitest Admin/provider/feedback files | 25 | 0 | 0 |
| Actual Chrome Admin + behavior journeys | 2 | 0 | 0 |
| Real Dapr recurrence/restart/recovery | 1 | 0 | 0 |

Ruff check and format-check passed for source plus affected fixtures (292 files).
`mypy --platform linux src` passed for 274 source files. `npm run build` passed
TypeScript and Vite. The native Python runs retain one existing Dapr packaging
FutureWarning; no dependency migration was attempted.

```powershell
.venv\Scripts\python.exe -m pytest tests/unit/test_admin_capabilities.py tests/unit/test_advanced_capabilities.py tests/unit/test_capability_research_admission.py tests/unit/test_capability_composition_execution.py tests/unit/test_research_dialogue_execution.py tests/unit/test_world.py tests/unit/test_world_review_remediation.py tests/unit/test_attention.py tests/unit/test_attention_historical_meaning.py tests/unit/test_feedback_adaptation.py tests/unit/test_personalization_budget.py tests/unit/test_public_source_acquisition.py tests/unit/test_guarded_model_accounting.py -q --tb=short

# Explicit task-owned DSN, port 55417; never an owner installation.
.venv\Scripts\python.exe -m pytest tests/integration/test_advanced_capabilities.py tests/integration/test_feedback_learning.py tests/integration/test_feedback_effect_recovery.py tests/integration/test_personalized_research.py tests/integration/test_attention.py tests/integration/test_admin_capabilities_postgres.py tests/integration/test_epic117_initial_migrations.py tests/integration/test_capability_runtime_postgres.py -q --tb=short
.venv\Scripts\python.exe -m pytest tests/integration/test_advanced_capabilities.py -q -k attention_admin_on --tb=short
.venv\Scripts\python.exe -m pytest tests/integration/test_global_source_storage_postgres.py tests/integration/test_public_source_permissions_postgres.py -q --tb=short

.venv\Scripts\python.exe -m mypy --platform linux src
npm --prefix web run test -- src/CapabilityAdmin.test.tsx src/ProviderAdmin.test.tsx src/BriefFeedback.test.tsx
npm --prefix web run build
# From web, with separate disposable Admin DB and behavior-server URL:
npx playwright test admin-capabilities.spec.ts capability-behavior-local.spec.ts --config playwright.capabilities.config.ts --workers=1
```

The main SQL run includes fresh and pre-epic upgrades through 0049, new defaults
OFF, actual application-login updates of all four fields, audit immutability,
concurrency, source/funding preservation, consent loss, current-write fences and
committed-result crash recovery. The additional Attention case proves supported
selection without a feature reference, denial after OFF and historical access.
The source follow-up checks current content/charge fences and all eight public
fetch/inspect/store combinations. Test resources sharing installation settings run
serially; disposable Dapr/browser databases are separate.

The real Dapr test was run again after implementation: **1 PASS in 34.34 s**, using
the existing task runner image, read-only worktree mount and actual disposable
PostgreSQL/placement/scheduler/sidecar. It checks OFF admission/dispatch, worker
restart OFF, ON latest-only resume, no duplicate dispatch, preserved accepted plan
and owner pauses, and actual simulated financial settlement. The original initial
verification remains separately recorded above and in its original manifest.

An actual restart of the labelled task-owned PostgreSQL container preserved all
nine settings, the immutable audit, programme/funding bodies and SourcePermit
rows byte-for-byte by canonical JSON digest. See
[restart evidence](evidence/epic117-remaining-20261024/restart-result.json).

## Actual browser observations

Chrome exercised the built application against real Product API/ResearchExecution,
PostgreSQL and controlled source acquisition with synthetic authentication/models,
HTTP/DNS fixtures and direct RuntimeService test dispatch. No live identity or
provider credential was used. The dedicated Playwright configuration does not
reuse an owner's Vite server.

- Nine understandable controls in three groups; independent edits, saved/unsaved
  state, server restart persistence, version conflict, current-role denial and
  session expiry passed. [Admin screenshot](evidence/epic117-remaining-20261024/admin-nine-controls.png).
- All advanced features OFF still permits ordinary source-authorized research.
  Composition ON with Attention OFF produced a factual cited brief without copied
  source passages. Composition OFF retained research without a final brief.
- Feedback submission succeeded while adaptation OFF. World ON then produced an
  independently reviewed committed World update without a feature approval ref;
  World OFF then allowed ordinary research with no World commit. Personalization
  availability did not manufacture missing financial/context authority.
- Recurring OFF/ON preserved actual schedule/history, user pause and completion.
  Actual dispatch and final brief publication occurred only through existing checks.

The post-browser SQL audit records seven completed research/assessment executions,
one CREATED foundation fixture record, one World revision/commit, one retained
feedback record, five non-display source permits, zero adaptive/learning dispatches,
zero STARTED operation receipts and zero unsettled simulated programme operations.
See [audit](evidence/epic117-remaining-20261024/browser-audit.json) and
[behavior screenshot](evidence/epic117-remaining-20261024/world-and-feedback-browser.png).
Adaptation funding is not configured in this browser fixture; causal adaptation
OFF/ON, user consent and in-flight mutation protections are proven by the SQL and
unit fixtures, not inferred from this browser's zero dispatch count. Its knowledge
settings endpoint is not a real user-consent browser acceptance.

## Independent review and dispositions

Two independent read-only agents reviewed actual changed code and integration
boundaries. `remaining_readiness_review` covered Research Intelligence, Evidence /
Independent Evaluation, supported World/Attention readiness, personalization funding
and stable Runtime/schedule attribution. `review_capability_controls` covered
Product / Platform, API/UI/schema, feedback privacy, retention, concurrency and
financial persistence. Their final source reviews reported **0 remaining Critical
and 0 remaining Major findings**. They did not independently execute tests; this
is not human owner acceptance.

| Finding class | Disposition |
|---|---|
| Attention used OFF-era feedback; relevance personalization could lack inclusive funding | Capture-epoch filtering/rechecks and financially admitted port injection; regression SQL checks pass |
| Legacy personal completion SQL prevented ordinary research OFF | Additive trigger correction preserves historical provenance; real ordinary completion test passes |
| Capture acquired settings after owner locks | Settings SHARE fence precedes retention/tracking/generation locks; capture remains allowed OFF |
| New denial paths could lose known charges or leave adaptive result-write races | Existing guarded receipt support plus app-owned Runtime persistence hooks; known-charge/ambiguous-claim tests pass |
| Exact knowledge receipts and conversation effect history could be blocked OFF | Historical receipt recovery separated from new work; active/unknown dispatch identity and exposure retained |
| Feedback evidence could append after disable during minimization | Same-transaction capture-epoch fence before mutation locks; OFF and OFF/ON regression cases pass |
| Committed completion could fail after crash followed by disable | Exact content-free recovery and constrained checkpoint path; real Runtime/PG crash regression passes without model call |
| Controlled DENIED checkpoint omitted Runtime step metadata | Bounded existing step identity plus SQL-proven denial; receipt/learning regressions pass |

## Development attempts and evidence limits

Earlier attempts were retained and corrected, not represented as acceptance:
208 PASS / 6 FAIL for missing enabled World/version test composition; 262 PASS /
15 FAIL for an old financial fixture lacking Start metadata; 9 PASS / 1 FAIL for
an incorrect test repository method; 43 PASS / 10 FAIL in the first broader SQL
run for old fixture admission/flag assumptions and controlled-denial recovery;
21 PASS / 4 FAIL for new fixture construction mistakes and overlapping singleton
setting tests. Targeted recovery attempts exposed the missing Runtime step metadata
and inappropriate unpublished-run check; both were fixed and verified. The final
serial SQL run passed all 69 cases, and separate focused additions passed.
One browser attempt passed Admin but timed out its expanded behavior journey:
the two servers had shared a singleton DB, and extra World runs exceeded the old
180-second bound. Separate Admin/behavior databases and a bounded 240-second
expanded journey passed both cases. Disposable fixture databases preserve prior
synthetic attempts and financial records. Source assertions and security tests
were not weakened to obtain passing results.

Full repository suites, fresh-clone readiness, real Platform DEV IAM/provider
execution, paid semantic/benefit evaluations and sealed Holdout were not run.
No real-model semantic acceptance is claimed. World remains bounded by existing
readiness/source/evaluation requirements. Experimental Attention meaning v0.1
still needs historical finding-reference admission and prompt-attribution repairs
plus appropriate readiness evidence before activation. Cluster 5 Gate C/D, C5-BM
and C5-BE limitations remain; ON does not prove effective adaptation. Missing
funding, user consent, privacy/restore admission, source permissions or independent
acceptance still prevents the corresponding execution.

No owner DEV installation/database/container/credential/financial record was
modified. Only labelled task resources and synthetic ledgers were used. Task
services are stopped; databases, volumes and evidence are retained. No PR/draft,
PR-preflight, push, merge/rebase, hosted Actions, paid provider/model/search call,
reserve release, deployment or Holdout inspection occurred. The existing epic
branch is the finished local checkpoint for owner review, not merge/deploy approval.

Machine-readable counts and final source hashes:
[final verification manifest](evidence/epic117-remaining-20261024/final-verification.json).
