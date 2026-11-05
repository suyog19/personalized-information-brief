**Superseded activation details:** see [basic capture/research runtime corrections](private-cloud-basic-runtime-fixes.md). Private basic mode now uses ledger + research configuration without the unrelated brief-conversation binding; old candidate pins are not adopted. The earlier design below is retained as review history.

# Private cloud-dev local identity and live-provider candidate

Owner-approved scope: private single-developer cloud-dev, OpenAI and Exa,
$10 total verification exposure. This candidate is not merged or deployed and
is not evidence of live end-to-end acceptance. Base main is
`3a6a9c952140c9e0ff95644523fdc006954bb6bc` (#145 increment A / #146).
No frontend source changes are included.

## Private activation and composition

`up --private-cloud-live --live-providers` requires explicit `--ledger`,
`--financial-binding`, and `--research-config` on each startup. Platform IAM
cannot be combined with this exception. Defaults remain simulated. Production
and shared entrypoints reject developer configuration. Both published ports
remain loopback-bound; do not publish or forward this login publicly.

The dedicated bootstrap opens a scoped composition context only after validating
the campaign, PrivateCloudIdentity and the exact funded LocalAcceptanceBudget
wrapper. Its underlying OpenAI provider must use Standard pricing, disable cache
writes and pin the supported model. Product and research factories reject an
environment-only opt-in, an absent/mixed model, a missing dispatch guard, or a
mixed identity/authorization object. The context is cleared on exit. No factory
may fall through to a separately constructed, unwrapped provider in private mode.

Local Admin retains configuration screens; Local User alone can start funded
activities. Installation identities and repository ownership remain distinct.
Existing consent, rights, provider controls, publication vetoes, single-attempt
accounting and outstanding holds remain binding. AWS is unnecessary in this mode;
ordinary Platform IAM paths and #145's ordinary real-IAM acceptance remain unchanged.

## Combined exposure through immutable allocations

The previous hardcoded $8/$2 split is removed. Choose positive, immutable model
and research allocations whose sum is **at most $10**, for example $7/$3 or $9/$1.
This is conservative partitioning for one verification campaign, not a freely
shared pool or permanent product budget policy:

- LocalAcceptanceBudget bounds every model call, including privacy and research.
- One immutable ResearchProgram bounds all research model/tool exposure under
  the existing global PostgreSQL programme lock, across owners.
- Research model fees are counted in both allocations. No transfer of unused
  headroom, automatic refill, settlement replay, reserve release or reset is added.
- Existing ambiguous/failed reservations remain held. Neither allocation may be
  advertised separately as the inclusive $10 allowance.

The model ledger additionally contains `private_cloud_campaign`, with
`version=private-cloud-campaign-v0.2`, exact installation `instance`,
`research_fingerprint` of the full ResearchConfiguration JSON model dump,
`binding_fingerprint` of the ConversationFinancialBinding JSON model dump, and
matching decimal-string `model_ceiling_usd` / `research_ceiling_usd`.
Use the existing `fingerprint` function. All approval references must match.
The bound owner must be this installation's Local User and the model OpenAI
`gpt-6-sol`. Additional provider-discovery authorities are rejected.
Missing/mismatched pins fail closed. A normal configuration swap cannot introduce
a fresh programme allowance. Pins do not protect privileged deletion or rewriting
of accounting files; such actions remain prohibited recovery/funding operations.

Campaign validation occurs on startup, composition and under the existing model
dispatch lock before reservation/external execution. Research retains current
rights checks and global programme admission. The conversation binding's
`paid_non_model_tools=False` describes its model-only allowance; the separate
pinned research allocation funds Exa under this explicit exception.

## Verified published tariff scope — 5 November 2026

[Exa pricing](https://exa.ai/docs/admin/pricing) lists $7/1,000 `auto` requests
with up to ten results. Extra results and AI summaries cost more.
[Search request reference](https://exa.ai/docs/reference/search) describes the
separate result-count and contents options. PIB's exact wire shape contains only
query, `type=auto`, and `numResults<=10`; it requests no contents, synthesis or
other paid features. The adapter now refuses to advertise or dispatch an attempt
with a non-finite reservation or one below $0.007. Runtime still reserves the
advertised amount before dispatch. A reported overrun remains a known charge and
stops continuation; missing usage remains ambiguous, retaining the existing hold.
It is not valid to use post-dispatch detection as the initial spending gate.

[OpenAI's GPT-6 Sol model page](https://developers.openai.com/api/docs/models/gpt-6-sol)
lists Standard input/output rates of $2/$10 per million tokens, cache writes at
$2.50, long-context multipliers of 2x input/cache and 1.5x output, and a 10% regional
premium. Conservative private campaign ceilings must therefore be at least
$5.50/$16.50 per million input/output tokens, including these premiums even though
this mode requires the global default endpoint and Standard/no-cache-write provider.
Binding, programme and ledger ceilings must agree; provider/model pins are checked.
Fast/auto service tier, hosted tools, alternate model IDs and custom endpoints are
outside this reviewed private scope. No provider account was queried or changed.

Published prices do not establish an account's contract or billing configuration.
Before paid execution verify that the actual account tariff is no higher than
these approved ceilings and that these published schedules are still current.
If that cannot be established, keep live calls disabled. No credential validation
or paid reconnaissance call is authorized by reading the public tariff pages.

## Remaining operator and deployment gates

No campaign ledger, programme, source licence/retention authority or tariff grant
is fabricated or installed by implementation. Credential and network changes
require separate action-time approval. The current launcher intentionally strips
host provider variables and uses encrypted storage; published host variables do
not automatically reach the runtime. Do not import credentials automatically.

Candidate Docker/UI smoke uses actual candidate auth/API modules with fixture
storage, no provider transport and a disposable loopback web endpoint. It does
not establish full Runtime/Dapr bootstrap, funded execution or live semantics.
The current cloud-dev installation still serves the older simulated build.
Independent re-review and owner deployment approval remain required before release.
The legacy signed research-preflight CLI remains IAM-specific, not a private
runtime dependency. There is no dependency on the owner's computer. Persistence
after cloud task teardown remains unverified.
