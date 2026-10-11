# Microsoft ecosystem — Provider-first research charter and initial verified taxonomy

**Research started:** 2026-10-11. **State:** DOC-level reconnaissance; NO Azure/Microsoft service provisioned, authenticated, queried, or charged. This is a distinct ecosystem, not a single Search API.

## Governing standard

Follow [Atlas charter](../../00-research-charter-and-decisions.md), [Evidence Preservation Protocol v0.2](../../evidence-preservation-protocol-v0.2.md), and the completed Exa/Brave/Parallel/Perplexity closure matrices. Investigate complete published breadth, source/interface parity, operational and legal terms, then build bounded live POCs **only after separate approval**. A feature's existence in Microsoft Learn is DOC, not proof of account access or execution.

## Product families and critical boundaries

| Capability family | Fundamental data/product scope | First evidence |
| --- | --- | --- |
| Legacy Bing Search APIs | Former public-web results API; **retired August 11, 2025**. Do not plan new Bing Web Search REST execution. | MS-DOC-001 |
| Grounding with Bing Search / Bing Custom Search | Web grounding tools inside Foundry Agents; model-produced responses versus raw web-result contract must be distinguished. Data governance and tool charges require verification. | MS-DOC-001, MS-DOC-002 |
| Azure AI Search classic | Indexed full-text, semantic, vector and hybrid retrieval over customer-indexed content; analyzers, filters, indexers, skillsets, integrated vectorization, document cracking, ACL/security trimming to review. | MS-DOC-003 |
| Azure AI Search agentic retrieval | Knowledge sources/bases, LLM query planning (some preview), parallel subqueries, semantic ranking, retrieved grounding and activity log; potential answer synthesis. Not Bing public-web Search by default. | MS-DOC-003, MS-DOC-004 |
| Foundry IQ / Microsoft Foundry Agents | Managed knowledge/agent experience over Azure and external knowledge; distinguish grounding tool, hosted agent service, and resource lifecycle. | MS-DOC-004 |
| Azure MCP Server for Search | Local/self-hosted integration to Azure AI Search service/index/knowledge bases, exposing list/get/query/retrieve; Azure subscription and indexed resources required. | MS-DOC-005 |
| Microsoft Graph Search API | Microsoft 365 permission-filtered search of tenant content and connector-backed externalItems; not an open-web index. | MS-DOC-006 |
| Microsoft 365 Copilot Retrieval API | Natural-language retrieval across SharePoint, OneDrive and Copilot connectors, access trimming; licensing and pay-as-you-go behavior differs by data-source/user. | MS-DOC-007 |
| Microsoft 365 Copilot connectors | Tenant external-content ingestion and index schema/groups with Entra app permissions, item quotas and compliance semantics. | MS-DOC-008 |
| Related adjacent products | Azure AI Content Understanding, Azure Document Intelligence, Fabric/OneLake, Windows search, Microsoft Research scholarly datasets, Copilot Studio knowledge/search tools: inspect relevant families and explicitly classify overlap/non-equivalence; don't count every Microsoft product as a web search API. | MS-DOC-009 (discovery pending) |

## Principal findings and corrections

1. **Bing Search REST retirement:** Microsoft's lifecycle announcement says Bing Search APIs were retired 2025-08-11 and existing instances decommissioned; the replacement recommendation is agent-based Grounding with Bing Search, **not proof of raw-result endpoint parity**.
2. **Azure AI Search versus public web search:** customer-managed indexed document retrieval is a distinct product from Bing-grounded agent web access. Both should remain in the Atlas, without misclassifying them as interchangeable providers.
3. **Preview distinctions:** Agentic retrieval has current generally available and preview operations/features; the Microsoft documentation explicitly warns some preview features have no SLA and may change.
4. **Microsoft 365 permissions:** Copilot Retrieval/Graph depend on tenant licensing, user permissions and data entitlements; access-controlled content must never be tested against the user's live tenant without separate consent.
5. **Azure Search MCP tools:** Official Azure MCP Server supplies tools such as search index query, knowledge-base retrieve, service list; catalog in documents does not establish a live `tools/list`.

## Research obligations

### A. Complete ecosystem inventory
Traverse current Microsoft Learn indexes and official GitHub SDK/MCP repositories; identify all materially relevant web-grounding, search, agentic, enterprise retrieval and ingestion surfaces, noting preview/deprecation/region.

### B. Detailed capability contracts
Capture REST+SDK operations, request/response shapes, query/ranking/filter/vector/hybrid controls, source IDs and activity logs, citations, pagination, cost/usage, auth/role scope, limits, async jobs, stream/poll, retry/cancel/cleanup, versioning, output storage and failure behavior.

### C. Tool and agent interfaces
Compare Foundry grounding/tools and Graph/Azure REST with Azure MCP, SDKs, CLI and skills. Examine whether source provenance and query planning trace is retained, and whether tool wrappers hide model calls/retries.

### D. Pricing and data-governance
Separate Azure Search fixed provisioned infrastructure, index/query charges, agentic query token/semantic ranker billing, Grounding with Bing use, Foundry model/token billing and Microsoft 365 tenant licensing/pay-as-you-go. Inspect data residency, proprietary-web-grounding restrictions, tenant authorization, privacy, training and source-output persistence. **No actual subscription cost is known or authorized.**

### E. Execution strategy
Prepare isolated `research-poc/search-provider-atlas/microsoft/` matrix with synthetic owned content, exact resource creation/deletion plan, time-bounded and cost-bounded Azure resources, pre-dispatch ledger in USD/consumption units, no retries/accidental always-on provisioning. For Microsoft 365, use only explicitly approved sandbox tenant/users and data; if unavailable, DOC/SRC verification and explicit access blocker.

### F. Independent evidence
Find independently published relevant retrieval evaluations, with version/workload/methodology caveats. Do not rank against other providers until Atlas synthesis.

## Initial source register (official, accessed 2026-10-11)

- **MS-DOC-001** https://learn.microsoft.com/en-us/lifecycle/announcements/bing-search-api-retirement
- **MS-DOC-002** https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/manage-grounding-with-bing
- **MS-DOC-003** https://learn.microsoft.com/en-us/azure/search/agentic-retrieval-overview
- **MS-DOC-004** https://learn.microsoft.com/en-us/azure/search/search-get-started-agentic-retrieval
- **MS-DOC-005** https://learn.microsoft.com/en-us/azure/developer/azure-mcp-server/services/azure-mcp-server-for-search
- **MS-DOC-006** https://learn.microsoft.com/en-us/graph/api/resources/connectors-api-overview?view=graph-rest-1.0
- **MS-DOC-007** https://learn.microsoft.com/en-us/microsoft-365/copilot/extensibility/api/ai-services/retrieval/overview
- **MS-DOC-008** https://learn.microsoft.com/en-us/graph/connecting-external-content-connectors-api-overview
- **MS-DOC-009** https://learn.microsoft.com/en-us/azure/search/search-what-is-azure-search (to audit next)

## Pending decisions

- No Microsoft Azure subscription/Entra sandbox/Microsoft 365 Copilot license is assumed.
- No provider calls, tenant permissions, Azure resource creation, billing or external site changes authorized.
- Do not connect personal Outlook/SharePoint/Graph or production Azure services to establish capability without explicit authorization.
- Next task: full technical and financial research; draft a finite, permission-aware execution plan, then obtain the needed account/sandbox details and separate budget. Create closure only when the public inventory and selected real evidence or explicit blockers are reconciled.
