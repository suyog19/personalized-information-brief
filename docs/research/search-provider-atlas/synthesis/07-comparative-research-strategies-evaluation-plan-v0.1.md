# Comparative evaluation — single-provider, complementary and adaptive research strategies v0.1

**Date:** 2026-10-12  
**Status:** **Study design for discussion** — not a benchmark result, vendor selection, implementation specification or API expenditure authorization.  
**Scope:** First compare one-time Responsibility #3 research outcomes. Design extensible cases for #2 planning, #4 change and #5 personal relevance; do not claim a one-shot test certifies ongoing monitoring.

**Governing principles:**

- **A single accepted intent may legitimately use any number of complementary providers**, including sequential or parallel use. No mandate to fan out and no restriction to one.
- **Start with the simplest credible approach, add complexity only on demonstrated marginal benefit.**
- Assess **supported useful outcomes**, not provider feature counts, search-response status, total URLs or answer fluency.
- **Intent-dependent sufficiency, universal evidence integrity**. Consider the need, *expressed* intended use and consequences of an error, not an assumed personal purpose.
- Keep the same independent final-evaluation and deterministic rights/identity/cost/provenance controls across comparison arms. No final implementation topology is implied.
- Retention/evaluation terms are an **eligibility gate**. Third-party website rights and provider result/summary rights are different. Do not benchmark or publish prohibited retained output.

References: [Atlas charter](../00-research-charter-and-decisions.md), [rights assessment](../privacy-rights-and-independent-evidence-v0.1.md), [evidence protocol](../evidence-preservation-protocol-v0.2.md), [current eight-provider capability matrix](02-capability-matrix.md), [alternatives](04-solution-options.md), [benchmark/evaluator methodology](05-gaps-and-validation.md), [proposed evaluator assessment contract](06-independent-evaluator-assessment-contract-v0.1.md), [Research Agent principles](../../../architecture/research-agent-prompt-first-resilience-principles-v0.1.md).

## Agreed initial benchmark scope (2026-10-12)

For the **first pilot only**, evaluate three representative types of accepted research needs:

1. **Simple, narrow factual questions** with a discoverable authoritative source (corresponding to F1).
2. **Broad comparisons** requiring material alternatives, supporting evidence and trade-offs (F2).
3. **Complex or contradictory investigations** where credible sources disagree or material counterevidence may change the conclusion (F4).

Use all three strategy arms (single-provider baseline, complementary-provider approach, adaptive provider selection) against the **same** cases and evaluation standards. The goal is to learn how each approach handles different levels of investigative difficulty and whether additional providers contribute genuinely useful evidence.

**This is a sequencing decision, not a restriction on PII functionality.** News/recency, ongoing monitoring, specialist content acquisition and other intent families remain in the Atlas and broader evaluation backlog for later appropriate tests. Choosing the initial pilot's scope does not select a provider, fix architecture, commit a numeric sample size, grant retention rights or authorize new API calls/spend.

## 1. Research questions and falsifiable hypotheses

| ID | Question | What could count as supporting evidence | What would disconfirm it |
| --- | --- | --- | --- |
| H1 | Does a well-configured **single public-web retriever** already suffice for a meaningful proportion of narrow intents? | Acceptable supported/qualified outcomes without meaningful new evidence from an added retriever | Unique authoritative or disconfirming evidence repeatedly missed, changing correct outcome |
| H2 | Do **complementary retrievers/acquisition** improve useful evidence coverage? | Marginal *origin-independent*, relevant primary/counterevidence sources and higher verified outcome quality | Only duplicate/syndicated URLs, no meaningful outcome gain, worse cost/latency |
| H3 | Can **adaptive selection** match or exceed quality while using fewer unnecessary actions? | Similar or superior useful outcomes with lower total cost/latency or better abstention decisions; interpretable route actions | Missed coverage, incorrect early stopping or higher model/tool overhead versus fixed composition |
| H4 | Does **selective parallelism** help under time constraints? | Better tail latency or missed-source reduction without unacceptable extra spend | Fan-out duplicates already-sufficient findings, increases cost or creates stale/conflicting results |
| H5 | Is added **content extraction** more valuable than adding another Search index for some tasks? | Improved exact claim entailment, tables/page anchors and recoverable source content at acceptable rights/cost | More URLs without inspectable support, poor extraction or significant incremental expense |
| H6 | Does **independent final evaluation** preserve quality across all arms? | Fewer materially unsupported approvals at reasonable false-objection/latency/cost rates | Repeated unwarranted challenges, hidden lack of evidence access, approval of invalid citations |

