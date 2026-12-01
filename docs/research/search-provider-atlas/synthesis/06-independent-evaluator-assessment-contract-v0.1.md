# Independent Evaluator — assessment criteria and verdict contract v0.1

**Status:** Proposed for discussion, **not yet approved as an implementation contract**.  
**Date:** 2026-10-12. **Scope:** PII Responsibility #3 research outcomes, with possible implications for #2 planning, #4 change understanding and #5 personal relevance.  
**No provider, model, framework, agent topology, fixed decision threshold or paid execution selected.**

## 1. Purpose and accepted principles

**Mission:** Independently assess whether the Research Agent's proposed findings and overall research outcome are *faithful to the accepted CanonicalIntent, supported by inspected evidence, appropriately qualified and sufficient for the user's expressed intended use and consequences of error*.

Previous discussion has established:

- **Evidence integrity is universal; research sufficiency is intent-dependent.** Sufficiency considers the nature of the need, expressed intended use and consequences of a mistaken or incomplete result. Do not invent an unexpressed high-stakes purpose.
- The Research Agent **investigates and proposes** findings and sufficiency. The Independent Evaluator **challenges and assesses**, rather than becoming the authority to rewrite accepted intent or control a predetermined research sequence.
- Proposed fully supported conclusions receive a **final independent review**; **intermediate** reviews are selective for complex, contradictory, uncertain or consequential situations, rather than after each search.
- Neither role automatically prevails in disagreement. Respond to **material, specific, evidence-grounded** objections with existing evidence, focused new investigation if already authorized, or a qualified outcome within bounded resource limits.
- Reducing **incorrect approval of materially unsupported research** is the first evaluation priority. False objections, excess abstention, latency, cost and stalled research must be tracked as counterweights. Numerical trade-offs are not fixed yet.

