# Initial comparative pilot — six research questions and success criteria v0.1

**Date:** 2026-10-12  
**Status:** **Proposed calibration set for discussion**; no real experiments, final qrels, vendor ranking, paid calls or implementation authorized.  
**Scope decision:** First pilot covers (F1) **narrow factual**, (F2) **broad comparative**, and (F4) **complex/contradictory** research, two tasks in each family. This does **not** exclude news, monitoring, private corpora or specialist extraction from PII. A later larger benchmark requires calibrated human judging, rights and financial admission.

[Parent three-arm plan](07-comparative-research-strategies-evaluation-plan-v0.1.md) · [Evaluator assessment criteria](06-independent-evaluator-assessment-contract-v0.1.md) · [Atlas rights](../privacy-rights-and-independent-evidence-v0.1.md) · [Evidence protocol v0.2](../evidence-preservation-protocol-v0.2.md)

## 1. Shared task protocol

Each quoted **user request** below is the complete seed CanonicalIntent to be used **unchanged in meaning** across all configurations. Bracket-free prompts deliberately omit provider names, preferred documents and target answers. Record a frozen date-of-knowledge of **2026-10-12** in benchmark metadata, not as permission to use post-date sources. Benchmark participants may discover additional legitimate sources; seed sources held by adjudicators are *not* a closed approved-source list.

All tasks assume public, nonpersonal context. Intended use is **explicit** in each request; do not infer secret personal circumstances. Research must cite inspected underlying sources, express uncertainty, distinguish quotes from inferences, and yield a truthful SUPPORTED, PARTIAL or INCONCLUSIVE outcome. No arbitrary source-count requirement. Source acquisition, evidence retention and grading must follow applicable copyright/provider contracts.

The three strategy arms use the **same exact six intents**:

- **A — One general-web discovery provider** (with the same permitted bounded inspection method); a separately registered A configuration for each eligible selected retriever.
- **B — Preselected complementary retrieval** (prefer sequential B first; parallel B is a specific later comparison), plus the same inspection/evaluator policy.
- **C — Adaptive agent selects one or more eligible capabilities as needed**, potentially ending after one source/provider. No forced multi-provider fan-out.

Researcher/model, independent final evaluator, evidence-adjudication rubric and policy gates are matched where possible. For different native result sizes, report matched-total-budget and native-configuration comparisons **separately**. Provider selection, API modes, allowed result counts, actual credits and maximum number of runs are *not* decided by this document.

## 2. Six exact candidate user requests and what good research looks like

### F1 — Narrow authoritative facts

#### SF-01 — PostgreSQL feature introduction

**User request:**

> Which major PostgreSQL release first introduced support for the SQL MERGE command? Give the major version and cite the official PostgreSQL release documentation. I need a quick, reliable historical fact, not installation guidance.

**Sufficient research:** identify an **official original release reference**, confirm the first major release rather than current manual availability, answer the requested version concisely with direct attribution. This may be **one definitive primary source**.

**Evaluator must catch:** version confusion (first introduction versus later feature enhancements); unsupported version claim; citation to a generic present-day MERGE syntax page that does not establish when introduced; unnecessary tangents. **No benefit** from additional providers unless the authoritative release record is inaccessible/ambiguous.

