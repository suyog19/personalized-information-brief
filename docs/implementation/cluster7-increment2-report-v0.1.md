# Cluster 7 Increment 2: RES-02 and RES-08 engineering report v0.1

20 October 2026. Branch `feat/cluster7-discovery-reuse`, integration baseline
`c04a2425d6d22b975e50174a4f7ba5e396d21d3f`. Implementation revision: the commit
containing this report (identify with `git log -1 --format=%H --` this path).
Owner-directed bounded engineering; separate RES-02 and RES-08 acceptance PENDING.
No merge, push, hosted CI, deployment, paid API or new credentials/subscription.

## Existing behavior and proposals

The [actual-baseline/Gate A record](cluster7-increment2-gate-a-v0.1.md) separates
implemented Exa/Runtime/history/World Knowledge/evaluation behavior from catalog
and reuse gaps, and distinguishes Atlas documentation from executable operations.
Separate observable positive/negative/edge requirements and test matrices:
[RES-02](cluster7-res02-behaviors-v0.1.md), [RES-08](cluster7-res08-behaviors-v0.1.md).
These are proposals implemented within the owner direction, not inferred owner
acceptance or workbook promotion. Gate A had a separate read-only agent challenge;
human review across the five existing contributor lanes remains outstanding.

## Minimal vertical slice

[Engineering contract](../contracts/research-discovery-reuse-v0.1.md):
`discovery-catalog-v0.1`, research agent/prompt v0.11, decision schema v0.5 and
reuse guidance v0.1. A trusted capability catalog describes currently eligible
operations, rights, argument contracts, result bounds, price ceilings and simulation
status. The existing Exa adapter is retained. A TEST-only zero-price structured
registry requires collection and record kind, preserving a different provider
contract through the same registered router and RuntimeTool path. Each model
search decision selects one admitted operation. Unknown tools/versions/extensions,
wrong registry values/limits and DEV-ineligible replay fail closed.

Runtime remains domain-neutral. Existing IAM, gates, programme/per-run budgets,
operation identities, replay checks, reservations, timeouts and financial accounting
remain in control. Typed settled failure can inform another decision. Unknown
charge fences identity replay; RuntimeService fails the run and prevents subsequent
fallback. No new generic engine, supervisor, service, migration or dependency.
DEV still admits only existing Exa metadata search or DISABLED.

Authorized ResearchHistory source attribution is projected into bounded dated
leads with run/observation/status lineage and UNKNOWN eligibility. The agent can
inspect a relevant known original URL directly. Freshly assembled history retains
existing owner/read/rights checks and changed-history fences; prior findings and
World Knowledge never become current observations. Existing World Knowledge
retrieval is unchanged. Search history now records actual selected capability,
query, typed extension and outcome for later investigation decisions.
RES-05 rubric, evaluator independence, vetoes and historic evidence are preserved.

## Measured controlled observations

`test_efficiency_counts_real_agent_tool_coordination` uses scripted decisions,
actual ResearchAgent validation, RuntimeTool receipts, MockTransport Exa parsing,
structured registry lookup and the original-source inspector. Its source content
is a controlled fixture. Assertions and JUnit properties count actual adapter
invocations and successful Runtime receipts; decisions are scripted, not inferred.

| Scenario | Discovery operations | Inspections | Successful tool receipts | Observed behavior |
| --- | ---: | ---: | ---: | --- |
| New need, no useful history | 1 | 1 | 2 | Exa locator then current original passage |
| Repeat, retained relevant source | 0 | 1 | 1 | Direct inspection avoids one discovery |
| Current question, year-old lead | 0 | 1 | 1 | New current observation; old finding never copied |
| First structured collection unsuitable | 2 | 1 | 3 | Empty registry result then model-selected Exa |
| Settled unavailable capability | 2 | 1 | 3 | UNAVAILABLE receipt then model-selected Exa |

Paired scripted repeat/stale cases avoid **one search operation** relative to the
new-need script while retaining one inspection. This is a mechanism demonstration,
not measured model intelligence, generalized redundancy prevention or monetary
savings. Exact-query suppression under a new logical action is deferred. Existing
same-operation replay prevents redispatch, including after repository reconstruction.

Ambiguous Exa HTTP503 fixture: one attempted discovery, zero registry fallbacks,
zero successful receipts for that attempt, retained STARTED reservation USD0.007
(synthetic tariff/exposure only), FAILED run. No real charge occurred. A separate
scripted test exercises production ResearchExecution catalog selection/history
projection and recording with controlled repositories. PostgreSQL tests verify
real durable admission, limits, changed-argument conflicts, replay after restart,
rights revocation, ambiguity and terminal lifecycle. They do not constitute a
full Dapr-backed multi-provider research/publication journey or semantic evaluation.

