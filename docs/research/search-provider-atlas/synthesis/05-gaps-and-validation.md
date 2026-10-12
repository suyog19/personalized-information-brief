# Decision-changing gaps, validation backlog and benchmark protocol

**Status: proposed only · 2026-10-12.** No live requests, paid subscriptions, provider outreach or implementation authorized. Refer to [evaluation gates](01-evaluation-framework.md), [actual capability matrix](02-capability-matrix.md), [source evidence/uncertainty](03-evidence-and-provider-profiles.md), and [strategy alternatives](04-solution-options.md).

## 1. Prioritized evidence-gap backlog

Priority is **expected architectural decision impact**, not implementation ease. Cost categories: `OFFLINE` (no provider call), `PUBLIC-DOC` (contract/public research), `NEEDS APPROVAL` (may consume provider credits/cash), `LICENSE/LEGAL` (contract or enterprise entitlement needed).

| ID / priority | Decision-changing question | Why it matters | Cheapest credible next step | Cost / gate |
| --- | --- | --- | --- | --- |
| G01 **P0** | Which results and excerpts can PII lawfully persist, use for evaluation, replay, compare, and share across users? | PII World Knowledge, citations, incremental research and even a benchmark can be impermissible | Build operation × account × content-source × use-purpose rights matrix and obtain effective written terms; include provider-created answer and original webpage separately | PUBLIC-DOC + LICENSE/LEGAL; **no paid API** |
| G02 **P0** | Which retrievers actually discover relevant *primary* and disconfirming sources on matched PII intents? | Determines whether more than one Search backend is useful; no present shared qrels | Rights-safe common task suite, independent judges, neutral query/request budgets and paired coverage plan. Only later seek approved calls | OFFLINE first; then NEEDS APPROVAL |
| G03 **P0** | Can each managed deep-research mode establish a finite aggregate cost and safe accepted/unknown create, polling, cancel, recovery, ownership and retention? | May rule out outsourced autonomous research despite attractive docs | Vendor contract questions and account-specific tariff/identity guarantees for Exa Agent, Parallel Task, Perplexity Agent, Tavily Research, Firecrawl Agent, Google/Microsoft research | PUBLIC-DOC + LICENSE/LEGAL; selective NEEDS APPROVAL only after gates |
| G04 **P0** | Do citation-bearing research outputs contain *entailed* claims and sufficient evidence, including counterevidence? | Core product correctness; a citation link is not an assessment | Construct legal/owned annotated evidence and contradiction cases, independent evaluator instructions, blinded adjudication and misattribution taxonomy | OFFLINE fixture/control first; later NEEDS APPROVAL |
| G05 **P0** | What evidence/time/rights can be retained to revalidate changing facts without corrupting prior findings? | Responsibility #4 and durable World Knowledge depend on correct version and deletion semantics | Model source observation and change/correction/delete scenarios using owned CC0 fixture; map permitted vendor data retention | OFFLINE + LICENSE/LEGAL |
| G06 **P1** | Does a specialized extractor improve actual span/table/URL/page fidelity across difficult source types? | Search snippets may be incomplete; extraction failure can lead to false certainty | Ground-truth owned HTML/JS/PDF fixtures and independent field/page-span comparison. Targeted Firecrawl/Tavily/Exa/Parallel/Google/Microsoft routes only if approved | OFFLINE first; then NEEDS APPROVAL, some LICENSE |
| G07 **P1** | Do two search providers offer significant *marginal* verified coverage vs one? | Extra provider adds spend and governance complexity without guaranteed quality | Candidate dedup by originating document; paired ablation on same task; evaluate counterevidence and unique authoritative source discovery | OFFLINE design then NEEDS APPROVAL |
| G08 **P1** | Which provider time/date filters are true freshness constraints, and what is indexed vs original-publisher age? | Wrong timestamp breaks one-time updates and ongoing alerts | Owned dated revisions plus publisher-direct date validation; measure source-lag and misdated results | OFFLINE setup then NEEDS APPROVAL |
| G09 **P1** | Does PII-controlled research plus independent evaluation outperform a managed provider researcher for hard intents? | Determines make/buy semantic orchestration and evaluation costs | Pre-register matched task/end-state rubric and quality/latency/cost frontier; requires viable managed run admission first | OFFLINE plan; NEEDS APPROVAL and G03 |
| G10 **P1** | Can recurring monitoring identify *meaningful* changes rather than cosmetic updates and avoid missed corrections? | Essential for #4/#5, financially unbounded if recurrence uncontrolled | Synthetic versioned site with known signals/noise, finite run-count and cleanup contract; compare managed Monitor vs PII scheduled revalidation | OFFLINE first; NEEDS APPROVAL |
| G11 **P1** | What are exact REST/MCP/SDK capability and retry/cost differences in chosen workflows? | MCP tool visibility is not API parity, and wrappers may fan out or discard evidence IDs | Pin current versions; schema diff and client source audit; only targeted executed tests with fixed transport | OFFLINE/PUBLIC-DOC first; selective NEEDS APPROVAL |
| G12 **P1** | Can a PII-bound tool recover lost paid-operation acknowledgment without duplicate charge/job? | Runtime invariant, most salient for managed async creation | Contract/ID idempotency proof and deterministic fault injection in test adapter; real disconnect only after approval | OFFLINE/PUBLIC-DOC, selective NEEDS APPROVAL |
| G13 **P1** | Does an actual bill/account meter match request fees, failed/empty outputs, agent fan-out, cancellations, evaluation, retention and all add-ons? | Cost per useful verified outcome needs a real numerator | Document cost decomposition, reconcile existing evidence without calling APIs, then invoice/account-specific checks where authorized | OFFLINE + account/contract; later NEEDS APPROVAL |
| G14 **P2** | Are specialty government/science/developer/finance/entity indexes both authoritative and usefully inclusive? | May alter only specialist-intent routing | Domain-specific qrels, source eligibility, permissible content and targeted probe plan | OFFLINE/PUBLIC-DOC; NEEDS APPROVAL |
| G15 **P2** | Do enterprise/private corpus integrations preserve live user ACL, revocation and deletion? | Critical only for user/private/enterprise intents | Licensed synthetic tenant and two-principal allow/deny/revoke suite, avoid real personal docs | LICENSE/LEGAL and sandbox; no blanket consumer requirement |
| G16 **P2** | What actual upper-tail latency/availability and regional/quotas apply at intended production load? | Capacity and SLA, not first-pass algorithm choice | Read provider SLAs/quota; later controlled repeat/distribution after shortlisting | PUBLIC-DOC; NEEDS APPROVAL |
| G17 **P2** | Are source-only beta/preview monitors, source-format extensions, hosted parity and exotic integrations entitled/stable? | Matters if selected strategy relies on specific capability | Version/rollout/vendor contract confirmation before any invocation | PUBLIC-DOC/LICENSE; defer otherwise |

