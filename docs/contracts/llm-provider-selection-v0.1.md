# LLM provider selection v0.1

Issue #129 extension to Provider Administration v0.1, 26 October 2026. Applies to
the integrated development application. No canonical semantics, Agent #1 prompt,
publication authority, source rights, consent, retention or financial authority changes.

## Configuration and authority

The eight provider identities include separate `openai` and `anthropic` LLM rows.
Anthropic Web Search is not registered or enabled. Catalog
`llm-catalog-2026-11-18-v2` allows `gpt-6-sol`, `gpt-6.1-sol`, and
`gpt-6.2-sol` for OpenAI and `claude-sonnet-5-5` / `claude-opus-5-5` for Anthropic. Catalog entries are supported
API identities, not quality-equivalence claims or account-access guarantees.

`GET /api/v1/admin/providers` returns `items`, provider-keyed `supported_models`,
`catalog_version`, and `active_llm` (provider, version, actor, timestamp).
The existing batch PUT additionally accepts:

```json
{"updates":[],"active_llm":{"provider":"anthropic","expected_version":0,"expected_provider_version":0}}
```

Provider patches retain their own expected versions and independent settings.
Selection also checks the target provider's observed version, so a concurrent model
edit cannot silently activate a different model from the one the administrator saw.
Selection and all submitted settings commit with their immutable audits in one
PostgreSQL transaction. Selection-only batches are valid. Empty batches, duplicate
providers, arbitrary models and crossed provider/model combinations are rejected.
The singleton selection row is not insertable, deletable or identity-editable by
the application role. ADMIN authorization, optimistic concurrency and no-store
responses remain mandatory. Migrations 0050/0051 preserve OpenAI settings, select
OpenAI initially, and create Anthropic disabled, unselected and unfunded.

An administrator may save an unready selection. This does not enable dispatch:
disabled providers, absent models, unavailable credentials, incompatible run pins
or inadequate tariffs fail closed with bounded non-secret codes. The UI shows
enablement, model and credential readiness separately. Budget remains informational.

Credentials use the existing SecretStore and revision/audit workflow. SQL settings
save before independent credential operations. Partial or uncertain saves require
reconciliation. Environment credentials remain non-editable; encrypted DEV storage
never falls back to the environment. No plaintext credential enters SQL or receipts.

## Attempt and version boundaries

`DatabaseControlledModel` obtains a fresh joined selection/settings snapshot for
each raw attempt, validates the owning ModelBinding or explicit programme pin,
resolves that provider's current credential, and revalidates the complete snapshot
before constructing the external attempt. There is no selector cache or failover.
Final successful revalidation is attempt admission; an already admitted attempt
may finish while an administrator changes configuration. Later attempts revalidate.

New generic intent and learning admissions resolve current provider/model versions.
Attempt-local context carries that immutable pair and the caller's tariff ceilings
through nested guards. Existing research, recurring, conversation and evaluation
programmes retain their exact grants and pins. A switch never transfers their
funding authority: incompatible work stops with VERSION_INCOMPATIBLE before SDK
dispatch. A fresh separately approved programme is required for a different pin.

Already dispatched attempts retain their original receipt identity even if selection
changes before persistence. Receipt/checkpoint compatibility still checks every
other deployed contract. Subsequent steps and SDK attempts cannot use a stale pair.
Historical records, operation IDs, fingerprints and reservations are not rewritten.

### Academic Demo model selection v0.1

The owner approved using each Academic Demo installation's existing allowance
for the enabled OpenAI model selected in Administration when its standard input
and output rates fit the programme's existing tariff ceilings. The approval
covers localhost and the `pib-dev` Academic Cloud Demo, which uses the dedicated
HTTPS origin and proxy configuration. The model saved at setup is the initial
selection and remains part of the original programme fingerprint. For new work,
the active Admin selection supplies the runtime model identity. The original
programme and source witness continue to govern Research and retain their
original identity, expiry, and accounting limits.

New Intent Formation and Research admissions record the exact provider/model
in their version envelopes. The existing attempt gate rechecks the selection.
An attempt admitted before a switch can finish with its original attribution.
Further attempts on the old model stop while the selection differs. Exact
research command replays recover the original admission. New monitoring plans
use their assessment's model version. Existing plans require a matching model
selection to dispatch. The Platform DEV application and other funded programmes
continue to use their own approved model requirements.

## Anthropic wire schema v1

The owner explicitly approved a versioned wire projection with full local validation
in the issue #129 implementation conversation on 26 October 2026. This is a schema
representation approval, not live semantic acceptance or spending approval.

`anthropic-wire-schema-v2` preserves closed object structure and required fields
outside explicitly JSON-encoded subtrees. Historical v1 receipts remain unchanged.
Unsupported scalar/array constraints move to schema descriptions and remain binding
in the original Pydantic type. Open JSON objects, unconstrained JSON and recursive
values travel as explicitly JSON-encoded strings and are decoded once. Version 2
also encodes nullable object/array unions this way to reduce grammar branching;
their original schema and reachable definitions remain in field descriptions.
Unused provider grammar definitions are pruned, never domain fields or validators.
The research synthesis grammar drops from 16 expanded unions to two; provider
acceptance remains a live evidence gate, not an inference from that reduction.
The adapter
validates the projected shape, screens decoded content for credential echoes, then
validates against the original exact type. Unknown fields and invalid original
constraints fail; no rejected output becomes a finding or published artifact.