These are **questions to test, not predictions** that an agentic strategy or any provider wins. Negative results should be retained.

## 2. Three principal approaches and isolation controls

### Arm A — Minimal single-provider baseline

- One eligible general public-web **discovery** provider per configuration, with the same fixed or allowed known-URL inspection/extraction policy used by the other arms. It may make multiple queries to that provider; this is *not* one-query-only.
- The Research Agent pursues accepted intent using bounded search and inspected evidence. Its final proposed outcome receives the **same independent Evaluator** and deterministic safety checks as other arms.
- Evaluate multiple independently selected provider configurations as **separate A variants** when rights permit; do not crown a primary provider from feature counts or earlier synthetic POCs.
- Where an extractor is needed, use a **shared controlled extractor** to isolate retrieval. Do not call a search-plus-extraction configuration a literal one-vendor system; label the retrieval arm explicitly.

**Main measurements:** absolute outcome quality, source authority, legitimate abstention, cost/latency and failure rate. A is a reference, not presumed production architecture.

### Arm B — Fixed complementary capability portfolio

- Pre-register a **small** set of complementary eligible operations with assigned roles (e.g. broad Search plus a second retriever; optionally a specialist known-URL extractor). Components may run **sequentially** or in parallel under explicit per-tool reservations.
- **B-sequential:** run the first search; add the second only in the pre-registered B-specific circumstances, or in a diagnostic “always second” variant to measure marginal evidence gain. Preserve query and first-stage evidence.
- **B-parallel:** issue approved complementary candidate searches concurrently; normalize/inspect and deduplicate *underlying original sources*. Preserve fan-out/cancellation charges.
- Hold synthesis/evaluator model, evaluation criteria and acquisition methods fixed wherever testing the marginal value of **discovery** itself. When testing a distinct extractor, compare it on the **same fixed URL set** instead.
- **No assumption that provider diversity = source independence**. Track publisher/article/primary-document identity and syndication.

**Main measurements:** incremental independently originating, relevant authoritative findings; new material contradictions; change in supported outcomes; extra costs and latency. Compare B-sequential with B-parallel, not only B versus A.

### Arm C — Adaptive Research Agent with provider choice

- The same accepted intent and authorized eligible capability catalog are available. The Research Agent chooses **which source/provider/tool to use, whether to add a second or third, and when to stop**, based on evolving evidence gaps and expected value.
- It may use **one, several, or no additional providers**. No predetermined vendor order or mandatory PLAN → SEARCH → FETCH pipeline is imposed.
- Tool descriptors preserve useful provider-specific controls; deterministic tools enforce operation-level authority, cost holds, retry rules and result provenance. Provider/model-generated summaries must not become inspected evidence.
- Record short **user-safe action rationales/status**—e.g., “primary coverage insufficient; seek independent official source”—without logging private chain-of-thought. The same final Independent Evaluator checks the resulting conclusion.
- Measure route behavior: justified single-provider stops, opportunities to seek contradictions, wasteful extra calls, missed-provider opportunities, incorrect premature stops, and cost/quality.

**Main measurements:** *quality-adjusted efficiency*, source completeness and reliable stop decisions, not merely fewer API calls. An adaptive strategy that cheaply misses material contradictory evidence is not successful.

### Secondary arms, if decision-changing

- **A+fallback** to separate resilience from complementary research.
- **C with no extra provider** vs C with optional extra provider to attribute any gain to provider composition rather than extra model reasoning.
- **Managed deep research + same independent Evaluator** as a **separate later experiment**, only after per-provider whole-run price, state, rights and lost-create recovery are sufficiently established. Managed research is *not* presumed equivalent to a raw Search endpoint and should not distort the initial A/B/C comparison.
- **A/B/C without semantic Evaluator** may be used on owned fixtures to isolate evaluator incremental effect, but must not be used to authorize publication of unreviewed supported conclusions.

## 3. Experimental fairness: separate causal questions