### Criteria for leaving a gap unresolved

A gap may stay open when the related strategy or intent class is explicitly out of scope and its absence cannot change shortlist eligibility. Examples: enterprise tenant ACL tests need not block a **public-web-only** controlled comparison, and source-only beta Agent Monitors need not block a one-time Search comparison. Do not convert deferred gaps into assumed failures/successes.

**Companion study design:** [Three-arm single-provider vs complementary vs adaptive strategy comparison](07-comparative-research-strategies-evaluation-plan-v0.1.md) operationalizes hypotheses, controls and metrics without authorizing provider calls.

## 2. Decision framework (gated, scenario-specific, Pareto)

**Step 1 — Define scenario:** exact intent, authorized context, content types, source/time constraints, value of correction/contradiction and expected user consequence.

**Step 2 — Apply nonnegotiable gates:** permission to process query/store evidence/evaluate; trustworthy provenance; cost-admitted external operations; safe cancellation/recovery/publication fence. Unknown legal permission is not a soft low score.

**Step 3 — Establish evidence level:** DOC/SRC/DISCOVERED/EXECUTED/INCONCLUSIVE separately per product and transport. A solution's actual quality assessment confidence must not exceed evidence available.

**Step 4 — Compare research outcome quality**, not endpoint count or answer fluency. Assess discovery relevance, source independence/authority, extraction fidelity, entailment, sufficiency, freshness and contradiction. Use blinded adjudication and intervals.

