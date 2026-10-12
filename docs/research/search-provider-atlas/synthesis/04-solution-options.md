# Complementary capabilities and solution strategies — alternatives, not selection

**Status:** Discussion options only, 2026-10-12. No proposed system diagram here is a production decision or implementation authorization. The [charter](../00-research-charter-and-decisions.md), [Research Agent design principles](../../../architecture/research-agent-prompt-first-resilience-principles-v0.1.md) and [adaptive routing ADR](../../../architecture/adr-on-demand-adaptive-research-routing-v0.1.md) require exact CanonicalIntent and permit agentic selection of tools, with independent runtime controls.

## Agreed strategy — simplest credible research capability first (2026-10-12)

**Start with the simplest credible research approach; retain clean extension points, and introduce multiple providers, new specialists or more elaborate orchestration only after controlled evaluation shows material benefit.** This is an evaluation and evolution principle, **not** the selection of any provider, fixed pipeline or production architecture.

- Establish a minimal baseline research configuration that can investigate exact accepted intents with inspected evidence, a simple independent final sufficiency assessment and safe, bounded operational controls. The concrete search/extraction provider(s), agent/model and adapter contracts remain **unselected**.
- Benchmark the baseline by intent class on correct supported outcomes, authoritative/contradictory source discovery, claim entailment, appropriate partial/inconclusive answers, cost per useful result, latency and failure resilience.
- Add a second search source, specialist extractor, managed deep-research service, selective intermediate review, or recurring intelligence feature **only** when measured marginal improvement justifies incremental complexity, spend, vendor rights and operational risk.
- Preserve replaceability and future composition as design qualities; do **not** implement general-purpose multi-provider orchestration, speculative abstractions or a large evaluator hierarchy merely because those options exist.
- Simplicity never waives evidence fidelity, user authorization, rights, durable operation safety, budget controls, independent sufficiency review or version-fenced publication.

**Benchmark before expansion, not before every basic design action.** Target the smallest end-to-end useful capability and make extra sophistication earn its place with evidence. Source/provider quality uncertainty remains unresolved pending matched tests. No new experiments or application changes are authorized by this decision.

## Agreed multi-provider non-exclusivity within a single intent (2026-10-12)

**The eight Atlas providers are not mutually exclusive, including when fulfilling one accepted user intent.** A single investigation may lawfully and safely combine different providers for candidate discovery, specialized retrieval, known-URL extraction, deep research or cross-checking, either sequentially or in parallel. The Research Agent should retain discretion to choose based on currently observed gaps and expected marginal value, while deterministic controls enforce provider-specific entitlements, rights, budgets, identity, retry/recovery and evidence provenance.

This is compatible with the **simplicity-first** direction: the initial reference evaluation may exercise a minimal combination, but **one provider per intent is neither a principle nor a product restriction**. Multi-provider use is available as an option to validate, not a mandatory fan-out to all eight. When one authoritative source suffices, extra calls can be wasteful; when complementary retrieval is likely to reveal independent sources, disconfirming evidence or inaccessible content, using more than one provider may be warranted.

**Important:** Multiple provider responses do not automatically constitute multiple *independent* sources; provenance, URL/original-document identity, syndicated evidence, source inspection and retention permission must still be examined. Added complexity should be evaluated by improvement in supported outcomes, useful counterevidence and coverage relative to cost, latency and operational risk.

The eventual selection and dynamic routing mechanism remain undecided. No provider calls or product implementation are authorized by this clarification.

## Agreed skill- and tool-oriented research approach (2026-10-12)

**The Research Agent should be given a goal, context, appropriate research skills and a catalog of bounded tools; it should select useful actions adaptively rather than follow a hardcoded provider chain.** This continues the already agreed [prompt-first Research Agent principles](../../../architecture/research-agent-prompt-first-resilience-principles-v0.1.md), particularly principle 5; it is not a new product architecture or implementation decision.

