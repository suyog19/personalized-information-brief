# Search query refusal v0.1 (opt-in, Academic Demo only)

**Status:** off by default. This is the fifth fix in the retrieval batch, after the [retry allowance](inspection-retry-allowance.md), [access-challenge recognition](access-challenge-recognition.md), [inspection find](inspection-find.md) and [host denials](inspection-host-denials.md).

## Problem

Before a search query is sent to the discovery provider, PIB checks it. A query is refused if it resembles a secret or payment data, or if it contains the user's or tenant's identifier. That guard is right to fail closed. Until now, though, a refusal failed the **whole run**.

In the 29 November P4 rerun (intermittent fasting compared with calorie restriction):

- After two blocked reads, the agent searched again for open-access sources, which is what host denials are meant to encourage.
- Its query included "2023 2024 2025 2026".
- Those four years form a 16-digit number in groups of four that also passes the Luhn card checksum. The payment-card check refused the query, as designed.
- The run ended `FAILED` with `RESEARCH_PRIVATE_IDENTIFIER_QUERY` and produced no brief. Nothing was sent.

## Behaviour

With `research-query-refusal` v0.1 pinned on a run:

- **The guard is unchanged.** A query is refused for exactly the same reasons as before, and a refused query is never sent to any provider.
- **The search is declined, not the run.** No tool call is made. The agent's history gains a declined search with a fixed summary: the query resembled personal, credential or payment data, was not sent, and should be rephrased as a public-topic query.
- **Bounded.** If a refusal follows straight after another refusal, or at most one ordinary action remains, the investigation finishes with its retained evidence instead of failing. Review and publication then run as usual.
- **No echo.** The refused text is never written to history, events, action keys or telemetry. The event `research.search.declined` records only the version, the code `RESEARCH_PRIVATE_IDENTIFIER_QUERY` and whether the investigation finishes.

## Why this keeps the security posture

AGENTS.md ranks privacy constraints first, so this version deliberately does not loosen the guard. Option (b), teaching the card check to ignore runs of years, was considered. It was not adopted, because it would make the check itself less strict. Under this version the same data is refused and the same data stays local; only the consequence of a refusal changes, from a failed run to a declined action.

## Not changed

- The privacy checks: `contains_research_secret_or_payment_data` and the principal-identifier match.
- The research agent's schemas, prompts and guidance.
- Tool limits, budgets, review and publication.
- Behaviour without the version: a refused query still fails the run.

## Enabling it

```
PIB_RESEARCH_QUERY_REFUSAL=1 python3.11 dev.py up --demo
```

- This is independent of the other batch flags.
- The runtime refuses the flag outside the localhost Academic Demo.
- No installation amendment is needed.

## Verification

`tests/unit/test_research_query_refusal.py` uses the exact P4 query:

- **The guard.** It still refuses the query.
- **Without the version.** The run still fails with `RESEARCH_PRIVATE_IDENTIFIER_QUERY`, and nothing is dispatched.
- **With the version.**
  - The search is declined with no tool request, and the decline event has the exact data above.
  - The refused text appears nowhere in retained state or events.
  - The agent sees the declined search in its next decision, and its rephrased search dispatches.
- **Two refusals in a row.** The investigation finishes and reaches synthesis instead of failing.
- **Admission and flag.** The pin is admitted only in the run snapshot with the exact version, and the bootstrap flag is limited to the demo.
