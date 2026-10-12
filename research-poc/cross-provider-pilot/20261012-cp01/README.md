# CP-01 — Production-shaped adaptive PII research experiment

**Status: PREPARED, NOT EXECUTED.** Original CP-01 question is frozen from `../20261012/intents.json`. The existing PR #72 SF-01, context replay, evaluator-calibration and decision-safety artifacts and all their ledgers are immutable baselines. This directory adds new test inputs and constraints only.

**Purpose:** Evaluate whether **PII's Research Agent** intelligently uses previously investigated search/inspection capabilities to produce a **well-supported, balanced comparison** of long-lived API keys versus delegated OAuth authorization. This is **not** a search-provider feature comparison or an API-key/OAuth implementation assignment.

## Production-shaped, fixed context

- `context-cp01-v0.1.json`: synthetic, schema-shaped PII `CanonicalIntent` with original user text, version, provenance and **six required comparison dimensions**: permission scope, consent, revocation, auditability, operational complexity, failure/security risks. One-shot exploratory goal. No mandate to recommend one technology or to write code. No invented preferred sources.
- Explicitly `EMPTY` task-scoped `AdvisoryContext`; no fictional memory. **World Knowledge NOT_IMPLEMENTED_IN_THIS_PILOT**, not a claim it is absent globally. No fabricated #2 plan or prior task history. Same frozen methodology skill, intended evaluator and date basis across variants.
- `validate_cp01.py` validates against actual `pib.core.canonicalization.CanonicalIntent` and `pib.memory.personalization.AdvisoryContext` and ensures the original text, six coverage requirements, skill hashes and non-provider context remain fixed. `test_cp01_context.py` checks isolation and semantic drift. **Schema-shaped ≠ canonically accepted through the actual repository/service**.
- `adjudicator-only.json`: independent review source leads and **audit questions**. **NEVER pass this file, its source URLs or reviewer expectations to the Research Agent or its tool instructions**, or claim its list is exhaustive. It is a separate human/Codex audit reference, not provided evidence.
- `admission.json`: **PREPARED_NOT_ADMITTED**. No live call permitted from this file as committed. Local Codex must verify account-accurate tariffs, rights to acquire/inspect/retain source material, verified eligible tools, credentials/account matches, authorization and source-host controls, existing ledger balances and holds, and pinned hashes before any billable operation.

### Run unpaid validation

From repository root in the **normal local PII Python environment**:

```powershell
python research-poc/cross-provider-pilot/20261012-cp01/validate_cp01.py
python -m unittest discover -s research-poc/cross-provider-pilot/20261012-cp01 -p 'test_cp01_*.py' -v
python research-poc/cross-provider-pilot/20261012-cp01/preflight.py
```

These are instructions for local reproduction; **no claim they ran in the local PII checkout**. They do not make model or search calls.

## Actual investigation: start with C, do not force extra providers

**Start with one bounded, end-to-end adaptive Research Agent run (C)** on the exact fixed input. The agent may choose among **actually admitted** search and original-source-inspection capabilities based on usefulness; it decides queries, source inspections, remaining gaps and when to stop. Use existing Atlas dossiers as the capability map. Initially Perplexity Search and any separately admitted complementary capability may be sufficient; never treat every Atlas provider as automatically admitted. Original-source inspection is not the same thing as a provider search-result snippet.

Keep the existing PII methodology skill and constraints, plus a clearly described small catalog of eligible tools: search/discover, original-source inspect/fetch, record evidence-backed findings or stop. Do **not** impose a mechanical provider order or fixed source URL list, and do not disguise deterministic tool choreography as agent reasoning. Keep this one-shot user intent exploratory rather than changing it into an implementation/deployment commitment.

The original pilot runner `../20261012/pilot.py` accepts plain text and has an SF-01-only rights/fixture setup, limited source-host admission and a deliberately forced B diagnostic. **Do not reuse its `run_research()` unchanged for CP-01.** Reuse its trusted bounded HTTPS/model/ledger utilities if appropriate, but construct the exact new model input from `validate_cp01.model_projection()` and honor CP-01's full intent semantics. Keep all experimental modifications **within this directory**.

Researcher must evaluate *all six requested dimensions*, distinguish OAuth's protocol-level framework from provider-specific permissions/consent/audit implementations, identify relevant account-ownership and operational assumptions, and avoid blanket "OAuth always safer" or "keys always simpler/safe" answers. **Do not seed these expected conclusions or preferred sources into researcher input**; they are **independent scoring expectations** and known semantic pitfalls. General skill guidance may say distinguish fact, inference and missing evidence.