- **Skills = research guidance and reusable know-how.** For example, how to seek authoritative sources, look for credible contradictions, assess coverage, or investigate changing facts. A skill may describe how a specialized provider capability is useful; a written vendor “skill” by itself does not prove its functionality or entitlement.
- **Tools = executable, bounded capabilities.** For example, `search_web`, `inspect_url`, `extract_document`, `search_specialist_source`, or an admitted `start_managed_research`. Specific adapters can use direct REST, SDK, MCP or a vendor-hosted research service as appropriate. Those interfaces need not have feature parity, and some capabilities need provider-specific parameters.
- **Providers = possible implementations of one or more tools**, not mutually exclusive choices for an intent. The same investigation may use zero, one or multiple providers sequentially or in parallel when justified; the Agent need not invoke every available provider.
- **Agent = semantic choices.** It decides what evidence to seek, which exposed skills/tools apply, what to inspect, whether to pursue counterevidence and when to propose completion. A skill must not silently override CanonicalIntent or impose a mandatory search sequence.
- **Runtime/policy = deterministic controls.** It enforces authorization, legal data-use boundaries, budgets, rate/retry/idempotency policy, persistent operation records, observability and publication fences independently of skill prose or model decisions.

**For the comparative A/B/C experiment:** apply a common base research methodology skill and independent final evaluator to all arms. Change the **eligible tool catalog / choice policy**, not the task meaning: A permits a designated discovery source; B a predeclared complementary set; C adaptive selection among the same eligible bounded capabilities. This isolates the value of provider composition and adaptive selection without presuming an agent-specific orchestration framework.

**Simplicity rule:** do not pre-build a generic skill framework, exhaustive provider abstraction, or eight-tool integration before evidence demonstrates a need. Begin with useful tool descriptions and one lightweight methodology skill; retain room for specialist skills and additional tools later. No provider, transport or model is selected by this principle.

## 1. Complementarity map: what might genuinely combine

| Functional role | Observed relevant possibilities | Independent capability needed before promising an end-to-end result |
| --- | --- | --- |
| Broad public-web candidate discovery | Exa, Brave, Parallel, Perplexity, Tavily selected REST; Firecrawl limited Search | Task-specific relevance/recall, diversity and rights tests. Different provider does not necessarily imply independent index or better result |
| News/vertical/specialized discovery | Brave news/images/video/local; Firecrawl government/developer; Parallel Image and licensed indexes; Exa categories; Google/Microsoft separately scoped ecosystems | Reliability of specialized indexes, real authoritative sources, publisher timing and permission; don't substitute image metadata for inspected image claims |
| URL/HTML acquisition | Firecrawl Scrape, Exa Contents, Parallel Extract, Tavily Extract, Brave LLM Context; Google URL Context owned test | Same-source formatting fidelity, links/quotes, JS/PDF failures, provenance and legal retention |
| Managed long-running research | Exa Agent, Parallel Task, Perplexity Agent, Brave Answers Research, Tavily Research, Firecrawl Agent, Google/Microsoft deep research docs | Actual end-to-end execution, citation entailment, recoverability, account entitlement, finite total cost and stored state/privacy; evidence today low |
| Customer-owned/private content | Executed Microsoft Azure AI Search, Google File Search, plus documented enterprise connector/ACL products | Cross-tenant permissions/ACL revocation, ownership, residual data, indexed corpus coverage, separate rates; not default public web |
| Change/watch | Exa Search Monitors + beta entity Agent Monitors; Parallel Monitors/FindAll/Memory; Firecrawl Monitor; enterprise ingestion/change APIs | False changes, missing updates, lifetime control, dedup, deletion, revalidation; DOC/SRC only for most |
| Independent evidence/claim evaluation | PII research/evaluation capability (architecture under discussion), possibly using separate LLM and deterministic provenance controls | Independent original-source access, entailment evaluation with calibrated error, side-by-side disagreement studies, human adjudication on consequential uncertainty |

