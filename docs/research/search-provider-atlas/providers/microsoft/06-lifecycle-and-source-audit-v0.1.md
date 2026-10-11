# Agentic retrieval, grounding lifecycle and source audit

**2026-10-11; DOC/SRC.** This study explains observable contracts and static implementation, not measured service behavior.

## Agentic lifecycle

1. Create/inspect an owned Search service, authentication configuration, models and any source prerequisites only in a separately approved sandbox.
2. Create knowledge source before KB. Existing-index sources wrap an index; generated indexed sources can create data source, skillset, indexer and index. File sources and image asset stores have separate lifetime/limits. Remote sources call native APIs at retrieval time.
3. Choose exact stable/preview version. Stable semantic intents/minimal/extractive differs from preview chat-based planning. Low/medium can choose sources, expand queries and run parallel retrieval; medium adds iteration. Web summaries can still invoke an LLM in minimal mode.
4. Preserve REST activity and references, model tokens, query arguments, per-source warnings/errors and partial status. `maxOutputSizeInTokens` bounds returned material, not total reranked/planned/model input. Model summary and retrieved source text have distinct provenance.
5. Detach/delete KB, then source. Verify generated resources and external stores individually. Delete deployments/connections/agents/responses as separately applicable. Reconcile resource inventory and meters; maintain holds for unconfirmed deletion.

