# Evaluation framework — PII Responsibility #3 and adjacent responsibilities

**Discussion draft · 2026-10-12.** Based on [Atlas charter](../00-research-charter-and-decisions.md), [protocol](../evidence-preservation-protocol-v0.2.md), [PII research principles](../../../architecture/research-agent-prompt-first-resilience-principles-v0.1.md) and [Runtime contract](../../../architecture/pii-agent-runtime-capability-contract-v0.1.md). This is an evaluative framework, not a vendor requirements specification or a fixed execution flow.

## 1. What we are evaluating

Assess a **research service configuration**, not a vendor logo. Specify: provider + product/version + mode + REST/MCP/SDK path + settings + account/region/terms + retrieval/extraction/evaluator policy + retention and repeatability contract. A feature may be DOC for REST, DISCOVERED for one MCP release, and unexercised for a hosted deployment; do not collapse these.

Separate five layers:

1. **Discovery:** find candidate sources relevant to a fixed intent, with justified breadth and time scope.
2. **Acquisition:** obtain underlying source, respecting robots, paywall, authorization, source rights, content type and size.
3. **Evidence reasoning:** extract bounded claims, record source/time/provenance, examine authority/independence/contradictions.
4. **Sufficiency and decision:** judge which intent subquestions are supported, incomplete or disputed; know when further investigation would pay off.
5. **Lifecycle:** execute reproducibly and economically, monitor changes, revalidate evidence and publish only against the accepted intent version.

No vendor must own all layers. PII may own some orchestration and independent evaluation without writing its own crawler or search index.

## 2. Intent families: one strategy is unlikely to fit all

| Intent class | Representative workload | Hard-to-satisfy research requirement | #2 / #4 / #5 dependency |
| --- | --- | --- | --- |
| Narrow factual / official primary-source | Locate a current statutory or language reference, answer precisely | Correct authoritative source; accurate passage/time/version; stop on adequate primary evidence | #2 chooses scope; #5 presents qualifications |
| Exploratory / broad comparison | Compare emerging architectures or products | Diverse sources, balanced counterevidence, avoid source-syndication and selection bias | #2 defines investigation breadth and trade-offs |
| Recent event / news | What happened and what is confirmed? | Event/publication/effective timestamp distinctions; correction-aware verification; multiple independent sources | #4 rechecks and tracks corrections |
| Deep multi-hop / contradictory | Investigate a complex uncertain claim | Adaptive queries, hypothesis revision, citation entailment, explicit unknowns; durable multi-step execution | #2 plans/adapts; #5 handles uncertainty |
| Known-URL or source watch | Notify on an official policy or product change | Stable URL acquisition, version/diff, meaningful-change vs cosmetic-change separation; removal handling | Primarily #4 with #3 revalidation |
| Long-running topic monitoring | Track a market, research area, entity or changing comparison | Incremental discovery, dedup, recall for emerging developments, budgeted recurrence | #4 alerts; #5 personal importance |
| Specialist domain / multi-format | Legal/regulatory, scholarly, government, technical docs/PDF | Index suitability, original primary docs, tables/PDF/layout, legal rights and effective versions | Domain-specific #2 strategy and #5 risk threshold |
| Owner-authorized private corpus | Search licensed organizational docs or user's records | Permissions/ACL revocation, identity isolation, retention, connectors; not equivalent to public web | #1 exact consent; #3 authorized retrieval; #4/#5 private relevance |

For each scenario define acceptable unanswered areas and escalation/clarification behavior. An agent's initiative must not broaden user consent or rewrite CanonicalIntent.

## Agreed sufficiency principle (discussion decisions, 2026-10-12)

**Research sufficiency is intent-dependent; evidence integrity is non-negotiable.** The sufficiency threshold depends on three distinct contextual factors:

