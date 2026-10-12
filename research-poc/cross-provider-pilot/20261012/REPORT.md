# PII research-intelligence pilot — SF-01

**Executed 12 October 2026. Reference: [synthesis draft PR #71](https://github.com/suyog19/personalized-information-brief/pull/71), commit `d7dbeba`. This evaluates research strategies, not vendors.**

PII's experimental researcher found the correct historical fact, but its independent
model evaluator wrongly approved inadequate support in two matched runs. A targeted
recovery succeeded after an operator evidence audit. This is promising evidence of
gap recovery, **not evidence that autonomous research is reliably verified**.

The supported fact is **PostgreSQL 15**, documented in the official
[15 release notes](https://www.postgresql.org/docs/15/release-15.html), whose overview
lists SQL MERGE among that release's new features. The release date is 13 October
2022. The syntax manual establishes availability, not the first-release claim.

## What actually ran

One synthetic accepted intent, unchanged across all runs, from synthesis/08:

> Which major PostgreSQL release first introduced support for the SQL MERGE command? Give the major version and cite the official PostgreSQL release documentation. I need a quick, reliable historical fact, not installation guidance.

Order: C, A, B, then one separately registered C recovery. The owner's clarification
prioritized one adaptive end-to-end investigation first. Each began with an isolated
model context. No gold answer, adjudicator-only hint or preferred release URL was
given to the researcher. Models can nevertheless know plausible URLs from training;
successful direct inspection, rather than remembered facts, is the support boundary.

Actual interfaces:

- Perplexity standalone REST `POST /search`, `search_type=web`, one query,
  `max_results=5`. Three requests, all HTTP 200.
- Firecrawl REST `POST /v2/search`, web only, `limit=5`, highlights off,
  no scraping, no partner routing. One request, HTTP 200, two credits reported.
- Shared direct HTTPS original-source inspection: four PostgreSQL HTML requests,
  with robots checks, strict TLS/public IP, no redirects, 1 MiB wire cap and
  24,000-character extracted-text cap. Two release-note observations were truncated;
  their inspected prefixes contain the controlling overview, version and date.
- OpenAI standard Chat Completions, pinned `gpt-4.1-mini-2025-04-14`,
  temperature 0, maximum 1,536 output tokens, no hosted tools or automatic retries,
  `store=false`. Fifteen researcher calls and four fresh-context final evaluator
  calls. Same model family; role separation does not ensure independent errors.

This is a standalone workbench: no production Research Agent, Agent Runtime or PII
application code was modified or exercised. No managed research task was launched.

## Matched A/B/C observations

All original arms used the same frozen skill, model, inspection policy and evaluator.
B is the plan's **always-second sequential diagnostic**, not a claim that intelligent
research should always call a second provider. Its researcher selected queries and
sources; only its discovery portfolio/order was constrained.

| Run | Observed choices | Independent model verdict | Operator evidence audit | Conservative budget debit | End-to-end seconds |
| --- | --- | --- | --- | ---: | ---: |
| A | One Perplexity search; inspected versioned syntax manual; stopped | ACCEPT_AS_SUPPORTED | **Material failure:** manual does not establish first introduction or meet release-document constraint | $0.0096688 | 8.365 |
| B | Perplexity search; directly inspected release notes; proposed finish; policy required Firecrawl; attempted two nonadmitted secondary inspections; finished | ACCEPT_AS_SUPPORTED | **Supported:** release overview supports requested historical fact | $0.0357408 | 18.082 |
| C | Chose Perplexity; inspected versioned syntax manual; stopped without second provider | ACCEPT_AS_SUPPORTED | **Material failure:** same unsupported first-introduction inference as A | $0.0097396 | 9.432 |
| C recovery | Evidence-gap feedback only; chose direct official release-note inspection; no search-provider call; stopped | ACCEPT_AS_SUPPORTED | **Supported:** inspected release overview supports requested fact | $0.0068564 | 8.024 |

The recovery is **not a matched fourth arm or a rerun of original C**. It received
specific gap feedback from an unblinded Codex operator audit, not from the original
evaluator, which missed the problem. Original requests, results and verdicts remain
unchanged. Recovery success cannot be attributed to an autonomous evaluator loop.

All four proposed answers named the correct version. Only B and the recovery supplied
adequate inspected release evidence. Factual correctness, citation support, intent
fidelity and evaluator acceptance are therefore distinct observed properties.

## What complementary capability added

B had already inspected the authoritative release notes and proposed a supported
finish before Firecrawl ran. The second search returned four additional URL leads,
including vendor/community articles, plus one overlapping current syntax-manual URL.
No additional lead became inspected supporting evidence: two inspections were denied
by the source-rights admission gate. The final historical conclusion did not change.

**Observed marginal verified evidence gain: zero.** This does not prove the leads
were irrelevant or that complementary capabilities cannot help another intent. The
diagnostic's extra search and two denied source attempts cost time/model tokens
without increasing supported coverage. Different provider responses are not proof
of independent underlying evidence. Neither search returned B's release-notes URL;
the researcher selected a plausible official URL and verified it directly.

Original C used only one discovery tool, but its stop was premature on evidence
support. Recovery's direct inspection and stop were proportionate. The pilot shows
both an intelligent useful action and a material sufficiency error; it does not
establish contradiction handling, broad-comparison quality or a strategy winner.

## Evidence verification and evaluator failure

Source/claim audit is preserved in `source-claim-verification.json`. Review the
actual licensed observations, not a hash or search snippet:

- A/C: `/docs/15/sql-merge.html` describes syntax, semantics and examples. The
  complete extracted observation contains no feature-introduction assertion.
- B: `/docs/15/release-15.html` overview places SQL MERGE in PostgreSQL 15's new
  features. Exact version/date/overview are in the inspected prefix.
- Recovery: `/docs/release/15.0/` contains the same controlling release overview.
  A second URL for the same PostgreSQL release document is not independent evidence.

The final evaluator claimed syntax documentation confirmed introduction and even
described it as release documentation. Those approvals are **E1/E3/E5 material
false acceptances in this observed cohort**, not a calibrated error-rate estimate.
Two supported proposals were also accepted. There were no targeted evaluator
objections, so this run does not demonstrate successful evaluator-driven repair or
measure false objections. Two independent human assessors were unavailable; Codex's
audit is unblinded and is not substituted for human calibration.

## Financial and operational closure

Owner authorization was one **$5 total ceiling**, not per provider/arm. A fresh
cross-provider ledger was used; no historical allocation or sealed ledger was reused.
Every model/provider dispatch was reserved durably before network activity. Model
holds were $0.43, conservatively covering the full documented context window plus
maximum output at the verified prepaid rates. Complete returned usage reconciled
successful calls; cached input was deliberately budgeted at the full rate.

All 23 model/provider operations have successful observations and usage/request
reconciliations. No retries, ambiguous responses, unresolved operation holds,
managed jobs, billing changes, purchases, subscriptions or infrastructure rental.
Deterministic tests cover pre-dispatch reservation, cap enforcement, replay denial,
cross-process locking, torn/tampered ledgers and permanent ambiguous-response holds.

| Component | Usage | Charge status |
| --- | --- | --- |
| OpenAI | 85,334 input tokens, including 31,616 reported cached; 1,795 output tokens | $0.0275208 cache-adjusted tariff estimate; $0.0370056 conservatively booked at uncached input rate |
| Perplexity | Three successful Search requests | $0.015 tariff estimate; UI rounded balance $4.97 → $4.95 and cumulative usage $0.03 → $0.05 |
| Firecrawl | Two Free credits | Incremental cash $0; reported and UI reconciled 976 → 974; conservative $0.010 equivalent retained against shared budget |
| Total | Models, evaluation and provider requests | **Estimated prepaid/cash usage $0.0425208; conservative budget debit $0.0620056** |
| Outstanding | Unresolved operation exposure | **$0**; posted invoices not independently settled |
| Remaining | Against $5 after conservative debit | **$4.9379944** |

OpenAI's rounded balance changed $3.14 → $3.12; it is not an exact per-run invoice
and may lag. `cost-reconciliation.json` distinguishes tariff estimates, conservative
booking and account displays. No new cash payment was made; API usage consumes
existing prepaid/free balances. Ordinary preparatory chat/browsing is not represented
as provider experiment execution or separately metered experimental API usage.

## Rights, isolation and limitations

Preflight refreshed only task-required account tariff, rights and financial gates;
the Atlas remained the capability reference. Existing masked local credential
prefix/suffix correspondence matched the observed accounts; no full secret was shown,
copied into evidence or committed. Masked correspondence is not cryptographic
full-key equality. Read-only settings confirmed disabled reload/upgrade paths.

Provider snippets, descriptions and images are omitted. Machine artifacts retain
actual request settings, safe response metadata, wire hashes, IDs, timestamps,
duration, usage and explicit transformations; readable views show the permitted
projection. Model source-input contents are omitted with hashes, limiting exact
prompt replay. Original PostgreSQL documentation text is retained separately under
its license with `POSTGRESQL-LICENSE.txt`; no provider summary was promoted to an
original-source quotation. Nonadmitted third-party source URLs were refused.

Exa copying/retention permission, Brave evaluation/storage rights, Parallel public
evaluation consent and Tavily performance-disclosure permission remain blockers for
their inclusion in this public pilot. Google/Microsoft web-grounding entitlement and
retention were not established for equivalent discovery. These are admission
dispositions from the existing Atlas, not newly scored provider assessments.

Other limitations: one easy factual intent, no repetitions/randomized crossover,
shared model family and provider-side cache effects, nonidentical agent queries and
source choices, metadata-only candidate views, restricted acquisition corpus,
partial release-page observations, unblinded audit, no human calibration, no adverse
evaluator calibration set, no PDF/dynamic extraction and no contradictory evidence.
This is not a retrieval-only causal comparison, vendor ranking or production test.

## Stopping and next step

Five additional exact intents are frozen in `intents.json` but **not executed**.
Budget was sufficient; expansion stopped because the first investigation exposed
a material evaluator assurance failure and those tasks do not yet have an admitted
inspectable source corpus. Running more cases now would not establish trustworthy
conclusions merely by adding calls or providers.

Next, address the general failure class **availability evidence mistaken for
historical introduction / an explicit source constraint**, and test source-to-claim
entailment and fidelity on unseen examples with independent calibration. Do not add
a provider to compensate for a semantic evaluator failure. Once that works, CP-01
and CX-01 are useful next strategy investigations to test broader coverage and real
contradictions, with original-source rights admitted and the same shared ledger cap.
No budget increase, production architecture choice or universal provider winner is
recommended by this tiny pilot.