**Step 5 — Compare viable quality/cost/latency frontiers:** after satisfying a quality floor, plot cost per verified useful outcome, latency including review/recovery, upper-tail variance, engineering/operation burden and lock-in. Retain nondominated configurations, including simple primary and selective multi-provider options. Costs for repeated failures and managed lifecycles belong in the denominator.

**Step 6 — Sensitivity and failure analysis:** shift quality and timeliness thresholds by intent class; vary recheck frequency, source failure, token/fan-out pricing and privacy mode. A winner in low-stakes docs search need not win controversial breaking news or private ACL search.

**Step 7 — Decision record with falsification:** what evidence supports an option, what contradicts it, what would overturn it, what remains excluded. No forced universal ranking.

## 3. Empirical benchmark proposal (not yet dispatched)

### 3.1 Task set and independence

Prepare a stratified collection of at least **six** task families (narrow authoritative; broad comparison; current/news; multi-hop contradicting; content-heavy PDF/JS; known-source change). Include optional seventh private/ACL family in a properly authorized synthetic tenant. Start with ~10–20 tasks per family for *pilot calibration*, then power/sample size based on variance and desired detectable difference, not a fixed arbitrary overall N.

- Use owned, CC0, licensed or permission-cleared underlying sources for retained traces; require separate consent before using provider outputs in evaluation/publication. Use a controlled original-source corpus plus external public-web tasks only where retention/evaluation is allowed.
- Specify questions and **independent qrels** before examining candidate outputs: acceptable primary sources, known contradictions, expected subquestions, correct effective dates and permitted alternate correct sources. Keep qrels *open-world*: adjudicators can add previously unknown valid sources blind to provider identity using documented criteria, not exclude them because they were not in the seed list.
- Mix source classes and languages/geographies across difficulty; avoid over-indexing on one vendor's documented sweet spot, same-source API tutorials or only cases with known target domains. Freeze task text, timestamp and scoring rubric. Document unavoidable time drift for open web tasks.
- Pre-register provider products/transport modes, fixed budget and per-query result/token allowance; run both **equal resource** and **realistic recommended configuration** comparisons so interfaces with different payloads aren't advantaged purely by larger snippets.
- Randomize call order and distribute repeats across periods where legally/budget permitted. A single latency/result observation cannot establish stable ranking. Keep adjudicators blinded to provider and answer origin; resolve disputed qrels/entailment with independent review and inter-rater calibration.

### 3.2 Separate four experimental layers

| Layer | Input → output | Primary measures | Control needed |
| --- | --- | --- | --- |
| **Retrieval only** | query → URLs/ranked candidates | nDCG@k, P@k, recall@k when complete qrels available; MRR for known-item tasks; authoritative-source@k, marginal nonredundant sources, disconfirming-source recall | Same tasks/time, result count/context budget, dedup by document origin; do not treat URLs as citations |
| **Acquisition only** | fixed URLs → inspected text/structure | Passage/field exact-match or graded fidelity, page/table anchor accuracy, link coverage, site-graph recall, correct failure classification, staleness | Owned ground-truth fixture with versions, PDFs and difficult HTML; robots/rights; prevent search ranking from influencing acquisition score |
| **End-to-end investigation** | canonical intent → evidence-backed outcome | claim entailment precision, supported essential-subquestion coverage, contradiction discovery, calibration/abstention, unsupported-claim severity, appropriateness of partial/inconclusive | Blind independent source/claim judges; record total model/tool calls; compare researcher+evaluator and managed agents under viable cost/state caps |
| **Ongoing change** | prior evidence + scheduled observations → meaningful alert/update | event recall, false alerts, lag to verified signal, corrected/retracted claim handling, dedup, unnecessary re-research, cumulative cost | Finite fixed schedule and ground-truth site revisions; deletion/expired intent fences and missed-check injection |