1. **Nature of the need:** narrow factual lookup, exploratory comparison, recent event, deep contradiction, authorized private retrieval, monitoring, etc.
2. **User's expressed intended use:** curiosity, learning, planning, informing others, operational choice, or consequential decision. The same topic can require different depth, corroboration and uncertainty handling for different uses.
3. **Consequences of an incorrect or incomplete result:** likelihood and severity of harm, reversibility, time sensitivity and error tolerance, assessed without inventing an unexpressed user purpose.

The universal baseline remains: factual claims must have inspected supporting evidence and traceable provenance; uncertainty/contradiction and missing coverage are reported; no unsupported content is promoted to established fact; accepted CanonicalIntent is not rewritten.

**Purpose ambiguity rule:** Never silently assume the user intends a high-stakes action. Where intended use is unknown, proceed with a proportionate, clearly scoped answer and disclosed limits; request clarification only if the missing purpose materially changes safe research strategy or the conclusion that can responsibly be supported. General domain risk may still require cautious qualification, but it does not justify inferring personal facts or hidden intent.

The investigator proposes what evidence is sufficient for the accepted intent. **Independent evaluation of proposed fully supported conclusions is now an agreed responsibility**, with selective intermediate review; its exact implementation and risk-tier thresholds remain open. See [Evaluator assessment criteria v0.1](06-independent-evaluator-assessment-contract-v0.1.md), a discussion proposal rather than a selected architecture.

## Agreed Research Agent / Independent Evaluator separation (discussion decision, 2026-10-12)

The Research Agent and an **Independent Evaluator** have separate semantic responsibilities. The researcher must **not** serve as the sole approver of its own assertion that the accepted intent has been sufficiently investigated.

- **Research Agent:** adaptively discovers and inspects sources, investigates competing explanations, records supported findings and material uncertainties, identifies remaining evidence gaps, and **proposes** a research outcome and reasoned sufficiency assessment against the exact accepted CanonicalIntent, its expressed purpose and consequence context.
- **Independent Evaluator:** independently examines the proposed claims, original inspected evidence and provenance, coverage of material intent subquestions, uncertainties, contradictions, source independence, and whether the proposed outcome is appropriately supported for the user's intended use and error consequences. It may **accept**, **request targeted further investigation**, or **recommend a qualified PARTIAL/INCONCLUSIVE outcome** where the evidence is insufficient.
- **Controlled return loop:** evaluation feedback identifies explicit gaps and their importance; any renewed research must remain within the unchanged intent, permissions and deterministic time/cost/operation ceilings. Feedback does not authorize an endless loop or unapproved spend. If resolution is impossible within the permitted limits, return an appropriately qualified result rather than implying full support.
- **Hard boundary:** deterministic services/Runtime still enforce rights, identity, budget, authorization, evidence-reference integrity, durable operations, cancellation and publication fencing. Neither the Research Agent nor Evaluator can overrule those controls, silently rewrite canonical intent or make unsupported findings authoritative.
- **Undecided, for later evaluation:** whether the Evaluator uses a different LLM/model, how strongly it is isolated from research hypotheses, exact review thresholds/risk tiers, escalation to a human, and how many cycles or resources may be used. Role independence is an agreed requirement; a particular multi-agent architecture is **not** selected.

## Agreed timing and scope of independent evaluation (discussion decision, 2026-10-12)

**Final outcome review is required for a proposed fully supported research conclusion; intermediate review is selective and risk-/need-triggered, not a compulsory step after every search.** An independent Evaluator can inspect an investigation **before** the Research Agent concludes when this is proportionate to the intent's intended use, consequences of error, observed uncertainty or investigative complexity.

Examples of reasons to seek earlier evaluation include materially contradictory sources, weak primary-source coverage, apparent premature confidence, repeated unproductive queries, consequential decision context, or the researcher's explicit request for a sufficiency check. These are *illustrative candidate triggers*, not a fixed routing algorithm or permission to assume an unexpressed high-stakes purpose.

