# Sandbox and finite first-tranche readiness

2026-10-12. This is the execution-readiness follow-up to accepted public/offline
foundation PRs #68/#69. Original evidence and proposals remain dated and unchanged.
Only the subsequently authorized AI Studio project/key setup was performed.
No model, retrieval, indexing, Search, hosted catalog or quota-consuming workload
was run. Paid billing remains disabled. Production PII and unrelated project
resources were not modified.

## Verified setup

Windows user-level GEMINI_API_KEY was present; GOOGLE_API_KEY was absent. A default
Free-tier project/key appeared in AI Studio's imported-project list. Its role and
exact relation to the existing environment key were not inferred or reused.
The user selected the current authenticated account and a dedicated variable.

Created **PII Atlas Google Research** and the dedicated **PII Atlas Google research
v2** authorization key. Exact copied-key-to-user-variable equality was checked
without printing it. **PIB_GOOGLE_ATLAS_API_KEY** is present at Windows user scope;
existing GEMINI_API_KEY is preserved, GOOGLE_API_KEY remains absent, clipboard
cleared. Exact project identifiers live only in the gitignored local setup record;
no key is stored in that file or in either PR.

The first unused Atlas key appeared in tool output because new `AQ.` auth-key
format was not covered by the original redactor. With explicit user approval it
was deleted and verified absent, then replaced. The replacement secret-bearing
dialog was not emitted or photographed. Redaction now covers both `AQ.` and
`AIza` formats, with a deterministic regression test. Neither key made an API
workload request. No assertion of instantaneous provider revocation propagation
was obtained by exercising the deleted key.

Minimum setup is now met: authorized account, isolated project, project-associated
credential and observed Free tier. API key UI shows **Set up billing**, and the
dedicated Rate Limit page also shows Free tier. No payment page, billing upgrade,
prepayment or auto-reload setting was changed. New AI Studio auth keys bind service
account identity and restrict Gemini API by documented default; exact IAM
permissions were not independently audited through Cloud APIs.

## Account-specific model observations

Read-only AI Studio metadata was explicitly selected for the dedicated project:

| UI label | RPM | TPM | RPD | Meaning |
| --- | --- | --- | --- | --- |
| Gemini 3.5 Flash Lite | 15 | 250,000 | 500 | Selected model family has advertised nonzero Free-tier quota |
| Gemini Embedding 1 | 100 | 30,000 | 1,000 | Advertised embedding quota; exact File Search import acceptance unexecuted |
| Gemini 2.5 Flash | 5 | 250,000 | 20 | Advertised nonzero quota, not a guarantee that the legacy model accepts a request |
| Gemini 2.5 Search grounding family | — | — | 1,500 | UI family limit differs from generic published Free allowance; not an invoice/fee promise |
| Gemini 3 Search grounding family | — | — | 0 | No usable Free-tier Search grounding allowance shown |

The UI is a nonbillable account observation, not execution evidence. It lists model
families, not an accepted exact version/tool request. Public 2.5 model docs say
access is limited to prior active users and recommend newer models for new projects.
The UI's positive 2.5 quota leaves a specific rollout/entitlement uncertainty;
neither signal is silently discarded. Use `gemini-3.5-flash-lite` for the owned-data
proposal; provider acceptance remains the subject of the first approved experiment.

## Costs and Search decision

Published standard text rates: Gemini 3.5 Flash-Lite $0.30 input/$2.50 output per
million tokens, including thinking; selected text embeddings $0.15/million. URL
and retrieved File Search content count as input. Managed File Search storage and
query embeddings are free by documentation; indexing/model meters remain explicit.
Free-tier prices do not authorize quota consumption.

Model maxima are 1,048,576 input/65,536 output. Dispatch proposal requests one
candidate, maxOutputTokens=1024 and MINIMAL thinking; reserve full native maxima
as additional conservatism: $0.4784128 rounded to **$0.50 per generation**. Tiny
owned content is fixed separately. These bounds rely on selected native model/token
tariff, not timing out the client or assuming zero thinking. Unmodeled multi-step
agent/model loops are excluded.

