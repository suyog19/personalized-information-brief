# Microsoft ecosystem — Verification matrix and activation boundaries

**Version 0.1, 2026-10-11.** Proposed investigation only. No Azure/Graph/Foundry operations are approved.

| Workstream | Exact verification target | Setup/charge risk | First-pass evidence target |
| --- | --- | --- | --- |
| Legacy Bing | Retirement date, decommission and migration paths | Do **not** dispatch retired API | DOC closure with discontinuity finding |
| Bing Grounding / Custom Search | Current Foundry tool schema, sources/citations, restrictions and usage; differentiate web tool vs custom index | Azure project, agent run/model tokens, Bing grounding billing | DOC+SRC then separately bounded real agent execution |
| Azure AI Search index/query | Create tiny index, synthetic docs, lexical/vector/hybrid queries, filters, scoring/profiles, semantic reranking and source metadata | Azure service **provisioning may be hourly**; vector/semantic charges, region | Bounded resource lifetime, query fixtures and cleanup |
| Agentic Retrieval / Foundry IQ | Knowledge source/base, LLM planner, parallel subqueries, activity logs, grounding passages, preview/version | Search service + model/semantic ranker charges, possible Preview | Source/version schema and tiny fixed-evidence retrieval, gated |
| Azure MCP Search | Local source/version-pin, `tools/list`, REST parity and safe query; distinct from Microsoft-operated hosted | Client can expose subscription management; destructive tools must be denied | Offline scoped tool schema, provider call only after role/resource gate |
| Microsoft Graph Search | `/search/query` request/response and externalItem, driveItem, site, message type coverage | Entra tenant, delegated permissions, organizational content privacy | DOC schema; live only with sandbox app/data |
| Copilot Retrieval | `/copilot/retrieval` dataSource/limits/KQL/filter, passage references and ACL | Microsoft 365 Copilot licenses and pay-as-you-go tenant billing | DOC exact parity and sandbox test only with authorization |
| Copilot connectors | ExternalConnection schema, ingest externalItem, ACL/group sync, search access, deprovision | Tenant permissions, quotas, durable indexed content | DOC+offline mocked SDK; sandbox tenant lifecycle if approved |
| Adjacent indexing/agents | Azure Document Intelligence, Content Understanding, Foundry tools, Copilot Studio, Graph retrieval and skills | May incur token/page/resource charges and modify cloud tenant | Include in taxonomy, select representative bounded tests after plan |
| Compliance/billing | Cost Management, region/network, data retention, model training, grounding-result use rights | Sensitive account/billing settings and license grants | Published contracts first; account-specific verification only with consent |

## Execution tiers

**Tier 0 — public/source-only (currently authorized):** Microsoft Learn, official OpenAPI/SDK, GitHub source/release review, offline contract diff, sandbox mock tests.

**Tier 1 — free/no-resource metadata (not automatically authorized):** Any authenticated Azure/M365 calls, even list/read, require identity, account/resource access and confirmed nonbillable behavior.

**Tier 2 — paid or stateful POCs (not authorized):** Index/service provisioning, Foundry grounding/agent runs, Microsoft 365 ingestion, model inference, billing changes, permissions and admin application registrations.

## Technical requirements for proposed POCs

- No user's real emails, documents, PII knowledge or tenant data. Synthetic owned pages and documents only.
- Exact Azure region, SKU, max hours, endpoint rates, maximum model tokens, calls/queries, semantic ranker/agentic retrieval multipliers, webhook/scheduled resource behavior, retry/redirect, cleanup.
- Durable resource IDs, creation ambiguity locks, ownership, and deletion verified; client timeout != server cancellation.
- Cost ledger in USD and provider consumption units, with fixed ceilings, pre-dispatch holds, process locking, no paid retries, ambiguity reserved, seal.
- MCP tool allowlist excludes resource creation or permission mutation unless explicitly included.
- No simulation promoted to execution evidence; no assertion of plan entitlement from Microsoft Learn.
- Contractual analysis of Bing grounded output, Graph security trims, Copilot tenant content, result reuse and storage rights, national-cloud and preview terms.
- One coordinated future execution program can be authorized after pricing/tenant preflight; avoid repeated micro-approvals while keeping distinct cloud-resource and tenant-permission gates.

## Immediate research work

1. Expand scope via official docs index navigation and Azure REST specifications, check current GA/preview API versions.
2. Produce product-specific request/response matrix, access and SKU matrix, and lifecycle/cost risk.
3. Source-pin Azure MCP, SDKs, examples, agent tools and their package behaviors.
4. Ask for Azure account / M365 sandbox / billing preferences only if needed for an executable POC.
5. Open a separate POC PR for deterministic offline controls when specs are sufficiently understood; do not create or deploy cloud resources.
6. Final dossier closure after bounded real evidence or documented access/cost blocker; defer ranking and PII architecture.

**Current budget:** $0 authorized Microsoft spend. No credential or subscription has been assumed.
