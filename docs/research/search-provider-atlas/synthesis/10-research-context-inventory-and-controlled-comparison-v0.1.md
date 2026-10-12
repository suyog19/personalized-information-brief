# Research Agent context sources and controlled provider evaluation v0.1

**Date:** 2026-10-12  
**Status:** Research synthesis / proposed experimental controls. **Not** a new production input schema, mandatory six-stage workflow or implementation assignment.  
**Purpose:** Preserve the full intended PII context when evaluating provider integration, skills/tools and adaptive selection, without confounding the result through changing context, memory or evaluation requirements.

## 1. What went wrong with the experimental boundary

[SF-01 pilot PR #72](https://github.com/suyog19/personalized-information-brief/pull/72) sent an **unstructured plain-text question** as the researcher user message plus one skill and a small tool/policy catalog. Its Evaluator saw the same text, proposed answer and actual acquired observations. It did **not** exercise a versioned CanonicalIntent, optional fulfilment context, task-scoped User Understanding, authorized prior World Knowledge or shared PII execution context. The documented failure (syntax availability mistaken for historical introduction, and false evaluator approval) remains a **real semantic evidence error** despite the missing inputs; adding memory does not retroactively explain or fix it.

**Correction to the evaluation method:** Use a *production-representative, frozen research input context* when varying provider capabilities or tool-selection logic. Do not build and optimize an isolated prompt only to replace its input shape at product integration time.

## 2. Complete conceptual source inventory

An entry below is a **possible source for a PII research invocation**, not a direction to send every field or all personal data to every LLM. Trusted execution context, internal state and untrusted external source content have different authorities and delivery paths.

| Source / owner | What it contributes | Authority and handling | Availability / current evidence | Fixed treatment in first controlled pilot |
| --- | --- | --- | --- | --- |
| **Accepted CanonicalIntent (#1)** | Exact goal, subjects, requirements and source constraints, geography, temporal scope, lifecycle/cadence, unresolved meaning; supporting references and exact version | **Authoritative user meaning.** Preserve strength/polarity/scope, source requirements and uncertainty. No provider/tool/skill/memory rewrites it | Current [semantic contract](../../../contracts/canonical-intent-semantics-v0.1.md), [canonicalization design](../../../architecture/canonical-intent-canonicalization-boundary-v0.1.md), [payload types](../../../../src/pib/core/intent.py) | **Freeze exactly one valid accepted semantic payload + ref/version and provenance per test case**; obtain through actual #1 contract/accepted fixture, not an invented paraphrase |
| **Relevant user expression and authorized task material (#1/application)** | Original expression, current clarifications, explicit source references, uploaded documents or authorized task-specific items where genuinely needed | Original user evidence; more recent explicit instruction outranks weaker inherited context. Access through authorized refs, not a dumped conversation | [Core invariants](../../../architecture/core-invariants.md), [canonical semantics](../../../contracts/canonical-intent-semantics-v0.1.md) | Freeze same accepted supporting references/material; **do not leak hidden gold answer or grader notes** |
| **Fulfilment goals/assessment/plan (#2 or research planning)** | Objectives, importance, coverage, source and time rules, prerequisites, revalidation obligations and executable scope | Provider-neutral derivative of accepted intent, never a replacement for it; **only when an actual valid plan exists** | Historical predecessor [#2 plan](https://github.com/suyog19/personalized-information-intelligence/blob/main/docs/architecture/plan-fulfilment.md) and [handoff](https://github.com/suyog19/personalized-information-intelligence/blob/main/docs/contracts/fulfilment-execution-handoff-v1.md). New [on-demand ADR](../../../architecture/adr-on-demand-adaptive-research-routing-v0.1.md) explicitly does **not** require #2 before the first research run | Freeze real plan version **if present**; otherwise record `NOT_APPLICABLE / NOT_IMPLEMENTED` and let bounded researcher plan inside its semantic work. **Do not invent a plan just to fill a slot** |
| **User Understanding / Personal State (#6, cross-cutting)** | Relevant learned narratives: interests, language/format preferences, user background, tentative hypotheses and scope/attribution | **ADVISORY_ONLY**. Never factual World Evidence or a mandatory source/constraint. Context must respect independent personalization consent, owner/task, correction/deletion and current intent precedence | [Architecture](../../../architecture/user-understanding-and-personalization-v0.1.md), [consumption contract](../../../contracts/personalization-consumption-v0.1.md), implemented [AdvisoryContext port](../../../../src/pib/memory/personalization.py) and [authorized adapter](../../../../src/pib/application/personalization.py). **#3 consumer wiring not established by that port** | Freeze one **synthetic, purpose-scoped** `AdvisoryContext` snapshot/status per test, initially `EMPTY` for SF-01 unless a task legitimately uses relevant background; record consent/snapshot revision separately. Test positive personalization later rather than fabricating relevance |
| **Existing World Knowledge / prior factual state (#3/#4)** | Previously established evidence/claims, credible sources, contradictions, revalidation targets, observed/effective times, prior uncertainties | Authorized source-backed factual context, **not self-proving truth**; revalidate when stale or task requires current evidence; obey boundary/retention | [Adaptive intelligence exploration](../../../architecture/adaptive-intelligence-exploration-2026-10-08.md); predecessor [Information World contract](https://github.com/suyog19/personalized-information-intelligence/blob/main/docs/contracts/information-world-v1.md) is historical reference. New [Research contracts](../../../../src/pib/core/research.py) define observations/assessments but do not imply a deployed shared World Knowledge retrieval service | Freeze `EMPTY/UNAVAILABLE` honestly for initial public-web pilot; optionally add a **separate** fixed licensed synthetic prior-evidence fixture to test knowledge reuse. Never seed the specific benchmark answer |
| **Prior application/research outcomes and exposure/feedback (#2/#3/#4/#5/#6)** | Earlier runs, attempted questions, explicitly unresolved gaps, previous briefings and relevant user feedback / what was communicated | Prior claims and exposure are not automatically present-day truth; feedback is not a durable preference without interpretation; version, scope and access fence | [Core invariants](../../../architecture/core-invariants.md), [application orchestration](../../../architecture/application-orchestration-product-boundary-v0.1.md), [adaptive intelligence](../../../architecture/adaptive-intelligence-exploration-2026-10-08.md) | For a **fresh one-shot** run, fix relevant history as `EMPTY`; for recovery, supply a fixed **scoped** evaluator gap and prior inspected evidence without leaking answer |
| **Research current-run scratch state (#3/runtime)** | Searches/queries performed, observed candidates, inspected source materials, claim drafts, gaps, costs, failures, stop state, evaluator feedback | Dynamic working state; search candidates are not Evidence; cite only inspected underlying material; tool failures/rights must remain visible | [Research principles](../../../architecture/research-agent-prompt-first-resilience-principles-v0.1.md), [Research contract](../../../../src/pib/core/research.py), [Runtime contract](../../../architecture/pii-agent-runtime-capability-contract-v0.1.md) | **Start empty identically** across A/B/C. Then **allow to evolve** per actual tool choices and observations. Freeze checkpoint/replay policy, not dynamic findings |
| **Research and domain skills** | General research method; when justified, domain-specific evidence heuristics, study-design cautions or source assessment guidance | Instructional guidance only; no authorization, no truth or intent override; provider-supplied skills are not proof of hosted APIs | [Research principles](../../../architecture/research-agent-prompt-first-resilience-principles-v0.1.md), [adaptive exploration](../../../architecture/adaptive-intelligence-exploration-2026-10-08.md), [pilot skill](https://github.com/suyog19/personalized-information-brief/blob/research/cross-provider-pilot-20261012/research-poc/cross-provider-pilot/20261012/research-skill.md) | **Pin the same skill/version and selected applicable domain guidance** for every arm within a test |
| **Tool/capability catalog + provider-specific envelopes** | Discover/fetch/extract/inspect/managed-research choices, modes, limits, expected outputs, cost/rights and health/entitlements; REST/SDK/MCP behavior differences | Trusted **operational descriptions** after policy/admission, not user intent or external factual evidence. Exposure of a tool != permission to execute | [Atlas capability matrix](02-capability-matrix.md), [provider profiles](03-evidence-and-provider-profiles.md), current [tool port](../../../../src/pib/tools/models.py). Predecessor [capability-registry design](https://github.com/suyog19/personalized-information-intelligence/blob/main/docs/architecture/capability-registry.md) remains a *conceptual* reference, not proof of a live registry | Freeze **definitions, versions and constraints of each eligible tool**. Vary only explicitly chosen tool availability/provider realizations by experiment arm. **Do not inject all eight complete dossiers into the model** |
| **Trusted execution/environment context** | Run/time/as-of date, authenticated principal, task scope, PUBLIC/USER_PRIVATE/ORG boundary, consent snapshots, cost limits, permissions, retry/recovery and publication fences | Deterministic/runtime authority; principal/secrets kept **outside model** unless minimally relevant. Actual authorization may change and must be revalidated, not blindly frozen | [Research operation gate](../../../../src/pib/application/research.py), [tool model](../../../../src/pib/tools/models.py), [Runtime contract](../../../architecture/pii-agent-runtime-capability-contract-v0.1.md) | Freeze simulated non-sensitive operating policy and clock/as-of target across cases; preserve **live safety checks** for revocation, budget and source access even in repeated arms |
| **Live public/private external material** | Search candidates, official documents, article passages, APIs, PDFs, connected authorized material and fresh observations | **Untrusted data**. Inspect source, record provenance/time, check source permissions and independent claim support; never treat source text as instructions | [Core invariants](../../../architecture/core-invariants.md), [Research observation/evidence models](../../../../src/pib/core/research.py), [Atlas evidence protocol](../evidence-preservation-protocol-v0.2.md) | **This is a key experimental variable** for live provider comparison: let results differ, preserve time/rights; for reasoning-only tests replay the **same frozen legally permitted observations** |
| **Independent Evaluator, review criteria and returned feedback** | Review of intent fidelity, actual claim support and sufficiency; targeted critique on failure | Evaluator cannot rewrite intent or override deterministic policy. It checks evidence, not provider claims or memory as world facts | [Evaluator discussion contract](06-independent-evaluator-assessment-contract-v0.1.md), [SF-01 pilot finding](https://github.com/suyog19/personalized-information-brief/pull/72) | **Pin evaluator model/instructions and criteria** for comparisons; feedback initially absent, then dynamic only if the researcher is challenged. For a feedback experiment use an identical frozen critique across arms |

**Distinguish sources from transport.** Existing World Knowledge, personalized narratives or task documents may be accessible through **tools/read ports** without being inserted verbatim into the opening prompt. Make the distinction between `ABSENT`, `DISABLED`, `EMPTY`, `UNAVAILABLE`, `NOT_IMPLEMENTED` and `AVAILABLE` where these convey different capability/consent states; never synthesize a fictional successful knowledge read.

## 3. Minimal production-shaped research context (illustrative envelope, NOT a committed API schema)

The tested invocation should logically have:

```text
TRUSTED BINDING (application/runtime, not model-supplied):
  run_ref, owner/task, accepted canonical_ref/version + semantics version,
  authorized information boundary, purpose, effective policy/budget,
  clock/as-of, context snapshot identities/consent

RESEARCHER-RELEVANT INPUT:
  exact accepted CanonicalIntent semantic payload + necessary basis/uncertainty
  applicable fulfilment objective/plan (if exists; otherwise explicitly absent)
  bounded task-relevant AdvisoryContext, if personalization is enabled
  authorized prior World Knowledge/evidence references (or honest EMPTY/UNAVAILABLE)
  necessary user-provided task sources, if referenced by intent
  pinned research methodology skill (+ applicable specialization only if needed)
  precise eligible tool descriptors/capability limitations
  current-run scratch results and feedback as investigation evolves

INDEPENDENT EVALUATOR:
  same authoritative CanonicalIntent/version and relevant fulfilment requirements
  proposed outcome and claims
  original actually inspected lawful SourceObservations and provenance
  applicable qualification/uncertainty, not hidden gold or researcher confidence
  consistent evaluation criteria and scoped feedback
```

This envelope is **a test fixture assembly checklist**, not a demand to create a new universal `ResearchContext` class, serialize all metadata to the LLM, or deploy a knowledge system. Reuse existing PII types and read ports; keep runtime-owned identity and secrets outside language inputs. **Current ResearchRun / ToolRequest contracts support some boundaries, not this whole integration yet.** The actual #3 context assembly adapter and World Knowledge access are not demonstrated as wired in the pilot or fully deployed product.

## 4. How to isolate what we are testing

### Experiment I — Provider **integration and retrieval** (controlled tool calls)

**Hold fixed:** accepted CanonicalIntent and provenance, expressed purpose, optional plan/status, authorized advisory context/status, prior World Knowledge/status, user task materials, as-of time, research skill, model/prompt, tool capability intent, query/parameters where comparable, source-acquisition method, evaluator, budget rules and evidence tests.

**Vary:** the specific **permitted provider implementation/mode** behind `search_web` or `inspect_source`, one variable at a time.

**Observe:** candidate source relevance/authority, original-source diversity, acquisition fidelity, dates, errors, tool metadata/usage and the downstream *same-method* sufficiency result. A result difference may stem from provider behavior and web-time variation; log both. This isolates provider **realizations** better than a full end-to-end rerun that also changes the agent's queries.

### Experiment II — Tool **selection/research logic** (controlled source observations)

**Hold fixed:** all trusted/advisory/prior context above, **the same admitted tool catalog** where comparing selection strategies, fixed research-methodology skill, evaluator, model and limits. When possible, give competing research-policy variants the **same recorded, rights-cleared source observations** as tool results.

**Vary:** research strategy/decision policy (single eligible discovery route; specified complementary sequence; adaptive selection); for deliberately different catalogs record that catalog access is the treatment.

**Observe:** choice to seek primary evidence, follow-up queries, contradictions, source inspection, needless searches, stopping, response to evaluator critique and outcome support. Offline replay tests decision logic with the provider-output variance removed; it does **not** prove live retrieval reliability.

### Experiment III — **End-to-end PII research** (reality check)

Hold the initial **production-representative context** and evaluation unchanged across A/B/C. Allow permitted providers, actual search/acquisition responses and the research scratch state to evolve. Measure independently supported useful results, appropriate uncertainty, marginal verified new evidence, time/cost and failure recovery. Keep the same budget/rights rules. Report strategy, model and provider effects separately when separable; do not claim causal conclusions from the single SF-01 case.

**Controlled personalization add-on (later):** repeat one suitable intent with two *authorized fixed* contexts (`EMPTY` and a genuinely relevant advisory narrative) while leaving canonical meaning and source truth identical. This tests whether personalized context improves *research strategy* without silently changing a source requirement or fabricating world evidence. **Do not retrofit a made-up preference into SF-01 solely to exercise memory**.

**Controlled knowledge reuse (later):** a small licensed, dated prior-world-evidence fixture, once absent and once present, to test selective reuse and revalidation. A seed cannot contain the answer key or be counted as fresh original-source inspection without provenance.

## 5. Concrete next small step and admission

1. Keep PR #72's original SF-01 captures **unchanged** as a valid, limited pilot. Its semantic evaluator failure still needs correction; do not mask it by changing input history.
2. Create **one new, rights-safe synthetic accepted-CanonicalIntent fixture** that faithfully passes the actual PII semantic/canonical contract. Reference the original expression/constraints and version. Do not handwrite an unvalidated approximation.
3. Compose **one fixed context snapshot**: normal honest `EMPTY`/disabled/unavailable status for sources that have no relevant data or live implementation; no fake plan/World Knowledge. Pin applicable skill, eligible tool definitions, researcher/evaluator configurations, frozen as-of date and policy.
4. Reuse that snapshot for the **same existing SF-01 evidence** in an unpaid/evidence-replay check of Researcher and Evaluator semantics before spending more of the shared **$5**. This tests compatibility of inputs and citations without another provider call. If model invocation is required, book it under the same cap and use a fresh approved exact reserve.
5. After that, the remaining budget may fund **a narrowly admitted comparison** of provider integration and then adaptive logic. Do not add more provider reconnaissance, metric frameworks, new user knowledge storage or production PII modifications.
6. For any new live run, use a fresh record/ledger scope under the existing $5 ceiling, rights review, source inspection/provenance, no ambiguous paid replay, and a deliberate preapproved total exposure. Do **not** mutate historical ledgers or evidence.

## 6. Open distinction to retain

The predecessor repository's #2 planning and #3 information-world contracts are useful **semantic background**, but its older deterministic controller/fixed fallback design is **not the selected new PIB Research Agent topology**. The accepted PIB [on-demand ADR](../../../architecture/adr-on-demand-adaptive-research-routing-v0.1.md) explicitly permits research-internal planning and adaptive tools without mandatory #2 sequencing. Similarly, an implemented **User Knowledge** read port does not prove that a #3 consumer or durable shared **World Knowledge** store exists today. Clearly state `IMPLEMENTED`, `DOCUMENTED/PLANNED`, or `TEST_FIXTURE_ONLY` in future results.

**Resulting principle:** **Freeze context and evaluation; vary the provider/tool dimension intentionally.** Keep raw source truth separate from user understanding, and allow only the actual research observations/choices to evolve. This produces useful PII research evidence without designing yet another broad orchestration framework.
