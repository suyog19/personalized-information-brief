# Interface audit: MCP, SDKs, CLI, skills and integrations

Checked 2026-10-10. Source presence is not deployment or entitlement evidence.
[Package pins](sources/packages.json) include archive hashes; [repositories](sources/repositories.json)
pin six commits and file hashes. Local MCP is actual DISCOVERED metadata; all SDK,
CLI and framework behavior below is static source review, not provider execution.

| Interface | Version / observed coverage | Material differences and risks |
| --- | --- | --- |
| Main REST | OpenAPI 1.0.0; ten operations, plus separate three key operations | Broadest captured functional contract, including Feedback, Usage/Logs/org usage and full Research inputs |
| Local MCP | npm 0.2.22, actual initialized tavily-mcp 0.2.22, negotiated protocol 2025-03-26 | Five tools: tavily_search/extract/crawl/map/research. Fixture-key and keyless catalogs identical. No outputSchema or annotations exposed. Search topic schema **general only**, max_results minimum 5/default 5, raw content boolean. Missing answer/usage/chunk/language/date-output/domain-preference/safe controls; Extract lacks URL cap/timeout/usage/chunk controls. Map/Crawl omit excluded paths/domains and timeout/usage; Crawl hardcodes chunks=3. Research accepts only input/model, no schema/files/citation/stream/filter/length controls |
| Hosted API MCP | https://mcp.tavily.com/mcp/; DOC only | Bearer/API key or OAuth; DEFAULT_PARAMETERS header; generated per-session X-Session-Id, forwarded human ID. Deployed identity/schema/retries unknown; no remote handshake made |
| Documentation MCP | https://docs.tavily.com/mcp; DOC only | Documentation search/read plus a documentation-feedback write tool ([agents guide](https://docs.tavily.com/agents.md)); name/schema unverified and feedback separately approval-gated. Separate from provider API tools; nonbillable guarantee not established for permitted metadata handshake, so unverified |
| Python | tavily-python 0.8.5 wheel | Sync + async search/extract/map/crawl/research/get_research/feedback; raw dictionaries, byte-stream wrapper; kwargs preserve newer API fields. Context/QNA deprecated helpers transform results and default QNA advanced. No explicit default paid-retry loop found in released client; requests/httpx or supplied session policy can differ. get_research sync has no explicit timeout. No Usage/Logs/enterprise helpers established |
| JS/TS | @tavily/core 0.7.14 tarball | search/extract/map/crawl/research/getResearch/feedback, QNA/context conveniences; camelCase main outputs, raw snake_case getResearch. Search preserves result id/images/date/favicon/requestId/usage but reconstructs objects and drops unknown fields. No explicit default paid retries found; Axios redirects/proxy transport policy still requires control |
| CLI | tavily-cli 0.1.8 wheel, tvly | search/extract/map/crawl, research run/status/poll, feedback, auth/login/logout, init/update/repl. Research waits/polls (10s/default 600s) unless no-wait; deadlines are not cancellation. JSON streaming transforms data lines to NDJSON, discards non-JSON/done framing. Source has native OAuth and legacy MCP-token fallback, credential files, session persistence, keyless fallback; no invocation/auth performed |
| Skills | pinned eight SKILL.md assets | search, dynamic-search, extract, crawl, map, research, cli, best-practices plus references. Instructional assets, not deployed products, executable entitlements or authorization. Dynamic search/CLI guidance can choose extra operations |
| Agent Toolkit | tavily-agent-toolkit 0.1.0 wheel + pinned cookbook agent-toolkit source | search_and_answer/search_dedup/crawl_and_summarize/extract_and_summarize/social_media_search/hybrid_research. Client orchestration, external LLM/RAG configuration and fan-out; multi-agent mode uses native Research as a component. LLM fallback chains/second attempts and multi-query searches add costs; not another hosted Research tariff |

The official MCP npm metadata latest is **0.2.22**, while captured repository HEAD
package.json is **0.2.23** and source serverInfo still **0.2.22**. MCP SDK dependency
is 1.26.0 in released package vs 1.30.0 at HEAD. Old docs install examples 0.1.2/0.1.3
and display @tavily/mcp although linked package is tavily-mcp. These are provenance
differences, not assumptions that latest source was released.

