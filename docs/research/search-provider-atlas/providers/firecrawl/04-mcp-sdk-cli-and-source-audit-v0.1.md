# Firecrawl MCP, SDK, CLI, skills and deployment audit

Checked 2026-10-10. Source commits are in [source-pins.json](source-pins.json).
Actual local metadata artifacts live in the separate Firecrawl workbench PR;
hosted catalogs and every provider tool execution remain **UNVERIFIED**.

## Four MCP implementations

| Surface | Authentication / published tools | Established evidence | Contract and cost differences |
| --- | --- | --- | --- |
| Hosted keyless `/v2/mcp` | No key; Search/Scrape/Parse only, per-IP request and credit quotas | DOC/SRC only; no handshake | Free is still consumption. Hosted Parse uses upload references, not direct file access. No anonymous ZDR guarantee |
| Hosted authenticated `/v2/mcp`, OAuth `/v2/mcp-oauth` | API-key Bearer or managed OAuth/team connection | DOC/SRC only; no handshake | Hosted safe mode removes browser actions/webhooks from certain tools and loads profiles without saving. Entitlement varies by team; cannot infer catalog from local package |
| Hosted search-only `/v2/mcp-search` | Own OAuth resource/audience; source supports API-key variants and configurable OAuth-only deployment | DOC/SRC only; no handshake | Published current source lists **nine**, not the preliminary eight, tools. Search has no scrapeOptions, but a separate Scrape tool **can spend** on URL retrieval or Alexandria execution |
| Official installable `firecrawl-mcp@3.29.1` | STDIO by default; fixture/absent/self-host URL configuration tested | **DISCOVERED local only**: 28 fixture-key, 26 keyless, 28 self-host-config tools | Local registration does not establish server authorization, backend reachability, self-host feature parity or hosted availability |