Source evidence: complete versioned contracts in [stable](evidence-20261011/contracts/search-2026-04-01.json) and [preview](evidence-20261011/contracts/search-2026-08-01-preview.json), [source types](https://learn.microsoft.com/en-us/azure/search/agentic-knowledge-source-overview), [retrieve guide](https://learn.microsoft.com/en-us/azure/search/agentic-retrieval-how-to-retrieve), [migration](https://learn.microsoft.com/en-us/azure/search/agentic-retrieval-how-to-migrate) (MS-DOC-014/015/018).

Preview SSE uses `Accept: text/event-stream`; preflight failures return JSON. Lifecycle includes retrieval.started, activity events, response/references completion and terminal retrieval.completed or error. Inspect the terminal payload status (200/206); HTTP 200 after stream open is insufficient. Synthesized response completion is not token-by-token answer streaming. Disconnect/cancellation is documented to cancel retrieval but earlier work and billing remain possible. Older API streaming returns 406; SSE reconnection must not resubmit a paid retrieval automatically. Exact event definitions are captured in the OpenAPI and Python stream source.

Permission headers distinguish caller authorization from end-user access: a Search Reader token authorizes the operation, while source-specific user headers control protected content. In the retrieve guide, indexed content without user identity can be returned unfiltered; remote delegated sources need their user context. The live plan must include positive and negative users. A label/ACL option in a source definition is not proof the ingested chunks carry the label.

## Bing lifecycle and hidden work

Connection-backed tools require Bing resource/connection plus Foundry project/model/agent version; general web_search reduces setup but not Bing processing/charges. A single user request can lead to multiple searches and model synthesis. Domain restrictions limit Bing-indexed public domains, not private organization permissions. Toolbox wrappers add version/connection setup and possible model-mediated MCP calls. [Bing tools](https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/tools/bing-tools), [web search](https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/tools/web-search) (MS-DOC-010/011).

Preserve response ID, complete terminal status, model usage and citation annotations. Capture query-link metadata only where allowed. No raw ranked full-web-results contract has been established; web KB output is summarized. End-user citation display is contractual, not optional formatting. Cancellation of a deep-research client poll does not demonstrate server cancellation. Before live research, establish a finite enforceable transaction bound, supported cancel/status endpoint and retention/cleanup behavior for its API generation.

## Official Azure MCP source findings

Pinned `microsoft/mcp` commit **406c2dbd3b7ef1e4341e449103732f0cb7b59c47**; `Azure.Search.Documents` **12.1.0-beta.1** in Directory.Packages.props. Captured [SearchService.cs](evidence-20261011/mcp/SearchService.cs), command/options/models, [retry helper](evidence-20261011/mcp/AzureHelper.cs), [cache constants](evidence-20261011/mcp/CacheDurations.cs) preserve copyright/MIT notices.

| Source behavior | Evidence | Implication |
| --- | --- | --- |
| QueryIndex fetches index definition before search | GetIndexAsync followed by SearchAsync | One tool call is at least metadata + search on a cold path; SDK requests/paging/auth add more. |
| Automatic vectors | Finds every dimensioned field; adds VectorizableTextQuery with k=50, even when queryType simple/full | Apparent lexical tool call can trigger vectorization/model charges or fail if field lacks vectorizer. Code computes vectorizable fields but does not use that result. |
| Fixed result controls | IncludeTotalCount=true, Size=20, nonhidden nonvector fields selected | No arbitrary filter/top/vector selection parity with REST. |
| Metadata loss | ProcessSearchResults returns Document only | Scores/reranker metadata, total/count/captions/answers are not preserved by this projection. |
| KB preflight | Gets KB definition before retrieval; chooses minimal intents or messages based on KB settings | Hidden metadata call; minimal messages flattened and role structure lost. |
| KB projection | ProcessRetrieveResponse keeps only response and references | Activity, sensitivity metadata and other envelope fields dropped; wrapper result is a JSON string. |
| Caching | service names 5 min; SearchIndexClient instances 15 min | Client cache is not content/result cache; no evidence of query-result caching in this service implementation. |
| Retry behavior | AzureHelper clamps configurable retries to max 10 unless disabled; Search clients use AddDefaultPolicies and SDK defaults | Clamp is not zero retries or a spend bound. Actual configured retry chain needs a controlled fake transport or approved sandbox trace. |
| Message parsing | query XOR messages; role user/assistant; first-colon split | Not arbitrary REST conversation/prompt schema; invalid or dual input rejected. |

The server marks retrieval read-only/idempotent/open-world. **Read-only and idempotent do not imply free execution** or bounded remote fan-out. Names in command metadata and docs are SRC/DOC, not observed tools/list. No server was launched.

## SDK and skills evidence

Pinned Azure Python SDK commit **9ecc26194268d26a377f0ca133eb3e88d526fc24**: captured generated retrieve operation, stream handling and configuration; default preview version, synchronous/stream methods and shared Azure pipeline retry policies. Selected Foundry model classes are source extracts, not runnable installed packages. No claim that all language SDKs expose every preview property follows from Python parity.

Pinned official Azure skills commit **0727d81638d64b6888f796287ee00baecfb08ced**. Azure AI guidance and toolbox skill attachment describe CLI/MCP authoring and resource-based skill discovery. These files were inspected as research evidence, not invoked as instructions to provision services. Static references do not establish service entitlement.

## Organizational hidden work

Graph application search can trigger private-content index provisioning; its documented initial build can take days and idle decommission can occur after three months. This is excluded from first-tranche execution. [Application search](https://learn.microsoft.com/en-us/graph/search-concept-searchall) (MS-DOC-034).

Copilot Retrieval performs query transformations and returns unordered extracts. Invalid KQL can execute unscoped. PAYG enable/disable propagation is about two hours, with documented first-call anomalies and possible charges after disabling. Do not test by enabling billing and hoping prompt cancellation or a budget alert is a hard cap. [Retrieval PAYG](https://learn.microsoft.com/en-us/microsoft-365/copilot/extensibility/api/ai-services/retrieval/paygo-retrieval) (MS-DOC-037).

Synced connectors retain copied external content; federated connectors leave it in the source. Connector schema registration is asynchronous and item acknowledgment is not search freshness. Work IQ can retain intermediate workspace outputs and expose mutations through tenant policy; source/tool permissions and Copilot Credits are a different lifecycle from basic Graph search.

## Evidence gaps

Server-side planner prompts, query expansion thresholds, grounding cache hit accounting, retry charging, planner token ceilings, precise retention/deletion lag, actual preview error behavior, and hidden per-source calls are **UNVERIFIED**. Source inspection proves the inspected wrapper's behavior only; it cannot reveal proprietary service internals. A Work IQ reference claims ten tools but has eleven tool headings (including ask/list_agents/search_paths); exact catalog is **INCONCLUSIVE** pending authorized discovery.

No independent cross-product ranking or retrieval benchmark is claimed. The Atlas still needs workload/version-specific independent evidence before comparative claims; vendor demos and offline fixtures are not that evidence.
