# Microsoft ecosystem capability atlas

**Review date: 2026-10-11. Status: public DOC/SRC investigation, authorized sandbox management execution, and isolated engineering.** Free creation was accepted, then cleaned up after an adapter validation error; an explicitly approved additional Free-only creation failed with ServiceNameUnavailable and was reconciled absent. No indexing, Search or retrieval call ran. See the current execution report; earlier readiness/proposal documents are historical. Account signup was completed by the user; private account/billing metadata is excluded from Git. No vendor ranking or PII architecture decision is implied.

Read the [charter](01-ecosystem-taxonomy-and-research-charter-v0.1.md), then:

1. [Capability tree and version boundaries](03-capability-tree-v0.1.md)
2. [Operation and interface contracts](04-operation-and-interface-contracts-v0.1.md)
3. [Access, pricing, regions, and data rights](05-access-pricing-and-rights-v0.1.md)
4. [Agentic and grounding lifecycle study](06-lifecycle-and-source-audit-v0.1.md)
5. [Proposed verification matrix and blockers](07-live-verification-and-blockers-v0.1.md)
6. [Evidence register and integrity](evidence-20261011/README.md)
7. [Execution readiness and zero-cost proposal](08-execution-readiness-and-zero-cost-proposal-v0.1.md)
8. [Free Search final admission and private binding](09-free-search-final-admission-v0.1.md)
9. [Separately authorized trial-funded Search proposal](10-trial-funded-search-proposal-v0.1.md)
10. [Actual Search execution outcomes and cleanup](11-search-execution-results-v0.1.md)
11. [Fresh Free-only lifecycle awaiting authorization](12-fresh-free-lifecycle-authorization-v0.1.md)

The initial [activation matrix](02-verification-scope-and-cost-gates-v0.1.md) remains historical context; the detailed matrix above supersedes its provisional operation/version assumptions. The source bundle contains complete stable and preview Azure Search OpenAPI contracts, a machine operation index, selected official SDK models, and official MCP source. Documentation references preserve retrieval fingerprints and section headings without republishing full articles.

Evidence levels: **DOC** published official documentation; **SRC** inspected version-pinned public source; **DISCOVERED** actual service/catalog discovery; **EXECUTED** actual authorized provider invocation; **INCONCLUSIVE** conflicting or insufficient evidence; **UNVERIFIED** behavior or entitlement not established. Static source is never DISCOVERED; deterministic fixtures are never EXECUTED. Anonymous retail catalogs and scoped Portal metadata are DISCOVERED; management creation/cleanup now has EXECUTED evidence; no Search/retrieval data-plane capability has EXECUTED evidence here.

This is a breadth-complete inventory of the public surfaces identified in this review, with operation-depth evidence concentrated on Search, Foundry grounding, Graph, and Copilot Retrieval. It is **not execution closure** or proof that every newly released preview has a fully audited implementation. The explicit gaps in the verification matrix remain open.
