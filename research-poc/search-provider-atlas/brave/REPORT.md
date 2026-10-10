# Brave capability verification — sealed first tranche

Date: 2026-10-10 (Asia/Calcutta). Provider research only. No PII application,
Runtime, UI, migrations, production settings or semantic evaluation changed.
This branch is independent of [documentation PR #56](https://github.com/suyog19/personalized-information-brief/pull/56).

## Outcome and accounting

Twelve real REST requests were sent once each: ten returned HTTP 200; Autosuggest
and Spellcheck returned HTTP 400 with `OPTION_NOT_IN_PLAN`. Two local MCP sessions
captured actual initialization and tools/list. The Web tools/call returned an
error **before provider dispatch**, because the external network policy expected
a URL without three Zod-inserted defaults. Successful MCP search execution remains
**unverified**. No HTTP MCP listener, paid retry, Answers call, summarizer call,
stablecoin payment or other provider execution occurred.

| Accounting measure | USD | Qualification |
| --- | ---: | --- |
| Brave overall authorization | 0.3000 | Separate from Exa, Parallel and PII budgets |
| First tranche ceiling | 0.1500 | Now sealed |
| Permanent reserved exposure | 0.1120 | All holds retained, including rejected and locally blocked calls |
| Tariff estimate for ten successful REST requests | 0.0500 | Published fixed rates, not invoice evidence |
| Tariff estimate counting both rejected REST requests | 0.0510 | Rejection billability unverified |
| Original full planned tariff estimate | 0.0560 | Includes MCP request that never reached the provider |
| Unused first tranche headroom | 0.0380 | Sealed; unavailable for automatic dispatch |
| Remaining second tranche | 0.1500 | Not consumed or automatically authorized |

The [published pricing](https://api-dashboard.search.brave.com/documentation/pricing)
lists Search at $5/1,000 requests and query assistance at $5/10,000. Reservations
are twice these fixed rates. No credit, free allowance, rejected-request refund or
balance assumption reduces exposure. Actual invoices, prepaid debit, taxes and
account-specific tariff are **unreconciled**. Responses exposed rate-limit headers,
not monetary usage receipts. The $0.1120 is a conservative retained exposure, not
a demonstrated provider charge or provider-guaranteed invoice cap.

The append-only [ledger](evidence/budget-ledger.jsonl) contains 14 reservations,
14 outcomes and a final seal. The authoritative cross-worktree copy lives under
`%LOCALAPPDATA%\PII-Research-Budgets\brave-atlas-2026-10-10\ledger.jsonl`.

## Actual REST evidence

Every row links its actual human-readable record. Adjacent request.json,
response.json and manifest.json hold exact sanitized synthetic inputs, observed
structure, hashes, UTC timestamps, latency, error IDs, redaction notes and ledger
links. Latency is one observation, including transport overhead.

| Operation | Observed outcome | Returned representation | ms |
| --- | --- | --- | ---: |
| [Web](evidence/BRV-REST-web/response-readable.md) | 200 | 3 web entries | 1202.85 |
| [site operator](evidence/BRV-REST-web-filtered/response-readable.md) | 200 | 3 web entries; 1 URL fingerprint shared with baseline | 1102.05 |
| [freshness=py](evidence/BRV-REST-web-freshness/response-readable.md) | 200 | 3 web entries; no URL fingerprint shared with baseline | 1420.85 |
| [inline Goggles](evidence/BRV-REST-goggles/response-readable.md) | 200 | 3 web entries; 1 URL fingerprint shared with baseline | 1136.73 |
| [LLM Context GET](evidence/BRV-REST-llm-get/response-readable.md) | 200 | 2 generic sources, 7 chunks, enriched source map | 1114.39 |
| [LLM Context POST](evidence/BRV-REST-llm-post/response-readable.md) | 200 | Same retained shape and content fingerprints as GET | 1108.02 |
| [News](evidence/BRV-REST-news/response-readable.md) | 200 | 3 entries with age/page_age, profile, thumbnail and meta_url | 1012.57 |
| [Images](evidence/BRV-REST-images/response-readable.md) | 200 | 2 entries with properties, thumbnail, source, confidence and page_fetched | 1256.80 |
| [Videos](evidence/BRV-REST-videos/response-readable.md) | 200 | 2 entries with nested video metadata and age/page_age | 1105.05 |
| [Places](evidence/BRV-REST-places/response-readable.md) | 200 | 2 POIs plus geographic groups and mixed ordering | 1238.40 |
| [Autosuggest](evidence/BRV-REST-suggest/response-readable.md) | 400 | OPTION_NOT_IN_PLAN | 747.68 |
| [Spellcheck](evidence/BRV-REST-spellcheck/response-readable.md) | 400 | OPTION_NOT_IN_PLAN | 760.91 |

Web used a nonsensitive Python documentation query and `result_filter=web`,
`count=3`, `summary=false`. The site operator changed the input query, so this is
not a controlled relevance-quality comparison. The exact inline Goggle was:

```text
$discard
$site=docs.python.org
```

This asks for discard-by-default with one site exception. The successful request
and different returned fingerprint sequence prove acceptance and an observed
result difference. Retention-safe captures do **not** establish that every returned
host satisfies the exception or that Goggles improved relevance. News/LLM Goggles
were documented but not executed.

LLM Context used `count=3`, two URLs, approximate 1024 total tokens, 512 tokens per
URL, four requested snippets, two per URL, `context_threshold_mode=strict`,
`enable_local=false`, and `enable_source_metadata=true`. Both methods returned
four chunks for one source and three for the other. **The requested snippet
counts did not bind in these calls.** This matches the caveat in the
[official context guide](https://api-dashboard.search.brave.com/documentation/services/llm-context).
No tokenizer was run, so token-limit compliance is unverified. Enrichment fields
included site_name, hostname, title, age, description, snippet, favicon, thumbnail
and fetched_content_timestamp. `grounding.map` was empty.

Place Search used a synthetic museums query near San Francisco, `count=2`,
`radius=5000`. POI fields included coordinates, postal_address, rating,
opening_hours, profiles, contact, pictures, provider_url and category data.
No POI details/descriptions were fetched. As
[documented](https://api-dashboard.search.brave.com/documentation/services/place-search),
radius is a bias, not a guaranteed hard cutoff, and POI IDs are ephemeral.
Distance enforcement, accuracy, opening hours and original source pages were not
independently checked. Phone/contact strings and opaque result IDs were omitted
or hashed, not retained as a reusable directory.

Account restriction: both query-assistance calls returned `OPTION_NOT_IN_PLAN`.
This establishes rejection for **this key**, not general API absence. No plan
activation, subscription change, fallback key or repeated attempt followed.
Search responses advertised `50;w=1` plus a second long-window limit; its zero
values must not be interpreted as a balance or free-credit receipt.

## Official MCP: actual catalog, not successful paid search

The [catalog session](evidence/BRV-MCP-catalog/response-readable.md) initialized
`brave-search-mcp-server` version **2.1.4**, negotiated protocol **2025-03-26** and
listed these eight actual tools:

- brave_web_search
- brave_local_search
- brave_video_search
- brave_image_search
- brave_news_search
- brave_summarizer
- brave_llm_context
- brave_place_search

Full discovered input/output definitions are in
[mcp-discovered-tools.json](schemas/mcp-discovered-tools.json).
[rest-mcp-parity.json](schemas/rest-mcp-parity.json) compares field sets after
normalizing MCP `query` to REST `q`.

| Surface | Actual catalog/source difference |
| --- | --- |
| Web | REST also exposes enable_rich_callback, include_fetch_metadata, operators and deprecated goggles_id; MCP Web omits them |
| News/Video | REST include_fetch_metadata and operators absent from corresponding MCP inputs |
| LLM Context | MCP exposes request-header controls including api-version/location/cache; lacks REST safesearch |
| Place Search | MCP includes header controls and geoloc; query/control field parity otherwise matches captured REST reference |
| Autosuggest/Spellcheck/Answers | No corresponding tool in this discovered release |
| Local Search | Source performs web/POI/details fanout; not equivalent to standalone Place Search |
| Summarizer | Legacy summary-key API, distinct from modern Answers; source polls up to 20 times, never executed |

Source pin: official repository tag v2.1.4 resolves to commit
`8bcb302657b0f072612c2f3e53182ff17912013c`. The npm release's installed files and
dependency lock are captured. The Web execute path calls issueRequest once;
issueRequest invokes native fetch with no retry loop. Source-derived formatting
returns individual JSON text content items and drops some REST metadata. This
formatting was inspected in source, not established by a successful live tool call.

The [Web tool session](evidence/BRV-MCP-web/response-readable.md) completed handshake
and tools/list but returned `isError=true` for tools/call, with **zero network-policy
dispatch events** and no provider HTTP status. Offline fixture inspection of the
unchanged package showed that Zod supplies `ui_lang=en-US`, `offset=0` and
`spellcheck=true`. Our original exact-URL guard omitted these defaults, so it
rejected the request before fetch. This is a **workbench error, not Brave API
rejection or an account restriction**. Its reservation remains retained.

The correction models those defaults and compares canonical query order. Offline
tests establish one-call admission, destination/duplicate-field rejection,
redirect rejection and retry prevention. These fixtures are engineering evidence
only. The executed source is archived separately; the original installation
manifest still pins the original policy, deliberately preventing live execution
with the changed policy. **No retry or second paid MCP attempt occurred.**

There is no established Brave-operated public hosted MCP service in the reviewed
[official manifest](https://github.com/brave/brave-search-mcp-server/blob/v2.1.4/server.json).
Official open source plus local STDIO is different from provider-operated hosting.

## API specifications, skills and SDK investigation

Sixteen official rendered API reference operations were captured successfully:
Web GET/POST, LLM Context GET/POST, News GET/POST, Video GET/POST, Images, Place,
Autosuggest, Spellcheck, Answers, Local POIs, Local Descriptions and Rich Search.
See [operation-inventory.json](schemas/operation-inventory.json). Each specification
contains published field names/types, optionality and displayed constraints,
linked to the raw reference-page hash. These are **reference table captures,
not a discovered provider-wide OpenAPI or a fully validating JSON Schema**.
Descriptions/examples stay in ignored public-document snapshots; no schema was
invented to fill gaps. MCP schema definitions are actual discovered JSON schemas.

REST findings, documented unless listed as executed above:

- Web: q, country/language/UI, count 1–20, offset 0–9, safety, spellcheck, freshness,
  units, decorations, result_filter, extra snippets, Goggles, summary keys, rich
  callbacks, fetch metadata and operator controls. Count applies to web entries,
  not all rich vertical result types.
- LLM Context: GET/POST, q up to 600 characters/75 words; count/URL maximum 50;
  token range 1024–32768; URL/token/chunk limits, threshold mode, source enrichment,
  local context, safety and Goggles. Api-Version can select an older extraction
  pipeline; version pinning was inspected, not exercised.
- News/Video: separate result arrays, freshness, country/language/UI, count/offset,
  safety/spellcheck, fetch metadata/operators. News additionally exposes Goggles
  and extra snippets.
- Images: count up to 200, country/language, off/strict safety, spellcheck; returns
  source/thumbnail/properties metadata, not an image-generation service.
- Places: coordinates or location string, optional query/explore mode, radius,
  locale, units, count up to 100, safety/spellcheck and geoloc.
- Suggest: q, lang, country, count 1–20, rich metadata. Spellcheck: q/lang/country.
- Answers: POST chat/completions, messages, streaming, citations/entities,
  search context/location, seed, completion tokens and research limits on
  queries/iterations/time/results/tokens. Research requires streaming according
  to the official skills. Cost includes query and input/output tokens; neither
  mode was executed.
- Goggles: ranking/filter DSL on Web, News and Context, inline or hosted, up to
  three rulesets. Not a separate independent corpus or synthesis engine.

The official skills repository was pinned at
`62793e0c49ed2fc7c8f0c99a8ab8898abdf32a1d`: twelve `skills/` files plus the separate
ClawHub bx-search file were inspected; they were not installed or followed as
execution instructions. Its catalog includes bx, places and local detail skills
beyond the shorter documentation table. Official bx CLI release **v1.7.0** and
source tree were discovered, not installed or executed.

Relevant client evidence: Brave's Answers skill documents compatibility with an
OpenAI SDK using Brave's base URL. The official MCP package itself depends on
MCP SDK 1.30.0. No Brave-owned general Python/TypeScript REST SDK was established
from the reviewed official integrations/skills sources; community SDK branding
must not be treated as an official supported SDK. No external SDK or LLM was used
to generate answers in this POC.

## Human-readable evidence and retention limitation

Every live bundle has response-readable.md and append-only investigator-notes.md.
Examples of readable observations are: three ordered web entries with titles and
source metadata fields present; LLM Context returning 4+3 extracted chunks for two
sources; three news entries with date fields; two place entries with rich POI
structure; two clear account-plan rejection codes. Differences are computed from
actual recorded fingerprints and shapes, without reconstructing discarded text.

The [current standard terms](https://api-dashboard.search.brave.com/terms-of-service),
updated 2026-09-01, restrict durable Search Results storage in §3(b)(i). The user's
initial answer suggesting special retention permission was retracted. No
account-specific exception was established. Therefore actual titles, returned
URLs, publisher/date strings, excerpts, images and raw responses were **not saved**,
even privately. The contractual fallback uses non-content factual observations,
response structure and hashes. This is not a corpus of readable source content.
No subsequent call was made to recover discarded text.

Credentials come directly from Windows HKCU Environment BRAVE_SEARCH_API_KEY.
The value is mapped only into the subprocess's BRAVE_API_KEY environment. It is
never written, displayed, placed on a command line or committed. Secret comparison
checks also scan decoded execution archives. `.local/` holds public docs, MIT
source and installed package material only; no private provider responses.

## Verification and remaining work

Deterministic control tests cover both ceilings, chain integrity, partial writes,
restart floors, cross-process locking, dispatch/seal exclusion, stable identities,
payload replay, retained ambiguity, redaction, immutable artifacts and dry runs.
Offline evidence checks cover all manifests, readable hashes, request
fingerprints, ledger linkage, the seal, exact execution-source archives and the
artifact inventory. Node policy tests use an in-memory fake fetch only.

Local repository verification: Ruff lint/format, repository strict mypy (150
source files), 625 unit tests and Python sdist/wheel build passed in the existing
repository venv. An initial global-Python unit invocation used a stale installed
PII package and failed collection; the repository venv resolved that environment
issue. POC type checks use their independent check_untyped_defs configuration;
they are not claimed to match production strict typing. GitHub results are
reported with the PR; CI has no Brave credentials and cannot dispatch paid calls.

Suggested future tests, **requiring a separately authorized tranche**:

1. Review/pin the corrected external policy and execute one MCP Web call; verify
   real serialization/formatting and REST parity. Do not reopen this ledger.
2. Obtain explicit account retention permission before preserving identifiable
   results/excerpts; then test Goggles host compliance with a controlled contrast.
3. Reconcile billing by operation times/error IDs, including rejected requests.
4. Test LLM threshold/token behavior and extraction-version pinning, News/Context
   Goggles, and additional structured result types within fixed bounds.
5. Investigate query-assistance entitlement through account administration without
   automatically activating subscriptions. Answers, legacy summarizer, POI detail
   fanout and stablecoin payment mechanisms remain unexecuted.

No ranking, general search-quality conclusion, production integration, second
tranche consumption or automatic merge follows from this work.
