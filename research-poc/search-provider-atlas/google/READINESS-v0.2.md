# First-tranche readiness revision

The accepted `first-plan.json`, original 28 proposals and integrity manifest remain
unchanged. `first-tranche-plan-v0.2.json` supersedes the current execution proposal,
with its own manifest and owned fixtures. No transport or workload authorization
is enabled by either proposal. All generation/provider requests still require
separate approval; local preparation and explicitly approved key setup are distinct.

## Why the basket changed

Current model-specific documentation restricts Gemini 2.5 to prior active users and
recommends newer models for new projects. Its per-grounded-prompt tariff would
bound the grounding fee independently of hidden query count **if exact account
entitlement were verified**. The dedicated project's UI advertises nonzero 2.5
quota (5 RPM/20 RPD), but exact legacy endpoint acceptance remains unexecuted.
The dedicated project/key association and Free tier are verified through UI.
The former requirement for a query-count maximum was overly broad for per-prompt
billing: finite cost and finite observable query count are different claims.

For current Gemini 3.5 Flash-Lite, Search grounding costs $0.014/internal query
after applicable quota. No published aggregate query maximum was established in
the captured tool schema. Output-token limits, “search once” prompt text, cloud
budget alerts, project caps and prepaid balance do not bound that hidden count.
Therefore **Google Search grounding is excluded** from this new-project tranche.
Maps, Deep Research, agent/background loops and other projects are also excluded.

## Exact preparation and costs

Selected generation model: `gemini-3.5-flash-lite`, standard text; candidateCount=1,
maxOutputTokens=1024, thinkingLevel=MINIMAL, includeThoughts=false. Two generation
calls maximum: one owned public URL and one owned File Search retrieval, never
combined in one request. The native input/output model maxima are 1,048,576/65,536.
Reservation uses **both full model maxima**, not tiny-prompt estimates or an assumed
zero thinking charge: $0.30 × 1.048576 + $2.50 × 0.065536 = **$0.4784128** each.
Rounded upward to $0.50 per generation. This is a model/list-tariff planning
envelope, not an account-wide provider hard cash cap or empirical usage evidence.

Owned text indexing: explicit `models/gemini-embedding-001`, three ASCII documents
(under 2 KiB combined), zero chunk overlap, no multimodal/enrichment. The proposal
allocates $0.01, with a conservative 4,096 embedding-token planning allowance
at $0.15/million: $0.0006144. Actual embedding/tokenizer/Free-tier entitlement must
be accepted before indexing; unexpected model/config/meter fails closed.

Holds: URL $0.50 + retrieval $0.50 + indexing $0.01 + cleanup/contingency $3.99 =
**$5 gross ceiling**. Zero credit/free-quota discount assumed; Free-tier execution
is preferred and does not authorize billing activation. Actual authorized spend
and authorized provider requests remain zero. Scope: one store, three owned files,
three imports, twelve total bounded LRO polls, two generations, sixteen reserved
cleanup/absence operations; **42-request maximum**, no retries/fallback/continuation.

`fixtures-v0.2` contains a content-hash-named HTML page, three texts and a rights/
size/hash manifest. HTML has no external assets, links, scripts or redirects.
Nothing is published. URL execution remains blocked until an owned publicly
reachable HTTPS origin is approved, exact bytes hosted unchanged, robots/access
checked, and the placeholder origin bound into the approval snapshot.

File Search can be considered as a separate owned-data-only sub-basket before URL
publication. Upload transport uses the exact local text bytes and text/plain;
import requests use only returned handles from this approved sandbox, category
metadata, maxTokensPerChunk=200 and maxOverlapTokens=0. Store/file/document handle
ownership must be journaled before follow-up. Force deletion is only for that exact
owned store. Verify LRO completion plus independent exact-resource absence; a
cleanup timeout/403 does not prove absence. An independent cleanup process and
the 30-minute lease must be active before persistent ingestion begins. That worker
can use the same dedicated credential; no second key or production identity is needed.

## Rights and secure setup

Synthetic prompts reduce personal-data/third-party-input issues; they do not exempt
Search-grounding output from collection/analysis/storage restrictions. Private raw
grounded results, source URL arrays, snippets and excerpts are not approved merely
because access is private. Grounding is excluded, so its content is never collected.
Owned URL/file content can support reviewed sanitized evidence; optional private
raw owned-data evidence has a seven-day local retention policy, not a Google erasure
promise. Unpaid content can be processed for improvement/human review under terms;
only owned nonsensitive synthetic content may be submitted.

`Store-AtlasKey.ps1` accepts hidden input or an explicitly copied newly approved
key, writes only user-level `PIB_GOOGLE_ATLAS_API_KEY`, verifies exact equality and
preserves existing GEMINI_API_KEY/GOOGLE_API_KEY. It never uses a key argument,
prints a value, creates credential files or performs API validation. Clipboard
mode clears the clipboard afterwards. Windows user environment is registry-backed,
not an encrypted vault; normal access under that user account remains possible.
The eventual executor must select this variable explicitly; SDK auto-discovery of
the unrelated default key is prohibited for Atlas tests.

Public sources rechecked 2026-10-12: model-specific 2.5/3.5 pages, pricing,
grounding, URL Context, File Search, thinking, key setup and billing docs. The
documentation PR records URLs, account-neutral metadata and the account UI findings.
No dedicated key is exercised to verify eligibility. No paid setup/billing changes
are implied by key creation. Project spend caps/prepay have documented billing
latency/overages; neither establishes a hard $5 barrier for an unbounded tool loop.
