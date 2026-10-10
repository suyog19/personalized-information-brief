# Privacy, rights and independent evidence — closure supplement

Checked 2026-10-10. DOC below describes published terms, not an account-specific
legal opinion. No order form, negotiated MSA, DPA execution, BAA or written storage
exception was inspected. Contract precedence and source-content rights require
human legal review before production use. The public source register preserves
access times and wire hashes; it does not confer a content license.

## Exa

The [privacy policy](https://exa.ai/privacy-policy) explicitly describes query data
use to train/fine-tune and improve models/services. It discourages personal
information in queries except designated contact-data fields. Account information
and query data are different categories. Ordinary API availability is not evidence
of permission to submit arbitrary personal/sensitive data.

The [API terms](https://exa.ai/terms-of-service), notably §§1.2(c), 4.1 and 4.2(a),
provide broad continuing input/output improvement rights, condition use on
documentation and third-party rights, and restrict copying/downloading/
redistribution except as permitted in writing. Product addenda can prevail.
Therefore downloadable output is not proof of an unrestricted archival or
redistribution license. Obtain the operative agreement and clarify permitted
retention of search text, highlights, generated reports, contacts and partner data.

[ZDR](https://exa.ai/docs/admin/security/zero-data-retention) is an Enterprise
team-enabled option for Search, Contents, Agent and Answer; Websets is excluded.
Its availability does not establish the semantics of persistent Agent continuation,
events, Monitors or source-only Agent Monitors under a particular contract.
[HIPAA mode](https://exa.ai/docs/admin/security/hipaa) requires Enterprise enablement
and a BAA: cached instant/fast search with text/highlights, not unrestricted live
crawling or summaries. Geographic WAF blocks are not a data-residency commitment.

Run/Webset deletion endpoints establish interfaces, not a universal retention
period, backup erasure SLA or region choice. Connect introduces partner-specific
licensing, access and personal/contact-data duties; Exa's platform terms do not
replace those licenses. Websets paid plans and ownership/access rules need written
confirmation. Source-only Agent Monitor cells/backtests have no established public
retention or deletion guarantee beyond the inspected interfaces.

## Brave

[Standard API terms](https://api-dashboard.search.brave.com/terms-of-service),
§3(b), limit Search Results storage to transient processing, restrict redistribution,
derivative uses and AI model creation/evaluation/training/benchmarking/improvement
without an applicable agreement. The definition includes generated results.
Provider-mark requirements and third-party rights remain separate; termination
requires erasure. Consequently the prior POC retained structure/hashes, not a raw
candidate corpus. There is no established account-specific exception here.

Documentation recommending caching is operational advice, not a contractual
override. The restriction matters for Search, LLM Context, specialty results and
Answers/research outputs, including titles/URLs/snippets and generated synthesis.
Written permission is needed before durable archival, cross-request reuse,
redistribution or prohibited evaluation. This assignment inspects public documents
and old structural evidence; it does not run a comparative benchmark.

The [API privacy policy](https://api-dashboard.search.brave.com/privacy-policy)
states query logging up to 90 days for billing/troubleshooting, with legal exceptions,
and describes queries without individual identifiers. That does not mean a query
cannot itself contain personal data. The published DPA linked from the terms
excludes Search Query Data from its covered processing; obtain applicable terms
before submitting personal data. General Brave browser privacy is not this API's
contract. Enterprise full-funnel ZDR is a distinct offering, not developer default.
No selectable API storage region or public per-query deletion interface was
established. Client-side disposal does not delete provider logs.

## Parallel

[Customer terms](https://parallel.ai/customer-terms), especially §§2(b), 2(c), 4(b), condition
output use on one End Customer and primarily that customer's benefit; restrict
cross-customer caching, database/resale/competing uses, model training and reuse
that diverts later requests. Publishing evaluation results requires consent.
Customer IP provisions coexist with broad continuing provider improvement/training
rights and third-party restrictions. Ownership language is not an unrestricted
license. This is a private technical research record, not permission to publish
provider evaluations externally.

The [privacy policy](https://parallel.ai/privacy-policy) distinguishes Parallel's
own processing from API customer processing governed by the applicable DPA.
[ZDR](https://docs.parallel.ai/getting-started/glossary) requires applicable
configuration/terms; §4(d) requires a separately executed DPA before personal-data
processing. Stateful/background/continuation features must be reviewed
individually. No blanket no-training, region or erasure SLA is established here.
Source licenses remain relevant for automatic Index Partners, explicitly selected
databases, Carbon Arc and BYOL MCP sources.

The [Marketplace guide](https://docs.parallel.ai/integrations/google-cloud-marketplace)
distinguishes ordinary Gemini grounding, a separate grounding ZDR subscription,
and the broader Parallel API offering with Enterprise-agreement ZDR. The
[Gemini guide](https://docs.parallel.ai/integrations/google-gemini-enterprise)
requires that ZDR subscription plus `enable_zero_data_retention: true`; its SDK
wrapper does not expose that setting, so REST is required. This is integration-
specific, not a universal API boolean. [Responses statefulness](https://docs.parallel.ai/responses-api/features/statefulness)
is disabled for ZDR organizations; Task interactions are unavailable under ZDR.

[Memory](https://docs.parallel.ai/resources/memory) can retain completed Task,
FindAll and Monitor inputs/outputs. Personal Memory is documented enabled by
default; retrieval is explicit, not automatically injected into ordinary API calls.
Opt-out stops new captures without removing previous records. Clear, evict and
admin permanent deletion are distinct. Application scope keys require deliberate
tenant isolation. Memory/reuse guidance and anti-caching terms must be reconciled
in the operative agreement. Retention, pricing and ZDR compatibility are not
established for every resource. FindAll schema export is not a complete backup of
webhook metadata/MCP credentials; clients must protect original configuration.

## Rights decision table

| Intended operation | Exa | Brave | Parallel |
| --- | --- | --- | --- |
| Submit personal/sensitive queries | Designated fields, ordinary privacy and Enterprise agreements must be reviewed | Query-data DPA exclusion and 90-day logging need specific review | Applicable API DPA, tenant boundaries and data-source licenses needed |
| Persist results/snippets/full text | Written permission and third-party/partner rights unresolved | Standard transient-only restriction; no exception inspected | End-Customer/reuse limits and source rights; no generic archive permission |
| Persist generated research/table | Agent/Websets/ZDR/product terms differ | Generated Search Results included in restrictions | Task/Memory ownership does not erase reuse limitations |
| Redistribute or train/evaluate models | No implied permission from API delivery | Express restrictions absent applicable agreement | Express restrictions, including evaluation publication consent |
| Regional processing/deletion guarantees | Not established by WAF or DELETE alone | No region/per-query deletion established | No universal region/backup-erasure guarantee established |

## Independent evidence: collection, not a new ranking

**INDEPENDENT:** [Artificial Analysis, Search API methodology](https://artificialanalysis.ai/articles/search-api)
is dated 2026-08-18 and uses GPT-5.6 Luna medium/Stirrup, native provider payloads,
snippets, ten results and 25 turns. DeepSearchQA has 900 tasks, BrowseComp a hard
200-task subset, and AA-Omniscience a private 600-task subset. It is an
end-to-end answer experiment: payload differences, the chosen model/tools and
private ground truth limit conclusions about raw retrieval. Published cost estimates
combine list prices/model usage, not our invoices. The launch methodology and
dated leaderboard should not be treated as a timeless provider ordering. No new
run or comparison is performed here; public methodology lacks a complete
reproducible private dataset and universal uncertainty estimates.

**INDEPENDENT:** [Similar Accuracy, Unequal Evidence, version 2](https://arxiv.org/abs/2607.10198v2)
is revised 2026-09-13 and reports 100 of 254 SealQA-Hard questions using frozen
GPT-5.4/shared fetch and Kimi-K2.6 evidence oracle; Brave is tested, Exa/Parallel are not.
Accuracy and evidence/action behavior differ. The
[full paper](https://arxiv.org/html/2607.10198v2) identifies independent researchers,
stratified sampling, sequential 2026-05-17 collection, unequal snippet surfaces,
question-bootstrap intervals and single-annotator oracle/answer audits. Noninterleaved
collection and unequal text budgets limit causal attribution. Released code,
configuration and derived results exclude complete content-bearing traces for
rights reasons; full replay needs fresh credentials/permissions and changes with
the web. Funding independence, peer review and external replication are not proven.
Small observed accuracy differences do not establish equivalence or general quality.

**INDEPENDENT:** [Agent First Tools official-documentation experiment](https://agentfirsttools.com/benchmarks/official-docs-search-api-may-2026/)
is dated 2026-05-12 and tests Brave/SerpAPI/Tavily on 30 official-docs tasks.
Expected-source/top-k success and MRR
measure that niche rather than synthesized answer fidelity, broad recall or
production economics. Its consultancy context is a potential commercial interest;
no independently replicated provider-wide result is established. URL/domain-pattern
qrels were reviewed for moved official domains; one call/provider/task is not a
stability study. [Task set/qrels](https://agentfirsttools.com/benchmarks/official-docs-search-api-may-2026/task-set.json)
and downloadable tables support narrow reproduction; the
[commercial disclosure](https://agentfirsttools.com/disclosure/) must accompany reuse.

These sources supply workload-specific external evidence. None certifies every
family in the matrices, legal permission, cited-claim truth, reliability, retention
or paid-agent cost caps. No reliable independent validation was established here
for Exa beta Agent Monitors, Parallel Memory/FindAll lifecycle or Brave research
mode across general workloads. Provider benchmarks remain DOC/marketing evidence,
not INDEPENDENT. No numerical ranking or winner is inferred.