The columns are **candidates for tests**, not product endorsements. Search+extract are often complementary, but only when legal rights, common source IDs, bounded fan-out and correct per-source lineage exist. Different vendors can retrieve duplicate syndicated material; provider count is not evidence independence.

## 2. Strategy A — One direct Search provider, bounded fetch and one evaluator

**Flow:** PII research strategy selects direct Search; PII or provider fetches chosen URLs; PII applies independent provenance/sufficiency checks; optional alternative source on failure.

- **Advantages:** simplest repeatable integration and cost accounting; one retrieval ranking to debug; low synchronization burden.
- **Costs/latency:** straightforward requests but repeated revisions/fetch still add; serial query/fetch may be slower for hard tasks.
- **Risks:** source/index bias, blind spots, availability concentration, overreliance on one provider's scores; rights may prohibit durable evidence.
- **Evidence:** selected direct Search and some fetch endpoints genuinely executed, *not* a supported end-to-end benchmark.
- **Decision test:** does a second source materially improve recall/authority over a strong single-provider baseline on PII intents?

## 3. Strategy B — Complementary search providers with selective fallback or corroboration

**Flow:** one source first; trigger a different retriever for low-confidence/no-coverage/high-risk intents, disconfirmation or service error; normalize candidate locator/observations while retaining provider-specific details.

- **Advantages:** potential coverage and resilience gain; independent retrieval pathways might find omissions.
- **Trade-offs:** higher spend, duplicate results, extra retrieval/merging/evaluation, cross-provider source-rights conflicts and rate-limit management.
- **Quality caveat:** multiple engines may share upstream content and rank the same popular pages. Treat independent *underlying origin* as the unit of corroboration.
- **Evidence:** different REST providers executed on synthetic tasks, but no paired PII workload measures marginal complementary recall.
- **Decision test:** `incremental_relevant_primary_sources`, `new_counterevidence`, `verified_questions_resolved`, and incremental cost/latency relative to baseline; use sequential and parallel arms.

## 4. Strategy C — Search specialized for discovery + extraction specialized for fidelity

**Flow:** Search suggests canonical URLs; specialized extractor obtains underlying authorized HTML/PDF/structured content with source version/timestamp; PII compares source anchors, verifies claims, and records allowable excerpts or metadata.

- **Advantages:** decouples ranking from page parsing; may address JS, partial pages, PDF/JSON, crawl. Useful for known-site investigations and #4 watches.
- **Trade-offs:** extra calls and bytes, robots/paywall/SSRF controls, URL canonicalization, source-side changes between search and acquisition; two vendors' licenses and retention terms.
- **Evidence:** Firecrawl owned HTML extraction is positive; Exa Contents/Parallel Extract/Tavily selected Extract also positive; Firecrawl crawl coverage and Tavily graph behavior are partial/inconclusive.
- **Decision test:** run rights-safe common owned/CC0 HTML/PDF fixtures and hard web-edge cases; measure text/span/table/link fidelity and true recovery, not HTML200 alone.

## 5. Strategy D — Managed deep-research engine, independently verified

**Flow:** Submit an authorized bounded question to a provider Agent/Task, receive claims/citations/trace; independently fetch and verify source support; reject unsupported or incomplete conclusions and optionally commission independent searches.

- **Advantages (unproven):** autonomous follow-up, provider-internal tools, possibly faster discovery for complex tasks with less PII strategy logic.
- **Costs:** potentially variable tokens, tool fan-out, recurrent/partial jobs, incomplete logs, private provider state, source citation only as output rather than a reusable evidence graph.
- **Reliability risk:** unknown create result, client timeout vs server continuation, cancel race and secondary tool charges; ordinary provider citations don't validate entailment.
- **Evidence:** current Atlas has published lifecycle interfaces but almost no live end-to-end managed Agent/Task runs. Exa Deep **Search** execution does not establish Agent lifecycle or claim correctness.
- **Decision test:** first obtain contractual finite run admission and retention/rights; then test controlled complex/contradictory tasks, disconnection/cancel/unknown-ID handling, independent claim scoring and spend.

