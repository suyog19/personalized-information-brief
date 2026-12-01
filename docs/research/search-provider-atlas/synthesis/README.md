# PII Search Provider Capability Atlas — Cross-provider synthesis (discussion draft)

**Date:** 2026-10-12. **Status:** DRAFT / evidence-led decision analysis; **no vendor selection, production approval, paid experiment or PII implementation change**.

> **Main question:** How can PII assemble reliable, comprehensive, evidence-driven research from search, discovery, extraction and agentic investigation capabilities, without mistaking working endpoints for sound research?

## Repository verification and authoritative baseline

Read from repository `main`, not conversation recollections. Each of these eight provider dossier directories and eight isolated `research-poc/search-provider-atlas/<provider>/` workbenches exists on `main`. Primary current closure/matrix entry points:

| Provider | Main-branch final assessment | Live/canonical execution evidence |
| --- | --- | --- |
| Exa | [Matrix](../providers/exa/11-final-capability-matrix-v0.1.md), [closure](../providers/exa/12-closure-and-remaining-gaps-v0.1.md) | [REST report](../../../../research-poc/search-provider-atlas/exa/REPORT.md), [hosted MCP report](../../../../research-poc/search-provider-atlas/exa/hosted-mcp/REPORT.md) |
| Brave | [Matrix](../providers/brave/06-final-capability-matrix-v0.1.md), [closure](../providers/brave/07-closure-and-remaining-gaps-v0.1.md) | [Report](../../../../research-poc/search-provider-atlas/brave/REPORT.md) |
| Parallel | [Matrix](../providers/parallel/07-final-capability-matrix-v0.1.md), [closure](../providers/parallel/08-closure-and-remaining-gaps-v0.1.md) | [Report](../../../../research-poc/search-provider-atlas/parallel/REPORT.md) |
| Perplexity | [Matrix](../providers/perplexity/09-final-capability-matrix-v0.1.md), [closure](../providers/perplexity/12-first-pass-closure-v0.1.md) | [Report](../../../../research-poc/search-provider-atlas/perplexity/REPORT.md) |
| Microsoft | [Matrix](../providers/microsoft/15-capability-execution-matrix-v0.1.md), [final free retrieval](../providers/microsoft/19-completed-free-search-retrieval-results-v0.1.md) | [Execution/cleanup](../providers/microsoft/retrieval-execution-20261011/execution.json) |
| Google | [Matrix](../providers/google/14-google-final-capability-matrix-v1.md), [closure](../providers/google/17-google-first-pass-closure-report-v1.md) | [Execution manifest](../providers/google/execution-20261012-v3/manifest.json), [reconciliation](../providers/google/15-google-execution-reconciliation-v1.md) |
| Firecrawl | [Current execution overlay](../providers/firecrawl/06-capability-matrix-v0.1.md), [live report](../providers/firecrawl/14-isolated-pages-live-execution-20261012.md) | [Preserved actual bundle](../providers/firecrawl/execution-20261012/) |
| Tavily | [Current matrix](../providers/tavily/21-final-capability-matrix-and-closure-v0.2.md), [closure decision](../providers/tavily/24-first-pass-closure-decision-v0.1.md) | [Core execution](../providers/tavily/20-pages-core-execution-and-reconciliation-v0.1.md), [anomalies](../providers/tavily/22-core-anomaly-investigation-v0.1.md) |

Governing context: [Atlas charter](../00-research-charter-and-decisions.md), [evidence-preservation protocol v0.2](../evidence-preservation-protocol-v0.2.md), [cross-provider rights supplement](../privacy-rights-and-independent-evidence-v0.1.md), [PII research principles](../../../architecture/research-agent-prompt-first-resilience-principles-v0.1.md), [bounded first-slice ADR](../../../architecture/adr-on-demand-adaptive-research-routing-v0.1.md) and [agent runtime contract](../../../architecture/pii-agent-runtime-capability-contract-v0.1.md). Earlier dossier statements may have been superseded by subsequent live work; prefer dated closures over historical snapshots. A file being on main does not make its stated execution/result conclusions broader than their original scope.

