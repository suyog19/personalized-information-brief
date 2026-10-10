# Brave Capability Atlas — Authorization and POC execution boundary

**Decision date:** 2026-10-10. **Status:** Authorized by project owner; this record does not itself execute provider calls.

## Approved spending
- New **Brave-only** aggregate experiment authorization: **USD $0.30**.
- First execution tranche maximum: **USD $0.15** of conservative cumulative reserved exposure, including ambiguous calls and modeled billable extras.
- Remaining $0.15 is held for future explicitly scoped work, not automatically available to this tranche.
- No borrowing, pooling or transfer with previously approved Exa, Parallel or PII agent-testing budgets.
- Actual provider billing remains unknown until separately reconciled. Free credits do not increase authorized spending.
- If specific operations cannot be conservatively bounded, omit them and report the gap. Do not authorize uncontrolled Answer multi-search/streaming, third-party billing, paid subscriptions or stablecoin agent-payments.

## Execution constraints
- Isolated POC at `research-poc/search-provider-atlas/brave/` on a separate branch/PR. No changes to `src/pib/`, the PII Runtime, APIs, UI, migrations or production dependencies/configuration.
- Use the Windows **user-level** environment variable `BRAVE_SEARCH_API_KEY`. The official MCP package may expect `BRAVE_API_KEY`; map only in the child-process environment without printing, persisting or changing user/global variables.
- Use synthetic, non-sensitive test queries.
- Implement persistent append-only cost ledger, pre-dispatch reservations, stable logical IDs and payload fingerprints, concurrency locking, no automatic paid retry, ambiguous-exposure retention and explicit tranche sealing.
- Version and capture public REST and officially released MCP tool schemas before sending billable requests.
- Human-readable results are mandatory per [Atlas Evidence Preservation Protocol v0.2](../../evidence-preservation-protocol-v0.2.md): readable legally retainable titles, URLs, dates and representative safe summaries, alongside hashes, redactions, request IDs, usage and latency. Never replace all useful human context with SHA256 strings.
- Complete source licensing/retention review before persisting third-party page text. Raw responses should only be stored securely where permitted; do not publish full third-party passages without rights.
- Prefer REST Web/LLM Context, bounded specialty search and low-cost Suggest/Spellcheck operations. The POC may capture metadata from the Brave-maintained MCP server through local STDIO with an isolated process, while not assuming Brave runs a hosted MCP endpoint.
- Do not execute `brave_summarizer`, Brave Answers, research-mode generation, or persistent/irreversible provider resources without a separately modeled bound and approval.
- Run local deterministic tests and all applicable CI; preserve exact actual request/response artifacts and provenance; do not merge automatically.
- Execute only the approved initial $0.15 tranche in this task; stop, seal and report before any further spend.

## Evidence source
See [03-rest-mcp-pricing-and-live-proof-plan-v0.1.md](03-rest-mcp-pricing-and-live-proof-plan-v0.1.md), with an illustrative 13-call base-tariff cost of USD $0.056 before extras. The two authorization ceilings are **accounting limits**, not provider-guaranteed invoice caps.

**No paid Brave API call is reported by this decision entry.**
