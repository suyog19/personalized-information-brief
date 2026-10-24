# Epic #117 local implementation checkpoint — 24 October 2026

Status: **incomplete; not ready for a consolidated PR or deployment**.
Branch: `feat/epic117-admin-capability-controls`, based on authoritative main
`158224d`. Isolated worktree: `C:/Users/ADMIN/repositories/pib-epic117`.
The original checkout, its unrelated integrity-file change and owner DEV resources
were not altered. This checkpoint does not redefine the full three-story objective.

## Implemented scope and remaining decision

| Requirement | Current evidence/status |
|---|---|
| One settings facility, all five default OFF | `CapabilitySettings`, migration 0045; strict Boolean/independence tests |
| PostgreSQL persistence, restart, version conflict, atomic immutable audit | PostgreSQL tests, actual API tests, restricted application-login test, browser restart |
| Existing Admin UI/API, current ADMIN only | Authenticated GET/PATCH `/api/v1/admin/capabilities`; five visible controls and descriptions; session/conflict tests |
| #118 fetch/inspect/store operation enforcement | **Partial operation admission only.** Current settings admit each operation independently without a positive source grant; all eight combinations have unit/API/DB coverage. Full inspection still requires the existing retention/display grant. Unlisted evidence acquisition, durable storage and publication acceptance remain incomplete. |
| #119 new-execution composition availability | Current settings replace approval-reference feature gating; new starts pin settings; scripted ResearchExecution/Composer/Fidelity tests and PostgreSQL final-persistence tests |
| #120 recurring availability | Application and DB activation/dispatch fences, current reader, owner-state preservation, latest-only recovery tests |
| Financial, owner, consent, publication authority | Existing gates retained; no spending granted by a toggle; selected regression suites passed |
| Historical data/attribution | No programme/evidence/brief rewrite; valid historical plan version fingerprint test; immutable/no-backfill tests |
| Real UI/browser evidence | Passed Chrome UI → actual ProductAPI → PostgreSQL test; synthetic test authentication only |
| Independent review | Independent agent source review, findings corrected; not human approval |
| Real provider/model semantics and real DEV IAM | Unrun; no paid/live execution authorized or performed |
| Future consolidated PR readiness | **No**: #118 decision, implementation and required acquisition/storage/publication acceptance remain outstanding |

### Blocking #118 publication contract question

Existing `PublicSourceInspector.grant_for` requires fetch, retain and display
permission together. `PostgresResearchSessions.store_source` also requires
`display_excerpt=true`, as do retained evidence/read and final brief persistence
paths. An operator's global storage permission cannot truthfully be represented
as a website licence or an unrestricted source-passage display grant.

An owner decision was requested: separate internal bounded evidence retention
from source-passage display, permit factual cited briefs, and withhold copied
passages without a genuine source-specific display grant; or keep publication
restricted to source-specific display grants. The latter would make the global
switch insufficient for general-purpose factual briefing and must be an explicit
owner choice. No fabricated licence, wildcard source URL or silent publication
policy change has been introduced. The full #118 implementation remains open.

Do not deploy this checkpoint: operation admission is wired, but the three
public-source switches do not yet provide their full advertised research behavior.
`ResearchConfiguration` still requires positive source rights; unlisted full
inspection remains denied before acquiring a source body. No acquired passage is
released under Admin permission alone.

## Operation boundaries

New research start input pins the settings/version observed at admission.
Changing settings alone starts no research, Composer or scheduler job.
Composition requires an admitted-ON new execution and current ON at subsequent
Composer/Fidelity calls. Independent research/fidelity, IAM, provider enablement,
reservations, programme funding, price ceilings and source controls remain.
The final short PostgreSQL fence serializes publication against disable. OFF at
that boundary retains evaluated research without a new final brief; already
incurred Runtime receipts/costs remain. Re-enabling cannot add a first composition
receipt to completed research. Existing receipt recovery remains idempotent.
Historical `brief_composition_approval_ref` values remain untouched attribution.
Concurrent/retried identical start commands recover the original admitted capability
snapshot; differing programme/task authority or command fields remain rejected.
Attention is skipped with composition OFF rather than preventing research completion.

Recurring OFF blocks new activation, occurrence claims/attempts, launches and
subsequent recurring operation admission. It does not pause/cancel/delete an
existing schedule or change a user's lifecycle decision. Operator availability is
projected separately in the Monitoring UI. Operator-disable races are recognized
separately from genuine failed-plan blocks. Pause and complete do not acquire the
Admin row lock, including while OFF. ON permits valid active schedules to use the
ordinary bounded scheduler: older misses are recorded, at most the latest eligible
occurrence is admitted, and no backlog is launched by the settings update.
Accepted-plan scope, original programme funding/fingerprints, consent, ownership,
expiry and existing idempotency/recovery remain authoritative. An already in-flight
feasibility assessment that becomes terminal FAILED during OFF is retained and may
be projected BLOCKED after ON; it is not silently retried with a fresh paid identity.
Explicit reassessment remains necessary. Existing accepted ACTIVE schedules do not
take that assessment-failure branch, and user terminal/paused states stay preserved.

