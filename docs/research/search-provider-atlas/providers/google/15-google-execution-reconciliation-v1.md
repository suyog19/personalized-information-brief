# Google execution reconciliation

**2026-10-12, final first-pass review.** No provider workload was added during
closure. The sealed [machine projection](execution-20261012-v3/request-response.json),
[readable result](execution-20261012-v3/response-readable.md),
[manifest](execution-20261012-v3/manifest.json) and
[reconciliation](execution-20261012-v3/reconciliation.json) remain unchanged.

## What the 32 real requests established

| Request group | Count | Preserved result |
| --- | --- | --- |
| Model-only, owned File Search and owned URL Context generation | 3 | All HTTP 200, gemini-3.5-flash-lite; correct owned markers; File/URL source support captured |
| Store creation | 1 | HTTP 200, explicit models/gemini-embedding-001 |
| Resumable upload start/finalize | 6 | Three owned ASCII files, 157 total bytes, all successful |
| File imports | 3 | Metadata category, 200-token chunks, zero overlap accepted |
| Import polls | 3 | All LROs done successfully on first poll |
| Independent delete + two exact-resource observations for four resources | 12 | All DELETE 200; store GET 404 twice; file GET 403 twice each |
| Independent complete Files inventory reconciliation | 2 | Both 200, complete/empty; no owned handles present |
| Exact model catalog GET | 2 | 2.5 Flash and embedding-001 metadata HTTP 200; grounding eligibility not established |
| Total | 32 | 14 cleanup/reconciliation requests, no retries, no Search request |

The URL fixture is the approved isolated public repository's one 386-byte HTML,
commit `8972f79f0ea31e69f80cf87f51fa0b38024270e8`; HTTPS bytes matched the frozen
SHA-256 before dispatch. URL status SUCCESS and citation chunks do not establish
Google Search. File Search returned the owned Violet text/metadata/support span;
one correct answer does not certify general retrieval quality or ACL semantics.

## Usage, aggregate reservations and billing

Reported generation totals are 146 direct prompt + 898 tool-use prompt + 205
candidate = **1,249 tokens**. At the captured $0.30/$2.50 standard tariff, the
generation list-price equivalent is **$0.0008257**. It is not a posted charge.
Import responses expose no embedding-token meter. Final AI Studio chart bounds
match 32 calls/3 generations/205 output; direct input 147 differs by one token.
The [account follow-up](13-final-account-meter-followup-v0.3.md) remains qualified
by chart aggregation and update lag; it is not an invoice.

The one campaign ceiling remains **$5 gross**. Retained reservations are **$1.7599**:
$1.50 generations, $0.0099 imports, $0.25 cleanup capacity. Headroom **$3.2401** is
not new authority. The extra URL call was explicitly approved and drawn from the
same contingency. No credit/quota discount reduced the holds, billing was disabled,
no paid billing change occurred and no cash charge is confirmed. Invoice and
indexing-meter reconciliation remain UNVERIFIED. Closure spend/request increment: zero.

## Private ledger and historical preservation

Read-only local audit verified all **69 private events**, sequence/hash links,
the fsynced head and the public anchored head
`85d810ac41f2c8e7a3949e1b185440152a5fce8a2b90295ab8d13d7f73b17104`.
The audit re-counted 32 attempts and 1,759,900 retained microUSD; database/head
bytes were unchanged. Public projection hashes are independently verified and
match their PR #69 counterparts. Source captures, zero-authority old plans and
both original proposal integrity manifests remain unchanged. The sealed ledger
is not reopened for further calls. New admissions would have to cover retained
historical exposure and preserve history rather than create another $5 allowance.

## Cleanup interpretation

The separately running worker was active before store creation, with durable
heartbeat/owned handles and 30-minute leases. It used the same approved dedicated
identity in a separate process with reserved cleanup capacity. The later complete
inventory checks ran in another independent process. All four delete submissions
succeeded; the store had two exact 404 observations. File GET **403 is INCONCLUSIVE**
for absence. Two complete empty listings are positive inventory evidence that
the three owned handles were absent at those times. This proves observed logical
API removal, not provider physical erasure, backup expiration or training deletion.
The public fixture intentionally remains published under its separate approval.

## Missing artifacts and reproducibility

| Artifact | Available? | Consequence |
| --- | --- | --- |
| Exact permitted sanitized request/response projections, timestamps and coarse elapsed seconds | Yes | Narrow behavior/usage/source observations can be inspected and hashed |
| Private append-only event chain/head, retained holds and owned-handle records | Yes; local read-only audit | Budget/lifecycle linkage is preserved; CI checks public projections, not private account records |
| Readable owned source passages/URL/version/markers | Yes | Humans can assess selected fidelity without reversing hashes |
| Original complete raw response wire bytes/hashes for all 32 calls | No | Canonical JSON projection hash cannot certify original HTTP bytes or discarded fields |
| Exact per-phase executed adapter snapshots before those calls | No | Reviewed commits ae52925/718e052 are not proof of the exact code of every earlier phase |
| Original token-detail arrays, omitted signatures/response IDs/session locators | Redacted/omitted | They cannot be reconstructed; aggregate named usage counters remain |
| Settled invoice and indexed embedding-token usage | No | Charge/free eligibility observations are not complete settlement evidence |

No hash is invented and no successful request is repeated to repair these gaps.
They limit byte-exact historical replay and protocol completeness; they do not
invalidate intact labeled projections or prove a rights/credential breach.
Future workbench capture freezes reviewed source bytes/runtime and exact request
body hashes before dispatch, records received response hashes before parsing,
labels bounded prefixes incomplete, and refuses overwrites. These controls have
synthetic offline tests, not a new live execution claim. Old evidence remains
readable as originally captured, with its limitations intact.
