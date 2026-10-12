# Economics, privacy, rights and operations

2026-10-12, public documentation only. USD list prices are planning references;
taxes, currency conversion, negotiated tariffs, regional differences and actual
account eligibility are unverified. No account, credits, payment settings or
invoice was inspected. Authorized Google workload spend is **$0**.

## Meter register

| Product / selected tariff | Public list price / meter | Account and exposure caveat |
| --- | --- | --- |
| Developer Gemini 2.5 Flash, standard text | $0.30 input / $2.50 output per million tokens including thinking | Grounding $35/1,000 grounded prompts beyond eligible daily allowance; model charge separate. |
| Developer Gemini 3.8 Flash, standard | $0.75 input / $3.75 output per million through 2026-12-31; $1.50 / $7.50 from 2027-01-01 | Search $14/1,000 internal queries after shared 5,000 monthly quota; one prompt can multiply queries. |
| Developer Gemini 3.5 Flash-Lite | $0.30 input / $2.50 output per million | Tool support/entitlement must be checked for exact model. |
| Developer URL / File Search | URL fetched context and retrieved file text billed as input; File Search indexing embeddings $0.15/million tokens, storage/query embeddings free | Raw Files expiry does not expire indexed documents. Embedding-model choice can change tariff. |
| Developer Maps grounding | Current 3+ models $14/1,000 queries after shared allowance; 2.5 models $25/1,000 grounded prompts | Distinct from Places charges and rights. |
| Cloud Gemini grounding | Captured Vertex pricing separately lists older model/prompt rates, Google Search $35/1,000, enterprise web $45/1,000, own-data grounding $2.50/1,000 requests | Do not substitute Developer prices or quotas. Model generation is additive. Current page redirects to Agent Platform pricing; freeze exact model/region before approval. |
| Agent Search General | Standard $1.50/1,000; Enterprise $4/1,000; advanced generative +$4/1,000 inputs | Website requires Enterprise. Published trial: 10,000 queries/account/month, excluding advanced answers. Eligibility unverified. |
| Agent Search index | $0.006849315/GiB-hour (approximately $5/GiB-month); published 10 GiB free quota | Website accounting 500 KiB/page. 1,000 pages approximately $2.38/month before applicable quota. Basic Google-index search and advanced owned indexing are different workloads. |
| Standalone ranking | $1/1,000 units, each up to 100 records | Round record batches upward, not one unlimited request. |
| Configurable Agent Search | Minimum subscription 1,000 QPM + 50 GB; query unit $0.008219178/hour, storage $0.001369863/hour; semantic/generative/embedding add-ons | Billing begins on enablement. Scaling down waits until next billing cycle. Excluded from POC. |
| Gemini Enterprise app | Standard/Plus marketed starting $30/seat/month | Subscription/trial/seats/pooled indexing and connector entitlements are not API free quota. No tenant or license activation. |
| Agent Runtime / Memory Bank | Current platform pricing describes agent compute and storage; Memory Bank storage $0.30/GiB-month; reads $0.085/3M operations, writes $0.085/1M; generation/embedding tokens extra | Memory Bank tariff effective 2026-09-01; gateway billing effective 2026-07-13. Historical preview-free assumptions are unsafe. Runtime compute/memory/session/tool/log meters require resource-specific quote. |
| RAG Engine | Embeddings/ranking/parsing/model inference plus vector-backend compute/storage | Managed database bills a Spanner instance; a tiny document does not establish tiny total cost. Region/edition/node capacity, egress and deletion need a separate quote. |
| Places API New | Field-mask selected SKU; global Text Search Pro base $32/1,000, higher-detail masks cost more | India pricing and subscriptions are separate eligibility regimes. Published monthly SKU allowances are not the former universal $200 credit. |
| BigQuery | On-demand analysis $6.25/TiB after applicable 1 TiB/month allowance; separate regional storage/index/model meters | Minimum scan billing, remote embedding calls and slot reservations matter. Set maximumBytesBilled; avoid capacity commitments. |
| Document AI | Enterprise OCR $1.50/1,000 pages after eligible first 1,000; Layout Parser $10/1,000; Form Parser/custom extractor $30/1,000 at first tier | OCR add-ons, hosting/version, GCS, re-chunking and model costs can add charges. Count actual pages before dispatch. |
| Workspace / legacy / developer docs | Workspace subscription and tenant quotas; historical Custom Search $5/1,000 beyond 100/day; Developer Knowledge has a distinct public quota page | No new Custom Search enrollment; no confirmed user eligibility. Documentation MCP/knowledge is not a hosted general web search entitlement. |

