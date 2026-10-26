# World review authority handoff - local DEV correction

25 October 2026. Branch `feat/research-e2e-diagnostic-profile`, HEAD/base
`945e18f429731919d0380eadcd7d21c28cc1e37f`, plus uncommitted working changes.
Owner authorized correction and deployment to the existing local DEV, leaving live
research to the owner. Pre-existing changes are preserved; no branch/commit/PR.

## Retained incident

Run `res_743bc1a300e3531c03fec205d8a4ad78` completed WITHHELD after independent
REJECT. It made 12 model and 10 tool calls, used 199,519 input + 10,016 output =
209,535 tokens, and settled USD 0.513198 without an unresolved operation/reservation.
The material authorization objection claimed proposed new World identity
`wld_1160d30d6b0e98399d02039a1f4f318c` was absent from supplied allocation context.
That identity is in the application's deterministic pool for this run. Synthesis
had the pool; the reviewer input and investigation projection omitted it. This was
an incomplete authority handoff, not an actual unauthorized allocation. The reviewer
also noted a minor date-only October 21 source represented as UTC midnight without
explicit unknown time/timezone qualification. Attention/composition never ran.
The correction route correctly declined authorization-class repair. Historical
REJECT and publication withholding remain unchanged.

## Localized change

`src/pib/agents/research/world_authority.py` validates an application-context packet
against the existing run allocation pool, availability and consumed World context.
`agent.py` supplies the exact pool to independent review, binds it into the existing
sufficiency fingerprint and versions the synthesis/review guidance. `models.py`
adds an absent-by-default optional version flag; bootstrap pins
`world-review-authority:v0.1` only for new admissions. Existing schema, review
criteria version, budgets, allowances, operation identities and commit vetoes stay.
Legacy launches retain old prompt suffixes/projections. No new call or component.

Allocation grants no factual support, identity/continuity judgment, rights, promotion
or publication permission. Foreign/duplicate pools, unsupplied proposed new IDs,
mismatched run/context/availability fail before reviewer dispatch. Independent
material authorization rejection still withholds and remains correction-ineligible.
Date-only anchors require explicit unknown time/timezone qualification; publication,
observation and effective-event time remain distinct. No missing date is invented.

## Verification

Independent code review found no blocker. Unit fixtures cover the shared pool,
invalid contexts rejected before dispatch, stale fingerprint rejection, legacy wire
compatibility and retained independent veto. These are control-path tests, not proof
of real-model semantic quality. Full Windows unit suite: 2,985 passed, 67 platform
skips, two existing warnings; two additional authority cases subsequently passed
in the focused 12-case suite. Ruff/format checks pass. `mypy --platform linux src`:
278 source files pass; native Windows mypy sees Linux-only filesystem API errors.
Frontend: 161 tests across 14 files pass; production TypeScript/Vite build passes.

Disposable PostgreSQL and real native Dapr use synthetic evidence/models/IAM only.
Three native workflow cases pass: supported Attention+World delivery, bounded
correction+World delivery, and independent research veto. They also exercise the
subsequent continuity/no-change route. The fixtures assert exact allocation equality
at review and retain date-only precision qualifiers. No DEV data is used by tests.
The World conflict integration fixture was updated to explicitly admit composition
rather than depend on global capabilities; production authorization is unchanged.
World knowledge/reconciliation PostgreSQL rerun: 18 passed. The initial failure
was composition OFF in the test fixture; the explicit admission fixes that setup.
Disposable test containers/network were removed after verification; DEV untouched.

An unpaid read-only retained-case check used the original completion and six
observations with a reconstructed minimal ResearchInput. It confirms the actual
proposed ID is allocated, the old projection omits that pool, and the new validated
projection/fingerprint includes it. This is not an exact original-request replay or
fresh semantic reevaluation. Private diagnostics stay outside Git. No historical
acceptance was fabricated and no retained result was changed.

## Local readiness

Deployed at 19:37 IST, 25 October 2026 to the existing installation
`C:/Users/ADMIN/repositories/pib-dev-main-fresh-20261024`, project
`pib-dev-eb623b6bf9eb`. Runtime image
`pib-dev-eb623b6bf9eb-runtime:world-review-authority-v0.1`, immutable image ID
`sha256:d8d4ebbd7c80784c9f3ac596f2737f25a7a39194c2e94fdaa8873bd4664a1e6b`.
Installed `world_authority.py` SHA-256
`015b553951c7d1eabd85d1262d6b855129ffe3b9530f07a5d4223355be1b2f7f`
matches the tested workspace. Previous image/private compose backup retained.
No migrations, volume replacement or historical result mutations were needed.

All six DEV services are healthy; API `/healthz` and UI return HTTP 200.
Normal DEV-IAM-authorized product reads, with model dispatch forbidden and every
transaction rolled back, confirm `research_available=true`, `rerun_eligible=true`,
latest status COMPLETED, and the new capability v0.1 loaded. The owner can refresh
http://127.0.0.1:5174 and select Research again. The prior WITHHELD result remains.

Active configuration is unchanged: programme
`research-e2e-diagnostic-v0.1-500k-usd3-20261025-04`, USD 3/run, 500,000 total tokens,
20,000 output, 20 model calls, 12 tools, 30 steps, 300-second operation timeout and
one attempt/operation. Aggregate authority USD 9.769042 minus the two settled runs
USD 0.172580 and USD 0.513198 leaves USD 9.083264. Expiry remains 26 October
04:10:01 UTC / 09:40:01 IST. Private configuration SHA-256 remains
`8af0871a96eac992187cb4b3d8b31b8c0981cd3f361fe351a1b07ae813160a63`.
Deployment before/after hashes of all research budget-operation rows and private
funding/accounting JSON files match. Historical reservations USD 0.155866 and
USD 0.368622 remain unsettled. Real DEV IAM refreshed from the developer's own
workload profile; no IAM bypass or copied credentials. Recurring monitoring OFF.

Unrun: paid live semantic research and final owner browser acceptance. A real run
can still be independently rejected for a genuine unsupported/authorization issue;
fixture success establishes control-path completion, not guaranteed publication.
The owner will trigger Research from the UI. Recurring monitoring must remain OFF.
No paid model/provider/research call, reserve settlement/release, funding change,
new financial authority, hosted CI or deployment outside local DEV was performed.