One uncached `CapabilityReader` is injected into application/execution services.
`PostgresCapabilities.in_transaction` provides the short DB admission fence.
Admission fences precede tracking/run locks; no DB locks cross model or HTTP calls.
Missing settings/configuration fails closed. No second programme-level capability
switch or new feature approval reference was added. Historical valid accepted
plans retain the same version envelope; settings attribution is in new start input.

## Schema and changed areas

- `0045_admin_capabilities.sql`: singleton, five Booleans, version and immutable audit.
- `0046_admin_capability_privileges.sql`: restricted application grants, reapplied
  after bootstrap's broad grants.
- `0047_capability_operation_gates.sql`: replaces only redundant feature-reference
  clauses in accepted-plan validity and adds current activation/dispatch fences.
  No historical migration was edited. The new migration was refined
  during development and validated against a fresh disposable database.
- `application/capabilities.py`, `adapters/postgres/capabilities.py`: closed contract,
  current reader, Admin partial updates, optimistic concurrency, atomic audit.
- `api/product_api.py`, bootstrap wiring/local migration sequence: authenticated API
  and shared dependency composition.
- Research service/execution, PostgreSQL research sessions, fulfilment service/
  PostgreSQL monitoring and the historical programme validator: replace feature
  reference gates, retain financial/task authority and immutable attribution.
- `CapabilityAdmin`, `ProviderAdmin`, `Monitoring`, scoped CSS: five controls,
  saved state, conflict/expiry handling and separate operator availability.
- Focused unit/PostgreSQL/browser tests and test-only server/fixture wiring.
- README, architecture/status/onboarding/quickstart and final-brief/recurring
  contract amendments describe this incomplete local candidate.

## Verification commands and results

Python: isolated worktree `.venv`, Python 3.11. PostgreSQL 16: newly created
`pib-epic117-postgres`, loopback port 55417, task label `pib.task=epic117`.
All database contents/accounts are disposable synthetic fixtures. No owner
installation, database, Docker resource, credentials or financial ledger was used.

The following focused unit command passed **167 tests**:

```text
python -m pytest tests/unit/test_admin_capabilities.py tests/unit/test_capability_research_admission.py tests/unit/test_capability_composition_execution.py tests/unit/test_research_product_service.py tests/unit/test_research_dialogue_execution.py tests/unit/test_fulfilment.py tests/unit/test_research_configuration.py tests/unit/test_final_brief.py tests/unit/test_brief_fidelity_boundary.py tests/unit/test_provider_admin_security.py -q
```

The affected PostgreSQL command below passed **57 tests**. A subsequent focused
admission-recovery regression passed **1 additional test** after the final small
idempotency correction. A retry that observes different capability settings now
recovers the first persisted snapshot, without changing programme/task authority.
Earlier fresh-migration validation found one legacy-schema fixture failure, corrected
by seeding the original v20 storage shape directly instead of asking today's
fail-closed adapter to operate without the capability table; final rerun passed.

```text
python -m pytest tests/integration/test_admin_capabilities_postgres.py tests/integration/test_capability_runtime_postgres.py tests/integration/test_final_briefs.py tests/integration/test_recurring_fulfilment.py tests/integration/test_accepted_fulfilment_plans.py tests/integration/test_integrated_research_storage.py -q
```

Frontend `npm run build` passed (TypeScript and Vite). The focused command below
passed **44 tests** after the final navigation refinement:

```text
npm test -- CapabilityAdmin.test.tsx ProviderAdmin.test.tsx Monitoring.test.tsx App.test.tsx
```

`npx playwright test browser-tests/admin-capabilities.spec.ts` passed **1 browser
test**, using a separate fresh `pib_epic117_browser_final_tests` database. It verifies
five controls, real API/DB saved values, actual application restart, stale concurrent
edit/conflict refresh, non-admin/forged-header denial and session expiry. Initial
attempts failed only at the last assertion because expiry correctly displays a Sign
in form, rather than a Sign in button; that assertion was corrected and rerun.
The captured page was visually inspected; checkbox layout was corrected and the
successful capture repeated. [Screenshot](evidence/epic117-admin-controls-20261024/admin-capabilities.png)
(SHA256 `3ba99f0670be236e601e01db419da83c1f911e0b9eb2ba90bbcbc51fcaddb584`).

Ruff check passed; Ruff format check passed (281 files). `mypy --platform linux src`
passed (270 source files). Native Windows mypy also exposed 14 Linux-only `os`/
`fcntl` attribute errors in unchanged secret-provisioning adapters; Linux-target
checking matches the supported container platform. Existing fixture serializer and
Dapr packaging warnings remain disclosed; dependencies were not changed.
`git diff --check` passed apart from the pre-existing integrity-file newline notice.