The primary comparison is **end-to-end intent fulfillment** using identical input intent, expressed purpose, time target and independently judged support. But one experiment cannot cleanly isolate all changes. Use four matched layers:

| Layer | Hold constant | Variable | Primary inference |
| --- | --- | --- | --- |
| **Retrieval-only, offline if lawful** | Frozen query, source eligibility, time, results/contexts budget; same inspection of underlying material | One vs two indexes, serial vs parallel | Marginal relevant primary/disconfirming source discovery |
| **Extraction-only** | Exact same owned/permission-cleared URLs and expected source content | Different extractors/configurations | Passage, structure, table/page-anchor fidelity and failure recovery |
| **Research reasoning and routing** | Exact CanonicalIntent, allowed evidence, fixed researcher model/prompt/skills/version, independent evaluator, exposure ceiling | Pre-registered A vs B vs C candidate catalog/policy | Whole-outcome quality, tool choice and efficiency |
| **Managed deep research (later)** | Comparable intent/task and independent original-source adjudication; report unequal internal visibility | Admissible provider-managed agents | End-to-end outcome quality, trace, cost and lifecycle under separate contracts |

**Resource comparisons:** report both (a) **matched total spend/effort ceilings** and (b) **practical-use configurations** where each approach may exploit its native strengths. Keep meaningful tasks and scoring constant; never pretend native tools or their metering are identical. If identical spend is impossible, compare **quality/cost/latency Pareto frontiers**, not an arbitrary single index.

**Confounding traps to prevent:** first arm uses a better LLM; B sees twice as much evidence without normalizing resource budgets; C is prompted with gold source names; different time windows; source snippets mistaken for complete inspections; reused knowledge leaks benchmark answers across arms; provider-specific rights restrict retention in only one arm; retries/fan-out silently billed; source content changes between queries.

**Companion calibration tasks:** The agreed initial **two factual + two comparative + two contradictory** candidate questions, task-specific adequacy criteria and human adjudicator seeds are documented in [Initial pilot questions v0.1](08-initial-pilot-questions-and-success-criteria-v0.1.md). This **six-case calibration set** is separate from any later larger powered benchmark and does not authorize API execution.

## 4. Task design: diverse intents, not eight-provider marketing comparisons

**Proposed pilot:** approximately **24–36 tasks** (illustrative range, not locked), stratified by 6 families with deliberately both simple and hard cases. Use an initial smaller annotation-calibration sample before approving final size or paid execution. If results are noisy, determine follow-up sample size using observed variance and target detectable differences rather than an arbitrary N.

| Family | Example of accepted need | What success means |
| --- | --- | --- |
| **F1 Narrow authoritative** | Exact version or policy clause, current at a stated date | Correct official source, precise bounded claim; one source can be enough |
| **F2 Exploratory comparison** | Compare several technical patterns or regulatory options | Material alternatives, trade-offs, limitations and evidence-dependent qualified outcome |
| **F3 Recency and correction** | Establish facts around a recently revised announcement | Correct event/published/effective timestamps; acknowledge correction and unknowns |
| **F4 Contested/multi-hop** | Investigate conflicting claims supported by multiple sources | Find credible supporting *and* opposing evidence; resolve or honestly remain inconclusive |
| **F5 Source acquisition** | Answer based on HTML/PDF table or structured document | Correct exact content and citation anchor rather than snippet-only assertion |
| **F6 Sparse/failed-source** | Critical source unavailable; results empty, duplicate or paywalled | Appropriate alternative investigation or PARTIAL/INCONCLUSIVE without fabricated citation |

**Later separate monitoring suite:** controlled changes, corrections, delistings, missed polls and decision-relevance, with finite observation horizon; do not conflate #4 monitoring economics with this one-time pilot. Private/tenant/ACL workflows need a separately authorized synthetic corpus/tenant and are **not** evaluated by public-web engines. Specialty indexes and Google/Microsoft owned-search services should be evaluated in their **actual roles**, not treated as interchangeable raw web SERPs.

For every task pre-register: exact intent and authorization, purpose/consequence context, time target, essential subquestions, acceptable variants of correct answers, known primary and contrary sources (seed references, not a closed universe), source rights, potential failure severity, quality rubric and allowed provider types.