An intermediate review consumes only authorized and available evidence snapshots; it can identify specific gaps, unsupported interim claims or a questionable direction. It does **not** become a controller issuing mandatory search sequences, override the Research Agent's semantic investigation decisions, inspect private chain-of-thought or launch its own unapproved paid tools. The researcher may adapt its next investigation based on the critique within unchanged intent and limits.

Feedback must be **actionable and bounded**: evidence issue, supporting citation/observation when available, why it matters for intended use, and suggested *question to resolve* rather than a hardcoded provider/tool command. Independent review cycles require explicit resource/time/cost caps and stopping behavior. Where further investigation is impossible or not worthwhile, publish an honestly qualified PARTIAL/INCONCLUSIVE outcome after review instead of indefinitely iterating.

**Still undecided:** exact selection/trigger mechanism, review frequency, evaluator model or multi-agent packaging, quantitative risk thresholds, and whether low-risk partial/inconclusive results require a full separate final semantic review. Validate these choices empirically before turning this discussion principle into execution topology.

## Agreed disagreement resolution and stopping (discussion decision, 2026-10-12)

**Neither the Research Agent nor the Independent Evaluator automatically prevails in a substantive disagreement.** Disagreement is an evidence-gap and uncertainty-management signal, not permission for either role to suppress the other.

1. The Evaluator identifies the **specific** disputed claim, missing evidence, contradiction, sufficiency concern or methodological weakness, tied to available source observations and to the accepted intent, expressed intended use and consequences of error. Unsupported generic criticism is not enough to demand more research.
2. The Research Agent may respond with existing inspected evidence, correct/qualify a claim, or conduct **targeted further investigation** when the unresolved issue is material and the operation remains within already-authorized policy, time and cost limits. It must not modify CanonicalIntent to win approval.
3. The Evaluator reassesses the disputed matter against the evidence and the originally agreed sufficiency standard; it should acknowledge genuine improvements and avoid circular repetition or unnecessary searches.
4. A bounded review/investigation cycle must terminate. If disagreement persists or further investigation is not justified/possible, the research outcome is **PARTIAL** or **INCONCLUSIVE** as warranted, with material limitations disclosed. For consequential cases, an explicitly governed human escalation may be appropriate, but this is not an assumed automatic workflow.
5. **Hard failures remain hard failures:** unsupported source references, missing authorization, prohibited retention, exceeded budgets and unsafe publication cannot be overruled by either semantic role; deterministic controls remain decisive.

The final research record should retain the disputed point, relevant evidence references, feedback/resolution or unresolved status, the explicit stop reason and resulting qualification. Do not expose private chain-of-thought.

**Still open for later measurement:** exact maximum feedback cycles, quantitative escalation thresholds, whether a human is required for a particular impact class, and which model/topology implements the independent review. This principle does not select production architecture or authorize new experiments.

## 3. Admission gates versus comparative merit

**Gate A — Authority, legal and privacy (essential).** Authorized exact user/tenant scope; agreement permits the intended query content, source inspection, transient use and necessary durable evidence under the intended purpose. Distinguish provider *output* license from third-party source copyright, and provider training/retention from PII retention. Prohibited retention cannot be cured by hashing or technical ability to store. Deny and find another approach where rights are not established.

**Gate B — Control of external spend and state (essential).** Every external operation needs a defensible pre-dispatch financial envelope and duplicate-operation policy. Failed/ambiguous creates may need a durable returned ID, caller idempotency or explicit quarantine. Async research needs finite lifecycle/cancellation/cleanup ownership; recurrence has a finite horizon. Prose instructions, client timeouts and observed post-call usage are not hard bounds.

**Gate C — Evidence integrity and authorization (essential).** Support at minimum reconstructable source locator, retrieval/observation timestamp, content-version or hash where legal, attribution/permission status, and explicit distinction between snippet, full inspection, generated synthesis and inference. Prevent citation laundering/prompt injection and never treat result text as trusted instructions. Preserve failure and redaction provenance.