## 6. Strategy E — PII-controlled adaptive Research Agent over bounded tools

**Flow:** accepted intent + approved context + methodology guidance → PII Research Agent chooses next search/fetch/inspect/revisit/finish action. Deterministic adapters/runtime authorize, meter, persist, reconcile and trace; independent evaluator reviews sufficiency and source-to-claim entailment before publication.

- **Advantages:** control of investigation objective, stopping, counterevidence, cross-provider routing and PII-specific outcome semantics; explicit domain provenance and version-bound publication.
- **Costs:** more orchestration, evaluation, operational complexity, model iterations and engineering verification. An evaluator also has failure modes and costs; LLM disagreement is not proof of correctness.
- **Evidence:** [PII principle](../../../architecture/research-agent-prompt-first-resilience-principles-v0.1.md) establishes intended separation; current Atlas only tests underlying vendor endpoints. This strategy's *quality benefit is unproven*.
- **Decision test:** compare PII-led and managed research under matched evidence/time/cost, source-access and independent adjudication. Prevent evaluator/model from seeing privileged irrelevant context or accepting self-generated citations.

**Important:** This is not a mandate to build a crawler, search index, general RAG framework, second workflow engine or chain-of-thought recorder. Keep semantics agentic, infrastructure controls deterministic and adaptable.

## 7. Strategy F — Intent-class routing, not a universal engine

**Flow:** by canonical intent/risk/content/temporal need, choose one of: narrow primary-source lookup; broad web comparison; known-URL extraction/watch; authorized private corpus; deep managed/PII-led research; specialty legal/scientific/government sources.

- **Potential gain:** avoids paying for deep research on simple primary-source answers and avoids mistaking global search for private ACL retrieval.
- **Costs:** policy/routing complexity, misclassification risks and inconsistent quality/trace shape. Need routing confidence and safe fallback; not static keyword rules alone.
- **Evidence:** product categories really differ, but routing benefit has not been evaluated on PII workload.
- **Decision test:** per-intent Pareto profile and routing error rate; compare with always-primary and always-multi-source baselines. Do not infer user preferences outside authorization.

## 8. Strategy G — Incremental monitoring, targeted revalidation, research only on meaningful deltas

**Flow:** track authorized sources/topics through scheduled discovery and fetch/compare. Generate versioned raw candidate changes. Determine whether change affects accepted user need; if material, trigger bounded investigative revalidation, counterevidence and #5 relevance assessment.

- **Potential gain:** lower redundant research, better update quality and reuse of prior verified evidence.
- **Trade-offs:** stored state/rights, indefinite recurrence expense, missed external updates, changed-but-irrelevant noise, source disappearance/corrections, URL identity drift and jobs surviving deletion.
- **Evidence:** Exa/Parallel/Firecrawl monitoring capabilities mainly DOC/SRC; Atlas contains no common monitoring-quality test. Firecrawl single cache hit is **not** evidence of change detection.
- **Decision test:** controlled site versions (new claim, correction, cosmetic diff, deletion, moved URL); measure event recall, false alerts, time to verified signal, spend over fixed duration and cancellation/lifetime behavior.

## 9. Independent evaluator and evidence assurance — orthogonal to strategies A–G

A separate evaluation *function* may inspect stored source observations, the claim, its qualifiers, provenance and counterevidence; it need not be a separate Agent in every topology. Another model can reduce shared assumptions **only if** the inputs, objectives, access and evaluation criteria are independently controlled. Do not treat a second LLM's agreement as ground truth.

Design questions:

