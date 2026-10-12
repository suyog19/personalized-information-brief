# Google — Live execution decision and no-cash activation boundary

**2026-10-12.** Owner directed: **“We should do necessary live testing/exploration execution now.”** This authorizes moving beyond offline preparation for narrowly bounded **Free-tier, $0-cash** provider experiments on the dedicated **PII Atlas Google Research** sandbox, as outlined below. It is **not** consent to enable paid billing, buy credits, use a different Google project, inspect personal Google account data or spend an unapproved $5.

## Account and credential

- Dedicated Google AI Studio project reportedly **Free**, billing disabled, created for Atlas.
- Runtime key source: Windows user-level `PIB_GOOGLE_ATLAS_API_KEY`. The compromised earlier key was revoked/replaced; preserve unrelated `GEMINI_API_KEY`; never log/commit/print key or use SDK auto-discovery of the wrong credential.
- Reconfirm key/project binding and Free eligibility before model calls. No API test should be interpreted as consent for AI training on non-synthetic user data; test only owned, non-sensitive synthetic content.

## Authorized execution scope

- **Zero incremental cash; no billing activation, PAYGO, card charging, subscriptions or top-ups.**
- Up to **one small model-only synthetic generation for transport/entitlement verification**, plus **one owned URL Context request** after its HTTPS fixture is published and verified, and **one File Search mini-corpus** (one store, at most three owned ASCII texts, three imports, one retrieval and bounded polling), **only if those operations are verified as Free-tier, no-cash for the exact account/model and retainable owned content**.
- Enforce POC's max two planned generation calls for URL and retrieval; use an independent offline-only/no-model key/endpoint check for eligibility if available. A separate model-only proof may count toward the two-call cap rather than enlarge the basket. Do not silently add billable or unbounded calls.
- Operative $5 **gross planning ceiling** and per-operation reservations in plan v0.2 remain modeling guardrails, not permission for $5 actual cash. If the provider requires billing for any step, skip it and flag **billing activation as a material owner decision**.
- **Google Search grounding is NOT executable on the reported project quota (0 per day)**. Gemini 3.5 internal-query fan-out lacks a finite published upper bound in the current model/tariff. Do not send grounded requests or interpret returned errors as a safe free allowance. Prepare a bounded paid alternative only after an explicit owner billing decision.
- Deep Research, Agent Search, Vertex paid storage/agents, Maps, Workspace/Drive/Gmail, x402 and admin mutations are excluded.

## Live admission requirements

1. Inspect current signed-in account project and key alias **without exposing private values**, verify zero-cash/Free quotas and any applicable service terms. If File Search import charges or cleanup storage cannot be bounded/free, omit File Search and report precisely.
2. Use version-pinned, single-attempt guarded transport (no SDK automatic retries, no multiple tool invocations or redirects); max token ceilings, strict request/response size, separate persistent reservation of actual free quota and gross price planning; abort on unknown billing or entitlement.
3. Publish owned, static HTTPS URL Context fixture only with separately approved public publication and host configuration, isolated from `dev.suyogjoshi.com`, `suyogjoshi.com`, Firecrawl/Tavily fixtures and production DNS. An existing user-approved fixture may not be silently repurposed.
4. File Search persistent resource requires an active independent cleanup worker, durable resource IDs and evidence, bounded polls, deletion verification; no repeat creates after ambiguous outcomes; unresolved resources fence further dispatch.
5. Capture actual legally permitted request/response evidence and owned-content fidelity; omit third-party source text/grounding material. Stop/seal on unexpected call/cost/resource persistence.
6. Original historical research/proposal/evidence in PRs #68/#69 unchanged. Add authorization/exec records append-only in new versions. No PII app changes or PR merge until review.

## Completion status

This document is an **authorization of conditional Free-tier tests**, not evidence that any Google provider call occurred. Under the broad Atlas charter, Google's grounding/deep research/enterprise capabilities remain DOC/SRC until independently approved/verified. The user wants practical live exploration promptly: execute eligible Free tests once bounded; do not create another generic readiness report in place of feasible execution.
