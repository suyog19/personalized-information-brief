# Evidence register, provider profiles, contradictions and rights

**Draft · 2026-10-12.** Evidence is scoped to original dated Atlas records on `main`, not live product certification. Sources remain unchanged. Links identify the exact provider file containing underlying dates, contracts, actual case bundles and interpretation.

## Evidence registration and classification

- **DOC:** provider publication/contract/pricing/legal assertion, not a provider execution or independent quality verification.
- **SRC:** version-pinned inspected source implementation, often local MCP/SDK. A local tool's code cannot certify the remotely deployed tool, billing or entitlement.
- **DISCOVERED:** actual schema/catalog/account read. Discovering a tool proves the interface in that specific context, not its effectiveness.
- **EXECUTED:** real request and retained permissible response evidence at specified mode/version. Separate transport success, functional outcome, task relevance and supported claims.
- **INCONCLUSIVE:** attempted case with conflicting/empty or pre-network outcome, so target behavior unproven.
- **UNVERIFIED:** no admissible empirical or contractual support for a material property.
- **INDEPENDENT:** external study with dataset/method/disclosures; never generalize beyond tested setting.

**Evidence integrity ≠ research quality.** Cryptographic hashes protect captured bytes/identities and help detect mutation; they cannot reconstruct omitted text, prove it supports claims, confer retention rights or measure relevance. For detailed rules use [original charter](../00-research-charter-and-decisions.md), [v0.2 protocol](../evidence-preservation-protocol-v0.2.md), [source registry](../closure-20261010/README.md). Preserve headers, API version, tool schema, source status, actual request/response where rights permit, timestamp, duration, cost unit and author observations as separate fields. Legal rights are not inferred from response presence.

## Provider-specific evidence cards

### Exa

**Distinct capability:** general ranked Search, selectable Deep Search retrieval/reasoning modes, known-URL Contents, asynchronous Agent/Ultra, Search Monitors; source-only beta Agent Monitors with typed fields/backtests, and Websets/Connect. These are *different* products and metering contracts.

**Actual:** 11 REST successful requests (10 Search variants, one Contents), three authenticated hosted MCP tools, as documented in [live REST](../../../../research-poc/search-provider-atlas/exa/REPORT.md), [hosted](../../../../research-poc/search-provider-atlas/exa/hosted-mcp/REPORT.md), [final matrix](../providers/exa/11-final-capability-matrix-v0.1.md) and [closure](../providers/exa/12-closure-and-remaining-gaps-v0.1.md). Deep mode acceptance with changed latency/cost does **not** demonstrate superior reasoning or durable execution. Hosted general tool unexpectedly requires `objective`; advanced tool omits deep modes. A hosted fetch excerpt exceeded a requested character cap.

**Unknown:** Agent/Ultra persistence, actual quoted grounds, monitor change accuracy and jitter costs, source-only beta entitlement, ZDR-state semantics, third-party/partner retention, full invoice. **Confidence:** high for selected API schema/requests; low for managed research, monitors and rights. **Counter-hypothesis:** managed modes may duplicate PII-controlled iterative search while making trace/claims harder to verify. Must test rather than assume.

### Brave

**Distinct capability:** general Search index and specialty news/images/videos/local places, direct LLM Context chunks, configurable Goggles, plus streaming Answers/research; without an established ordinary durable research job/monitor in captured inventory.

**Actual:** 10 REST successes (plus two `OPTION_NOT_IN_PLAN`), local MCP catalog; Web MCP attempted but stopped **before provider network dispatch**. LLM Context gave seven snippets despite four requested, consistent with provider soft-count caveat. See [matrix](../providers/brave/06-final-capability-matrix-v0.1.md), [closure](../providers/brave/07-closure-and-remaining-gaps-v0.1.md), [report](../../../../research-poc/search-provider-atlas/brave/REPORT.md).

**Unknown:** Answers Research iterative citation fidelity, strict total token behavior, result-storage exemption/benchmark permission, hosted equivalence, permissions for POI enrichment, full cost of fan-out. **Confidence:** high for selected REST; low for streaming managed research; **rights are material blockers absent separate agreement**. **Counter-hypothesis:** useful diversity of indexing may be offset by restrictions that prevent evidence persistence/evaluation required by PII.

### Parallel

**Distinct capability:** objective-aware Search modes and Extract; managed Task/deep research, task groups, FindAll, Monitors and Memory; licensed data sources/partner indexes. Grouped tasks are not an arbitrary workflow DAG and Memory is not automatically applied to every ordinary Search.