Actual local captures use an allowlisted environment, no inherited keys/proxies or
NODE_OPTIONS, an empty dotenv working directory, fixture/absent key, and a preload
that denies sockets, TLS, HTTP(S), DNS, fetch, datagrams and WebSocket before package
loading. Only initialize, notifications/initialized and tools/list occur. Dependency
lock and archive-to-installed code comparison precede startup. This is an audited
JavaScript guard, not an OS sandbox against arbitrary native/malicious dependencies.
See [catalogs](sources/mcp-local-fixture-key.json) and [keyless catalog](sources/mcp-local-keyless.json).

Released MCP search applies DEFAULT_PARAMETERS values **over explicit arguments**
for payload keys it recognizes; values are not merely fallback defaults. It discards
empty values and clears relative range when absolute dates are present. Country
forces general. Request contains key both as bearer header and legacy api_key body;
future evidence must remove body key without losing operation semantics. No ordinary
search/extract automatic retry loop found. Research POST then backoff polls 2–10s,
up to nominal 5min mini/15min pro/auto; elapsed counter excludes HTTP duration.
400 research_stream_required triggers **another POST**, stream=true. Header/idle/
total-stream timers close client connection only. Polling text result loses
request_id, sources array and usage; formatted other tools lose machine metadata.
Selected paid MCP requires outbound request interception, disabled fallback and
reservation of the actual materialized body; no tool was invoked in this phase.

SDK-only Search arguments days/max_age_hours (maxHours alias)/fetch_timeout/cache_fallback
are source-backed but absent current primary OpenAPI. They are **SRC-only freshness
controls**, not verified caching guarantees. Extract exposes no caller cache/live-origin
parameter in captured REST. No platform-wide cache freshness/retention SLA established.
Python custom base_url/proxies/session and JS apiBaseURL/proxies require allowlisting.
Project/org/session/human/client attribution is distinct from authentication; hashed
human ID is still linkage metadata. Documentation HUMAN_ID naming differs from released
local MCP's TAVILY_HUMAN_ID. Never send real end-user identifiers in tests.

CLI stores API keys/OAuth secrets in ~/.tavily/config.json and tracks sessions in a
separate local file; legacy ~/.mcp-auth handling exists. POSIX chmod intent does not
establish Windows ACL confidentiality. Avoid API keys as command arguments or URLs;
PowerShell workbench never reads the registry in this offline phase. Bash installer
is not a Windows command; Python package supports Python >=3.10, with Windows/native
OAuth browser behavior unexecuted. Installing/initializing skills is not authorized.

Integration pages cover agent frameworks (LangChain/LlamaIndex/CrewAI/Pydantic/Google
ADK/Vercel/Mastra/Haystack), automation/no-code, voice agents, coding-agent plugins,
Convex, Sheets and cloud marketplaces (AWS/Azure/Databricks/IBM/Snowflake). They
route Tavily retrieval through external hosts/models; credentials, fan-out, telemetry,
retention and third-party charges are separate. Public repos also include Use-Case-Skills,
Cursor/Grok/OpenCode plugins and competitor-monitoring tutorials. No independent native
monitor API is inferred from a tutorial that schedules searches.

Toolkit release retrieval wrappers default max_retries=1 (two possible attempts)
on timeout and broad exceptions; an async docstring incorrectly says default 3.
Search dedup fans out across queries. Wrappers force include_usage but on exhaustion
return an empty/error TavilyAPIResponse with credits=0; this is client-generated
fallback accounting, not proof earlier attempts were unbilled. Successful-attempt
aggregation can omit failed-attempt exposure. LLM fallback/second attempts add a
separate external-model budget. None of these helpers is used by the workbench.

Primary sources: [MCP guide](https://docs.tavily.com/documentation/mcp),
[keyless](https://docs.tavily.com/documentation/keyless),
[CLI](https://docs.tavily.com/documentation/tavily-cli),
[Python source](https://github.com/tavily-ai/tavily-python),
[JS source](https://github.com/tavily-ai/tavily-js),
[skills](https://github.com/tavily-ai/skills),
[Toolkit](https://docs.tavily.com/examples/agent-toolkit/overview).