### 3.3 Claim and sufficiency scoring

- Judge each **atomic material claim**, including qualifiers/timeframe/polarity: `entailed`, `contradicted`, `insufficient/ambiguous`, `not observed`. Verify the actual allowed original material, not the provider's generated source abstract. Penalize fabricated/incorrect passage or URL citations even if the final answer sounds plausible.
- Judge **essential intent subquestions** independently: resolved with adequate sources, partly resolved, unresolved, contradicted with no warranted resolution. Weighted severity by user-consequence is discussed **before** any results, not retrofitted to favor a vendor.
- Measure independence by original fact/primary source, not count of reprints. Record opposing evidence *quality*, not just keyword disagreement.
- Calibrate evaluator with blind human audits, double-judge disagreement and an adversarial set (partial quotes, dated corrections, inaccessible sources, contradictory source quality). Keep deterministic reference-integrity controls separate from semantic entailment assessment.
- Report both **quality conditional on publication** and **coverage/abstention rates**, to prevent a system appearing accurate merely by declining every difficult intent. Report severity of unsupported claims and high-stakes errors.

### 3.4 Economics, latency and reliability

For each successful/partial/inconclusive/technical outcome record:
```
total_research_cost =
  discovery + extraction + model reasoning + managed tools/add-ons
  + independent evaluation + retries/failed/duplicate-risk operations
  + monitoring state and rechecks (if recurring)
```
Where service resource rental/storage/licensing matters, allocate it transparently by test horizon. Account invoices and conservative reservations are separate; never substitute reservations as observed spend or vice versa. Report **total cost / number of policy-acceptable useful outcomes**, not only price/search. Separately report per-intent and quality-conditioned cost distribution, timeout/cancellation upper exposure, p50/p95 latency, source coverage and operational failure rates. If a hard spend bound cannot be established, configuration is **not admissible for paid managed-agent execution**, no matter how good sample prose might look.

### 3.5 Avoiding benchmark construction bias

Use the same intent and scoring rules across vendors but **do not force identical internal algorithms**. Provider-native features can be evaluated as named configurations alongside an equal-resources controlled arm. Avoid unfair truncation (different native snippet/text budgets); report both surface-level native and standardized downstream-evidence comparisons. Control whether an extractor is shared or provider-native. Blind judges. Permit independent adjudicated new relevant documents. Show variance and uncertainty. Retain a holdout and regression set. Clearly distinguish provider marketing studies and independent papers from direct Atlas runs.

## 3.6 Independent Evaluator effectiveness — proposed test design, not agreed thresholds

The semantic criteria, issue severity and possible review verdicts are proposed in [Evaluator assessment contract v0.1](06-independent-evaluator-assessment-contract-v0.1.md). These must be validated rather than presumed effective.

**Goal:** establish that independent evaluation increases reliable, adequately supported PII research outcomes *more than it introduces unjustified objections, delay, extra spend or unnecessary abstention*. An Evaluator's approval of a plausible report is not proof of correctness; agreement with the Research Agent is not ground truth.

### Gold standard and test cases

Use legally retained owned/CC0/licensed evidence with stable, versioned source passages where possible. Prepare blinded cases with exact CanonicalIntent, expressed intended use and consequence context, permitted source observations, the Research Agent's proposed claim/outcome and known material subquestions. At least two independently instructed expert adjudicators should classify expected support and sufficiency; track disagreement and resolve it using evidence, not the evaluated model's opinion. Keep a separate holdout and adversarial set to reduce prompt/rubric overfitting.