**Actual:** 8 Search, one Extract, one Image REST success; two keyless hosted Search/Fetch tools succeeded; authenticated Search/Task catalogs seen, Task unexecuted. See [matrix](../providers/parallel/07-final-capability-matrix-v0.1.md), [closure](../providers/parallel/08-closure-and-remaining-gaps-v0.1.md), [report](../../../../research-poc/search-provider-atlas/parallel/REPORT.md).

**Unknown:** Task source entailment, cancellation route and cost after failure, nonresumable Task events, group partial billing, source entitlements and state deletion, personal Memory default/opt-out under PII tenancy, published evaluations. **Confidence:** high narrow Search, low deep/recurring. **Counter-hypothesis:** managed Task might produce better evidence coverage for difficult intents; provider basis fields and attractive row pricing alone do not demonstrate it.

### Perplexity

**Distinct capability:** standalone Search independent of Agent with web/fast modes; multi-query bundle, filters; managed Agent and tools, background retrieval/reconnection, function/remote MCP integration and separate Computer/Orchestrator platforms.

**Actual:** 8 Search REST successes; local four-tool MCP *catalog only*; no Agent/tool call. Search multi-query returned pooled hits without per-query attribution. See [matrix](../providers/perplexity/09-final-capability-matrix-v0.1.md), [closure](../providers/perplexity/12-first-pass-closure-v0.1.md), [report](../../../../research-poc/search-provider-atlas/perplexity/REPORT.md), [Agent cost/lifecycle study](../providers/perplexity/10-agent-lifecycle-and-cost-v0.1.md).

**Unknown:** Agent total steps/tools/token budget *as a hard financial cap*, cite entailment and external actions, hosted MCP, durable state retention, SDK Windows compatibility. An Agent preset `max_steps` is not a maximum tool-invocation count or billable token bound. **Confidence:** high narrow Search, low autonomous research and hard spending admission.

### Microsoft

**Distinct capability:** strong owned-index lexical/vector/hybrid/semantic retrieval, stable extractive knowledge base, enterprise ACL/connector surfaces; Foundry Bing grounding and deep research are separately documented, *not* evidence of general purpose ranked-web Search REST.

**Actual:** Japan East Free synthetic resource creation, six uploads, four query types, two extractive KB retrievals with source activity, 3 refs/3 extracts each, scoped IAM grant and independent logical cleanup. One retrieved record was generic and the semantic `answers` field was empty; it was not requested as an answer extraction test. See [matrix](../providers/microsoft/15-capability-execution-matrix-v0.1.md), [report](../providers/microsoft/19-completed-free-search-retrieval-results-v0.1.md).

**Unknown:** web grounding, generative planning, actual multi-user ACL filtering/revocation, advanced ingestion, licensing, independent retrieval quality and paid billing. **Confidence:** high for narrow owned-index read/write and cleanup; low for public web and managed agent. **Counter-hypothesis:** excellent enterprise retrieval may not help primary public-web discovery except through separate service/contract.

### Google

**Distinct capability:** Gemini Search grounding (model-directed, not raw SERP), URL Context, File Search/Vertex/RAG, indexed website/customer content, interactions/Deep Research, Workspace/Drive/Document AI, BigQuery. Different service contracts and region/pricing terms apply.

**Actual:** selected Gemini 3.5 model-only requests, one owned URL Context success, three File Search imports, filtered attributed File Search retrieval and cleanup; **no** Google Search grounding. Historical byte-exact capture limitations are acknowledged, not retroactively reconstructed. See [matrix](../providers/google/14-google-final-capability-matrix-v1.md), [closure](../providers/google/17-google-first-pass-closure-report-v1.md), [reconciliation](../providers/google/15-google-execution-reconciliation-v1.md).

**Unknown:** Google Search grounding entitlement/retention and internal query fan-out caps, third-party source evidence rights; Vertex/Enterprise website/ACL/agent runtime actual semantics; posted invoice; physical erasure. **Confidence:** high for selected owned URL/File features; low for broadly applicable web search/deep research.

### Firecrawl

**Distinct capability:** content acquisition and site traversal (Scrape/Map/Crawl/Batch), optional structured extraction/caching, Search verticals, developer/government indexes, and separately documented Agent/Monitor/Browser.

