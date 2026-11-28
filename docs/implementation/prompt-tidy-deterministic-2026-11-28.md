# Prompt tidy-up and deterministic checks (28 November 2026)

Branch `feat/prompt-tidy-deterministic`. Goal: fewer tokens and fewer failed runs by moving
mechanical work from model prompts into deterministic code, for every model provider.
Agent responsibilities, publication authority and independent review are unchanged.

## Baseline (measured on recorded Gemini requests)

| Call | Instructions | JSON schema | Run context |
|---|---|---|---|
| Research decision (every step) | 6,156 | 3,261 | 1,100–5,700 |
| Proposal | 5,540 | 2,947 | 5,800 |
| Independent review | 2,668 | 1,321 | 6,800 |
| Intent formation / fidelity | 5,482 / 5,009 | 1,673 / 297 | 300–500 |

Research decisions took 60% of all input tokens. The decision prompt included world-knowledge
and specialisation guidance when those features were off, restated rules the runtime enforces,
and the proposal prompt was 80% a copy of the decision prompt.

## Changes

### Stage 1: shared structured-output cleanup
- `pib.model.structured_normalize`: one provider-neutral cleanup run by all four adapters
  (Gemini, OpenAI-compatible, Anthropic, OpenAI) before schema validation. It replaces the
  copies in `gemini.py` and `openai_compatible.py`. Rules are keyed on output shape.
- Tolerant parse: if strict JSON parsing fails, retry once without trailing commas.
- `RESEARCH_OUTPUT_INVALID` records its specific reason (`research.output_rejected` event:
  Pydantic paths/types or the validator's fixed sentence, never model or source text). The
  Overall analysis failure table shows it.
- Fetcher: a same-host `https://` → `http://` redirect is fetched over `https://` and fully
  re-admitted; cross-host `http://` redirects are still denied.

### Stage 2: deterministic proposal checks
- Quotes matching the cited source only up to typography (quotes, dashes, spacing) and uniquely
  are replaced by the exact source span through the existing reconciliation path (disclosed to
  the reviewer).
- Renamed briefing references are aligned when the text exactly equals one finding's claim;
  omitted findings are added with the exact claim. Altered text and stray claims are still
  rejected.

### Stage 3: compact prompts and guards
- Research decision v0.19 (`agents/research/compact.py`): an ~830-token core plus conditional
  history, world-knowledge and specialisation sections; schema generated from a narrowed subtype
  (only the run's search providers; no world query when off). Outputs are validated with the
  full type. Gated by capability `research-compact-prompts: v0.1` for new admissions; v0.16
  runs and their request bytes are unchanged.
- Proposal v0.19: evidence contract without decision tactics; no world-proposal schema when
  world knowledge is off; run ref, intent link, times and briefing lineage filled by code.
- Guards (no extra model call): a finish with nothing inspected while history names a source
  becomes an inspection of it; an oversized parallel search is trimmed to the allowance.
- Intent Formation v0.14 prompts: same rules, controls and finding codes in shorter role text.
  Supported pair `semantic-v0.15`/`v0.14`; the default stays `semantic-v0.14`/`v0.13` pending
  the Development comparison below.
- Evaluation harness: `--intent-prompt v0.13|v0.14`.

Not done, with reasons: presentation caching (each presentation key is already rendered once),
provider prompt caching (Gemini reported no implicit caching; explicit caching is
provider-specific and the remaining prefix is about 2,300 tokens), brief-fidelity pre-checks
(about 3% of tokens).

## Results

Fixed text per call (measured): decision 9,417 → 2,310 tokens; proposal 8,487 → 4,673.

Live Snapshot research runs:

| | v0.16 (Gemini) | v0.19 (Gemini) | v0.19 (OpenRouter Nemotron) |
|---|---|---|---|
| Published | 2 of 3 | 4 of 4, all ACCEPT | 1 of 1, ACCEPT |
| Cricket question input tokens | 108,301 | 75,977 | 83,544 |

PEP 779, which failed on v0.16, published on v0.19. Each rerun of a topic adds history, so later
runs carry more context; the per-step fixed-text saving is the reliable measure.

### Intent Formation v0.13 vs v0.14 (Development corpus v0.2)

35 Development scenarios, one trial each, Gemini 3.5 Flash Lite as agent and grader, harness
`--intent-prompt`. Gemini rate limits (HTTP 429) stopped some scenarios before dispatch; the
grader counts those as failures, so raw totals compare rate limits, not prompts. Errored
scenarios were rerun once; 6 (v0.13) and 8 (v0.14) still hit rate limits. Paired comparison over
the 22 scenarios that completed without error in both versions:

| | PASS | REVIEW_REQUIRED | FAIL | Hard violations |
|---|---|---|---|---|
| v0.13 | 0 | 19 | 3 | 1 |
| v0.14 | 2 | 16 | 4 | 1 |

v0.14 was better on IF-DEV-007, IF-DEV-010 and IF-DEV-022 and worse on IF-DEV-009 and IF-DEV-021.
Semantic failure classes were similar (fidelity-review miss 3 vs 2; one meaning loss each; v0.14
had one missed blocking ambiguity). The historical 28/35 Development result used a different
model (gpt-6-sol) and is not comparable. Evidence is small and mixed, so the default stays
v0.13; switching is a one-line change in `prompt_assets.py` once accepted. Cost: about $0.98.

## Fixes from manual test runs

- The independent reviewer re-verified quote reconciliations with the older exact-match rule
  only, so a Stage 2 typographic reconciliation was rejected as "invalid quote reconciliation
  context" (PEP 779, snapshot mode). Producer and reviewer now share one rule,
  `source_span_for_quote`.
- The evidence guard could send a live run to a snapshot-replay source
  (`pib-snapshot.invalid`) recorded by an earlier snapshot run in the same conversation,
  ending the run as `TOOL_AMBIGUOUS`. The guard now picks only a source reachable in the
  run's source mode.
- Not changed (existing behaviour, next phase): the tool runtime treats any tool exception
  as ambiguous, and live runs still list snapshot sources among historical leads.

## Verification

- Unit tests: same 33 container-only failures as clean `main`; no new failures.
- Isolated PostgreSQL integration tests for the outcomes endpoint pass.
- Tests pin v0.16 request bytes and v0.13 intent prompts unchanged.
- Fixture tests establish control paths, not real-model quality; the live runs above are a
  small sample.