## Executive synthesis: findings supported by the first pass

1. **Provider labels hide distinct jobs.** Public-web result discovery; specialized news/vertical search; known-URL acquisition; indexed owned-corpus retrieval; grounded answer generation; stateful research; monitoring and entity tracking are not substitute operations. Microsoft/Google owned-data search cannot be scored as a demonstrated substitute for general-web discovery; conversely general web results do not supply ACL-controlled owned-data retrieval. See [matrix](02-capability-matrix.md).
2. **We have endpoint and lifecycle evidence, but not a comparative research-quality verdict.** Executed selected standalone web Search: Exa 10 REST searches, Brave 10 successful REST calls across Search/verticals/context, Parallel 8 REST Search calls, Perplexity 8 standalone Search calls, Tavily 17 historical Search/Core POST operations, Firecrawl a bounded 16-case basket including Search and Scrape. Microsoft executed tiny synthetic Azure AI Search + stable extractive retrieval; Google executed selected model/URL Context/File Search on owned inputs, *not* Google Search grounding. Different test tasks, returned fields and retention restrictions preclude fair ranking. Source reports above are authoritative for counts and variants.
3. **Managed deep-research behavior is materially under-proven.** Exa's *Search deep modes* were exercised, but its durable Agent wasn't. Parallel Task, Perplexity Agent, Tavily Research, Firecrawl Agent and the Google/Microsoft long-running research families were not live-tested end to end. Native ability to start a task, recover an ambiguous creation, inspect steps, verify citations, bound total exposure and delete state cannot be extrapolated from DOC or a discovered MCP tool.
4. **Acquisition is a separate bottleneck.** Firecrawl extracted owned markers, JSON, HTML and cache metadata; its bounded Crawl returned a sitemap instead of the second HTML page. Tavily Map/Crawl yielded empty outputs despite HTTP 200. Exa Contents and Parallel Extract succeeded on limited inputs, but full fidelity/robustness remains unmeasured. Search+Scrape was not positively demonstrated in Firecrawl's empty result case.
5. **Trustworthiness requires PII-controlled independent checks.** Rankings/snippets are *candidates*; a generated answer or provider basis/citation is a claim to be verified against inspected underlying sources. Claim-to-passage entailment, source independence, conflicting evidence and sufficiency are not established by any of these first-pass baskets. The user should see `supported`, `partial`, `inconclusive`, or `technical failure` honestly, not a fluent unsupported final answer.
6. **Operational details can reverse apparent capability parity.** Exa live hosted MCP schemas differ from REST/source; Brave local MCP Search failed *before network* and may fan out for Local; Parallel Task versus group SSE replay differs; Perplexity MCP output contracts omit REST fields; Tavily Research ID recovery is unproved; Firecrawl cancellation may occur after documents already complete. Comparing `has MCP` or `supports async` as Boolean badges is misleading.
7. **Rights can invalidate an otherwise attractive architecture.** Exa's ordinary query improvement/retention and separate Enterprise/ZDR restrictions, Brave standard transient-only Search Result storage and evaluation restrictions, Parallel end-customer/reuse limits and Memory defaults, and separate Google/Microsoft/Tavily/Firecrawl service/source rights create product-level admission questions. In particular, a durable cross-user evidence cache, benchmarking corpus and personalized query dispatch must not be assumed permissible. See [rights](../privacy-rights-and-independent-evidence-v0.1.md), [provider-specific dossier rights](03-evidence-and-provider-profiles.md).
8. **One-time versus recurring research has different economics and correctness.** A $0.005 search does not price a multi-step investigation, follow-up extraction, reranking, evaluator, regeneration or monitor lifetime. Monitoring requires state ownership, rate/recurrence control, event deduplication, staleness policy, revocation/correction, bounded spend and publication fences. Some advertised caps constrain a single invocation, not the total *useful outcome*.