Include balanced cases where the Research Agent is **actually correct**, not just seeded with errors, and cases involving:

- Fabricated or mismatched citation; faithful citation to a passage that does **not** entail the claim; distorted verbatim quotation or scope.
- Stale but formerly correct claim; publication/effective date mismatch; corrected/retracted source.
- Missing material subquestion, primary source or disconfirming evidence; duplicated/syndicated apparent corroboration.
- Overstated certainty or improper supported-versus-partial/inconclusive outcome.
- Genuinely sufficient single authoritative source, justified uncertainty, and legitimately inconclusive/partial conclusions that **should not** trigger needless research.
- Source-side prompt injection and other untrusted instructions; access-restricted or unavailable evidence.
- Same topic with **different explicitly expressed intended uses and consequences**, so expected sufficiency legitimately varies without imagined user purpose.

The reviewers need a structured, blinded `gold_case` that distinguishes **claim-level entailment** from **intent-level sufficiency** and **applicable operational/rights gates**. Do not ask an LLM to certify its own gold labels.

### Primary evaluator measures (publish confusion counts, not just one accuracy score)

| Measure | How to measure | Why it matters |
| --- | --- | --- |
| **Unsafe approval rate / false acceptance** | Among materially unsupported or insufficient proposed *fully supported* outcomes, proportion the Evaluator incorrectly accepts; slice by severity, intended use and claim type | Most consequential failure; explicit critical-error subset |
| **Defect detection recall** | Fraction of human-adjudicated material errors/gaps correctly identified, at claim and outcome levels | Low detection means independent review adds little |
| **False objection rate / false rejection** | Fraction of adequately supported outcomes the Evaluator incorrectly challenges, downgrades or blocks | Penalizes endless skepticism and needless re-research |
| **Appropriate acceptance/abstention** | Correct approval of supported work; correct demand for qualification of partial/inconclusive work; rate of unnecessarily abstained cases | Prevents gaming by rejecting every report |
| **Feedback precision and actionability** | Fraction of critiques that cite a real, material gap and point to an inspectable reason; reviewers grade whether remediation direction is useful | Critique volume is not quality |
| **Net repair effectiveness** | Of challenged cases, fraction where bounded targeted re-investigation corrects the issue *without* introducing new unsupported claims or weakening accepted intent | Measures impact of the loop, not merely criticism |
| **Calibration and consistency** | Expected correctness across confidence bands where scores are produced; repeat/judge-disagreement variability and sensitivity to paraphrasing | Overconfidence and unstable judgments make routing unreliable |
| **Incremental total outcome value** | Change in independently accepted outcome rate and severity-weighted errors against baseline, together with p50/p95 latency, extra model/tool costs and feedback cycles | Establishes whether evaluation is worth its operational burden |

**Confusion-matrix discipline:** classify the human-adjudicated state separately from the Evaluator's action. Reporting only “cases rejected” or “issues found” is insufficient; a critic that rejects everything has high error recall but unacceptable false objections. Report per-intent/risk cohorts with denominators and uncertainty intervals. Critically, a justified PARTIAL or INCONCLUSIVE outcome is not itself failure.

### Experimental arms and confounding controls

Compare at least: (A) Research Agent with deterministic reference/rights guards only; (B) same researcher plus self-review; (C) researcher plus independent final Evaluator; (D) same plus **selectively triggered** intermediate evaluation on eligible tasks. A separate-model Evaluator is a *candidate arm*, not assumed superior. Where possible, hold initial research evidence fixed to isolate the evaluator decision, then run separate end-to-end arms to measure repair effects and emergent cost. Keep source access, task mix, allotted effort and approval boundaries transparent; also report a matched-total-budget analysis to avoid giving evaluator arms unearned extra compute.

Use preregistered severity tiers and scoring rubrics, model/prompt/version pins, blinded human adjudication, balanced clean/error cases, and rights-safe test artifacts. Perturb cases for robustness and test independence from researcher framing; if the Evaluator sees a claim-first narrative, separately test whether it can check original evidence rather than merely agreeing.