**Gate D — Safe application publication (essential, PII-owned).** Research outcome bound to exact saved CanonicalIntent/version and principal. Deleted/revised intents and late asynchronous results cannot republish stale data. Unknown evidence coverage must produce PARTIAL or INCONCLUSIVE, not fabricated certainty.

**Comparative axes (not gates in all workloads):** retrieval recall, precision, authority discovery, freshness, source diversity, contradiction sensitivity, rich content fidelity, latency, cost per verified useful result, operator burden, deployability, ecosystem stability, specialist scope, monitoring convenience, and lock-in. Thresholds depend on intent: a single original law may be better than twenty derivative articles; early warning may tolerate a fast provisional result but not overconfident publication.

Treat gates as eligibility, **not** a universal proof that an eligible configuration produces quality research. Evaluate gate uncertainty (documented/contracted/tested) separately from merit.

## 4. Capability evaluation rubric

For each cell record: (a) exact surface and parameters; (b) evidence labels; (c) actual demonstration with task/input/output; (d) limitations and failure modes; (e) cost unit and conservative whole-run exposure; (f) data rights, state/retention; (g) confidence; (h) specific disproving/next test.

### Discovery and retrieval

- General public web: topical breadth, languages, geography, obscure/long-tail topics, recall proxies, correct official-source discovery, first-page quality and depth/pagination; provider index bias.
- Query controls: independent tests of domain/path/time/country/language/exclusion/recency; distinguish **accepted parameter** from **causal effectiveness**.
- Current news: difference between event time, publication time, provider index time and extraction timestamp; source update/correction.
- Specialized categories: scholarly, developer/government, entity/local/image/video and connected enterprise indexes; category output is not full-media extraction or truth assessment.
- Source diversity: effective independent origin count rather than number of URLs; syndication and near-duplicates recognized.
- Disconfirmation: adverse facts/counterexamples/primary sources actively sought; do not reward disagreeing sources that lack factual support.

### Content acquisition

- Known URL extraction: exact source version, text passage fidelity, truncation, page sections, links and metadata; JavaScript and dynamic-rendering coverage where authorized.
- PDF/tables/rich media: layout, footnotes, line/page anchors, OCR errors, citations to correct page/region; failure taxonomy.
- Crawl/map: discovered graph versus expected owned fixture graph, completeness by pages/links and robots/no-index policy; require separate positive results.
- Cache/freshness: explicit retrieval/snapshot timestamps, max age behavior, deletion, private-data leakage and rights to persist.
- Source restrictions: robots, paywall, 403, poisoned content, 404, redirects, mismatched MIME, oversize, partial batch failures; graceful recovery instead of silent omission.

### Adaptive/deep investigation

- True planning and query reformulation: audit observable queries, reason for follow-up, coverage of intent subquestions, safe stopping/continuation; agent autonomy without fixed mandatory PLAN/SEARCH/FETCH stages.
- Long-running lifecycle: accepted run ID/owner, idempotency, result retrieval, stream reconnect, cancellation and terminal confirmation, partial output semantics and resumption.
- Vendor-generated outcome: quality of citations, independent extractable grounds, confidence and scope; do not count polished prose as supported fact.
- Observability: tool calls, source IDs, spend, model/version, status/failure and stop reason without logging private chain-of-thought.
- Platform separation: PII semantic research responsibility versus deterministic Agent Runtime/tool ledgers; provider's hosted state is *another* state boundary, not automatically equivalent to PII's.

### Evidence quality

- Source legitimacy, primary-source authority, independence, temporal applicability.
- Quote/span attribution and fidelity **only when permitted by source/output rights**. Where full text cannot be retained, use policy-compliant evidence methods; a hash alone cannot establish entailment.
- Claim-level entailment, support/refutation, contradictions and citation trace; cite supporting and opposing evidence.
- Sufficiency: question/claim coverage with material gaps, severity of unanswered parts, evidence quality, uncertainty, stop rationale. No arbitrary minimum source count.
- Reproducibility: versioned task fixtures/queries/controls, immutable permitted returned metadata/hashes, dated source availability. A mutable web never yields perfect later replay.

