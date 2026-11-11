# Issue #161: Admin execution discovery

Implementation and unpaid verification, 8 November 2026. Baseline:
`6bd56d99121fd0d637e42227833a322845be5ac2` (accepted #160 integration).
Implementation branch: `feat/admin-explorer-user-filter`; the commit introducing
this report identifies the implementation revision. This is local engineering
evidence, not deployed or formal owner acceptance.

PR #162 subsequently received independent Product/Platform and security/privacy
agent reviews. The [review correction and disposition](issue-161-independent-review.md)
records the confirmed same-reference owner-selection defect, title correction and
new adversarial tests. The original revision's verification receipt below remains
historical; final-head CI and correction results are recorded in that PR.

## Authority, design and challenge

The owner's explicit request to fully implement #161 supplies the separate
implementation go-ahead required by the planning issue. The
[v0.3 contract](../contracts/dev-llm-execution-explorer-v0.3.md) was written before
changing the owner-only read implementation. This is Product & Platform work;
security/privacy cross-boundary review is recommended. Author self-challenge below
is not represented as independent review or formal Gate A/owner acceptance.

One SQL selection uses trusted persisted principals, exact authenticated tenant
and the existing tagged tenant/user fingerprint. It selects events, retained
owner/canonical-version-bound titles, runtime receipts, gaps and financial
projections. It never constructs a selected-user principal or changes USER APIs.
Unknown users produce empty results; invalid identifiers produce a validation
error. Search uses literal case-insensitive substrings before pagination, including
`%` and `_` as ordinary characters.

Discovery is separate from chronological event detail. Need/journey cards use
100-row keyset pages ordered by latest recorded execution-attempt start, descending,
with owner/reference ties ascending. Missing starts use first request time, then
first lifecycle occurrence time. Receipt reuse alone does not replace a group's
recorded attempt time. Cards disclose the time basis. Index capture can remain
partial even when every discovery page has been loaded.

Artifact access first checks ADMIN and exact tenant, then locks the stored owner's
retention/lifecycle state, preserving existing restore, expiry, erasure, consent
and rights checks. Index reads record the real Admin actor and a content-free
selection fingerprint; artifact reads retain the real actor and event ID. Model
bodies remain separate from metadata, canonical state and financial authority.

Self-challenge examined cross-tenant ID manipulation, same-reference foreign-owner
titles, stale presentation metadata after removal, wildcard search, receipt reuse
versus actual attempts, cursor/filter mismatch, incomplete raw capture and delayed
browser responses after a scope/session change. Tests exercise these failure
classes. During development a scope-switch test exposed automatic reloading of
previously opened originals; scope changes now reset inspector state as well as
discarding stale requests. A serialization check also caught datetime objects in
discovery responses; the API now returns explicit ISO timestamps.

## Requirement–scenario–evidence matrix

All selectors below use deterministic synthetic data; no semantic quality claim
is made. Existing trace privacy tests now read through a different same-tenant
Admin, including restricted serving-role witnesses.

| Requirements | Scenario and authoritative evidence |
| --- | --- |
| 1–3: optional independent user/search scope | `ExecutionTraceAdmin.test.tsx`: independent inputs, clear actions, server parameters and navigation; `test_admin_search_intersection_titles_totals_gaps_receipts_and_originals`: all users including Admin, user only, search only, intersection and empty results |
| 2, 5: identifier meaning and validation | Server resolves exact userId with authenticated tenant; `test_invalid_user_ids_never_fall_back` rejects email, owner hash, whitespace/control characters and overlength; real browser checks validation and unknown-user emptiness |
| 4: search beyond loaded page | `test_newest_attempts_stable_group_pages_and_search_beyond_first_page`: 107 needs over two pages, title and reference discovery of a second-page need using a fresh filtered first page |
| 6–7: consistent metadata, links and scope changes | Cross-owner title mismatch/removal checks; unit scope/session races; real PostgreSQL browser test follows another owner's need, journey, call and originals through Back, Forward and authenticated refresh |
| 8–10: actual attempt order and bounded stable pages | Older-created need with a new failed attempt precedes newer-created need with older attempt; late ACCOUNTED and receipt replay do not displace the attempted time; 107 needs, two users, timestamp ties and 103 journeys traverse without skipped/duplicated cards; explicit fallback checks |
| 11: chronological detail, gaps, truthful partial index | Existing chronology/retry/single-flight pagination, unknown attempts, disabled/withheld originals, gaps and accounting-disclosure unit/browser witnesses remain passing; discovery pages have separate explicit Load more actions |
| 12: every outcome eligible | Successful, failed, cancelled, withheld and inconclusive fixture events appear without any final brief or publication predicate |
| Admin authority and USER denial | Authenticated ASGI checks deny ordinary USER list/artifact access with manipulated user query; cross-tenant artifact denial remains in original/private-role tests; real browser USER denial passes |
| Owner privacy and lifecycle | `test_execution_trace_postgres.py`, `test_execution_trace_dependencies.py`, `test_execution_trace_followup.py`, `test_execution_trace_app_role.py`: cross-owner expiry, erasure, consent, source deletion/rights, restore fences, buffered writes and restricted-role privileges |
| Consistent totals, gaps and finance | Cross-owner title/search intersection checks exact event, provider count, runtime operation, receipt and gap scope; existing cardinality/research-ledger fixtures still pass |
| Documentation and boundaries | README, architecture, status, onboarding, Product API and trace contracts updated; no agent, prompt, evaluator, migration, IAM or financial mutation change |

## Verification receipt

Windows host, Python 3.11.9 (`.venv-ci`), local Chrome, disposable PostgreSQL 16.15.
`PIB_TEST_POSTGRES_DSN` selected only the task-owned TEST container
`pib-issue161-integration-tests`, loopback port 55462, database
`pib_issue161_tests`; no shared DEV database was used. No credentials are reproduced.

| Command (repository root unless noted) | Result |
| --- | --- |
| `.venv-ci/Scripts/python.exe -m ruff check .` | PASS |
| `.venv-ci/Scripts/python.exe -m ruff format --check .` | PASS |
| `.venv-ci/Scripts/python.exe -m mypy --platform linux` | PASS, 310 production source files; matches the supported Linux runtime |
| `.venv-ci/Scripts/python.exe -m pytest tests/unit tests/evaluation tests/cloud -q` | 3,717 passed, 128 platform/prerequisite skips, 15 fixture serializer warnings, 27 subtests passed |
| `.venv-ci/Scripts/python.exe -m pytest tests/integration/test_execution_trace_discovery.py tests/integration/test_execution_trace_postgres.py tests/integration/test_execution_trace_followup.py tests/integration/test_execution_trace_dependencies.py tests/integration/test_execution_trace_app_role.py -q -x` | 40 passed, including the restricted application-role matrix |
| `.venv-ci/Scripts/python.exe -m pytest tests/integration/test_execution_trace_discovery.py -q -x` | Final discovery changes: 8 passed |
| `npm test` (web) | 191 passed; final expanded scope-race file independently rechecked: 18 passed |
| `npm run build` and `npm run build:admin` (web) | PASS, TypeScript and both builds |
| `npx playwright test --config playwright.admin.config.ts browser-tests/admin-explorer.spec.ts browser-tests/execution-trace.spec.ts --workers=1` (web; isolated DSN and Python 3.11 fixture) | 11 passed, including actual PostgreSQL cross-owner originals and scope/history/refresh |
| `git diff --check` | PASS |

Browser screenshots under ignored `web/test-results/admin-independent/` were
visually inspected at desktop and tablet sizes. They contain synthetic fixtures.
Early failures remain described here: the first empty TEST cluster needed the
existing `pii_app` bootstrap role; fixture presentation inserts needed lease
fields; one old test assumed blank Admin scope meant its own user and was updated
to request that user explicitly. These were not production permission changes.

Native Windows mypy reported 33 pre-existing Linux-only OS-attribute errors in
unmodified modules; Linux-target mypy passes. This is not a claim that the complete
FAST wrapper passed on Windows. Full Dapr/runtime integration, unrelated browser
suites, packaging/fresh-clone readiness, hosted Foundation, deployment and real
IAM/provider acceptance were not run. The changed persistence boundary has real
isolated PostgreSQL and serving-role coverage; no Runtime workflow changed.

No paid model/provider call, backfill, research replay, real-user raw export, migration,
IAM grant, CI dispatch, deployment or merge occurred. Charged spend and unresolved
charge exposure for this work are zero. Existing capture/accounting gaps remain
visible and unresolved. Formal acceptance and independent security review are
separate from this implementation evidence.
