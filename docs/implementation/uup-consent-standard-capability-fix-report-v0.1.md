# User Understanding consent and standard capability fix evidence

Date: 8 October 2026. PR #45 remains open and unmerged; production deployment is not authorized.

The general failure class was duplicated consent authority: account controls existed,
but another UI checkbox gated admission, and the ordinary local backend omitted the
capability altogether. The fix makes authenticated persisted controls authoritative
and assembles the capability in normal local execution with required privacy policies.

## Requirement audit

| Approved requirement | Implementation and evidence |
| --- | --- |
| One-time onboarding, atomic enable/decline, existing choices retained | `Consent.tsx` uses existing controls CAS/receipts; revision records both acceptance and decline. `Consent.test.tsx`, `consent.spec.ts`, and real HTTP `consent-local.spec.ts` verify refresh/login persistence. No schema or browser storage added. |
| Separate persisted settings and conflicts | Existing PostgreSQL controls reused; both UI projections refresh after mutation. `test_standard_consent.py` covers four combinations and parallel settings, and existing management tests cover replay and stale generations. |
| Remove conversation opt-in authority | App sends only message. Tracking create/edit derives generation from owner consent. Legacy strict boolean is ignored and excluded from fingerprints; affirmative input cannot override OFF or unavailable policy. Integration tests exercise both compatibility values. |
| Normal local composition | Container command selects `--local`; `compose_local_runtime` uses shared `compose_product_runtime`, including authorized personalization, knowledge management, learning execution, dispatcher, retention and existing Dapr worker. CLI tests cover local selection and production separation. |
| Required policies and operational availability | Missing privacy, sanitizer or restore fence makes serving/admission fail closed; primary tasks survive. All three missing-policy cases and restore mismatch are tested. Reviewed general deployment policies are still required; no permissive production stub was introduced. |
| Selective learning and bounded expense | Sanitized-empty input yields NO_CHANGE without semantic invocation. Existing learner decides among approved evidence, including task-only NO_CHANGE; no keywords, prompts or model schemas changed. One-call local run limits and owner/global rolling admission caps use existing Runtime metadata. Rate recovery and duplicate admission are tested. |
| Privacy, ownership, deletion and recovery | Existing privacy, personalization, deletion/clear/correction, restore, PostgreSQL boundary and Dapr A1–A14 suites exercised. New revocation tests prove that re-enabling consent cannot resurrect a revoked turn. Canonical Intent remains unchanged. |
| UI clarity and safe content | Checkbox and obsolete copy removed. Consent explains learning/use and later independent settings. Existing safe-text, uncertainty, logical deletion and responsive tests retained. Actual browser screenshot inspected. |
| Unpaid full verification and open PR | Fixed semantic outputs only; actual external model calls **0**, actual cost **USD 0.00**. CI now runs real HTTP consent/browser integration against normal local composition on Python 3.11 and 3.14, in addition to all existing gates. |

## Local results

- Ruff lint and format, mypy, Development corpus inspection (34 scenarios, no execution), package build and web build pass.
- Python unit suite: 538 pass (including three normal-entrypoint tests).
- Full local Python collection before adding the three CLI tests: 647 pass, 118 expected infrastructure skips. Infrastructure was exercised separately.
- Real PostgreSQL/Dapr: 211 pass in the broad run, plus the remaining A12 database shutdown/atomicity test passes after fixing WSL Docker access. No infrastructure cases were skipped in that broad run.
- Focused consent/product PostgreSQL run: 15 pass; the broad run additionally covers concurrent settings, rate limits/recovery and sanitizer-denial/re-enable cases.
- Web unit suite: 32 pass. Standard browser suite: 10 pass; the separately configured actual HTTP consent journey: 1 pass.
- Cloud CI results and exact final commit are attached to PR #45; merge requires the latest head's entire matrix to pass.

## Failure evidence and repairs

The first PostgreSQL attempt used an older disposable database with a migration ledger
that claimed tables absent from its schema (`pii.user_knowledge_management` missing).
A fresh isolated `pib_uup_consent_tests` database resolved this without touching local
user data or weakening migrations. The first rate query used a literal percent with
psycopg placeholders; it was replaced with PostgreSQL `starts_with` and the focused
suite rerun successfully.

The first broad Dapr run's sole failure was A12: WSL could not execute Docker stop/start.
Its leftover synthetic pause trigger was removed from the isolated test database;
a temporary local wrapper invoked the installed Windows Docker client. A12 then passed
with actual database interruption, rollback verification and recovery. Original and
rerun JUnit files remain in `local-dev-private` for inspection.

An existing mocked browser suite initially let the new knowledge fetch reach the real
backend with its fake token, causing delayed sign-out. An explicit knowledge fixture
now keeps that test isolated. Button geometry checks handle disappearance during
navigation while still checking every visible button. The real HTTP journey initially
checked settings after sign-out without reopening their page; correcting navigation
made the complete accept/decline/account-switch journey pass.

## Limits and deployment posture

No new paid semantic evidence is claimed. Prompts and provider output schemas are
unchanged, and mechanics use fixed outputs. Previously authorized evaluation budgets
were not reused. No major libraries, services or persistence schemas were added.

Normal local capability is composed automatically, but unconfigured privacy/sanitizer
or restore policies remain UNAVAILABLE. This is required fail-closed behavior; the
synthetic browser policy is restricted to its fixture and is not a general deployment
policy. See `docs/development/user-understanding-consent-local.md` for the exact policy
configuration, cost limits and production rollout prerequisites.