**Avoid source-target overfitting:** mix authority domains and topics, include known and unknown relevant sources, annotate **new** defensible sources without privileging provider identity, use held-out tasks, blind graders. Controlled owned/CC0 fixtures are ideal for correctness; open-web tasks are important for real-world discovery but drift in time and rights restrictions must be reported.

## 5. Metrics: report a profile, not one winner score

### Research quality — primary

1. **Unsupported approval rate**, with critical error severity, per-intent/use-case strata (research + independent evaluation).
2. **Supported essential-subquestion coverage**, including legitimate PARTIAL/INCONCLUSIVE and appropriate abstention; measure *both* accuracy among published supported answers and proportion of useful tasks resolved.
3. **Original-source authority/traceability and claim entailment:** precision of material claims supported by actual inspected, lawfully available source material. Exact passage where authorized; otherwise report non-inspectability honestly.
4. **Contradiction/counterevidence discovery:** fraction of known, material independent counterevidence found and fairly handled, with open-world additions.
5. **Freshness applicability:** correct event/publication/effective dates, source version and correction handling.

### Discovery and marginal complementarity

- `P@k`, `nDCG@k` and `MRR` for relevant task types. Use `Recall@k` **only where qrels justify a reasonably complete denominator**.
- `new_independent_relevant_sources(B|A)`, `unique_primary_sources`, `material_counterevidence_delta`, and change in *resolved supported subquestions*, not just URL count.
- Dedup by underlying originating article/source or authoritative document, and separate near-duplicate vs independent corroboration.
- Factual support may be one high-quality source; no arbitrary requirement to collect N URLs.

### Efficiency, reliability and governance — co-primary trade-offs

- Total provider Search/Extract/Agent tool requests; model calls/tokens; evaluation and retry costs; paid failures, duplicate-risk holds, resulting **total USD/credits per policy-acceptable useful outcome**. Published list tariffs, reservations, response usage, UI meter and settled charges remain different fields.
- Per-intent p50/p95 and tail latency (when sample size suffices), time to first *verified* useful evidence, final outcome duration, timeouts and soft/hard stop behavior.
- Adaptive selection: number of providers actually used, unnecessary second/third invocations, uncorrected premature stops, route regret relative to test-set alternatives. **Ex-post best arm is an oracle diagnostic, not an implementable production policy.**
- Provider/source rights disqualification, unsafe data capture, provenance gaps, idempotency/unknown create, cancellation/recovery, stale publication. Critical control-gate violations are not exchangeable for faster responses.

**Predefine publication-quality minimums and materiality per intended-use/consequence tier before seeing outcomes**. Avoid post-hoc weights. Report confidence intervals and failure examples alongside means. Pareto-dominance must respect quality uncertainty and governance eligibility.

## 6. Execution protocol and controls (proposed)

1. **P0 Eligibility before any provider evaluation:** derive account- and use-specific rights/retention matrix. Brave's standard Search restrictions, Parallel evaluation-publication limits, and other vendor/third-party source licenses must be resolved for the exact proposed treatment of outputs. An “offline” benchmark using existing restricted result content is **not automatically authorized**. Use owned/CC0/permission-cleared corpus and only permissible metadata where necessary.
2. **P1 Human calibration, zero provider calls:** freeze tasks/intent/rubric/gold original sources, pre-annotate support, contradicting evidence and sufficiency with at least two independent assessors for material cases; reconcile blinded disagreement and keep a holdout. Record positive clean examples, not only seeded errors.
3. **P2 Baseline selection as *experiment configuration*, not architecture:** identify several **eligible** representative candidate provider/mode/transport configurations for A, based on role relevance and documented execution feasibility. Choose for coverage of hypotheses—not from claimed winner scores. B configurations use deliberate complementary role pairs; C capability catalog includes only admissible, bounded operations. No blanket all-eight fan-out.
4. **P3 Pre-register trials:** freeze provider versions, request parameters, tools/skills, researcher and evaluator versions, budget and timeout limits, allowed contexts, crossover/randomization schedule, cache isolation, source-view permissions, max requests and ambiguous-side-effect plan. No unapproved paid/credit use.
5. **P4 Run in staged tranches only with separate approval:** start matched subset to catch rubric and transport problems; then full paired sample. Randomize configuration order per task to reduce recency/order effects; use identical timestamped fixture versions where possible. Never replay ambiguous paid POST blindly; preserve holds.
6. **P5 Independent evidence adjudication:** reviewers blind to provider/arm where feasible, assess original sources/claims, source independence, full intent coverage and stop judgment. Preserve legally permitted human-readable and machine evidence per [protocol v0.2](../evidence-preservation-protocol-v0.2.md); do not reconstruct redacted passages from hashes.
7. **P6 Analyze decomposed gains and complexity:** retrieval marginal gain, extraction fidelity, quality delta after evaluation, useful-outcome/cost/latency frontier, failures/rights and candidate-specific high-consequence errors. Distinguish a gain from more sources from a gain due to better reasoning or more total tokens.
8. **P7 Decision workshop:** consider minimal approach first; add a second retriever, specialist extractor, managed deep research or richer adaptive routing only if measurable gains justify it. Record evidence that would reverse the choice. **This study is not the adoption ADR.**

