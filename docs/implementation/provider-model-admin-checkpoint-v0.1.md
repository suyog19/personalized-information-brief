# PIB provider and model administration — implementation checkpoint

**21 October 2026. Status: IN PROGRESS / NOT READY TO MERGE OR DEPLOY.**
Branch: `feat/admin-operator-provider-controls`, based on `sj-integrated@fdf8eba374a64362f0441d4db00b18c9e97a4bfb`.
The separate `feat/local-dev-live-provider-enablement` branch is superseded; it is not part of this implementation.
No external model/search calls, releases, credentials, schema deployments, paid studies or hosted CI were performed.

## Implemented, unverified

- Migration 0041 creates default-disabled / zero-budget operation rows for OpenAI, Exa, Tavily, Parallel, Brave Web and News, Perplexity and Firecrawl; versioned operator control and immutable audit; once-only financial operation receipts.
- Trusted PlatformIAM authentication may carry `ADMIN` / `OPERATOR` roles ephemerally, excluded from durable Principal serialization.
- Existing ProductAPI now has operator-only `GET /api/v1/admin/providers` and `PUT /api/v1/admin/providers/{provider}/{operation}` with optimistic versioning and immutable audit writes.
- React Admin screen provides basic operation enablement, paid-execution controls, budgets and a secret-reference field.
- `OperatorControlledModel` guards the local-DEV application model through atomic DB reservation; source Research independent model path also uses it.
- Existing Exa research tool calls reserve DB budget before a potentially paid call, settle known actual usage and hold an unknown charge if the call fails ambiguously.
- Unit tests were added for default denial, role serialization, secret reference validation and model charge handling. **None executed yet.**

## NOT implemented / known blockers

1. **All provider LIVE transport:** Tavily, Parallel, Brave, Perplexity and Firecrawl remain OFFLINE_ADAPTER-only on this branch. The old live-provider-enable branch must not be merged wholesale because it uses non-DB operational flags.
2. **Dynamic provider catalogue:** Enabled DB rows must govern both eligible model/search choices shown to the Research Agent and operation-time authorization, not just actual dispatch.
3. **Secure secret references:** The field is stored and audited, but a secure resolver for AWS Secrets Manager/Vault is not implemented. Actual credentials still use the previous bootstrap environment mechanism. No raw key should be stored in the DB.
4. **Per-user and per-task budgets:** The usage table has owner/task attribution slots, but this checkpoint enforces only the global provider-operation budget. Scope-specific default-zero budgets, APIs and UI are pending.
5. **All models:** The current model is still chosen during bootstrap, not dynamically selected from a DB-backed model catalogue. A model-level enablement and versioned selection mechanism is pending.
6. **Legacy operational paths:** `PIB_RESEARCH_CONFIGURATION`, legacy research approval envelopes, DEV-only portfolio restrictions, and the local financial ledger are not yet migrated to this sole DB control plane. They are not safe to bypass ad hoc; keep the established authorization, privacy, source-rights, evaluation and operation-integrity invariants.
7. **Testing:** No Ruff, mypy, TypeScript/Vitest, PostgreSQL migration/integration, Dapr, browser or hosted CI has run for this branch. No independent security/reconciliation review has occurred.
8. **Operator IAM:** The platform identity service must actually issue trusted ADMIN or OPERATOR roles to intended accounts. No new IAM grants/roles have been provisioned or tested.

## Required before merging

- Complete the missing 1–6 through current architecture and contracts. Keep automatic paid dispatch disabled/zero budget on missing or unavailable DB state; do not add parallel environment-variable approvals.
- Test real signed authentication plus foreign-user denials, CSRF/no raw credentials, version conflicts, audit and migration grant/readiness.
- Test disabled state before any external dispatch for all seven search operations plus models; approved state with fake transports and exact provider usage, concurrent budget contention, duplicates, retries, timeout/ambiguous charges, revocation between offer/dispatch, and restart persistence.
- Independently review provider-specific pricing, rights, source validation, secrets, and financial admission. Preserve prior historical ledgers and receipts without retroactive mutation.
- Run isolated Docker TEST, FAST, integration and browser; only then submit a reviewed PR with explicit hosted cost authority. Real live model/search operations require a separately scoped and budgeted study.

**Current milestone is a guarded implementation scaffold, not operator-ready full activation.**