Sources: [Developer prices](https://ai.google.dev/gemini-api/docs/pricing),
[Cloud model prices](https://cloud.google.com/vertex-ai/generative-ai/pricing),
[Agent Search](https://cloud.google.com/generative-ai-app-builder/pricing),
[Agent Platform](https://cloud.google.com/vertex-ai/pricing),
[Spanner](https://cloud.google.com/spanner/pricing),
[Enterprise app](https://cloud.google.com/gemini-enterprise),
[Maps](https://developers.google.com/maps/billing-and-pricing/pricing),
[BigQuery](https://cloud.google.com/bigquery/pricing),
[Document AI](https://cloud.google.com/document-ai/pricing).
Each is registered with access time, redirect and received-byte digest.

## Credits and pre-dispatch admission

The [Developer billing guide](https://ai.google.dev/gemini-api/docs/billing)
states that Gemini API usage is excluded from the $300 Google Cloud Free Trial
starting March 2026. Eligible credits and prepaid balances follow separate rules;
neither the marketing credit nor Free AI Studio proves account eligibility.
Paid-project status also affects AI Studio data treatment. Do not change billing
to establish eligibility in this assignment.

Reserve gross list-price USD independently of credit consumption. Record original
currency, credit eligibility, expiry, token counts, internal tool queries, pages,
API requests, indexed bytes and time. Never offset an uncertain charge with an
assumed unused quota. Cost alerts and client timeout are not hard billing caps.
Unbounded provider loops and durable-resource leakage prevent admission despite a
small expected cost. Failed, ambiguous or partially completed attempts retain
their holds; refunds require separately established billing evidence.

## Developer data governance and output rights

[Gemini terms](https://ai.google.dev/gemini-api/terms) distinguish unpaid data use
for product improvement/human review from paid services' no-improvement promise
and processor terms. Regional exceptions and paid-project status matter.
Paid use is not blanket zero retention. Search grounding retains prompts/context/
output for 30 days for supporting-system debugging/testing. Grounded-result use
is restricted to the requesting end user's display with associated suggestions;
automated collection, analysis, syndication and database building are restricted.
Storage exceptions are purpose-limited, including certain displayed chat/display
optimization records up to two years. Public research publication is not expressly
established by these exceptions. Maps results have separate display/storage rights.
Obtain permission or preserve only permitted structural observations; even hashes
are not a universal legal workaround.

[Abuse monitoring](https://ai.google.dev/gemini-api/docs/usage-policies) documents
55-day safety retention. [ZDR](https://ai.google.dev/gemini-api/docs/zdr) requires
feature-specific conditions/exclusions. File Search is intentionally persistent;
explicit cache, logs, datasets and Interactions introduce separate state.
[Interactions](https://ai.google.dev/gemini-api/docs/interactions-overview) defaults
to storage, documents 55-day paid/one-day free retention and offers deletion;
background execution cannot use store=false. Shortened log windows do not prove
all service/security copies disappear immediately.

## Cloud and Workspace are separate contracts

[Cloud governance](https://docs.cloud.google.com/vertex-ai/generative-ai/docs/data-governance)
states training restrictions and retention exceptions; region support, abuse
monitoring, caching and grounding have distinct conditions. The operative
[Cloud service terms](https://cloud.google.com/terms/service-terms) must be checked
for the selected Search/enterprise-web/Maps product rather than importing Developer
terms. Customer-owned document processing and enterprise connector retrieval
require customer authority, IAM, source-system permissions and third-party rights.
Cloud DPA/security commitments do not create copyright rights in retrieved pages.

The captured Cloud service terms also restrict ordinary Search-grounding collection,
analysis and reuse, with purpose-limited storage exceptions and end-user display
requirements. Their suggestion-display exception refers to pricing conditions;
it is not blanket permission to suppress attribution. Enterprise web grounding
must be assessed under its own subsection. Neither variant grants general rights
to republish third-party content or build an Atlas corpus from grounded links.

Workspace scopes, domain-wide delegation, source ACLs and licensed tenant controls
are independent of billing IAM. Synthetic principals in offline fixtures do not
prove the provider honors revocation, federation or cross-tenant isolation. Need
allow/deny/revoke tests in a separately authorized sandbox with no personal data.

## Deletion, evidence and publication

Use exact project/location/resource names, ownership attestations, finite leases,
independent cleanup credentials/process and reserved cleanup calls. Verify long-
running deletion completion, exact-resource absence and inventory/pagination where
available. Remove store documents, stores, engines, sessions, imports/GCS outputs,
backing databases, temporary roles and indexes according to each lifecycle.
API 404 proves logical absence at observation time; not physical erasure, billing
settlement or legal retention expiry. A failed GET/403 never proves deletion.

For future permitted evidence, preserve sanitized request, structural response,
human-readable observations, timestamps/IDs/version/status/usage, redaction log and
hash linkage per Protocol v0.2. Display mandatory attribution where required;
publish source text/links/grounded answer only when the selected terms allow it.
No live response/public corpus exists in this assignment. Offline fixtures own all
text and are explicitly labeled OFFLINE_SIMULATION.
