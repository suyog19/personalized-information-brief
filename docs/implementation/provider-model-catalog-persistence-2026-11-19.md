# Provider model selection persistence correction

## Problem and evidence

The existing `llm-catalog-2026-11-18-v2` advertises OpenAI `gpt-6-sol`,
`gpt-6.1-sol` and `gpt-6.2-sol`. The classic Administration screen submits a
model-only versioned patch through the existing provider batch endpoint.
Migration 0050's database constraint accepts only `gpt-6-sol` for OpenAI, so
PostgreSQL rejects the other two advertised selections and rolls back the save.
The retained demo's constraint and unchanged provider audit confirmed this
mismatch; no live configuration write or provider call was used to diagnose it.

## Correction and compatibility

Append-only migration 0063 aligns the closed database constraint with that
existing catalog. Anthropic selections, null/unselected models and rejection of
model selections on search providers retain their existing behavior. `NOT VALID`
preserves historical stored selections without rewriting them; all new writes
must satisfy the constraint. Existing migrations are unchanged.

This is configuration persistence, not spending authorization. The application
still checks provider enablement, credentials, selected versions, programme/model
compatibility and financial authority before execution. In particular, the
retained Academic Demo programme remains pinned to OpenAI / `gpt-6-sol`.
Saving another model does not rebind that programme or authorize paid execution;
the existing readiness guard blocks incompatible execution. No programme,
allowance, tariff, consent, credential, permission or retained run is changed.

## Verification

The new PostgreSQL regression failed against the previous schema at the model
patch, reproducing the constraint rejection. It passes after migration 0063 on
both fresh and retained-upgrade databases using the actual non-owner `pii_app`
login. It exercises every advertised model, separate-instance readback, model
clearing, stale-version rejection, provider audit and database rejection of
unsupported/provider-mismatched models. Upgrade checks preserve historical
settings and migration markers; active-provider selection, credentials, capability
settings, programmes and financial records remain unchanged.

A classic UI regression cycles `gpt-6-sol` -> `gpt-6.1-sol` -> `gpt-6.2-sol` ->
`gpt-6-sol`, checking model-only versioned requests, readback after remount,
unchanged enablement/budget, and no credential or active-provider submissions.
The existing Playwright administration fixture repeats that cycle against the
built classic UI, real ProductAPI and isolated PostgreSQL, reloading and signing
in after every save. The fixture also retains its actual application restart,
Anthropic configuration and unauthorized-user checks. No provider calls occur.

Local evidence on Windows, Python 3.11.9 and isolated PostgreSQL 17.6:

- Classic UI: `npm test -- --pool=vmThreads`: 214 passed; `npm run build`: passed.
- Browser: `npx playwright test provider-admin.spec.ts --workers=1`: 1 passed,
  using `PIB_TEST_PYTHON`, `PYTHONPATH`, `PIB_TEST_POSTGRES_DSN` and bundled Chromium.
- Targeted pytest: 121 passed, 1 skipped across six provider/active-LLM integration
  modules and seven provider/security/configuration unit modules. The two new
  fresh/retained-upgrade cases passed. The existing encrypted credential-storage
  integration case requires Linux and was skipped on Windows. Existing tests
  using `asyncio.run` used a process-local Windows selector event-loop policy.
- Ruff lint and format checks passed across the repository.
- `mypy --platform linux src`: passed (331 source files). Native Windows mypy
  reports 51 errors for existing Unix-only APIs in eight unchanged modules.

These are configuration/control-path checks, not real-model quality or paid
execution evidence. Full Dapr/runtime integration and real macOS checks were not
run locally; the required latest-head Foundation gate remains the merge gate.

## Rollout

This development change is not applied to the retained demo. After review/merge,
use the supported stopped/idle managed `pib-local.py update` workflow to apply
the append-only migration, preserving the installation and all volumes. Do not
edit SQL in the retained database or amend programme/funding settings to make a
different model executable.