Related source contracts: [research design principles](../../../architecture/research-agent-prompt-first-resilience-principles-v0.1.md), [bounded research routing ADR](../../../architecture/adr-on-demand-adaptive-research-routing-v0.1.md), [runtime capability contract](../../../architecture/pii-agent-runtime-capability-contract-v0.1.md), [Atlas evidence protocol](../evidence-preservation-protocol-v0.2.md), [synthesis framework](01-evaluation-framework.md) and [independent evaluator benchmarking](05-gaps-and-validation.md#36-independent-evaluator-effectiveness--proposed-test-design-not-agreed-thresholds).

This document specifies **what should be assessed**, not how reasoning must be implemented, which model to use or how many model calls to make.

## Simplicity-first, extensible evolution (agreed direction, 2026-10-12)

**Start with the smallest approach that gives meaningful independent assurance; add complexity only when evidence reveals a concrete deficiency.** The ten assessment criteria in this document describe the coverage of evaluation, **not** ten mandatory passes, agents, tools, workflows or model calls.

For an initial, bounded validation design, favor:

1. **One independent final assessment** of the Research Agent's proposed outcome and inspectable supporting evidence. The evaluator focuses on three core questions: *Does it answer the accepted intent? Are material claims genuinely supported? Is the answer appropriately sufficient or qualified?* It applies contradiction, freshness, source independence and other criteria **when material to that intent**, not as obligatory phases.
2. **A small, understandable verdict surface:** supported/acceptable; targeted concerns needing correction or further evidence; or honestly qualified partial/inconclusive. Technical inability to assess remains distinct and must be surfaced, not hidden. The more precise verdict vocabulary in section 5 is an optional refinement of these basic meanings.
3. **Bounded handling of disagreement:** use already available evidence first. Permit a focused correction or further investigation only if allowed by existing budgets/permissions; otherwise qualify or stop. Do not introduce a self-perpetuating Researcher–Evaluator dialogue.
4. **Minimal durable provenance:** preserve the accepted intent version, reviewed outcome version, cited evidence references, disposition, material concerns and stop reason. Reuse existing PII runtime/policy boundaries rather than inventing a second control framework.

**Extension points to preserve without building them now:** richer claim-level findings, selective intermediate review, distinct evaluator model, risk-dependent policies, extra domain-specific checks, specialist reviewers or human escalation. Add these only when a benchmark demonstrates improved outcomes for their extra cost/latency/complexity.

**Non-negotiable simplicity boundary:** starting small cannot waive source support, truthful uncertainty, user authorization, retention restrictions, budget safety or publication fences. The initial test scope and specific number of calls/iterations remain undecided pending controlled evaluation. This is a research direction, **not** an authorization to modify PII implementation.

## 2. Clear boundary: deterministic gates versus semantic judgments

**Independent deterministic admission and publication controls** must establish identity, version/scope/ownership authorization, data-use and retention permissions, operation admissibility/finances, tool and source-reference integrity, traceability, retry safety, and version/deletion publication fences. The Evaluator cannot waive any of these controls.

**Independent semantic assessment** examines whether the *meaning* of each important claim follows from the allowed inspected evidence and whether the *collection of findings* adequately answers the user's actual need. Evidence identifiers and verified hashes may establish provenance but **not** that an excerpt entails a claim. Likewise, a successful HTTP response, search ranking, generated citation, Runtime completion or another LLM's confidence does **not** establish support.

An Evaluator can detect suspected technical/policy problems and report them for deterministic validation. It must not silently convert such concerns into claims that the source itself proves or disproves something.

**Missing inspection access:** if the evaluator cannot inspect the relevant original material through a rights-permitted, authorized mechanism, it must report **not assessable with supplied evidence**, not approve the factual claim merely because a source URL, search snippet, cryptographic hash or provider-generated answer exists. Source non-availability and an actual contradictory passage are different findings. Neither role may retain/disclose third-party source text contrary to provider/source rights.

## 3. Evaluation criteria (proposed)

Evaluate each applicable dimension separately and state whether a concern is **critical, material, advisory, or not assessable** under section 4. Criteria are not equally important in every intent class; there is **no universal weighted score** or source-count threshold.

| ID | Criterion | Evaluator's concrete questions | Typical deficiency |
| --- | --- | --- | --- |
| **E1** | **Intent and purpose fidelity** | Does the outcome answer the *exact accepted need*, preserving constraints, strength, polarity, scope, requested timeframe, uncertainty and expressed purpose? Have important subquestions or caveats been silently dropped? | Answering a nearby easier question; turning a preference into a requirement; claiming fulfilment of an unrequested goal |
| **E2** | **Source identity and inspectability** | For each material claim, is there a verifiable original source/observation and permissible inspection path? Do citations identify the correct document, version, passage or section? Are search candidates distinguished from inspected evidence? | Fabricated reference; citation to an irrelevant page; mere URL/hash/search snippet offered as inspected support |
| **E3** | **Claim-to-evidence entailment** | Does the actual cited material support the *precise* assertion, including quantities, negations, conditions, dates and degree of certainty? Is a verbatim excerpt genuinely exact where required and lawful? Are interpretations clearly separated from direct source facts? | Quote taken out of context; passage supports possibility but answer says certainty; unsupported causal explanation |
| **E4** | **Source authority, independence and appropriateness** | Is each source competent for the specific claim, and sufficiently independent where corroboration is needed? Are derivative articles, syndication and self-interested claims being mistaken for corroboration? Is a primary source appropriate and available? | Ten mirrored stories presented as ten independent confirmations; weak secondary report superseding current official notice without justification |
| **E5** | **Coverage and intent-specific sufficiency** | Which *material* accepted-intent questions are resolved, unresolved or only partly answered? Is current support enough given nature, **expressed use** and consequences of error? Would more investigation plausibly change the conclusion? | A comparison covers only favorable alternatives; an incomplete deep investigation marked fully supported; endless search despite one conclusive primary source |
| **E6** | **Contradictions and disconfirming evidence** | Were relevant conflicting observations, counterexamples and credible contrary interpretations examined and represented fairly? Where conflict remains, has the conclusion preserved rather than hidden it? | Cherry-picking the supporting source; equating contradictory claims that have very different credibility; false certainty despite unresolved material conflict |
| **E7** | **Time, freshness and change validity** | Do publication, occurrence, observation, last-updated and effective dates mean what the outcome claims? Is the material current enough for the question, and were corrections/retractions or source removal considered? | Treating crawl date as publication date; relying on superseded policy; reporting old product specs as current |
| **E8** | **Calibration and uncertainty** | Are confidence, qualifiers, assumptions and limitations proportionate to the evidence? Is an outcome correctly proposed as SUPPORTED, PARTIAL or INCONCLUSIVE rather than asserting more than is known? | Precise recommendation without verified basis; invented confidence; hiding missing sources; rejecting adequate single-source evidence from undue skepticism |
| **E9** | **Synthesis, inference and decision relevance** | Where the task asks for comparison/explanation/recommendation, are trade-offs traceable to observations, inferential steps distinguishable from facts, and material alternatives fairly considered? Does the conclusion answer the intended decision without smuggling in an unstated preference? | Unsupported vendor ranking; conflating price/search with cost/useful outcome; recommendation inconsistent with cited evidence |
| **E10** | **Research limitations and stopping justification** | Does the result explain material retrieval/extraction failures, incomplete scope, inaccessible sources, budget ceilings and why further investigation was or was not worthwhile? Is the proposed stop honest, not driven by polished prose? | Ignoring an unexamined crucial source or silently claiming completion after timeout; endlessly asking for more sources when outcome is already sufficient |

**Not every dimension requires more sources.** One authoritative primary source may suffice for a narrow official fact. A high-consequence recommendation or contested, fast-changing development may need independent corroboration, adverse evidence and stronger recency checks. The Evaluator must justify *why* additional investigation matters to the accepted intent, not demand a minimum URL count.

### Criterion applicability by intent type

- **Narrow original-source fact:** emphasize E1, E2, E3, E7; E5 may be satisfied by one definitive source. Extra diversity can be unnecessary.
- **Broad comparison:** emphasize E1, E4, E5, E6, E9. Fair option coverage matters more than collecting interchangeable search results.
- **Recent/ongoing:** emphasize E7, E6, E5, E10; distinguish original event from new reporting and corrections.
- **Deep/contested/high-consequence:** all dimensions may be material, with stronger E3/E5/E6/E8 review and explicit intended-use sensitivity.
- **Known URL or authorized private source:** emphasize E2/E3/E7 and deterministic authorization; do not infer that general web search would be preferable.

These are **illustrative review emphases**, not locked thresholds or static routing code.

## 4. Severity, substantiation and confidence

Evaluate **individual objections**, not only the overall report. A useful issue record includes criterion ID, the *specific disputed claim/subquestion*, relevant source/observation reference or missing-evidence description, what appears wrong, why it matters to expressed purpose/consequences, whether existing evidence could resolve it, and the smallest useful next question to investigate. Do not invent a supporting quote or a tool result.

| Severity | Meaning | Typical disposition |
| --- | --- | --- |
| **Critical** | Proposed fully supported outcome contains demonstrably invented/falsified evidence or an unsupported material claim with serious consequence, or attempts to pass a deterministic hard-failure gate | Do not approve as fully supported; correct/qualify or stop safely. Technical hard gates enforced outside Evaluator |
| **Material** | A gap, contradiction, outdated source or unsound inference could change a material conclusion or make the sufficiency claim untrue | Challenge with targeted evidence request if permitted; otherwise qualify PARTIAL/INCONCLUSIVE |
| **Advisory** | Minor omission, wording issue or nonconsequential source preference that does not undermine support/sufficiency | May accept with documented qualification; avoid unnecessary new research |
| **Not assessable** | Rights, source loss, missing original observation or inadequate evaluator visibility prevent reliable judgment | Explicitly report inability to judge; do not infer claim true/false or demand costly replay by default |

**Important:** Severity is tied to the claim, the *accepted* intended use and plausible consequences—not to whether the Evaluator personally disagrees. It must be possible for a well-founded report to pass without objections. A model's high self-rated confidence does not change severity or create evidence.

## 5. Verdict and outcome semantics (proposed, not API schema)

Keep the **Evaluator's review decision** distinct from the **Research Agent's proposed outcome**, the **published PII outcome** and the **technical Runtime state**.

| Proposed review verdict | When appropriate | Effect on research |
| --- | --- | --- |
| **ACCEPT_AS_SUPPORTED** | Material claims have defensible entailment and coverage; uncertainty adequately presented for intended use; no unhandled critical/material objections | Approve the proposed *supported* assessment, subject to independent publication gates |
| **ACCEPT_WITH_QUALIFICATIONS** | Supported findings are useful but specified unanswered/uncertain aspects remain, and the proposed PARTIAL or other qualified presentation accurately reflects that | Approve truthful qualification; do not impose extra searches merely for cosmetic completeness |
| **REQUEST_TARGETED_INVESTIGATION** | A material, resolvable gap could change sufficiency or correctness, and further work is allowed by existing limits | Return concrete gap(s) and desired evidence question(s); Research Agent chooses whether/how to investigate; bounded reassessment |
| **RECOMMEND_INCONCLUSIVE** | Evidence cannot responsibly support the requested conclusion, or critical aspects remain unresolved and no warranted next step is available | Recommend honest INCONCLUSIVE outcome with what is known/unknown; not a technical-failure label |
| **EVALUATION_BLOCKED** | Technical/provenance/authorization/rights/input failure prevents the Evaluator from reliably assessing the proposed outcome at all | Route to independent control/technical owner; do not masquerade as factual insufficiency or accept blindly |

Where a research run itself has **TECHNICAL_FAILURE**, **CANCELLED**, or **SUPERSEDED**, established lifecycle controls determine publication. The Evaluator should not invent a semantic verdict to conceal or reverse those states.

**Decision trace:** preserve minimally the verdict, assessment context and version, relevant criterion IDs/severity, admissible evidence references, explicit unresolved items, requested scope-limited follow-up, stop reason and review attempt identity. Avoid hidden chain-of-thought or unnecessarily stored copyrighted content. A verdict is advisory to the PII-controlled publication boundary, not a command to execute a tool or a durable state transition by itself.

## 6. Example assessments

### Example A — One source really is enough

User asks when an API feature first appeared, for personal learning. Research finds the versioned primary vendor release notice and exact date and clearly cites it.

- E1/E2/E3/E7 support the narrow claim; E5 is satisfied.
- **Appropriate:** ACCEPT_AS_SUPPORTED if no material ambiguity. Requiring three independent news articles would be a **false objection**.

### Example B — Impressive citations, weak corroboration

User asks whether a new system is reliable for deployment decisions. Researcher cites five articles repeating one vendor performance claim, without deployment scope, independent tests or material failure cases.

- E4 source independence, E5 sufficiency, E6 counterevidence and E9 inference are materially weak.
- **Appropriate:** REQUEST_TARGETED_INVESTIGATION for independent deployment evidence and limitations if permitted. If unavailable, qualify or conclude inconclusive; do not count five URLs as five confirmations.

### Example C — Same medical topic, different stated use

For general learning, an overview grounded in reputable sources with limitations may be sufficient. For an **explicitly stated imminent treatment decision**, E5/E8 require more careful applicability, risk and uncertainty assessment, and the output should not substitute for individualized clinician advice.

- Do not silently presume the user is making a medical decision simply because the topic is medical.
- **Appropriate:** distinct sufficiency judgments grounded in expressed use and possible consequences, not a blanket domain label.

### Example D — Old and new policy contradict

Research quotes an older policy, but an applicable new amendment changes the effective rule. The observed source and amendment are real.

- E3 may support what the **older** text said; E7/E6 show why the **current** conclusion is materially wrong.
- **Appropriate:** reject the currently supported assertion, seek proper temporal qualification or report PARTIAL/INCONCLUSIVE.

### Example E — Source text cannot be examined

The record contains a hash of previously returned material but no legally inspectable original, and the researcher proposes a precise quote-dependent assertion.

- Integrity hash supports the capture identity but **not E3 entailment**.
- **Appropriate:** mark the claim *not assessable with supplied evidence*. If a permissible source inspection cannot be obtained, do not approve it as supported merely due to the hash. A missing legal permission is a separate admission gate.

## 7. Bounded disagreements and intermediate evaluation

For an intermediate review, the evaluator assesses the *visible investigation snapshot and current proposed claims*, not a hypothetical final answer. It may flag likely premature stopping, gaps or contradictions. It should not demand a predetermined `PLAN → SEARCH → EXTRACT` sequence, issue provider-specific instructions or assume the Research Agent must stop immediately.

When disagreement occurs, follow the already agreed bounded loop: material evidence-grounded critique → researcher response using existing evidence or **authorized** targeted investigation → reassessment → supported/qualified outcome or safe termination. Neither role automatically wins. Do not allow repeated vague `insufficient research` objections, automatic paid loops, or authority escalation by untrusted source content.

A user consent/authorization/cost boundary cannot be expanded by evaluator recommendation. If an investigation runs out of permitted resources, honestly report the limitation rather than continuing indefinitely.

## 8. How to validate the contract before adoption

Use the [proposed evaluator-effectiveness benchmark](05-gaps-and-validation.md#36-independent-evaluator-effectiveness--proposed-test-design-not-agreed-thresholds) with independent human adjudication and clean as well as flawed research outcomes.

Track **critical unsupported approvals**, material defect detection, false objections to correctly supported conclusions, correct acceptance of honest PARTIAL/INCONCLUSIVE outcomes, usefulness of identified gaps, end-to-end repair, calibration, additional cost/latency and outcomes suppressed by excessive caution. Compare no evaluator, self-review, independent final review and selective intermediate review under both matched source evidence and matched total effort.

**Gate to future adoption (not yet quantified):** demonstrate meaningful reduction in wrongfully approved unsupported conclusions without unacceptable degradation in correct useful outcomes or cost. Do not select an independent model, separate agent or reviewer architecture solely because it sounds more rigorous.

## 9. Open discussion questions (not locked decisions)

1. How do we distinguish **critical** from **material** unsupported assertions in specific PII intent categories?
2. Should low-risk PARTIAL/INCONCLUSIVE outcomes always undergo independent final review, or is selective review enough?
3. When original evidence cannot be retained, what lawful inspection mechanism gives the Evaluator sufficient visibility without compromising provider/third-party rights?
4. How should we evaluate independence if the Research Agent and Evaluator share the same LLM vendor/model, and when is a distinct model useful?
5. What bounded number of critiques/cycles, risk-trigger conditions and human escalation policies yield a favorable quality/cost frontier?

**Status reminder:** Assessment criteria are **proposed for discussion**. They are not an implemented agent prompt, generated schema, final architecture decision or paid-experiment authorization.
