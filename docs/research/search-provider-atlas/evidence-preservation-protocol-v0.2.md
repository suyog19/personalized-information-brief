# Capability Atlas — Human-readable execution evidence protocol

**Version:** 0.2 (supplement to the original Atlas evidence preservation protocol)  
**Decision:** 2026-10-10, approved during Exa/Parallel POC review  
**Scope:** Future Search Provider Capability Atlas experiments only; no change to production PII Research Evidence.

## Why this change

Exa and Parallel first-tranche POCs preserved real HTTP/MCP execution, request IDs, response shapes and SHA-256 fingerprints, but often replaced titles, URLs and content with hashes. This supported integrity, cost and interface tests, but made the records difficult to interpret and prevented humans from evaluating the *actual* material returned. Hashes are not reversible and do not replace a useful source corpus.

**New rule:** Every new live evidence bundle should aim to include both a machine-verifiable record and a human-readable result view, while respecting provider terms, privacy and third-party intellectual property. Never invent reconstructed text.

## Two complementary representations

1. **Machine evidence:** Exact sanitized request, observed response schema/field types, hashes, provider operation IDs, usage/cost metadata, timing, status, auth mode (not secret), version, redaction log, immutable operation/ledger links. Existing integrity and spend controls continue.
2. **Human-readable evidence:** Readable permitted result metadata (titles, URLs, publisher/host, dates, result order, identifiers when non-sensitive), a concise factual description of the actual response, and strictly limited representative source passages only where retention is permitted. Explain what a field means and what the execution does *not* prove.

If retention or publication permission is unclear, preserve only permitted facts, short non-infringing summaries authored by the investigator, hashes and links; keep complete original response in access-controlled, gitignored storage **only when terms and rights allow**. Do not assume public webpages are free to redistribute or persist.

## Capture workflow

- Preserve received bytes transiently for hashing and sanitization. Where legally permitted, keep a secured raw copy separate from committed material, with an access and retention policy.
- Generate `request.json` (sanitized exact inputs), `response.json` (safe machine projection), `response-readable.md` (human-interpretable result sequence and limitations), `manifest.json` (provenance, timestamps, version, hashes, redaction and cost), plus any approved private/raw artifact references.
- For each result record readable, non-sensitive facts wherever permitted. Preserve meaningful order and distinguish provider-supplied metadata from author observations.
- Show short selected quotations **only when licensing and copyright permit**. If not, cite link and characterize content without reproducing text. Never promote a generated provider summary to verbatim source text.
- State plainly when a source was not inspected, a date was absent, an output was truncated, or contents were omitted for rights/privacy reasons.
- Ensure readable and machine artifacts have consistent evidence IDs and references; a SHA-256 value verifies equality of exact input bytes but does not explain semantics or permit reversing the source.
- Include offline validation for schema, redaction, linkage and hash integrity; test against fixture data only for engineering controls, never as proof of provider search quality.

## Privacy and licensing controls

- Never persist API keys, authorization headers, cookies, real user knowledge, personal identifiers, or real saved CanonicalIntent values in POC evidence.
- Use synthetic non-sensitive queries; apply a basic PII/secret scrub.
- Distinguish **safe-to-link** from **safe-to-republish** and **safe-to-retain privately**.
- Avoid large source text dumps and copying third-party articles into Git.
- Cite documented source URLs, license/usage conditions and verification date for any retention conclusion; when uncertain, stay conservative and flag review.

## Applying the change to Exa and Parallel historical evidence

- Do **not** mutate prior evidence, manifests, hashes or append-only ledgers.
- Do **not** re-run a paid request solely to recover discarded source text.
- May append a retrospective readable guide explaining the already available URL/host/date/count/cost fields and what cannot be reconstructed.
- Future controlled experiments should capture readable permitted outputs *at execution time*.

## Acceptance criteria for future POCs

A human reviewer can identify which sources were returned (when retention permits), what passages or metadata were available, how the provider represented them, and the practical limitations **without needing to reverse hashes**. A machine reviewer can still verify provenance, operation identity, sanitization, response shape, budget holds and artifact integrity.

This research protocol does not decide which PII provider, MCP architecture or skill strategy to use.