Sources: [MCP setup](https://docs.firecrawl.dev/mcp-server),
[rate limits](https://docs.firecrawl.dev/rate-limits),
[pinned server](https://github.com/firecrawl/firecrawl-mcp-server/tree/7b6791faae3c7fefd18604fa5fcbd331d47dca73),
[search profile](https://github.com/firecrawl/firecrawl-mcp-server/blob/7b6791faae3c7fefd18604fa5fcbd331d47dca73/docs/search-profile.md).

No official public passage explicitly guaranteeing a nonbillable hosted metadata
handshake was established. Therefore **initialize/tools/list was not sent to any
hosted endpoint**, including keyless. OAuth approval, account access and metadata
discovery are separate authorizations from paid tool invocation.

The actual installed package was downloaded with lifecycle scripts disabled,
pinned to 3.29.1 and compared byte-for-byte against its SHA-512-verified npm archive.
It depends on `firecrawl@4.42.0`; that installed SDK was similarly checked.
A minimal environment contains only OS process essentials plus a noncredential
fixture or documentation-only TEST-NET API URL. Node preload denies sockets,
TLS, HTTP(S), DNS, UDP, fetch and WebSocket; nine entry points have deterministic
deny tests. The real npm STDIO server negotiated initialize/initialized/tools/list.
No tools/call, file upload, credential lookup or provider connection occurred.
Input/output schemas and initialization responses are preserved, with timestamp,
package/profile/entry digest. These discoveries prove registration only.

## Local catalog and interface depth

Fixture-key tools: scrape, map, search, find_tools, search_feedback, feedback,
crawl, check_crawl_status, agent, agent_status, interact, interact_stop, parse;
eight monitor tools (create/list/get/update/delete/run/checks/check); four research
tools (search_papers/inspect_paper/related_papers/read_paper); developer_search,
gov_search and credit_usage. Names carry the `firecrawl_` prefix.
Absent-key local registration omits the two feedback tools but still lists many
tools requiring authentication at execution. Hidden deprecated research GitHub
tool handling does not mean it appears in tools/list.

Search-only publishes search, developer_search, gov_search, four research tools,
find_tools and scrape. Its strict Search schema accepts query/objective/clientModel,
limit/domains/tbs/filter/location/sources/categories/highlights/enterprise/
toolDetail/domainTools, omits scrapeOptions, and builds an explicit outgoing body.
Country/SafeSearch and other REST controls must not be assumed available per call.
It excludes map/crawl/agent/interact/parse/monitors/feedback/usage from registration.
It preserves a hidden deprecated research_search_github recovery response.

Local Scrape is richer than hosted safe-mode Scrape. Alexandria and URL modes
are mutually exclusive; Alexandria accepts one to ten capability calls with
provider/capability/options and optional version. Find Tools offers free staged
category/provider/tool browsing with contract expansion and pagination. A
catalogue suggestion is never an executed third-party result. The embedded API
is explicitly unstable across patch releases.

MCP Interact can take a URL or scrape ID. URL mode can scrape first, then start
a browser interaction. Prompt mode may autonomously navigate. Local Parse can
read a local file under its configured path; hosted Parse returns an upload URL/
command then uses uploadRef, with extra requests and file transfer. That upload
command is a credential-like capability and cannot be published or auto-executed.
MCP has no current dedicated Batch or Extract tool matching the REST families;
Scrape JSON/Agent are alternatives, not verified endpoint equivalence.
Current local catalog has crawl status but no dedicated crawl cancellation tool;
REST lifecycle coverage must not be assumed from tool registration.

Output schemas exist and tools can emit structuredContent plus compact JSON text,
ordinary text, image/media or error/recovery payloads. Preserve the actual catalog
schemas; do not assume every result is one JSON string or contains numeric usage.
Agent credit stops can surface partial results and advice to continue; advice
does not grant another turn or a larger budget.

## Retries and hidden work

The pinned Node SDK defaults `maxRetries=3`, implemented as **three total HTTP
attempts**, with exponential backoff on 502. Setting zero is not a safe no-retry
configuration: the loop may perform no request. Use one attempt when supported.
Local MCP creates the SDK without overriding this default. Its Search helper
can make a second web-only request after specific 403 Alexandria-entitlement
failures. Combined amplification can exceed one request per MCP call.
Credential-recovery guidance and agent hints must not trigger autonomous retries.
[HTTP client](https://github.com/firecrawl/firecrawl/blob/6f892bc5026efc6355d017ec38dfffb84c228100/apps/js-sdk/firecrawl/src/v2/utils/httpClient.ts),
[MCP fallback](https://github.com/firecrawl/firecrawl-mcp-server/blob/7b6791faae3c7fefd18604fa5fcbd331d47dca73/src/tool-helpers.ts).

Python source defaults three attempts for 502 and requests exceptions, using
max(1,retries). Long-running SDK convenience methods can poll, paginate or resume
jobs. Neither retry identity nor x-request-id proves ordinary URL Scrape billing
idempotency; the billing guide explicitly says each provider-routed URL request
is charged. Outgoing **REST requests**, pages, provider calls and session minutes
need their own bounds. Paid MCP execution stays blocked until an outgoing request
guard enforces those bounds, rather than estimating from one tool invocation.

## SDK and CLI inventory

Nine official SDKs are documented: Python, TypeScript/Node, Go, Java, Ruby, Rust,
.NET, PHP and Elixir. All source trees are pinned by the core monorepo commit;
that does not pin every registry's latest published release. PyPI metadata reported
firecrawl-py **4.50.0** at retrieval. MCP pins Node **4.42.0**. SDK examples can
target newer versions; doc methods and installed methods require separate checks.
[SDK overview](https://docs.firecrawl.dev/sdks/overview),
[core source](https://github.com/firecrawl/firecrawl/tree/6f892bc5026efc6355d017ec38dfffb84c228100/apps).

Python exposes sync/async and native schema helpers; Node exposes Zod helpers and
job watchers; both have wait/start/status variants and pagination. Go has context,
custom HTTP client and retry options; Java/.NET async/custom clients differ;
Ruby/Rust polling/errors differ; PHP includes Laravel facade and AI SDK tools;
Elixir is a generated Req/NimbleOptions client. Published capability overlap is
not uniform method or retry parity. None was executed against a provider.
Only the actual installed Node dependency participated in local metadata startup.

`firecrawl-cli@1.26.3` source/package and five recent release records were captured.
Commands cover scrape/search/map/crawl/agent/interact/monitor/research/developer/
gov/Alexandria/usage/auth/config. Hidden browser command is legacy. CLI login can
open authentication and provision a key; ordinary missing-key flows can enter
keyless or prompt for login. Telemetry can carry machine/user metadata; official
FIRECRAWL_NO_TELEMETRY disables it. CLI scripts/skills that call the provider were
not run. Automatic wait/output-directory/media actions are not permission to
persist copyrighted results.
[CLI](https://docs.firecrawl.dev/sdks/cli),
[pinned CLI](https://github.com/firecrawl/cli/tree/21a08f5579e3616dbec0bb28250fab0076a2c1a3).

Skills are instructions, not API entitlements or verified tool deployments. The
pinned skills repository includes core operations, build/integration skills and
workflow deliverables (research papers, deep research, knowledge ingest/base,
competitive/market research, leads, QA, SEO, design clone, shop, directories and
reporting). Current CLI docs also link a dedicated firecrawl-workflows repository;
keep packaging changes explicit. Agent-auth WorkOS ID-JAG and platform onboarding
are authentication/provisioning surfaces; their public instructions were treated
as research data and **not invoked as skills**.
[Skills](https://github.com/firecrawl/skills/tree/5348e9ed68062cff515f741eb61de92eeb509d12),
[agent auth](https://docs.firecrawl.dev/ai-onboarding/agent-auth).

Integrations include ChatGPT/Codex/Claude connectors, Cursor/OpenCode/Amp/Windsurf/
Gemini/OpenClaw/AutoGen harnesses and OpenAI/Anthropic/Gemini/ADK/Vercel AI SDK/
LangChain/LangGraph/LlamaIndex/Mastra/ElevenAgents/Jev. Cookbooks compose underlying
operations and sometimes independent model services: they do not establish a
new free hosted endpoint or authorize application installation. No PII production
dependency, framework, Runtime, database or UI was changed.

The linked workflow source was separately pinned at
[`94cc912`](https://github.com/firecrawl/firecrawl-workflows/tree/94cc91229d6cedc0613f140d3d013b150bc8e1b0).
Its recipes remain SRC examples, not executed workflows or independent limits.

## Self-hosting and licenses

Source presence is not managed Cloud parity. Default self-host core includes
scrape/crawl/map/search; LLM formats require configured model service; product/media/
anti-bot paths need separate services. Agent/Browser/Interact/dashboard/enterprise
controls are not included in the default stack. Current self-host guide pins
v2.11.162 and defaults to PostgreSQL queue (FoundationDB optional), not the old
assumed Redis-only topology. It disables authentication for a trusted-network
quickstart and does not establish production durability/security. No stack was
started, no model service or target-page requests were made.
[Cloud comparison](https://docs.firecrawl.dev/contributing/open-source-or-cloud),
[self-host guide](https://docs.firecrawl.dev/contributing/self-host).

Core is AGPL-3.0; SDK component licenses can be MIT, MCP MIT and CLI ISC. Read
component licenses before redistribution; API terms do not grant third-party
content ownership. The public docs repository has no discovered blanket license:
this dossier retains authored factual summaries and structural declarations,
not wholesale page copies. Original documentation bytes remain in ignored local
research snapshots, with URL/digest provenance. GitHub release lists are older
than several current package versions; do not substitute an old release tag for
the package actually audited.
