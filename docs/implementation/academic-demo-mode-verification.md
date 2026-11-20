# Academic Demo Mode: implementation and verification

14 November 2026. Implements [Issue #184](https://github.com/suyog19/personalized-information-brief/issues/184) and the [approved design](../architecture/academic-demo-mode-v0.1.md), based on main `4f5c0dce94b8fcb5833f1fd2b30e8b36f68b11e6`.

## Delivered behavior

`python dev.py up --demo` uses the existing isolated localhost Docker/PostgreSQL/Dapr application and combined UI. Email-only login extends LocalIdentity, gives USER/ADMIN, and derives stable installation-scoped ownership. Platform and local persona authentication retain their existing paths. Live providers are independent of demo authentication; users configure their own key in the existing encrypted Admin credential store. Simulated providers remain available for unpaid development and never invent successful AI execution.

The one-time initializer reuses knowledge authority, Research programme, financial ledgers, independent source-policy witness/enrollment and versioned application settings. Defaults are USD100 internal allowance, USD4 per Research run, 90-day fixed lifetime, direct-source inspection, independent review, brief composition and personalized Research. Learning/personalization consent starts OFF. Restart verifies retained authority; missing, partial, unsettled or inconsistent protected state fails without refill, reset or automatic repair.

The owner requested parity with actual pib-dev execution capacity. A read-only audit established the role bounds recorded in the design. A programme-bound `research-capacity-v0.2` amendment carries these bounds and the existing four-initial/two-recovery tool allocation without replacing the immutable programme, ledger or source authority. Old v0.1 serialization and behavior remain unchanged. Existing installations require the explicit drained-runtime upgrade; ordinary startup never silently upgrades retained state.

## Verification results

All automated provider execution below used deterministic transports, not paid provider calls.

| Verification | Actual result |
| --- | --- |
| `ruff check .`; `ruff format --check .`; `mypy --platform linux src` | Passed; 1705 Python files formatted, 320 source files type-checked |
| `pytest tests/unit -q -p no:cacheprovider --tb=short` (Python 3.11, Windows) | 3916 passed, 141 platform-dependent skips, 15 existing fixture warnings |
| `npm test -- --reporter=dot --maxWorkers=2` in `web` | 195 passed, 16 files; combined and separate Admin builds also passed |
| Existing knowledge, consent, provider-admin, provider-credentials and capability-strictmode Playwright specs | 8 passed, 2 environment-gated skips |
| `npm exec -- playwright test --config playwright.demo.config.ts` against the isolated fixture stack | 1 passed: email/Admin access, credential management, persistent consent, logout/relogin, Alice/Bob separation, no browser credential persistence |
| `tests/integration/test_academic_demo_journey.py` against actual HTTP/PostgreSQL/Dapr with test-only transports | 1 passed: canonical Intent, direct-source inspection, independent review, composition/Fidelity/publication, actual knowledge learning, later personal context, owner isolation, consent revocation, logout, backend restart and retained user state |
| Linux operator/PostgreSQL regression partition | 135 passed, 17 source-policy tests skipped because their separate DSN was not supplied; includes filesystem/authority, credential, knowledge, privacy and publication recovery regressions |
| Final capacity/initialization/PostgreSQL regression partition | 99 passed, no skips: demo initialization, model capacity, tool allocation, personalized Research, integrated storage and related unit tests |

The final 99-test partition used `test_academic_demo_initialization.py`, `test_model_capacity_runtime.py`, `test_research_tool_allocation_postgres.py`, `test_personalized_research.py`, `test_integrated_research_storage.py`, and the academic-demo, Research-configuration, model-capacity and tool-allocation unit modules. It ran as the existing Linux operator against an isolated disposable PostgreSQL test database, not the user's application database. Required CI now includes the new initialization module in its existing privileged PostgreSQL partition; normal CI still runs the full integration suite and existing runtime/browser partitions.

Fresh isolated startup was exercised without AWS/Platform credentials. Explicit upgrade verification compared retained financial records, encrypted credentials, knowledge authority, source witness and twelve application tables before/after: unchanged. Interrupted/missing-authority startup, repeated initialization, invalid sessions, email normalization, cloud-mode rejection and realistic Research request-capacity growth have regressions. No migration, new service or dependency was added.

The dedicated end-to-end tests are opt-in. They require an isolated stack whose runtime entrypoint is `tests.academic_demo_fixture` (test-only model and source transports), and the fixture's operator-created call-counter tables. They refuse an ordinary server before storing a fixture credential. Set `PIB_TEST_ACADEMIC_DEMO_URL` for pytest, optionally `PIB_TEST_DEMO_RESTART_CONTAINER` for the actual restart assertion, and `PIB_TEST_DEMO_BROWSER_URL` for the browser run. Do not point them at a normal/demo user's installation. These local Dapr/browser results are separate from the hosted required gates.

## Manual acceptance and limits

The owner's original live Research failure was an admission-capacity refusal: a later decision required 53,011 input bytes against the old 48,000-byte bound, before dispatch. The prior small fixture did not expose that growth. Two earlier Research calls settled at USD0.036956; no uncertain charge was discarded. The owner-authorized capacity amendment retained that failed run and all accounting, without automatically retrying it. Actual assembled provider configuration was inspected without dispatch to verify the admitted limits and 180-second shared SDK timeout.

After the local correction, the owner reported that the demonstration was working and authorized commit, push and a ready PR. This is owner-reported manual acceptance, not an independently observed real-provider semantic-quality evaluation. No agent-initiated paid acceptance, provider reconnaissance, sealed evaluation or FULL workflow dispatch was performed.

Public pib-dev, AWS infrastructure and Platform configuration remain unchanged. Everyone in the local demo can impersonate another email and has Admin authority: use localhost with disposable data. Provider credit/model availability, website permissions, publication judgments, exhausted allowances and unresolved charges remain real constraints. Direct URLs do not guarantee publication. Discovery stays disabled; recurring/Attention/feedback, native frontend demo login and durable browser sessions remain outside v1. The running manual-test installation and its retained evidence are preserved. Merge and deployment remain owner actions.
