# Small first pilot — skills, tools and $5 global budget admission v0.1

**Date:** 2026-10-12. **Status:** Experiment-preparation record; **no dispatch yet**. The user explicitly approved **USD 5.00 total** for the cross-provider comparative exercise. This supersedes earlier wording that no budget existed **for this exercise only**, but does not waive legal rights, accessible credentials, state/recovery admission or the restrictions on modifying production PII. The full $5 is an **upper bound, not a spending target or permission to purchase subscriptions/enterprise plans**.

Related: [agreed six tasks](08-initial-pilot-questions-and-success-criteria-v0.1.md), [three-way strategy comparison](07-comparative-research-strategies-evaluation-plan-v0.1.md), [provider evidence and rights](03-evidence-and-provider-profiles.md), [Research Agent principles](../../../architecture/research-agent-prompt-first-resilience-principles-v0.1.md), [evaluator contract](06-independent-evaluator-assessment-contract-v0.1.md).

## 1. Research approach — minimal, skill-guided tools

**One lightweight research-methodology skill** should help the researcher: preserve exact accepted intent; identify likely authoritative sources; inspect material before making claims; question contradictions/dated evidence; recognize sufficient evidence and stop; or produce an honest partial/inconclusive outcome. It is guidance, not a fixed action pipeline or authorization mechanism.

**Three initial capability types** are sufficient to start testing, without building an eight-provider dispatcher:

| Capability / candidate tool | Job | Eligible provider surface examples, NOT selected | Evidence and caveat |
| --- | --- | --- | --- |
| `search_web` | Find likely original sources and counterevidence | Exa Search REST, Parallel Search REST, Perplexity standalone Search, Brave Web, Tavily Search, Firecrawl Search | Selected search modes executed in Atlas; general recall and rights for comparative output remain unverified |
| `inspect_source` | Inspect an authorized original URL and retain only allowed evidence for support checking | Provider Contents/Extract/Context; when authorized, direct original-source acquisition | Exa Contents, Parallel Extract, Brave Context, Tavily Extract, Firecrawl Scrape executed narrowly; content/quote fidelity and storage rights vary |
| `record_finding` / source reference | Attribute source, time, scope, limitations and claim; purely local to the proposed test record | PII-owned research/evidence notes, no vendor required | A search snippet or generated answer alone is **not** inspected evidence; uphold permitted text and provider results storage rules |

The **Independent Evaluator** checks the same three core dimensions across A/B/C: **intent fidelity, factual support and sufficiency**, with contradictions/time/source independence when material. It does not need a separate provider-specific tool catalog in the first pilot.

The Research Agent chooses these capabilities adaptively in C. A and B deliberately restrict the *available discovery provider choices* for a fair comparison, without changing the research skill, accepted intent, inspection policy or evaluation rules. A single intent may use several providers; **none is forced to invoke all eight**. REST/SDK/MCP are alternative exact interfaces, not assumed feature-equivalent. Avoid managed deep-research job creation in this first step because actual lifecycle/cost/recovery proof remains insufficient.

## 2. Budget — one owner-approved shared USD 5 ceiling

| Budget element | Treatment |
| --- | --- |
| Total envelope | **USD 5.00** user-authorized across all provider API/credit-equivalent operations and explicitly metered models/evaluation for this exercise |
| Budget scope | Six proposed test questions, A/B/C comparative methods, preflight/controlled smoke, independent evaluation, retries only where operation-safe and bounded; no unrelated services |
| Across providers | **Shared** cap. Not USD 5 per provider, per question, per call or per testing arm |
| Charges/credits | Convert provider-specific credit units using the **effective verified account tariff**; charge unknown/ambiguous outcomes against conservative held exposure; don't assume free credits reset the dollar cap |
| First internal allocation (proposal) | **$1.00** max exposure for initial single-task smoke and controls; **$3.00** remaining planned comparisons; **$1.00** withheld contingency/evaluator/reconciliation reserve. These are planning slices within the already approved $5, not separate spend authorizations |
| Stop condition | If cumulative confirmed spend **plus unreconciled conservative holds** plus next operation's defensible worst-case exposure would exceed $5.00, **do not dispatch**. If full worst case cannot be bounded, do not dispatch that operation |
| Unused balance | Not permission for another experiment, new provider family or provider-monitor job; report remainder truthfully |
| Prohibited under this authorization | Credit purchase/top-up, activating PAYGO/Auto Upgrade, subscriptions, enterprise licensing, connectors/personal data, persistent agents/monitors with unknown lifetime charges, product deployment, or changing production PII |
| Spend recording | Preserve time, provider/product/operation, mode/version, billing unit, estimated charge, pre-dispatch reserved exposure, response-reported usage, dashboard/invoice observations when lawful, and whether fees remain unreconciled |

