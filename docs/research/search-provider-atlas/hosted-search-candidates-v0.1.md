# Hosted model-integrated web search candidates — 2026-10-14

**Status: EXPERIMENTAL CANDIDATES ONLY.** This is an additive entry to the existing provider atlas, not a revision of any previous provider closure or production routing decision.

| Candidate | Interface | Research role | Decision |
| --- | --- | --- | --- |
| OpenAI Web Search | Responses API `web_search` | Hosted discovery and synthesis | Retain; no production approval |
| Anthropic Web Search | Messages API `web_search` | Hosted discovery and synthesis | Retain; no production approval |

Both are **model-integrated research tools**, not interchangeable with ranked-result APIs such as Exa or Tavily. The comparison used five synthetic research intents, first as plain questions and then with PIB-derived research-output expectations. Ten baseline requests and seven contract-mode requests were completed; three contract requests were withheld at the budget gate. Total estimated cost $1.60005, not invoice-verified. Results were manually reviewed; no quality winner established.

**Known cautions:** OpenAI suffered output truncation and some citation/interpretation defects. Anthropic returned fuller reports but overclaimed source inspection and relied on snippets; Anthropic Web Fetch was not enabled. Both exhibited quotation/provenance or interpretation problems. Source discovery is not original-source inspection. HTTP success is not evidence success.

**Required gates:** independently retrieve and inspect underlying sources; verify verbatim supporting passages, source attribution, study scope and contradictions; retain uncertainty, provenance, inspection status and tool-limit failures; maintain cost/search/output controls and separate evaluator/publication authority. Do not rank or deploy without fair capability and rights comparisons.

Experiment code and decision: [PR #75](https://github.com/suyog19/personalized-information-brief/pull/75), [decision record](../../../experiments/hosted-web-search/PROVIDER_DECISION.md). Raw responses/reports remain local and gitignored, so this entry is a provisional summary of reported manual review rather than an independent audit of all native responses.

No new paid calls or PIB production modifications. Existing Atlas provider dossiers remain authoritative for their respective providers.