- Verify the existence and identity of *underlying* sources and exact allowed excerpts; generated citation lists do not prove inspection.
- Detect source duplication/syndication and independently originating contradictions; assess authority without automatically biasing to one host.
- Check entailment at **claim granularity**: supported / contradicted / ambiguous / not found, with scope and time qualification.
- Check intent **sufficiency**: which essential subquestions were resolved, which not, and whether the right output is PARTIAL/INCONCLUSIVE.
- Enforce deterministic provenance/rights/authorization/publication before semantic review. A semantic critic cannot waive contract or spend restrictions.
- Include adversarial tests: cherry-picked citation, outdated page, quote altered punctuation, policy injection, irrelevant primary source, unsupported confidence.

**Agreed evaluation cadence (2026-10-12):** The Research Agent proposes completion; an independent Evaluator checks proposed fully supported conclusions before publication. For complex, contradictory, uncertain or higher-consequence investigations, optional intermediate evaluation can inspect bounded evidence snapshots and return specific gaps or challenges while research is still underway. It is **not** required after every search or imposed as a fixed plan. Trigger selection, evaluator model/topology and numeric limits remain open to empirical testing. Critique does not authorize extra spend, expand accepted intent, or supersede deterministic Runtime controls.

This independent review is a cross-cutting **hypothesis worth benchmarking**, not proof that the combination will outperform one well-designed researcher.

## 10. Comparative decision table

| Strategy | Evidence today | Plausible upside | Main exposure | Cheap/no-paid preliminary work |
| --- | --- | --- | --- | --- |
| A Single primary | Narrow direct Search `EXECUTED` | Simplicity/cost discipline | Recall bias/single-provider | Source-rights review, shared offline task design |
| B Multi-provider selective | Individual Search endpoints `EXECUTED` | Marginal relevant/contrary source discovery | Duplication/extra cost/legal conflicts | Build paired qrels and marginal gain metric |
| C Search + extraction | Some acquisition `EXECUTED`; graph partial | Higher source fidelity | Parse failure/extra cost/rights | Fixture diff and extraction rubric |
| D Managed research + verifier | Mostly `DOC/SRC` | Outsourced multi-step investigation | Unknown state/caps/evidence | Vendor written lifecycle/budget/retention questions |
| E PII adaptive researcher + evaluator | PII design, not comparative execution | Control and traceability | Engineering/model-review complexity | Scenario/reviewer calibration + failure taxonomy |
| F Intent-based routing | Different product families real | Efficient specialization | Routing error/policy complexity | Task taxonomy + gates and sensitivity study |
| G Monitoring/incremental | Mostly `DOC/SRC` | Timely low-redundancy updates | Recurrence/retention/false alerts | Owned versioned fixture and finite scenario plans |

## 11. Architecture implications to preserve, not decide yet

1. PII-controlled **meaning** and accepted CanonicalIntent should remain provider-independent; no vendor query rewrite silently modifies user constraints.
2. Separate discovery candidates from inspected evidence, and inspected evidence from reviewed outcome. Generated summaries must never be upgraded to source quotations.
3. Keep feature-specific adapters possible: a minimal common discovery contract can coexist with capabilities for Deep Search, rich extraction, monitoring and managed tasks.
4. Runtime should own external operation ledger, idempotency/recovery, cost holds, technical retries and cancellation *policy*. Vendor-native job state and SSE are not automatically durable PII state.
5. Provider result IDs, source IDs, canonical URLs, retrieved versions and observed timestamps need explicit lineage bridges; use only lawfully retained artifacts.
6. Recurrence, change and #5 attention are not one-shot #3 search features; lifecycle must account for deletion/revised-intent fences and nontrivial notification quality.
7. Rights and account entitlements are part of the design space. A product's technical availability is not enough to admit personalized queries or World Knowledge persistence.

**No strategy is chosen here.** Debate which options merit validation after the [gap backlog](05-gaps-and-validation.md) and framework thresholds are agreed.