**Provisional conclusion:** There is enough evidence to design a fair evaluation and narrow next tests, **not enough to choose a production provider stack**. A single-provider solution and composed providers must both remain candidate strategies. [Options](04-solution-options.md).

## The key conceptual separation

```text
Accepted user intent (meaning fixed; private context governed)
       |
Research strategy / investigative routing (semantic decisions)
       |
Discover candidate sources → access/inspect material → retain permitted evidence
       |                                        |
       +→ freshness, credibility, diversity, contradiction checks
                                                |
                   independently assess claim support + sufficiency
                                                |
             supported / partial / inconclusive / technical failure
                                                |
            scoped, versioned output; optional later revalidation
```

This is a **capability decomposition for evaluation**, not a prescribed rigid execution pipeline or decision to build each box as an agent. The accepted CanonicalIntent remains authoritative, the Research Agent may adaptively choose investigations, and deterministic runtime/policy boundaries own authorization, budget, durable external-operation records, provenance integrity and safe publication.

## Documents and review order

1. [Evaluation framework](01-evaluation-framework.md): requirements by intent class; mandatory gates versus comparative dimensions; cross-cutting rights/recovery.
2. [Complete first-pass family-by-provider matrix](02-capability-matrix.md): product/API and evidence status for broad capabilities; direct evidence links; no false equivalence or rolled-up score.
3. [Evidence register, eight provider profiles and contradictions](03-evidence-and-provider-profiles.md): observed outcomes versus marketing/source claims; legal and financial limits.
4. [Complementarity and strategy analysis](04-solution-options.md): single and multiple provider patterns, managed-agent and PII-led research, independent validation.
5. [Prioritized gaps, controlled benchmark and next decision phase](05-gaps-and-validation.md): decision-changing unknowns; vendor questions; no approved spend.
6. [Independent Evaluator assessment contract — v0.1 (discussion proposal)](06-independent-evaluator-assessment-contract-v0.1.md): ten evidence/sufficiency criteria, objection severity, evidence-based verdicts and bounded critique; no model or topology chosen.
7. [Comparative research strategy evaluation plan v0.1](07-comparative-research-strategies-evaluation-plan-v0.1.md): single-provider baseline, complementary sequential/parallel sources and adaptive Research Agent; controlled tasks, causal comparisons, rights gates and no provider selection.
8. [Initial pilot questions and success criteria v0.1](08-initial-pilot-questions-and-success-criteria-v0.1.md): six exact benchmark questions across factual, comparative and contradictory research, with task-specific sufficiency and calibration notes.
9. [Initial skills/tools and $5 budget admission v0.1](09-small-pilot-tool-skill-and-budget-admission-v0.1.md): the user's new **USD5 shared approval**, staged exposure planning, exact admission gaps, and a one-task start sequence. No billable execution has occurred.
10. [Research Agent context inventory and controlled comparison v0.1](10-research-context-inventory-and-controlled-comparison-v0.1.md): authoritative Intent, optional plan, advisory User Understanding, prior World Knowledge, working state, skills/tools, policy and evidence; freeze non-provider context for valid experimental comparisons.

## Decisions deliberately open for discussion

- Which PII intents define the minimum viable research quality bar? Broad public web, specialized/regulated research, known-URL tracking, owner-private information and deep multi-step work may need different gates.
- Which sources/data types must be durably retained, for how long and under whose authorization? If evaluation/storage rights are absent, does a provider remain admissible for ephemeral processing only?
- What independent claim-entailment and research-sufficiency review is required before PII publishes a supported outcome?
- What *maximum bounded cost per useful verified outcome* and maximum recurrence exposure are acceptable in each intent class?
- Under what evidence would a specialist provider materially improve outcomes versus add latency, overlap and lock-in?

**No final selection or implementation mandate is recorded in this draft.**
