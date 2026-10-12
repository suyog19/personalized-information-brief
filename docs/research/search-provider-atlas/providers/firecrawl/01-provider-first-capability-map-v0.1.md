# Firecrawl — Provider-first capability reconnaissance and full verification program

**Opened:** 2026-10-10. **Status:** DOC/SRC preliminary inventory only. No authenticated API calls, paid credits, monitoring resources, browser sessions or provider agent runs. **Not yet a completed Atlas dossier.**

## Mission and standard

Apply the [Atlas charter](../../00-research-charter-and-decisions.md) and [Evidence Protocol v0.2](../../evidence-preservation-protocol-v0.2.md), using Perplexity's final matrix and Exa/Brave/Parallel closure as research standards. Investigate the **whole public Firecrawl product surface**, then execute representative operations **only when safely bounded and explicitly authorized**. For each material family track DOC, SRC, DISCOVERED, EXECUTED, INCONCLUSIVE, UNVERIFIED. Never claim that a catalog entry is an observed service behavior, or that one success establishes general quality.

## Discovered product families and interfaces — preliminary

| Family | Published nature | Initial evidence gaps |
| --- | --- | --- |
| Search | Ranked discovery; optionally scrapes returned URLs; Search Feedback exists | Actual query/filter/output fields, source attribution, extra scrape charge, result rights |
| Scrape | Single webpage extraction to markdown/HTML/structured content, optional JS render | Format options, cache/freshness, error/redirect semantics, content rights |
| Crawl | Asynchronous multi-page link-following, state and result retrieval | Page cap, depth, include/exclude, continuation, dedup, cancellation, job expiry and credit charging |
| Map | URL discovery without full-page extraction | URL cap, completeness/recency, domain scoping, async behavior |
| Batch Scrape | Multi-URL asynchronous extraction | Per-URL statuses, partial failures, batching/cancellation, dedup and billing |
| Parse / Extract | Structured extraction from web content; product names and versioning must be reconciled | LLM/tool add-on costs, schema quality, asynchronous semantics, provenance |
| Agent / Deep Research | Managed autonomous web research, dynamic pricing; free daily run allowance advertised | Hard cost and tool/iteration bounds, logs/citations, completion/cancellation, state retention |
| Interact / Browser | Browser sandbox turns with possible retained session; code vs prompt minute prices | Minimum minutes, fan-out, persistence, cleanup, external actions and run-level hard caps |
| Monitor | Website checks, change detection, recurring snapshots/structured extraction | Finite schedule, trigger, webhook signatures, lifecycle and termination, compounding credits |
| Research / Developer Index | Specialized paper and developer index via CLI/MCP/skills | Corpus, data licensing, query parameter differences and independence from general search |
| Hosted MCP | Provider-owned Streamable HTTP, keyless and authenticated modes | Exact live tool schema/catalog, keyless quota, paid execution semantics |
| Installable MCP | Official `firecrawl-mcp` package, local STDIO and HTTP | Retry/backoff, enabled tool profiles, side effects, API parity |
| CLI, SDKs and Skills | Official CLI, SDKs, agent skills and integrations | Pin versions; static import/parameter/auto-retry/cost behavior |
| Cloud vs self-host | Open-source core vs managed cloud feature differences | Feature parity, licensing, deployment/runtime requirements, privacy and storage |
| Feedback / admin / billing | Search/endpoint feedback and credit accounting | Exact endpoints and refund conditions, contract/plan entitlement, evidence retention |

This is **not** a negative assertion that other features do not exist. Traverse the complete official doc index, API reference and versioned source before closing.

## MCP — important discovery

