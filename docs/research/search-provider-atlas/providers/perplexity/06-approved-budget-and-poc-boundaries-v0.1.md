# Perplexity Capability Atlas — Authorized live-verification budget

> Dated investigation record. Consult the [final capability matrix](09-final-capability-matrix-v0.1.md) and [closure](12-first-pass-closure-v0.1.md) for reconciled current evidence and the sealed-tranche status.

**Decision date:** 2026-10-10  
**Decision authority:** User explicitly approved the Perplexity-specific budget proposed in the preceding architecture discussion.  
**Status:** Approved limits recorded; **no new provider API calls performed by this documentation update**.

## Financial authorization

- **Perplexity aggregate ceiling: USD $0.30.**
- **First execution tranche: maximum USD $0.15** conservative cumulative reserved exposure (including ambiguous calls, possible retries and billable extras).
- The remaining USD $0.15 is **not authorized for automatic execution** after the first tranche; explicitly stop/seal and report.
- No borrowing or pooling with Exa, Parallel, Brave or PII's actual Research Agent evaluation budgets.
- Published-tariff baseline is approximately USD $0.044 for twelve representative Search requests; this is a planning estimate, **not actual billing or a guaranteed upper bound**.
- If an operation lacks a conservatively determinable bound, skip it rather than assume the general $0.30 limit makes it safe.
- Free credits do not enlarge the authorized exposure. Reconcile actual provider debit separately.

## Sensitive-data and account boundaries

- `PERPLEXITY_API_KEY` is already set as a **Windows user-level environment variable**; read only in the isolated local process. Never print, persist, copy to git, echo through subprocess arguments or place in PR comments.
- The separate Perplexity **Search Addendum** places special conditions on Search inputs/output and personal data, as documented in `05-search-addendum-privacy-and-retention-v0.1.md`. Send **only synthetic, nonpersonal test queries**. No real user CanonicalIntent, user context, World Knowledge with personal details, email, names or saved tracking content.
- Inspect terms before retaining provider-output data. Preserve machine facts and human-readable, legally permitted metadata; avoid wholesale third-party snippets, and do not claim unrestricted source ownership.
- Use only the approved Perplexity Search operations within the first tranche, and metadata-only hosted MCP discovery if cost-safe; **do not execute model-backed MCP ask/reason/research, Agent API, Responses, Decisions, Embeddings, subscriptions or other paid products** without separate explicit scoping and cost admission.

## POC separation and proof

- Isolated location: `research-poc/search-provider-atlas/perplexity/` with independent dependencies/CLI and new separate POC PR.
- Never modify `src/pib/`, PII Runtime, UI, migrations, product application and production configuration; don't modify past Exa/Parallel/Brave evidence.
- Stable operation IDs, hashes/fingerprints, append-only ledger, process/concurrency lock, no automatic paid retries, retained ambiguous exposure, fail-closed policy and tranche seal.
- Capture current authenticated Search REST schema, current MCP catalog (if cost-safe), official source versions, real request/response outcomes, latency, provider IDs, usage and cost where observable.
- Pair machine evidence with readable human observations under Atlas protocol v0.2, constrained by provider-specific terms and copyright.
- Apply deterministic tests, integrity checks, credential scanning and all relevant CI. Simulated outputs prove plumbing only, not provider capabilities.
- Stop at the first tranche; do not merge automatically.

## Source links and prior plan

- [Perplexity initial verification proposal](03-bounded-live-evidence-proposal-v0.1.md)
- [Perplexity Search Addendum analysis](05-search-addendum-privacy-and-retention-v0.1.md)
- https://docs.perplexity.ai/docs/getting-started/pricing
- https://docs.perplexity.ai/docs/search/quickstart

**Evidence classification:** User authorization and documented scope. This is not proof of execution.
