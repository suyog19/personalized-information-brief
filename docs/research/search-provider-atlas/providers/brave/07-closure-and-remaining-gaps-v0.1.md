# Brave closure and remaining gaps

Checked 2026-10-10. Public documentation/source closure is complete for the captured
index; execution completeness and production readiness are not claimed. Additional
provider spending: **$0.00**.

## Established platform surface

The [matrix](06-final-capability-matrix-v0.1.md) and
[contract/client dossier](08-operational-contracts-and-client-audit-v0.1.md) cover
Web, LLM Context, News, Image, Video, Place/POI/descriptions, rich search, Suggest,
Spellcheck, Goggles, Answers/research, legacy Summarizer, official self-hostable
MCP, CLI/skills and plans. Current rendered parameter/result projections are
reference tables, **not** a published validating OpenAPI. No provider-operated
hosted MCP or ordinary persistent Monitor/Batch/dataset/crawl product was
established from the captured index. That is a bounded discovery result.

Answers/research is managed grounded synthesis, distinct from raw search. It has
streaming stage/evidence/usage output and multi-query cost amplification; no public
durable job/get/resume/cancel/webhook lifecycle or arbitrary strict output-schema
guarantee was established. Research requires streaming; ordinary explicit citations
and research-mode configuration differ. Summarizer tool presence is historical; the current payment proxy explicitly
calls it deprecated. The separate x402 V2 interface advertises eight search paths
and advisory $0.005 prices, not Answers; only public metadata was read. Rust CLI 1.7.0 and thirteen skill files are official interfaces, not live
execution evidence; no official general Python/JS SDK was established.

## Historical evidence and corrections

[PR #56](https://github.com/suyog19/personalized-information-brief/pull/56)
was documentation/source work; [#57](https://github.com/suyog19/personalized-information-brief/pull/57)
added the [REST/local-MCP POC](../../../../../research-poc/search-provider-atlas/brave/REPORT.md).
Ten REST requests succeeded across Search variants/Goggles, Context GET/POST,
News, Image, Video and Place. Suggest/Spellcheck returned `OPTION_NOT_IN_PLAN`;
that is an account entitlement finding, not platform absence.

Context returned seven chunks (4+3 by source) when four total/two per source were
requested. Current documentation explicitly permits exceeding snippet counts when
token budgets allow: snippet limits are not proven hard bounds. Token adherence
was not measured. Capture the pipeline/API version and both byte/token and chunk
observations in any future permitted test.

Official local MCP 2.1.4 catalog discovery exposed eight tools. Its attempted Web
call was blocked by the local workbench **before network dispatch** because default
fields materialized by Zod were absent from the preapproval body. The offline fix
was tested, not paid-retested. Classify this call **INCONCLUSIVE**, not a Brave API
failure or successful tool execution. Source confirms Web uses native fetch without
automatic retry; Local can fan out across Web/POIs/descriptions and Summarizer can
poll. No claim that every tool is one billable operation is justified.

Estimated historical cost $0.050 and conservative holds $0.112 are not invoices.
The POC saved permitted structural summaries/hashes, not titles/URLs/prose/raw
results, owing to standard storage restrictions. An intact structural manifest is
not a readable source corpus. Originals, ledgers and the blocked request remain.

## Completeness, rights and remaining gaps

All 48 entries in the official index were traversed; current rendered endpoint
tables, current source HEAD and immutable historical MCP release were inspected.
Account subscription/billing screens, negotiated storage rights and Enterprise
ZDR were not inspected. Current source HEAD need not equal the discovered 2.1.4
deployment. See [source register](../../closure-20261010/README.md).

Answers/research/Summarizer/rich-search/POI descriptions, token-bound behavior,
source freshness semantics, retry invoices, deployment-level tool output and
subscription entitlements remain unexecuted or only documented. Independent
workloads cannot establish all of these. Durable result storage, redistribution
and model evaluation restrictions, generated-result coverage, query-data DPA
exclusion and ordinary 90-day logging are production blockers; see the
[rights dossier](../../privacy-rights-and-independent-evidence-v0.1.md).

Documentation closure does not require additional paid execution. Operational
certification would require authorized tests and written rights first. Search
prices can bound a known number of calls, but Local/Summarizer fan-out and Answers
research query/token generation need explicit account/monthly and client limits.
Published monthly-limit descriptions do not establish exact concurrent enforcement.

## Bounded follow-ups — unexecuted, not authorized

1. Obtain written result-storage/evaluation permissions and effective API DPA,
   Enterprise ZDR/retention terms, Search/Answers/Summarizer/Suggest entitlements.
2. After those gates, one REST Context request with a fixed pinned pipeline/version
   and all token/snippet caps; proposed maximum $0.005 at the published Search
   tariff, reserve separately approved $0.01 with no retry. Save only legally
   permitted evidence; verify tokenizer rather than infer from chunk count.
3. Paid MCP retest is not included. If separately authorized later, exactly one
   canonicalized Web call, no Local/Summarizer fan-out, tool whitelist, no retries,
   proposed $0.01 ceiling only after tariff confirmation. Compare approved body
   with dispatch body; a local rejection incurs no inferred provider cost.
4. Answers/research requires a separate finite query/token/account-cap proposal;
   do not quote a single $0.004 search as its full research budget. No hard maximum
   is established here. Goggles reproducibility can be studied offline by retaining
   permitted rule text/hash/version independently of result storage.

No new REST/MCP call, subscription or persistent resource was created.