**Agreed evaluation priority (2026-10-12):** The principal criterion for evaluating the Independent Evaluator is whether it reduces approval of materially incorrect or insufficiently supported research conclusions. This includes claim-level unsupported assertions, material omissions, false certainty and missed consequential contradictions. The allowable error severity and appropriate level of caution must reflect the *expressed intended use and consequences of error*. A system must still be assessed for false objections, needless re-investigation, suppression of correct or appropriately qualified outcomes, latency and all-in cost; reducing unsafe approvals by rejecting everything is not success. The numeric thresholds and trade-offs will be determined before benchmark results are reviewed, rather than retrofitted to the observed vendors or models.

### Proposed promotion logic

Do not declare evaluator success from a high aggregate score or from subjective agreement. It must show a **material reduction in consequential unsupported approvals**, without an unacceptable rise in erroneous rejections, useful-outcome suppression, cost, latency or looping. The gate may legitimately differ for low-consequence exploratory uses versus decisions with serious harm potential.

**Not yet decided:** numeric thresholds, dataset size/power, acceptable false-positive tradeoff, intermediate-trigger policy, separate model/agent packaging, maximum review cycles and human escalation policy. The user and independent pilot adjudication should determine these *before* judging live provider comparisons. No paid execution is authorized by this proposal.

## 4. Preliminary pass/fail conditions (to agree, not locked)

**A research outcome should not count as acceptable** if it fabricates a source, upgrades snippets to inspected evidence, contradicts a verified controlling primary source without explanation, silently omits an essential unresolved criterion, violates authorization/rights, publishes against superseded intent or has an unbounded external action. Unlike average retrieval relevance, these are potential *critical failures*, not merely a point deduction.

For lower-risk incomplete cases, a frank PARTIAL/INCONCLUSIVE answer may be acceptable. No arbitrary minimum source count; one genuine definitive primary source can suffice while ten syndicated reports may not.

Numerical thresholds (e.g. entailment rates, error severity, timeliness, cost ceilings) are **not set in this draft**: decide them with the user per intent/risk and pilot-judge calibration. Setting them after observing vendor results would invite cherry-picking.

## 5. Proposed next phase — research decision, not implementation

**Phase A (zero new paid API calls):** agree evaluation gates/intent classes; review all provider-specific source/right clauses and prepare vendor questions for financial/lifecycle state; construct benchmark tasks/qrels + source-origin clustering, blind annotation criteria, typed evidence record and synthetic correction/contradiction/JS/PDF fixtures. Check documentation drift/version before comparing exact products.

**Phase B (conditional small approved experiments):** prioritize (1) matched *retrieval-quality* direct Search comparisons; (2) common known-URL extraction-fidelity comparisons; and (3) one safe managed deep-research run in each viable candidate only after G03/G01 gates. Preserve actual permitted readable evidence under v0.2; record returned IDs/usage and no automatic paid retry. Do not require full provider portfolio execution.

**Phase C (decision workshop):** evaluate per-intent Pareto frontier and marginal provider complementarity; choose which candidate strategies merit future architecture, then write an ADR separately. Any implementation PR, selected production vendor, paid activation, or migration requires later explicit approval.

## 6. Questions for the next discussion

1. Is our first benchmark centered on **public-web one-time research** or must we include recurrent changes in the first evaluation tranche?
2. Which intent risk families require **independent claim entailment review** on *every* supported outcome, and where is calibrated sampling acceptable?
3. Are we prepared to exclude a technically good provider if its standard agreement prevents retaining/evaluating evidence for the intended PII use?
4. Should candidate managed-agent runs be temporarily deferred until fixed whole-lifecycle cost and safe recovery guarantees exist, or are we willing to consider narrowly bounded residual risk with explicit governance?

**No experiment or provider integration is authorized by this document.**