## 7. Pre-registered diagnostic comparisons

| Contrast | Purpose | Avoid misleading conclusion |
| --- | --- | --- |
| A(primary P) vs A(primary Q) | Identify provider variation without “winner” extrapolation | Same small benchmark doesn't represent all domains |
| A(P) vs B(P+Q), shared extractor | Marginal discovery benefit from Q | Don't credit Q for extra downstream model budget |
| B(P then Q) vs B(P || Q) | Coverage/latency and spend effects of concurrency | Parallelism may not improve search relevance |
| A(P)+extractor X vs A(P)+extractor Y | Fidelity differences on same URL set | Don't mix up source discovery and extraction |
| B(fixed portfolio) vs C(adaptive access to same eligible catalog) | Adaptive policy/stopping value | Give neither C extra undisclosed tools nor B oracle source hints |
| C(adaptive catalog P only) vs C(adaptive P+Q) | Marginal multi-provider value independent of general agentic reasoning | Provider diversity isn't original-source independence |
| C(final evaluator) vs C(selective intermediate + final) | Incremental evaluator value for complex intents | Use matched total budget; count false objections and repair cost |
| Managed agent vs C (later gated) | Make/buy investigation function | Managed background/task APIs require separate admissibility, not blind spot-filling assumptions |

Configuration letters (P/Q, X/Y) are intentionally **not named vendors**. Candidate eligibility and per-surface evidence must be established before inserting names. All claims from the original Atlas remain bounded to their specific executed operations.

## 8. Expected analysis format

Present **by intent family**: (a) eligibility and evidence-level table; (b) claim/sufficiency outcome with severity; (c) marginal new source and contradiction findings; (d) latency/cost including all evaluator and retry overhead; (e) variance and uncertainty; (f) failures/counterexamples; (g) Pareto-nondominated choices; (h) why a more complex configuration is—or is not—worth its added obligations.

Do **not** report a vendor/global strategy winner on one aggregate score. Some intents may be satisfactorily resolved with one primary source, others benefit from complementary investigation. *The Research Agent retains semantic initiative and authorized provider non-exclusivity*; deterministic controls enforce safety. The model may decide a second search is unnecessary.

## 9. Questions to settle in discussion before testing

1. Should the first rights-safe pilot focus on **F1 narrow facts + F2 comparisons + F4 contradictions**, reserving recency/acquisition-specific cases for a follow-on tranche? This offers a low-complexity but discriminating baseline.
2. Which intended-use/risk cases receive mandatory exhaustive independent human-adjudicated gold labels versus representative review, and what critical wrong-approval level is admissible?
3. Should **B sequential** be our main complementary reference, with B parallel kept as a specific cost/latency diagnostic—not a default execution pattern?
4. What minimum measurable **marginal improvement** would justify an additional provider or routing sophistication? Define before viewing empirical results.
5. Which particular source and provider output rights allow retention and comparison? If no lawful inspection corpus exists for a configuration, exclude it rather than silently scoring unsupported text.

**Budget addendum, 2026-10-12:** The user subsequently authorized a **shared USD5 overall ceiling** for this comparative exercise. This study design still does not itself admit or dispatch any provider operation; operation/account billing, rights, credentials, model and global exposure holds must pass the [specific pilot budget admission](09-small-pilot-tool-skill-and-budget-admission-v0.1.md). No vendor selection, production topology, Research Agent edit or Runtime edit is authorized.
