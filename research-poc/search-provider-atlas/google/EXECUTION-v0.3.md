# Actual owned-data campaign

2026-10-12. The owner approved one coordinated **$5 gross** campaign and separately
approved isolated fixture publication and a third generation call. The original
offline proposals, their zero-authorization fields and all prior evidence remain
unchanged. They are superseded for this explicitly approved campaign only.

The dedicated project/key binding was reconfirmed by exact local equality with
the selected AI Studio project row. Only Windows user `PIB_GOOGLE_ATLAS_API_KEY`
was read; default keys, production projects, Gmail and Drive were not used.
AI Studio showed Free tier and no billing account; no billing state changed.

## Actual results

- Model-only `gemini-3.5-flash-lite`: HTTP 200; both synthetic markers correct;
  32 prompt + 35 candidate tokens.
- One File Search store with explicit `gemini-embedding-001`; three resumable
  uploads and three imports of the frozen 157-byte combined ASCII corpus.
  Each import completed on its first bounded LRO poll. Filter category=policy,
  topK=2, chunk size 200/overlap 0; one retrieval returned VIOLET-17 with the owned
  Violet document text, custom metadata and attribution support. Usage:
  16 prompt + 446 tool-use prompt + 38 candidate tokens.
- Approved [public fixture](https://github.com/suyog19/pii-atlas-google-url-fixture)
  contains only the 386-byte synthetic HTML, commit
  `8972f79f0ea31e69f80cf87f51fa0b38024270e8`. HTTPS bytes/hash matched before dispatch.
  One URL Context generation returned the version/marker correctly, URL retrieval
  status SUCCESS, owned URL citation chunks/supports. Usage:
  98 prompt + 452 tool-use prompt + 132 candidate tokens.

URL Context returning `groundingMetadata.web` does **not** establish invocation of
Google Search. Its only declared tool was URL Context. File Search similarly uses
grounding metadata for owned retrieved context. No Search request was dispatched.

## One budget and independent cleanup

One persistent SQLite aggregate ledger lives in gitignored local private storage;
the CLI fixes its canonical campaign location to prevent accidental creation of a
new allowance. Transactions serialize before dispatch, retain attempted bounds,
reject repeated operation IDs, hash-chain events against an fsynced external head,
and fence ambiguous workloads while allowing cleanup. No retries or redirects.
Fixed-host HTTPS transport has byte/time ceilings and reads only the dedicated
Windows user variable. The final adapter is reviewed source, not production code.

Allocations remain $1 generations + $0.01 indexing + $3.99 contingency = $5.
The separately approved third generation takes $0.50 **from contingency**.
Retained reservations: $1.50 generations + $0.0099 imports + $0.25 independently
reserved cleanup capacity = **$1.7599**. Remaining capacity is $3.2401, not permission
for arbitrary new capabilities. Gross holds are not reduced by free quota.
All 32 provider requests, including 14 cleanup/reconciliation calls, share this
ledger; maximum 42 requests, 16 cleanup calls, 12 import polls.

A separately running worker with a durable heartbeat and 30-minute leases was
active before store creation. It used the same approved dedicated identity,
separate process and reserved capacity. DELETE returned 200 for the store and all
three raw files. Store GET returned 404 twice. File GET returned 403 twice each:
these remain **INCONCLUSIVE** exact-resource absence checks. A further independent
process made two complete Files LIST calls, both 200/empty/no continuation, proving
the three owned handles absent from the complete project listing. This is logical
API absence, not a guarantee about backups, training or physical provider erasure.

## Reconciliation and evidence limits

Reported total: 1,249 tokens = 146 direct prompt + 898 tool-use prompt + 205
candidate tokens. At the published $0.30/$2.50 tariff this is **$0.0008257** generation
list-price equivalent, not an actual charge. File Search operations returned no
embedding-token meter; indexing usage remains UNVERIFIED. Free tier/billing-disabled
cash status was reconfirmed; no invoice exists to reconcile. AI Studio usage showed
the dedicated key's requests and two generation calls before the URL call; input
meter differed by one token and omitted separately reported tool-use context.
The UI warns of up to 15-minute lag; do not equate it with a settled invoice.

[Machine evidence](executed-20261012-v3/request-response.json),
[readable results](executed-20261012-v3/response-readable.md) and
[reconciliation](executed-20261012-v3/reconciliation.json) are real sanitized
projections from the private append-only ledger. Resource handles are aliased;
opaque signatures/response IDs/upload sessions are omitted. Original token-detail
arrays were already redacted and cannot be recovered. Initial raw wire-response
hashes and exact adapter snapshots were not captured before these 32 attempts.
These are explicit integrity gaps; canonical projection hashes do not replace
wire hashes, and the final reviewed source is not claimed as the exact source of
every earlier call. No request is repeated to repair capture gaps.

Only owned synthetic input/output/excerpts are retained under
[Gemini terms](https://ai.google.dev/gemini-api/terms). Optional private projections
have a seven-day local policy; durable budget/ownership metadata remains available
for campaign reconciliation. Unpaid content may be used for product improvement
and reviewed by humans. No Google Search output/third-party corpus was captured.

Search, paid activation, broader quality/fan-out, streaming, failure recovery,
enterprise ACLs and formal Atlas closure remain open. Old frozen Atlas workflow
scope failure remains separate; additive CI correction is PR #70. Do not merge.