Gemini 2.5 grounding's $35/1,000 **grounded prompts** establishes a finite tool-fee
bound for a fixed request count, conditional on real legacy entitlement. Hidden
internal query count need not be capped to bound that per-prompt fee. It remains
unbounded/unknown as a technical observation. For Gemini 3, $14/1,000 internal
queries plus no published query maximum does **not** establish a finite whole-call
grounding cost from maxOutputTokens or “search once” instructions. New-model Search
grounding is excluded; legacy grounding is separately excluded pending entitlement
and evidence/display rights, rather than mislabeled financially unbounded.

Current billing docs describe minimum $5 prepayment, optional auto-reload,
experimental project caps and tier account caps. Prepay and project caps allow
approximately ten-minute billing latency/overages. They are not hard $5 barriers.
None is activated or needed for the current Free-tier owned-data proposal. Switching
plans can affect other linked projects; no such account-wide operation is proposed.

## Exact basket and remaining gates

The independent POC now preserves v0.2 owned fixtures, request bodies, tariff
calculation and integrity manifest. Two generation calls maximum: one owned URL,
one File Search retrieval; separate tools/requests. One store, three ASCII text
fixtures, explicit embedding model, three imports with 200-token chunks/zero
overlap, metadata category filter and topK=2. Twelve bounded import polls and
sixteen cleanup/absence calls are reserved; entire provider basket <=42 requests,
no retries/fallback or agent continuation. Thirty-minute resource lease.

Allocation: URL $0.50, retrieval $0.50, indexing $0.01, cleanup/contingency $3.99,
**$5 gross ceiling**, zero assumed discounts. Authorized workload/spend remains
**zero**. No generic permission to spend the unused contingency on other operations.

The HTML is locally prepared under a content-hash filename, with no external
assets/scripts/links; nothing is published. The URL sub-basket needs approved
owned public HTTPS hosting and exact origin binding. File-only execution can be
considered independently, but still needs explicit workload approval, frozen
project/returned-handle ownership rules, exact text/embedding bound acceptance
and an independently running cleanup worker before creation. No second key or
production identity is needed for that worker; it can use the same dedicated
credential with separately reserved cleanup capacity and durable ownership state.

## Rights admission

Synthetic prompts do not waive grounding output restrictions. Search-grounding
terms restrict automated collection/analysis, copying source links and retention;
private evidence storage is not a general exception. Display/chat exceptions are
purpose-limited and do not establish Atlas corpus publication rights. Grounding
output/URLs/excerpts are excluded from the first tranche. Owned URL/file inputs
avoid third-party excerpts; reviewed sanitized evidence can preserve owned facts
and model structure. Optional private owned-data raw evidence has a seven-day
local retention policy, not a provider erasure guarantee. Unpaid inputs/outputs
may undergo improvement and human review; no private/personal content is allowed.

## Independent historical CI correction

[PR #70](https://github.com/suyog19/personalized-information-brief/pull/70) verifies
all 46 original artifact hashes against today's checkout, anchors the manifest to
the immutable October 10 capture commit, then runs the exact original verifier and
every original assertion in a detached historical worktree. Seven tamper/scope
regression tests and Windows/Linux checks pass. Original verifier, workflow,
manifest and evidence bytes remain untouched. Retiring the dated workflow trigger
or required-check registration is a separate repository-settings decision;
it was not performed or hidden as a passing old check.

## Evidence links

Targeted public-source receipts are in
[readiness sources](readiness-20261012/sources.json); no broad inventory rerun.
Official [2.5 model](https://ai.google.dev/gemini-api/docs/models/gemini-2.5-flash),
[3.5 model](https://ai.google.dev/gemini-api/docs/models/gemini-3.5-flash-lite),
[prices](https://ai.google.dev/gemini-api/docs/pricing),
[grounding](https://ai.google.dev/gemini-api/docs/google-search),
[billing](https://ai.google.dev/gemini-api/docs/billing),
[key setup](https://ai.google.dev/gemini-api/docs/api-key),
[File Search](https://ai.google.dev/gemini-api/docs/file-search),
[URL Context](https://ai.google.dev/gemini-api/docs/url-context) and
[terms](https://ai.google.dev/gemini-api/terms) support the dated reasoning above.
