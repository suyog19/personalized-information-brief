# Hosted web-search provider candidate decision — 2026-10-14

**Decision: RETAIN AS EXPERIMENTAL CANDIDATES, NOT ACCEPTED EVIDENCE PROVIDERS.**

OpenAI hosted Web Search (Responses API) and Anthropic hosted Web Search (Messages API) remain available for future PIB research-provider selection. Neither is selected as default, approved for publication without verification, or proven superior.

## Evidence and coverage

- Baseline: five public synthetic intents per provider (10 requests), estimated $0.6057.
- Contract-mode: seven of ten planned responses completed, with the same PIB-derived research expectations. Three requests were not dispatched due to the $2 experiment budget gate.
- Combined estimated spend: $1.60005, billing unverified.
- The contract pilot answered the Python 3.13 release-date question correctly on both providers, but quote punctuation and inspection-claim defects were observed.
- Subsequent manual review reported OpenAI truncations, Anthropic reliance on snippet quotations, and attribution/study-interpretation errors. No overall winner can be inferred.
- Local raw responses and reports remain gitignored; this record summarizes user-reported findings, not an independent audit of every native response.

## Cautions / integration gates

1. **Source inspection:** A web-search citation or snippet is a discovery lead, not proof of inspected original content. Require separate retrieval/inspection evidence before promoting a claim.
2. **Verbatim quotations:** Verify exact contiguous excerpts against persisted source material; do not trust model assertions of quote fidelity.
3. **Interpretation:** Check study population, scope, causal strength, contradictory results, dates and attribution; reject unsupported synthesis.
4. **Limits:** Treat truncation, tool/search caps, unavailable fetch capabilities and incomplete investigations as explicit partial/failure states. Do not interpret HTTP 200 as research success.
5. **Cost:** Bound calls/tokens where supported, monitor search charges and uncertain billed input, preserve usage ledgers; never assume a strict dollar ceiling from API parameters alone.
6. **Authority:** Retain the independent PIB evaluator and deterministic publication gates. Hosted-search output is a proposal, not publication authorization.
7. **Fairness:** Before ranking vendors, test comparable source-fetch access and output budgets. This experiment did not enable Anthropic Web Fetch.
8. **Privacy and provenance:** Use authorized inputs, retain source URLs, inspection status, model/tool versions and response IDs according to PIB retention policy; never commit credentials or private raw responses.

## Next decision

No immediate further paid runs. When PIB research orchestration revisits provider routing, consider hosted search as a **research discovery/synthesis capability** alongside direct search providers. Compare direct-tool integration versus delegated hosted research without changing canonical semantics. Revisit selection only with evidence of source-verification compatibility, cost and reliability.

**Status:** Decision record only. No production provider registration or routing change. Experiment PR #75 stays draft/unmerged pending ordinary review.