**Actual:** isolated Pages two-HTML owned fixture; 16 approved cases, 31 REST requests, all API-success HTTP statuses; positive Scrape/JSON/formats/cache, Map two URLs, bounded Crawl/Batch terminal/cancel, Search/news/images/developer/gov. 24 consumed Free credits reconciled. But Search+Scrape empty, Crawl missed beta HTML in one completion by returning sitemap, Batch charged a 404 and cancellation did not mean no completed work. See [live record](../providers/firecrawl/14-isolated-pages-live-execution-20261012.md), [execution matrix overlay](../providers/firecrawl/06-capability-matrix-v0.1.md).

**Unknown:** general third-party extraction fidelity, positive Search+Scrape, source PDF, runtime browser, deep Agent, Monitor change semantics and full retained source-rights. Rights restrictions forced third-party prose/image omission; this limits citation tests. **Confidence:** high narrow owned scraping, inconclusive coverage of requested traversal, low on unexecuted product families.

### Tavily

**Distinct capability:** standalone Search modes + Extract + Map/Crawl, and separately advertised Research mini/pro. Local MCP tools may carry different defaults than REST.

**Actual:** 17 Search/Core provider POSTs (two campaigns); basic/batch/MCP Extract success; advanced Extract fetch failure; Map/Crawl HTTP 200 with empty outputs and reported usage 0; guarded selected MCP tools. Research **never started**. See [matrix](../providers/tavily/21-final-capability-matrix-and-closure-v0.2.md), [anomalies](../providers/tavily/22-core-anomaly-investigation-v0.1.md), [closure](../providers/tavily/24-first-pass-closure-decision-v0.1.md).

**Unknown:** Research finite duration/total charges under this account, accepted create with missing ID, durable ownership/cleanup, stream-ID recovery, deep citations; positive graph capability; advanced extraction formatting. Published mini maximum 110 credits is not a provider-side lifecycle/recovery guarantee. See [specific vendor questions](../providers/tavily/23-research-gate-resolution-v0.1.md). **Confidence:** high narrow Search, inconclusive traversal, low research operation.

## Cross-cutting contradiction / chronology register

| ID | Observation in tension | Correct disposition | What would resolve it |
| --- | --- | --- | --- |
| X01 | Early provider dossiers say nothing executed; subsequent reports show REST/MCP successes | **Chronology**, not contradiction. Final dated matrices supersede early execution status, do not overwrite history | Read final matrix + actual request evidence |
| X02 | HTTP200 versus empty Map/Crawl or incomplete requested Crawl | Distinguish *transport*, *functional coverage* and *factual result*; Tavily graph I, Firecrawl completed-but-incomplete coverage | Positive owned multi-page graph with exact expected URLs, permitted repeat under new plan |
| X03 | Exa historical/source MCP declaration versus actual hosted `objective` requirement/deep omissions | Product/version/transport divergence; no REST↔MCP parity | Independent pinned hosted catalog + exact schema and restricted execution |
| X04 | Brave intended Context snippet caps versus seven returned chunks | Documented soft count; no token-level measurement. Do not infer token violation | Retain allowed text lengths/tokenizer and actual selected API version |
| X05 | Brave MCP error versus successful REST and functioning provider | MCP request failed *pre-network* in Atlas policy/canonicalization; provider did not reject HTTP | Correct offline canonicalization; new guarded live MCP test needs fresh approval |
| X06 | Parallel source age/date filters versus null publication fields | Provider metadata cannot independently validate time filtering; no conclusion of working or broken filtering | Compare to original publisher timestamps with stable permitted corpus |
| X07 | Parallel `cancelling` status and Task stream versus group resumable event semantics | Status vocabulary does not prove Task cancel endpoint; streams differ | Published supported API proof and gated lifecycle test |
| X08 | Microsoft `reasoningTokens` and KB activities versus absence of configured planning model | Counter is observed; no evidence of hidden LLM calls or absence thereof | Service-specific metering/tracing contract + isolated test |
| X09 | Google File Search exact file GET 403 post-cleanup versus empty complete list | API absence via list + store checks supported; 403 is not 404, physical erasure unresolved | Provider data lifecycle agreement/audit |
| X10 | Tavily published Research mini 110 max versus lack of admissible run | A price maximum does not prove finite duration, account tariff, recoverable identity or stored-state rights | Written entitlement/lifecycle/unknown-ID support; then separately approved execution |
| X11 | Firecrawl 16 recipes, 31 REST calls, 18 successful jobs vs 24 credits | Different units (recipes/HTTP/status polls/docs/billable jobs). Delayed CSV reconciles credits; not evidence of 31 billed actions | Metered per-operation+account reconciliation, retained original counters |
| X12 | Uniform provider features on marketing comparison charts versus distinct REST/MCP/SDK fields | Interfaces are first-class evaluation dimensions | Test each required concrete access path and version |
| X13 | Reproducible hashes versus unretained content | Hash supports integrity, not relevance or claim support; rights prevent reconstructing text | Rights-safe evaluation design with lawful captures or evaluator at acquisition time |
| X14 | Synthetic Free plan nominal zero versus universal zero or future no-charge claims | Limited account/basket evidence, no posted invoices/contractual pricing guarantees | Contract & delayed meter reconciliation in authorized test |