The [official Firecrawl MCP project](https://github.com/firecrawl/firecrawl-mcp-server) publishes local `firecrawl-mcp` and a provider-hosted service:
- Keyless hosted: `https://mcp.firecrawl.dev/v2/mcp`; limited tool and daily quota.
- Hosted API-key connection: same endpoint with bearer token.
- Hosted OAuth: `https://mcp.firecrawl.dev/v2/mcp-oauth`.
- Search-only MCP: `https://mcp.firecrawl.dev/v2/mcp-search`.
- The official MCP registry publishes a versioned npm/STDIO and remote descriptor; it currently advertises 3 keyless tools, 8 search-only tools, and a larger full-profile catalog. **Treat published counts as DOC, not discovered current live tools/list.**
- Official MCP can run automatic retries/backoff: **do not assume one model tool call equals one billable API operation**. Version-pinned source review and execution guard are prerequisites to spending.

Sources: [MCP registry](https://github.com/firecrawl/firecrawl-mcp-server/blob/main/server.json), [official MCP docs](https://github.com/firecrawl/firecrawl-docs/blob/main/mcp-server.mdx), [official server](https://github.com/firecrawl/firecrawl-mcp-server).

## Pricing and plan gate — document, not execution consent

Firecrawl [billing documentation](https://github.com/firecrawl/firecrawl-docs/blob/main/billing.mdx) and [pricing](https://www.firecrawl.dev/pricing) describe **credits**, with variable per-endpoint and option costs:

| Operation | Published starting credits |
| --- | ---: |
| Basic Scrape | 1 per page |
| Basic Crawl | 1 per page |
| Map | 1 per call |
| Search | 2 per 10 results, rounding upward |
| Browser Interact | 2 credits / browser minute (code), 7 / browser minute (prompt), minimum one minute |
| Agent | Dynamic usage; advertised five free runs daily (not a guaranteed zero-charge worst case) |

Additional formats, PDF pages, enhanced proxy, auto fallback, extraction and monitor settings can multiply usage. Free accounts currently advertise 1,000 monthly credits; paid plans can enable *automatic $5 pay-as-you-go top-ups*. **Free credit availability is not authorization for unrestricted test operations; a credit ceiling must apply even to free-tier experiments.**

Enterprise-level ZDR, endpoint/IP key restrictions and DPA entitlement cannot be assumed on the free plan. Core source is AGPL-3.0 with SDK components under other licenses; cloud-only behavior differs from self-hostable code. Do not infer provider permission to store or redistribute copyrighted third-party content.

## Evidence requirements

Each test operation must have persisted request fingerprint, durable pre-dispatch credit reservation, append-only outcome ledger, provider request/job ID, timestamps/latency, usage and errors, safe response projection/hashes, limitations and **human-readable descriptions plus permitted metadata**. Results may be stored only according to the actual API/third-party rights. Never fill gaps with hashes marketed as useful source corpus. Always pin official source and note unverified behavior.

## Required exploratory execution matrix — gated

The program must account for every capability family using one of:
1. Bounded real execution with genuine evidence.
2. Bounded, rights/entitlement-approved end-to-end lifecycle simulation against provider using tiny synthetic resources (then cleanup, with idempotency/recovery capture).
3. Offline, pinned-source execution/discovery for client/library behavior only, explicitly not provider validation.
4. Explicitly documented *cannot safely execute* with pricing/rights/authority justification and exact follow-up authorization proposal.

Do **not** execute unbounded Agent/Browser/Crawl/Monitor or any persistent resource until quotas, rollback, maximum duration/credit charge and provider billing semantics are verified. Do not create recurring monitors or start jobs merely for the sake of completion.

## Current decision and next work

1. Deeply inspect latest API specs, full official CLI/skills/SDK/MCP source, every documented endpoint and asynchronous lifecycle.
2. Audit terms, source content rights, caching, provider logging/training and plan-specific ZDR.
3. Design a precise credit-budget basket and safe admission controls for REST plus MCP; handle complex operations separately.
4. Ask for the **Firecrawl credential source and explicit Firecrawl credit/spend budget** before authenticated/billable calls.
5. Run isolated POC only after approvals; close with full capability matrix, operational/rights dossier, actual evidence and remaining gaps.

No PII application/Runtime/UI changes, no provider-selection or cross-vendor ranking. Firecrawl research remains in its own GitHub PR and POC branch.

## Expanded offline investigation

This initial inventory is historical. The reconciled 2026-10-10 dossier is indexed
in [README](README.md); documents03–09 and the structural specifications govern
the current inventory and64-credit/$0 proposal. No live execution occurred.