## Verification and preserved failures

Environment: Windows, Python 3.11.9 `.venv-ci`; synthetic sources/model responses;
new disposable PostgreSQL 17.6 Docker container bound only to loopback 55472,
database `pib_res0208`. Existing DEV containers/credentials/volumes untouched.
Local logs and JUnit are under the operator TEMP directory (`pib-res0208-*`);
raw local test state is outside Git and retained. No provider/model/hosted-CI spend:
**USD0**, actual unresolved charge exposure **USD0**.

Final verification:

| Command (Python is `.venv-ci/Scripts/python.exe`) | Result |
| --- | --- |
| `scripts/verify.py fast --part python` | PASS: Ruff check and format; mypy 235 source files; 2195 Python unit/evaluation tests passed, 5 Windows skips; Development corpus inspection 34 scenarios. Two existing Pydantic serializer warnings in negative final-brief fixtures. |
| `scripts/verify.py fast --part web` | PASS: 134 Vitest tests; TypeScript `tsc -b` and Vite build. |
| `-m pytest tests/unit/test_discovery_reuse.py -q --junitxml=<TEMP>/pib-res0208-targeted.xml -o junit_family=xunit1` | PASS: 26 tests; actual count properties captured. |
| `-m pytest tests/integration/test_discovery_reuse.py tests/integration/test_research_runtime.py tests/integration/test_research_history_context.py tests/integration/test_research_budget_freeze.py -q --junitxml=<TEMP>/pib-res0208-postgres.xml -o junit_family=xunit1` | PASS: 40 tests with isolated `PIB_TEST_POSTGRES_DSN`; includes 5 new durable interoperability tests. |

[Sanitized fixture count receipt](cluster7-increment2-fixture-results-v0.1.json)
extracts actual JUnit properties and pins exercised implementation/test file bytes.
No private state, raw model output or local financial ledger is committed.
The disposable test container is stopped after verification, with database state
and local logs preserved; no DEV service was stopped or restarted.
New v0.11 envelopes do not silently resume older-version work. Existing frozen
study gates continue to reject changed code; prior budget approvals are not reusable.

Unrun: live model
selection/reuse quality, live structured-output acceptance of decision v0.5, real
second provider, full isolated Dapr/browser journey, FULL and fresh-clone readiness.
Frontend unit/build checks are local only; no new browser flow is introduced.

Earlier attempts retained: the default `.venv` used unsupported Python3.14 and
lacked psycopg_pool, causing collection errors; corrected to existing supported
`.venv-ci` without installing dependencies. Early focused regression: 140 pass,
2 fixture/policy failures; corrected explicit catalog fixtures and fail-closed
policy expectations. Initial full Python FAST: 37 failures / 2150 pass / 5 skip
from stale current whole-file mapping digests. Reviewed modifications to
`test_missing_information_fidelity.py` are current-version assertions only;
`test_research_agent.py` adds explicit synthetic catalog context and current-version
assertions. Four current mappings (MAP-RES05-CP1-008/009/010/016) and derived
coverage are reconciled after review. No historical execution was reattributed;
RES-05 receipts/cases/specification/workbook/acceptance remain byte-identical.
This is necessary current engineering provenance maintenance, not RES-05 closure.
Initial PostgreSQL run: 33 pass / 1 failure revealed an overstrong test assumption
that the generic operation ledger globally blocks different IDs. Corrected the
demonstration to exercise the existing RuntimeService terminal failure authority;
no Runtime semantics were changed. New tests also caught a misplaced replay guard
during development; corrected and regression checked before delivery.

## Remaining integration and owner decisions

A real second provider requires owner choice of operation/contract, account/rights
and retention terms, explicit credentials through authorized sources, admitted
maximum exposure/tariff, typed provider-specific adapter, private-query protection,
no-hidden-retry/unknown-charge recovery verification, response/provenance mapping
and separately approved live schema/interoperability/semantic evaluation. The
singular provider-rights programme cannot be generalized silently. Stop here for
owner/cross-boundary review before changing or enabling that composition.

Owner decisions: accept/revise RES-02 and RES-08 behaviors independently; choose
whether/which real second operation to investigate next; approve the necessary
provider-specific admission/rights/financial proposal and any future study ceiling.
Cross-item historical semantic retrieval, new-action duplicate suppression and
real-model evidence of justified reuse/stopping remain future work, not acceptance
claims. No RES-07 or RES-10/11 scope has been added. RES-05 owner closure remains
separate. No protected canonical, Agent #1, Task Privacy or publication boundary
was weakened.