## Privacy, licensing and evidence storage: preliminary—not legal advice

The research [rights supplement](../privacy-rights-and-independent-evidence-v0.1.md) describes Exa, Brave and Parallel terms in depth. Provider-specific additional assessments:

- [Exa pricing/security/rights](../providers/exa/11-final-capability-matrix-v0.1.md) distinguish standard query improvement and Enterprise ZDR; Websets and Connect are separate.
- [Brave rights closure](../providers/brave/07-closure-and-remaining-gaps-v0.1.md) says standard Search Results including generated results are transient-only with restrictions on storage/redistribution/AI evaluation. Do not claim historical result snippets are retained; their older proof is mostly structural/hashes.
- [Parallel closure/rights](../providers/parallel/08-closure-and-remaining-gaps-v0.1.md) flags End Customer limits, evaluation-publication consent, Memory opt-out/clear vs deletion and ZDR incompatibility with some stateful surfaces.
- [Perplexity governance](../providers/perplexity/11-governance-and-discovery-boundaries-v0.1.md) separates standalone Search from background Agent and different Computer authorization; no universal retention promise.
- [Microsoft access/rights](../providers/microsoft/05-access-pricing-and-rights-v0.1.md) depends on Azure service/product, tenant corpus authorization and Bing/Foundry/Graph licensing.
- [Google economics/rights](../providers/google/05-economics-privacy-rights-v0.2.md) and [remaining gaps](../providers/google/16-google-remaining-gaps-and-rights-v1.md) separate Developer/Cloud/Workspace and grounded Web Search output controls.
- [Firecrawl credits and rights](../providers/firecrawl/05-credit-cost-and-rights-v0.1.md) and [live record](../providers/firecrawl/14-isolated-pages-live-execution-20261012.md) document owned-fixture retention vs third-party text omission.
- [Tavily account and rights](../providers/tavily/06-pricing-privacy-and-account-constraints-v0.1.md), [Research gate](../providers/tavily/23-research-gate-resolution-v0.1.md) preserve model-training/improvement and state/deletion uncertainty.

**PII consequence:** query minimization/sanitization, personalized-context admission, authorized source storage and evaluation, cross-user caching, monitoring history and generated answer reuse are separate product decisions. Enterprise ZDR is neither automatic nor equivalent to complete source-output rights. Deleting a local record does not prove provider physical erasure. We need terms applicable to each chosen exact product, account and processing purpose before durable World Knowledge design.

## Independent research evidence — bounded external context

The [rights/evidence supplement](../privacy-rights-and-independent-evidence-v0.1.md) records:

- [Artificial Analysis Search API methodology (2026-08-18)](https://artificialanalysis.ai/articles/search-api): answer-oriented fixed model/context design, some private ground truth; not directly raw retrieval qrels, our cost, our PII tasks or legal clearance.
- [Similar Accuracy, Unequal Evidence, revised 2026-09-13](https://arxiv.org/abs/2607.10198v2): selected providers and independent evaluation of evidence/action behavior; scope, frozen model, snippet inequity, sample and annotation limits; cannot rank all eight.
- [Agent First Tools official-docs experiment (2026-05-12)](https://agentfirsttools.com/benchmarks/official-docs-search-api-may-2026/): narrow 30-task official docs workload with commercial interest disclosure, not broad supported-answer quality or managed research ranking.

This evidence supports **benchmark design lessons**, not a cross-provider selection. Provider self-benchmarks remain DOC, not independent.

## Source fidelity / review checks before accepting this synthesis

1. Every important assertion links to dated matrix, closure or report; preserve raw original files unchanged.
2. Original artifacts and manifests remain unmodified; drafts append interpretation only.
3. No matrix `E` is a blanket product-wide execution label and no `?` indicates proved absence.
4. Published prices, temporary conservative reservations, observed response usage, dashboard balances and posted invoices are different objects.
5. Conflicting data are recorded with date/interface/account; uncertain cause remains uncertain.
6. Future benchmark rights are established *before* collecting or publishing provider results.