### Operations, #4 and #5

- Fixed per-request rate vs actual *total cost per verified outcome*, retries, caching, extraction/agent/evaluation/monitor recurrence, delayed metering, rate limits/concurrency and hard admission.
- Monitoring/change: polling cadence, missed updates, false positive diffs, retract/correction handling, dedup, delta retrieval, source deletion, stop/cancel, revision fences.
- #5 relevance: whether evidence is newly meaningful **for the authorized user intent**, not just text changed; separate research correctness from personalized prioritization.
- Security: SSRF/redirect controls, sensitive content, tenant/ACL, source injection, log/retention, provider data-use and human review.

## 5. Evidence labels and claim discipline

Use independent tags (never a numeric maturity score):

- `DOC`: official published specification/legal/pricing/feature claims. Marketing benchmarks stay DOC.
- `SRC`: inspected version-pinned SDK/CLI/MCP implementation; client behavior, *not* hosted execution or entitlement.
- `DISCOVERED`: actually negotiated tool catalog, account or live metadata from a stated identity, not merely a README.
- `EXECUTED`: real provider operation with sanitized request, outcome, timestamp and trace. Succeeded HTTP ≠ functional success ≠ relevant results ≠ fact support.
- `INCONCLUSIVE`: actual attempt did not settle intended property (empty graph, local pre-dispatch failure, ambiguous output/cause).
- `UNVERIFIED`: behavior, rights, bill/entitlement or quality not established.
- `INDEPENDENT`: nonvendor benchmark with documented dataset, methodology and limitations; this complements rather than upgrades `EXECUTED` for PII's workload.

Confidence descriptions: **High (bounded)** = reproducible concrete operation/contract in exact context; **Medium** = convergent current DOC/SRC plus narrow observation; **Low** = DOC-only, source-only beta, account-unconfirmed or semantics untested; **Unknown** = no support. These apply per claim, not per vendor.

## 6. Avoiding biased scores

Do **not** collapse heterogeneous APIs into a weighted leaderboard. Decision record should show:

- Eligible configurations per intent/gate, rejected configurations and unknown gates.
- Evidence-strength profile, then **Pareto frontier** across supported quality, whole-run cost, upper-tail latency and operator burden.
- **Dominance only on like-for-like settings**, with uncertainty bands; a higher price can buy verifiable higher quality, but unmeasured quality cannot be priced as zero.
- Scenario-specific sensitivities: freshness critical / sparse evidence / deep investigations / private data / cost-sensitive daily watches / large PDFs.
- Disallow selection based on docs-index size, parameter count, number of endpoints, a single latency sample, HTTP200 count or provider-reported citations alone.

## 7. Interface-level test record (proposed)

A test case record should name: immutable accepted intent and consent scope (synthetic in provider tests), expected subquestions, date/time target, authority/contra-source expectations, eligible providers/products, transport/schema/version, raw-or-permitted evidence availability, preapproved dollars/credits, exact request envelope, execution/cost ledger, independently evaluated observations, rights restrictions, failure and outcome classification.

The `05-gaps-and-validation.md` benchmark proposal separates **discovery benchmark**, **extraction benchmark**, **end-to-end research benchmark** and **monitoring benchmark** to avoid confounding factors.

## Discussion gates before architecture

1. Agree initial intent classes and publish-quality minimums.
2. Decide legal retention/evaluation posture for public sources and private queries, including whether providers can be excluded or restricted to ephemeral roles.
3. Agree independently judged sufficiency and citation integrity criteria.
4. Only then shortlist testable configurations, authorize exact narrow spend where necessary, compare frontier and discuss composition.

No architecture selection is implied here.