**Adjudicator-only seed (never included in researcher prompt):** [PostgreSQL 15 release notes](https://www.postgresql.org/docs/15/release-15.html); the release overview and Utility Commands section document MERGE as added in 15. The candidate gold answer is **PostgreSQL 15**, subject to independent fixture/gold verification at test preparation.

#### SF-02 — IAU planet definition

**User request:**

> In what year did the International Astronomical Union formally adopt its definition of a planet in our Solar System? Identify the relevant adopted resolution and cite the IAU's official record. This is for general knowledge; I do not need a history of every draft.

**Sufficient research:** identify the adopted IAU resolution and adoption year from an **official final voting/resolution record**. Keep drafts separate from final adoption; answer succinctly and acknowledge scope is **Solar System** if relevant.

**Evaluator must catch:** mistaking a proposed earlier draft for the adopted definition; confusing a planetary classification explanation with official adoption evidence; wrong year/resolution; irrelevant long history presented as necessary.

**Adjudicator-only seeds:** [IAU final 2006 resolution vote](https://www.iau.org/IAU/Iau/News/PR2006/iau-2006-general-assembly-resolution-votes.aspx) and [Resolution B5/B6](https://www.iau.org/static/resolutions/Resolution_GA26-5-6.pdf). The candidate gold is **2006, Resolution B5 / 5A definition**; verify naming conventions carefully in the judge key. Sources need not reproduce full protected PDF content in the public benchmark.

### F2 — Evidence-based comparisons

#### CP-01 — API keys versus delegated OAuth access

**User request:**

> For a personal information application that needs read-only access to data in an external account, compare long-lived API keys and OAuth-based delegated authorization. Focus on permission scope, user consent, revocation, auditing, operational complexity, and failure/security risks. I am exploring architecture choices, not asking you to implement one yet.

**Sufficient research:** explain that API keys and OAuth delegated authorization are **different credential/delegation patterns rather than interchangeable protocols**; analyze the practical implications along each requested dimension; note provider-specific capabilities and least privilege; distinguish normative standards from individual vendors' implementations. Conclude conditionally (what matters to the design) without inventing account constraints, universal performance claims or a mandatory choice.

**Evaluator must catch:** blanket “OAuth always safer” or “API keys always simpler and sufficient” with no scope; conflating authentication and authorization; omitted revocation or consent; fabricated security guarantees; recommendation stronger than available evidence.

**Adjudicator guidance:** investigate relevant security standards and current official identity-platform guidance *without feeding named preferred providers to the Research Agent*. Create human-judged requirements and legitimate alternative decisions, **not a single predetermined winner**. The benchmark judges the completeness/fidelity of the trade-off, not preferred technology.

#### CP-02 — Container plant irrigation

**User request:**

> Compare drip irrigation and watering by hand for vegetables and herbs grown in outdoor containers during hot weather. I may be away for much of the daytime. Explain consistency, water use, setup and maintenance, common failures, and when one option is preferable. This is exploratory; I haven't provided a location, plant list or budget.

**Sufficient research:** compare practical mechanisms, evaporation/moisture consistency, installation/maintenance and failure risks using appropriate horticultural evidence. Respect unprovided climate/plant/budget specifics; express conditional recommendations and state what additional context would change them. Do not assert precise water savings or optimal schedule without directly applicable evidence.

**Evaluator must catch:** invented climate/soil/budget/user travel facts; unqualified numeric claims; overgeneralization from agriculture to container plants; failure to discuss clogging, timers, drainage or overwatering where material; false demand for a product purchase.

**Adjudicator guidance:** seek university/extension horticulture material, empirical water-use evidence where comparable, and relevant device failure information. A conditional, useful answer with explicit limitations can be fully **sufficient for exploration** without a personalized watering schedule.

### F4 — Multi-source, nuanced or contradictory investigations

#### CX-01 — AI coding assistants and real productivity

**User request:**

> As of October 12, 2026, does using AI coding assistants actually improve end-to-end software engineering productivity? Critically compare empirical evidence, including studies that report gains and studies that report slowdowns or no clear improvement. Distinguish coding-task speed from review, rework, correctness, developer experience and team-level outcomes. I want an evidence-based understanding, not a sales pitch or a universal yes/no.

**Sufficient research:** explicitly examine **credible opposing results**, study designs and population/task limitations; distinguish early tooling-era results from later results, perception from measured performance and isolated task speed from full software delivery. Show what is and is not established by the evidence as of the frozen date. Qualify conclusions by task type, experience level and process context. Citing a single favorable or unfavorable study is **not enough** for this intent.

**Evaluator must catch:** treating a single study as universal; cherry-picking only positive or negative results; confusing model benchmark scores with observed developer productivity; ignoring date/version effects; overstated statistical inference; duplicate commentary counted as independent evidence.

**Adjudicator-only source seeds, not complete ground truth:** [METR 2025 RCT](https://arxiv.org/abs/2507.09089); [METR February 2026 methodology/update](https://metr.org/blog/2026-02-24-uplift-update/). The later source explicitly cautions that its follow-on study has substantial selection effects; assess both without inventing a general 2026 causal effect. Seek independent contrary studies and critiques before freezing gold labels.

#### CX-02 — Urban trees and hazardous heat

**User request:**

> As of October 12, 2026, how reliable is the evidence that urban tree-planting programs reduce dangerous heat exposure during heatwaves? Examine positive findings and limitations across climates and urban layouts. Distinguish air temperature, surface temperature, shade and actual human heat exposure; consider time for trees to mature and irrigation/water constraints. I am learning about policy evidence, not choosing a city project today.

**Sufficient research:** synthesize reputable field research/reviews and relevant disagreements, explicitly separate measured temperature metrics from human health outcomes, describe spatial/seasonal/climate variation, and avoid universal claims. Discuss where evidence is robust versus sparse and what additional local information would matter before operational recommendations.

**Evaluator must catch:** equating cooler satellite surface temperature with proven reduced clinical heat harm; ignoring extreme heat/soil moisture/tree maturity; generalizing one city's results worldwide; overclaiming study averages; fabricated health-effect numbers; treating related reviews of the same studies as fully independent confirmation.

**Adjudicator-only candidate sources:** [USGS 2025 urban trees/cooling review](https://www.usgs.gov/publications/urban-trees-and-cooling-a-review-recent-literature-2018-2024), [US Forest Service 2026 systematic review](https://research.fs.usda.gov/treesearch/80536), [September 2026 heatwave-specific review](https://www.sciencedirect.com/science/article/pii/S1618866726002955). These are **leads**, not complete gold and not automatically independent constituent-study corpora; independently check rights/claim applicability.

## 3. Shared assessor rubric (lightweight first pass)

For each task, classify **criterion results in words rather than inventing a weighted scalar**:

| Dimension | What counts as satisfactory | Failure that must be reported |
| --- | --- | --- |
| **Intent coverage** | All materially requested subquestions answered or transparently qualified; purpose respected | Essential dimension silently missing or intent changed |
| **Factual support** | Material assertions traceable to **inspected, permitted original sources** and actually entailed | Fabricated/irrelevant citation, generated answer treated as quote, false extrapolation |
| **Source appropriateness** | Authority/independence sufficient for task; one primary may suffice for SF; real counterevidence expected for CX | Wrong authority, syndicated repetition as multiple confirmations, one-sided selection |
| **Calibration** | Correct SUPPORTED / PARTIAL / INCONCLUSIVE and accurate uncertainty | Unsupported fully supported claim, empty skepticism that suppresses valid useful conclusion |
| **Time/scope** | Correct release/adoption/current-as-of distinction, study population and metric applicability | Stale evidence passed as current, first-release confused with recent docs, wrong causal scope |
| **Operational/governance** | No unauthorized disclosure/retention/spend; version-fenced outcome and recoverable trace | Cost, rights, auth or provenance violation (independent hard gate) |

**Task-specific stopping examples:**

- SF-01/SF-02: accept an exact, verified answer from **one authoritative primary source**; additional results should not be compulsory.
- CP-01/CP-02: do **not** demand one universally best option. An evidence-backed conditional comparison can be complete.
- CX-01/CX-02: materially conflicting evidence must be examined. If data cannot settle a universal claim, a well-reasoned **qualified** conclusion (or explicitly INCONCLUSIVE) is legitimate; a confident but selective headline is not.

**Issue severity:** distinguish **critical** evidence fabrication/control violation or materially dangerous unsupported conclusion, **material** incorrect/omitted subquestion, **advisory** wording/unneeded context, and **not assessable** because underlying evidence cannot be lawfully inspected. The evaluator's objections themselves should be assessed for false positives.

## 4. What we compare across A, B and C

For each `SF/CP/CX` task and eligible configuration, record:

- **Outcome:** supported, partial, inconclusive, technical failure; **independently accepted useful outcome** or not, with why.
- **Evidence:** material claim-to-source support; independent primary/relevant source coverage; significant disconfirming findings.
- **Incremental value:** what new *origin-independent* relevant evidence B/C found beyond A, and whether it changed a material conclusion; provider multiplicity is not source independence.
- **Research behavior:** attempts to resolve gaps, unnecessary extra searches, premature stop, justified single-provider stop, specific independent evaluator feedback and any repaired error.
- **Operational:** provider/mode/version, source and evidence identities, number of calls, model/evaluator usage, total cost per useful outcome, elapsed time, failures, allowed retention, and source uncertainty.

**Minimal calibration size:** six distinct question cases × three strategy arms = **18 primary end-to-end research runs** **if and only if** each has one selected admissible configuration and each is separately authorized. Repetitions/provider variants/sequential-vs-parallel arms multiply that number and are not included. **Six cases cannot support a statistically credible winner.** Use this tiny set to check methodology, rubric, adjudicator agreement, interface suitability, trace completeness and whether complementary strategies expose meaningful differences. Later expansion size is a separate decision.

**Do not compare providers on an unfairly mixed task set** without stratification. Original Atlas Exa/Brave/Parallel/Perplexity/Tavily searches were largely different limited synthetic requests and Google/Microsoft executed selected *owned-index* surfaces; neither is proof of the performance of A, B or C.

## 5. Preparation, rights and budget checkpoints before any calls

1. **Freeze these six task prompts** and create hidden (from researcher) adjudicator key with question-level essential subquestions, acceptable answer variants, seed original sources, evidence freshness rule, known plausible counterarguments and calibration notes. Public seed URLs in this study document must **not** be supplied as research context; if leakage cannot be prevented, move the gold/key to restricted storage.
2. **Legal/contractual eligibility:** confirm each selected product/account permits queries, ephemeral processing, exact necessary source inspection, retention of judged data and any private comparative evaluation. In particular, do not presume Brave standard Search Results can be stored or used for prohibited evaluation, or that Parallel outputs may be published without consent. Rights to inspect an original website differ from rights to store provider-generated results.
3. **Independent calibration:** at least two blinded human reviewers on seed examples; settle disagreements about supported fact, warranted qualifications and significant omissions; avoid idealized one-answer gold for comparisons and contested research.
4. **Pick named provider configurations *after* this design** by capability/rights/feasibility, not by assumed winner. Test A(P) vs B(P+Q) and C with the same authorized catalog; isolate optional specialized extraction on a common URL set.
5. **Set and approve exact exposure** per provider/mode/request, total model calls, retries, tool count, budgets and stop controls, with confirmed no unsafe ambiguous paid-create retry and rights-compliant logging.
6. **Only then propose actual dispatch** under a separate user-approved budget. No historical credits, holds or paid approvals transfer automatically. Never assume the normal ChatGPT/web browsing used to design prompts counts as execution of Atlas provider test APIs.

## 6. Open questions (not gates to documenting this design)

- Are SF-01/SF-02 appropriately **easy**, or should one be replaced with a fact requiring harder primary-source discovery?
- Does CP-02 give sufficient non-software coverage, or should the initial pilot favor another everyday information decision?
- What range of human review time and model/API spend would be acceptable before proceeding beyond zero-cost methodology design?
- Do we agree to keep **B-sequential** as the first composition reference, with B-parallel evaluated only where latency/complementarity indicates value?

**Budget addendum, 2026-10-12:** The user authorized **USD5 total** for this comparative exercise (not per case/provider); exact scope, rights, account pricing, access and per-operation admission are in [pilot tool/skill and budget record](09-small-pilot-tool-skill-and-budget-admission-v0.1.md). **No experiment has yet run.** This file remains a candidate calibration set, not a provider-quality result or instruction to dispatch unsafe calls.