Optional ModelSchemaEvidence records projection version and SHA-256 of domain and
wire schemas. The operation fingerprint, pre-dispatch attribution, retained response
and local allowance receipt bind this evidence. The existing domain schema generator
is unchanged. Registered provider wire capabilities contain no SDK types and do not
select a provider. Reservations use the larger serialized domain/wire schema size,
including existing input/output bounds. Provider acceptance of each production wire
schema remains a separately authorized live gate under core invariant 20.

## Transport and accounting

Anthropic uses the existing HTTPX dependency and first-party Messages API, one
request, explicit timeout, zero transport retries and no redirects, tools, cache
breakpoints, fast mode or endpoint override. Adaptive thinking remains provider
specific; reasoning-token counts are not invented. Output token bounds include
provider reasoning. Refusal, truncation, bad schema, key/permission denial, rate
limit, timeout and network failures use existing PII error categories.

Standard global reference tariffs verified on 26 October 2026, USD per million:

| Provider/model | Input | Output | Cached read |
| --- | ---: | ---: | ---: |
| OpenAI gpt-6-sol | 2 | 10 | 0.20 |
| OpenAI gpt-6.1-sol | 2 | 10 | 0.10 |
| OpenAI gpt-6.2-sol | 2 | 10 | 0.10 |
| Anthropic claude-sonnet-5-5 | 2 | 10 | 0.10 |
| Anthropic claude-opus-5-5 | 4 | 20 | 0.20 |

Sources: [OpenAI model/pricing](https://developers.openai.com/api/docs/models/gpt-6-sol),
[Anthropic prices](https://platform.claude.com/docs/en/about-claude/pricing),
[model catalog](https://platform.claude.com/docs/en/models/overview), and
[structured-output limitations](https://platform.claude.com/docs/en/build-with-claude/structured-outputs#json-schema-limitations).
These are reference facts, never approval to spend. Existing OpenAI Standard/cache
options and caller accounting remain unchanged. OpenAI long-context, regional and
processing-tier modifiers still require the matching approved tariff.

Bound attempts require finite input/output ceilings covering their selected model's
reference rates before dispatch. Anthropic's normalized input count includes ordinary and
cached input; known standard fees retain the cache split. Unexpected cache writes,
changed response model or unverifiable usage retain unresolved exposure and withhold
output. Cache counts and namespaced provider effort are retained in usage receipts;
reasoning counts remain unknown when not reported. Known usage on rejected/refused/truncated output survives without content.
Existing programme/Runtime/allowance reservations, inclusive ceilings and uncertainty
rules remain authoritative; this extension does not release uncertain reserves.

Standalone `configured_model` callers selecting Anthropic must explicitly supply
`input_price_usd` and `output_price_usd`, or configure both
`PIB_INPUT_TOKEN_PRICE_USD` and `PIB_OUTPUT_TOKEN_PRICE_USD` in USD per token.
Missing, non-finite or below-reference rates fail before dispatch. An inherited
owning binding cannot be replaced or repinned by this bootstrap path. Legacy
unbound OpenAI callers retain their existing behavior. Configuring a tariff grants
no funds or permission to call a provider.

Failure evidence carries optional cache-read/cache-write token counts and namespaced
provider effort when known, including content-free local allowance receipts.
Absent fields remain omitted from historical-compatible serialized evidence;
retaining these details does not settle a reservation or release exposure.

Catalog/price changes require an explicit version, reviewed model capabilities and
tariff evidence, migration updates where needed, and new provider-schema acceptance.
Retired or inaccessible models fail closed. Never substitute another model or
rewrite historical versions. There is no automatic catalog refresh or model fallback.

## OpenAI Sol catalog extension — 18 November 2026

The backend-only catalog extension introduces `gpt-6.1-sol` and `gpt-6.2-sol`
in the supported OpenAI model list. The existing Admin UI reads
`supported_models` from `GET /api/v1/admin/providers`; no frontend model list
is changed or independently hardcoded. Existing saved model selection, provider
enablement, credentials, budget, immutable programme model pins and historical
receipts remain untouched. Selecting a different model for *new* work does not
repin an in-flight or previously approved Research programme.

Both API model IDs support the Responses endpoint and structured JSON outputs.
Standard short-context global reference rates (USD per million input/output)
are **2 / 10** for both, matching the existing Sol floor. Their cached-input
reference rate is **0.10**, compared with 0.20 for original `gpt-6-sol`.
This adds those two entries to the existing reference price table but does not
change pre-existing rates or the `llm-standard-global-2026-10-26-v1` tariff
identity; reference entries do not authorize spending. Standard short-context
bounds apply; long context, regions, caching writes or different service tiers
still need appropriate approved rate limits and financial controls.

Sources checked 18 November 2026:
[OpenAI model comparison](https://developers.openai.com/api/docs/models/compare?model=gpt-6.1-sol),
[GPT-6.2 Sol](https://developers.openai.com/api/docs/models/gpt-6.2-sol),
[API pricing](https://developers.openai.com/api/docs/pricing), and
[GPT-6.2 migration guidance](https://developers.openai.com/api/docs/guides/latest-model).
The 6.2 guidance describes a change in treatment of top-level Responses
`instructions`; this catalog addition does **not** assert identical prompt
behavior or semantic quality. A funded, independently approved schema and
semantic acceptance run is required before declaring either model production-ready
for PIB's actual briefs. No model switch, paid provider test or deployment is
implied by adding catalog entries.
