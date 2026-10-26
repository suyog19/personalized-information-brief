# Provider Administration v0.1

Issue #129 adds the separately versioned [LLM provider selection extension](llm-provider-selection-v0.1.md).
It supersedes the seven-provider enumeration, flat model listing and OpenAI-only
execution boundary below. The financial and credential authority boundaries remain intact.

Owner scope: 21 October 2026, including the subsequent decision to defer the
financial model. This supersedes the operational prototype in migration 0041.
It does not change canonical intent, publication authority or financial policy.

## Administrative surface

Exactly seven PostgreSQL records: OpenAI, Exa, Tavily, Parallel, Brave, Perplexity
and Firecrawl. Each has `enabled=false`, `budget_usd=0`, and initially
`model_id=null`. Only OpenAI accepts a model identifier. The existing adapter's
currently supported selection is `gpt-6-sol`; there is no model registry.
Brave Web and News use the same provider setting.

**Budget — not yet enforced.** The amount is stored configuration for future
implementation. Zero does not prevent a call authorized by existing financial
controls. Increasing it grants no financial authority. There is no new money
reservation, settlement, spending API, counter, budget hierarchy or release path.
Existing campaign ceilings, programme reservations, Runtime limits, uncertainty,
full-activity serialization, owner checks and terminal proofs remain in effect.
Historical financial evidence is neither reset nor migrated into a new ledger.

`GET /api/v1/admin/providers` returns `items` and `supported_models`.
`PUT /api/v1/admin/providers/{provider}` accepts exactly:

```json
{"expected_version":0,"enabled":false,"budget_usd":"0","model_id":null}
```

Budget accepts a finite nonnegative decimal, up to USD 1,000,000 and twelve decimal
places (input/storage bounds, not spending authority). Enabled is a strict JSON
boolean and expected_version a nonnegative integer. Unsupported models, model
selections on search providers, credentials and unknown fields are rejected.
Updates lock the provider record, reject stale versions with 409, and append an
immutable audit entry in the same transaction. Failed audit means failed update.
Version, actor and timestamp are metadata, not additional administrative settings.
Migration 0043 and the final Docker bootstrap transaction restrict the application
login to SELECT and six non-identity UPDATE columns on this configuration table.
Obsolete control/usage tables are read-only; audit permits SELECT/INSERT only.
See the [privilege correction evidence](../implementation/provider-administration-privilege-correction-v0.1.md).

Every request authenticates through Platform IAM `/me`; only current active
`ADMIN` membership allows administration. Invalid/inactive sessions return 401;
authenticated non-admins return the existing non-disclosing 404. Responses are
`private, no-store`. Roles are transient and do not change durable owner equality,
hashing or serialization. Browser role claims cannot grant authority.

## Execution boundary

`DatabaseControlledOpenAI` reads current PostgreSQL enablement/model selection
and rechecks before each actual SDK attempt. Missing configuration, database,
credential or selected model fails closed. The selected model remains local to
the attempt; existing run versions and retained results are never rewritten.
Research/evaluation expectations still pin their historical model. Existing
Standard/cache modes, timeouts and financial wrappers remain binding.

Local and non-local application startup, independent research composition, the
shared configured-model factory and the composer evaluation factory use this
boundary. SDK clients remain confined to adapters. Standalone historical study
scripts/evidence retain their separately authorized, frozen execution gates;
this increment neither updates their grants nor runs them.

The Research catalogue refreshes current database enablement for every decision.
Each paid discovery attempt checks it again. No per-operation Admin switches
exist. Inspection remains governed by original-source rights, not by the
availability of an unrelated discovery provider. Credentials continue to come
from provider-specific process environment variables, never database/UI fields.

## Bounded discovery-authority extension

Existing Exa `discovery_rights` and `discovery_mode` remain historical Exa
permission inputs. They do not enable a provider in PostgreSQL. Missing, malformed,
expired or revoked Exa authority denies Exa without invalidating other licensed
providers or original inspection. Malformed original files remain untouched.

An optional `provider_discovery_authority` map supplies the five other families'
existing adapter inputs. Empty maps are omitted from serialization, preserving
legacy configuration serialization. Keys are `tavily`, `parallel`, `brave`,
`perplexity`, `firecrawl`; each value follows
`provider-discovery-authority-v0.1`:

```json
{
  "version":"provider-discovery-authority-v0.1",
  "rights":{
    "rights_ref":"<existing-authorized-account-rights-reference>",
    "expires_at":"<approved-UTC-timestamp>",
    "retention_until":"<approved-UTC-timestamp>",
    "allow_query_submission":true,
    "allow_metadata_retention":true,
    "allow_metadata_display":true
  },
  "tariff_ref":"<existing-authorized-tariff-reference>",
  "max_cost_usd":"<existing-adapter-exposure-bound>",
  "cost_per_unit_usd":"<authorized-USD-per-request-or-credit>"
}
```

Placeholders are explanatory, not a deployable grant. No entitlements or prices
are supplied by default. The maximum is the existing adapter's bounded tariff
exposure, not a new administrative budget. Brave/Perplexity require a pinned
request price; Firecrawl requires a pinned USD/credit price and `creditsUsed`.
Tavily/Parallel retain their documented usage semantics. Perplexity Fast uses the
existing optional `fast_tariff_ref`/`fast_cost_per_unit_usd` pair. A missing pair
leaves Fast unavailable while preserving Web. Invalid records isolate that family.

Grants must cover the programme lifetime, query submission, metadata retention
and display. Brave needs its own account-specific storage rights: Exa's licence
never implies Brave rights. Missing credentials/authority deny only that family.
All newly wired paid operations remain within existing programme/Runtime funding;
shared conversation and personalized programmes that exclude paid discovery do
not acquire it by enabling a provider.

New authority maps are fingerprinted in the run's version envelope. Each adapter
revalidates the exact originally composed grant/tariff, so edited or revoked
authority cannot silently upgrade an in-flight run. Existing exact Runtime
version compatibility also fences restarts with changed authority. Candidates
remain discovery metadata; original inspection and independent publication vetoes
are unchanged. No successful synthetic receipt constitutes live quality evidence.