**Important:** The $1/$3/$1 split is an **internal conservative staging proposal**. If a single experiment's known maximum differs, reduce the number of cases rather than exceeding the $5 envelope. The six cases × three arms are a *possible design*, not a promise that all 18 runs fit the budget. Only call products with a sufficiently established whole-operation monetary maximum and one-attempt/no-unknown-replay semantics. Treat user-visible chat/tool usage and provider-billed APIs as different metering systems.

## 3. Pre-dispatch eligibility and current disposition

| Gate | Required before actual first provider request | Atlas status as of 2026-10-12 |
| --- | --- | --- |
| **Exact authorized account and credential** | Execution surface must have authorized access to an existing provider test account; never reveal, copy, print or add secrets to repo | **Not established in this chat's execution environment.** Historical isolated desktop workbenches used locally held credentials; a GitHub dossier is not a credential |
| **Rights for this exact comparative use** | Confirm license/account terms allow the intended query, original-source inspection and comparative internal evaluation; retain only permitted artifacts; no prohibited cross-customer use | **Open.** Brave's standard terms explicitly restrict storing/evaluating Search Results, Parallel limits evaluation publication/caching; others have source/retention conditions. A nominal $5 budget does not waive these |
| **Rate/billing worst case** | Pin eligible operation/mode/version, account-applicable tariff, retries/SDK fanout, credit-to-dollar equivalent and max requests; disable automatic paid retries | **Partially documented**, but no live account-specific tariff/current billing confirmation for the new experiment. Managed deep research not admitted |
| **Evidence-safe read/write surface** | Preserve source identity/timestamp; obtain lawfully inspectable original text for entailment; never reconstruct unavailable passages from hashes | Existing v0.2 protocol ready; actual benchmark evidence source corpus and legal capture policy need freezing |
| **Isolation and experiment executor** | Separate test workbench/ledger; frozen six accepted prompts and common lightweight skill; same evaluator for A/B/C; no production PII mutation | Plan ready; **no authenticated provider executor available in this chat**. No local workbench start or provider dispatch claimed |
| **Reconciliation and stop** | Hard global $5 guard across providers/model costs/holds; deterministic unknown-response treatment; no copy of historical sealed budget | Approval recorded here, implementation/execution of cross-provider guard still not established |

**Disposition:** **$5 budget APPROVED; provider execution NOT YET ADMITTED.** Do not fabricate results or claim an API was called. The next safe action is a rights/account/transport preflight. If any gate remains unknown, keep this as an experiment-ready protocol rather than silently spending through different tools and calling it an Exa/Brave/Parallel/Tavily comparison.

## 4. First concrete micro-experiment — when gates pass

Use **SF-01 (PostgreSQL MERGE first major release)** for transport/budget calibration because a primary source exists and one definitive source can suffice. Pre-register one eligible Search provider `P` and an optional complementary provider `Q`, selected for supported exact operations and approved data-use rights (no selection made by this note). Keep original-source inspection common.

1. **A/P:** One research attempt with provider P available for discovery. Researcher seeks source, inspects and proposes answer; one independent final sufficiency review.
2. **B/P→Q:** Same intent and researcher/evaluator with complementary Q available under a *specified* use/stop policy. Record when Q contributes a new independent original source versus duplicates or no improvement.
3. **C/P,Q available:** The Research Agent is free to choose P, Q or both based on remaining evidence gaps and sufficiency; log bounded actions and why a second source was/wasn't necessary.
4. Record **only legitimate benchmark outcomes**: exact source and entailment, correct release/version, source independence where pertinent, successful vs justified partial/inconclusive, total spend/holds, latency, false evaluator challenge and extra provider marginal value.

This one task **cannot** demonstrate C's full advantage or all eight providers' relative merits. Proceed to one comparison and one contradiction example only if the cost and methodological controls remain sound, then expand through the same six-case suite as budget allows. Do not default to parallel fan-out where single-source sufficiency makes it wasteful.

## 5. Work that does *not* require paid dispatch now

- Reuse existing Atlas DOC/SRC/EXECUTED evidence to form a *capability admission shortlist*, without pretending old heterogeneous experiments are current matched quality runs.
- Finalize the tiny skill outline, tool intents and shared evidence/evaluator checklist from existing documents; **avoid new generic tooling architecture**.
- Prepare rights questions and bounded price models for candidate exact Search/Contents/Extract operations. Paid comparisons happen only on rights-cleared sources.
- Keep record of the hard budget and blockers visible so this can be executed in a suitable authorized isolated environment when the gates are fulfilled.

**No PII application, Research Agent/runtime changes; no historical provider evidence or ledgers modified. No paid API invocation in this document preparation.**