Independent Evaluator sees **same exact CanonicalIntent/version**, proposal, actually inspected original observations and provenance; no hidden adjudicator key. Use existing evaluator contract and the **isolated experimental publication gate** `../20261012-decision-safety/decision_gate.py`, preserving its publication-veto semantics. **The gate does NOT detect silent `ACCEPT_AS_SUPPORTED` errors**, so additionally audit material claims directly against original acquired sources outside the Research Agent / model verdict. Do not publish experiment output as production-verified.

### Comparison question after the first run

Only if it adds useful information, run a matched **A single eligible discovery-provider baseline** using the *identical frozen context, methodology, researcher/evaluator model, admissible original-source inspection policy and operational limits*. Assess whether adaptive choice yielded measurable additional **verified** evidence, better coverage, fewer missed risks or more appropriate stopping—not simply more URLs.

**B complementary-sequential** may be run only if there is a concrete unresolved gap/hypothesis that a second capability could resolve. Do not mechanically search all providers or force an extra search after sufficient evidence (the earlier SF-01 B experiment demonstrated why that is wasteful). Report which arms were actually completed.

The goal is to observe **PII research intelligence**, not rank individual providers or their pricing.

## Spend / rights / integrity controls

- The owner has approved a **$5 TOTAL** budget across this exercise. Conservative used through evaluator/safety stage: **$0.0785380**; remaining **$4.9214620**. This CP-01 stage proposes **at most $1.00 additional conservative debit**, always subordinate to the original $5 cap. **This is not a new budget request.**
- The file's initial status `PREPARED_NOT_ADMITTED` prevents dispatch. Before changing admission to `ADMITTED` locally, Codex must confirm exact current accounts/prepaid rates, legal source-output rights (independent acquisition/retention rights separate from search API output rights), approved source classes/hosts, full existing ledger reconciliations and that no old holds exist. Record corresponding evidence and pin all frozen files; don't copy secrets into Git artifacts.
- Bounded first C run: at most **14 researcher model calls, 3 independent evaluator model calls, 4 search requests, 8 source inspections, 20 research decisions, 1 targeted correction loop** (limits are stage maxima, not targets). No managed research jobs, subscriptions, billing change or automatic retry.
- Every potentially billable operation needs durable worst-case reservation and conservative reconciliation **before** the next one. Maintain a **fresh CP-01 ledger**, locked consistently with prior ledgers and their immutable financial floor. If result/charge state is ambiguous, preserve the hold and stop; never replay without verified idempotent recovery.
- **Provider snippets/results are discovery candidates**, not original evidence, and cannot be permanently copied without applicable rights. Only persist the original-source text where explicitly permitted with license/attribution; otherwise retain permitted metadata/claims with precise source/provenance and reinspection constraints. Source titles, URLs and hashes don't prove factual entailment.
- Use authorized, nonsensitive public material only; no real external account connections or credentials in the research question. Distinguish consent/authorization to operate from user knowledge used for advisory personalization.
- No PII production code or prompt assets are to be changed; no extra OpenAI model family without its own explicit capability/tariff admission. Keep draft PR #72 unmerged and preserve earlier artifacts byte-for-byte.

## Actual evidence and reporting

Produce an additive immutable CP-01 execution record with:

- Exact initial fixed-context hash, effective model/skill/evaluator and eligible tool descriptions/versions.
- Real Research Agent actions: searches, inspected source observations, claim/evidence refs, discovered contradictions and gaps, follow-up choices and stop rationale.
- Independent Evaluator result; experimental decision-safety gate output; **external/operator source-to-claim audit** including cases the model missed.
- Coverage of six required dimensions; whether the conclusion appropriately avoids universal guarantees and distinguishes provider implementation from the standard.
- Marginal verified evidence gain from additional tools/providers, if any; factual-source diversity (not response-provider diversity), costs, latency and failures.
- Every actual operation ID, source/rights restrictions, complete cumulative conservative spend including prior $0.0785380 and unresolved holds.
- Clearly distinguish completed C, any A/B comparisons and explicitly NOT RUN stages. Don't claim one study establishes a general winner or research reliability.

**Completion:** Return the actual end-to-end result or a precise admission blocker, link to the draft PR report, and state whether CX-01 contradictory-evidence research should start next. No merge without owner instruction.

## Further architectural background (not instructions to build)

- [Research source inventory and controlled comparison](../../../docs/research/search-provider-atlas/synthesis/10-research-context-inventory-and-controlled-comparison-v0.1.md).
- [Original SF-01 result](../20261012/REPORT.md).
- [Completed evaluation calibration](../20261012-evaluator-calibration/REPORT.md).
- [Experimental decision gate](../20261012-decision-safety/REPORT.md).

