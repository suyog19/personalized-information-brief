# Firecrawl — Approved first tranche, fixture-origin proposal, and execution gates

**Recorded 2026-10-10.** User explicitly approved a maximum of **64 existing Firecrawl credits** and **USD $0 incremental cash** for the 17-operation first tranche described in [07](07-live-verification-proposal-v0.1.md). Credential `FIRECRAWL_API_KEY` is configured in Windows user-level environment variables. User states the Firecrawl account is **Free, with no payment card and at least 64 existing credits**. These are user-provided prerequisites; Codex must still confirm runtime facts safely before dispatch. Historical POCs and other provider budgets are not transferable.

## Proposed owned fixture host — not yet published or verified

Preferred isolation: a **dedicated public GitHub Pages repository** under the user's GitHub account:

- Proposed repo: `suyog19/firecrawl-atlas-fixture`.
- Proposed GitHub Pages origin/root: `https://suyog19.github.io/firecrawl-atlas-fixture/atlas-v1/`.
- It must serve the previously prepared **two synthetic CC0 HTML pages**, fixed internal links, and an exactly-two-URL sitemap.
- This is a **proposed path, not an existing verified URL**. Do not assume the Pages service is active or that files are currently deployed at this address.
- Before publication check existing repo/name, ownership, Pages settings, deployment path, and whether a custom-domain redirect alters the actual origin. Do not overwrite an existing repository or unrelated site contents.
- The user requested a recommended owned fixture origin, not automatic publication. Codex may inspect and prepare the public fixture offline, but must obtain explicit user permission before creating the separate GitHub repository, enabling Pages or publishing files. Confirm no existing resources will be overwritten and no billable hosting/third-party resource will be created. If authorization, repo settings or URL resolution is ambiguous, stop and ask before mutation.
- Avoid using `suyogjoshi.com` production website or exposing PII app/UI/services.
- The fixture can be hosted under any verified equivalent owned origin if GitHub Pages is unsuitable, but **any different origin must be explicitly reviewed**; do not silently substitute arbitrary public sites.

## Mandatory pre-dispatch checks

1. Read the exact `plan.json` and hashes in isolated PR #62 and dossier 07. Independently validate the **17 listed operations sum to 64 credits**; the credit ceiling is an *absolute hard local admission limit*, not an instruction to spend all of it.
2. Confirm `FIRECRAWL_API_KEY` is readable from Windows user environment without printing or persisting. Verify account is Free/no-card, at least 64 credits available, **no pay-as-you-go or automatic top-up** (ideally account controls or verified read-only dashboard); if unverifiable or inconsistent, **do not dispatch**. Read-only account endpoints may be called only with confirmed nonbillable status; otherwise user-supplied screenshots or dashboard verification are allowed without saving financial or personal details.
3. Confirm the fixture URL is live and is *owned*, points to exactly the approved two HTML pages, uses no external links or redirects, has a static two-URL sitemap, and has deterministic 404 for missing.html. Validate content-type, status and final URL through a safe independent HTTP GET before spending credits.
4. Confirm all billing/add-on/permission assumptions, including Search+Scrape, Scrape JSON, Crawl/Batch credits, Browser minute/session charge, Developer/Government search availability, and any threat-scan surcharge. A provider hard account cap is preferable; if cost cannot be kept at $0 or bounded within 64 credits, skip those operations or stop and seek new approval.
5. Seal approved plan content hashes/fixture identity/operation IDs before dispatch; any changed request/limits or destination requires explicit new review.
6. Begin with simplest REST operations; gate async jobs and Browser separately on observed prior budget/cleanup health.

## Allowed scope

- Only **17 exact** proposed REST operations, with per-operation reservations of dossier 07 and cumulative reserved **<=64 credits**.
- **Incremental USD cash ceiling $0.** No credit purchase, card addition, account plan change, subscriptions, upgrades, auto top-ups or third-party payments.
- No paid retry, no automatic SDK/MCP retry/fallback, no unbounded Agent/Extract/Parse/Monitor jobs, no production PII code changes.
- Browser if admitted: code-only, approved fixture URL, TTL 60s, action timeout 10s, explicit DELETE/list verification; fail closed if TTL/cleanup cannot be verified.
- Crawl/batch: max 2 URLs, depth1, no external/subdomains; durable job registration, max 12 status reads per lifecycle, clear cancellation and result reconciliation.
- Feedback, hosted/paid MCP, Agent, Monitor, Extract, Parse, persistent Profiles and Alexandria routed actions are **not authorized** by this tranche.
- Keep all provider historical evidence immutable; new execution evidence in PR #62 branch with readable legally permitted metadata and digests. Retain only permitted user-owned fixture content; strip third-party snippets/source text as needed.
- If any account/provider ambiguity arises, **stop before dispatch** and record it; permission to use up to 64 credits is not permission to bypass preconditions.

## Outcome and approval boundary

Documentation of approval does not itself execute any Firecrawl operation. Once preconditions are satisfied, Codex may run the isolated bounded first tranche and must stop/seal/report immediately afterward. Remaining account credits are not automatically approved. Unresolved resource cleanup fences any next operation. All later provider families require separate scoped decisions.