Unrun: full suite, real Dapr integration, real Platform DEV IAM browser execution,
real model/provider/search calls, semantic acceptance, #118 source acquisition and
race acceptance, fresh-clone readiness, PR-preflight/readiness, hosted CI. There is
no claim of general semantic quality or owner functional acceptance.

## Independent agent review

An independent read-only agent reviewed settings, authorization, financial
preservation, historical compatibility, Runtime admission, database concurrency and
UI lifecycle. It found and rechecked corrections for:

1. Composition OFF with historical Attention prevented research completion.
2. A new version key invalidated existing accepted schedule fingerprints.
3. Disable after successful composition prevented research persistence.
4. An overly broad settings lock included owner-stop/history transitions.

Regression tests cover each correction, including completion/no-backfill,
historical version equality and pause/complete while another transaction holds the
Admin row lock. A further reconciliation race was corrected so an operator disable
does not mark an active schedule BLOCKED. This is agent source review, not human
approval. The partial public-source admission increment received a further
read-only agent review, described below; full #118 acceptance remains outstanding.

## Restrictions and continuation

No PR/draft, push, merge, PR-preflight/readiness, hosted Actions, paid call or
deployment was performed. No historical corpus, owner data or ledgers were reset.
All three stories remain the objective. After the owner resolves #118, implement
the remaining public-source retention/receipt split and races, factual-versus-passage
publication controls, full-operation combinations and required API/DB/browser evidence;
then obtain fresh cross-boundary source/evidence review and update this report.
The final agent recheck also verified that admission recovery ignores only the
settings snapshot, returns the original record and preserves every authority check.
The future consolidated epic PR is not ready at this checkpoint.

## Partial source-operation admission increment

Parent checkpoint: `5133af16458bf1bd23d5a2a892c2b596d34e0902`. This increment adds
`SourceOperationPermission` v0.1, a concrete-URL operation attribution record,
without changing historic `SourceRightsGrant` serialization. Its Admin basis is
an operator permission, never a website licence or passage-display grant.
The research composition root injects the shared current PostgreSQL reader.

Fetch, inspect and store admission read current settings independently. OFF falls
back to documented source-specific authority. Any matching explicit prohibition
wins over a broader positive grant. Expired authority cannot be upgraded by a
switch or an undocumented replacement; a genuine current documented replacement
still works. HTTPS/URL checks precede admission; existing DNS pinning, robots,
redirect, bounded-response and access restrictions remain. Fetch rechecks after
DNS and before releasing acquired bytes. Configuration failure grants nothing.
Historical replay, retained observations and lineage share explicit-denial
precedence and retain their original rights/expiry checks.

This is not full #118 acceptance: the original combined fetch/retain/display
check still precedes full inspection. Store admission metadata does not authorize
a durable Runtime receipt or evidence write. There is no global-only source
content, fabricated licence, new retention deadline or publication bypass.
Configuration eligibility, unlisted acquisition, receipt/storage fences and
factual-versus-passage publication remain unfinished pending the owner decision.
The browser evidence above covers Admin configuration, not those missing paths.

Focused verification of this increment passed:

```text
python -m pytest tests/unit/test_public_source_operation_permissions.py tests/unit/test_research_source_tools.py tests/unit/test_research_configuration.py tests/unit/test_research_tools.py tests/unit/test_research_runtime_dispatch.py tests/unit/test_research_tool_charge.py -q
# 109 passed; one existing Dapr packaging FutureWarning
PIB_TEST_POSTGRES_DSN=<isolated disposable DB> python -m pytest tests/integration/test_public_source_permissions_postgres.py -q
# 1 passed; actual Admin API / PostgreSQL / long-lived reader, all eight combinations
python -m ruff check src/pib/adapters/research_tools/http.py src/pib/bootstrap/research.py src/pib/tools/research.py tests/unit/test_public_source_operation_permissions.py tests/integration/test_public_source_permissions_postgres.py
# PASS
python -m ruff format --check <same five files>
# PASS, five already formatted
python -m mypy --platform linux src
# PASS, 270 source files
```

Both investigations in the unit matrix use the same mechanism (agentic AI and
marine ecology). Mock HTTP transports make no real source/provider calls. The
integration test uses only `pib_epic117_permissions_tests` in our task-labelled
PostgreSQL container; it does not claim acquisition or publication acceptance.
UI and migrations are unchanged in this increment, so browser and frontend checks
were not repeated. Prior evidence is preserved in `verification.json`; incremental
source hashes/results are in
[evidence manifest](evidence/epic117-admin-controls-20261024/source-admission-verification.json).

The independent agent found two gaps during review: cached replay could ignore a
narrower explicit restriction, and mixed expired/undocumented source entries could
fall through to Admin permission. Both were corrected with regressions, and the
agent rechecked the source with no outstanding finding for this increment. It did
not independently execute tests. This is agent review, not human approval or full
#118 cross-boundary acceptance. No PR, push, merge, hosted CI, paid call or owner
DEV change occurred. No additional migration or dependency was added.
