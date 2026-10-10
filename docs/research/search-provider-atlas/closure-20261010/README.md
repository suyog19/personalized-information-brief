# Public closure source and contract register

Captured 2026-10-10 for Exa, Brave and Parallel. This folder is new evidence, not a
replacement for historical POC evidence. Every network read was an unauthenticated
public documentation/specification/source/package GET. No provider product request,
authenticated account metadata, paid MCP tool, subscription or managed resource.

## Contents and interpretation

- [sources.json](sources.json): public URL/resolved URL, retrieval timestamp, wire
  SHA-256, byte length, DOC/SRC/INDEPENDENT label, format/headings and explicit
  errors. A successful download is not successful product execution or proof of
  every claim; interpretation lives in the matrices/dossiers. Legal PDFs are
  identified separately. Raw provider prose is not committed.
- [index-coverage.json](index-coverage.json): each official-index entry, resolved
  URL, original link, public capture/source review or exclusion. Package and
  source links are distinct from documentation; account screens remain excluded.
- [source-revisions.json](source-revisions.json): thirteen public official source
  repos pinned to immutable commit IDs; none installed or executed. Published
  source does not prove the behavior of hosted MCP deployments.
- [source-files.json](source-files.json): selected inspected implementation/skill
  paths, immutable URLs and hashes; repository commit anchors cover other files.
- [exa-openapi.json](exa-openapi.json), [team schema](exa-team-openapi.json),
  [Parallel current schema](parallel-docs-latest-openapi-openapi.json),
  [account schema](parallel-account-openapi.json): functional projections of
  current published contracts. Preserve path/method/security/schema/enum/default/
  constraints/error structure; remove description/summary/example/examples/
  externalDocs. They are not unmodified wire captures; original wire hashes are
  in the register and projection hashes in integrity.json. Parallel public and
  latest specs matched at capture; legacy differences were inspected but the
  duplicate/full legacy projection is not retained here (original POC snapshots
  remain). No YAML runtime dependency was added to the repository.
- Operation indexes: [Exa](exa-operations.md), [Team](exa-team-operations.md),
  [Parallel](parallel-docs-latest-openapi-operations.md),
  [account](parallel-account-operations.md). Nested definitions/defaults remain in
  their schemas, rather than being incompletely copied into a prose table.
- Sixteen `brave-*.json` files: current rendered material request/response tables
  with endpoint/method and original wire hash. **Not OpenAPI or validating JSON
  Schema.** Rendered documentation is the available authoritative API reference;
  absence of a published complete spec is a discovery gap, not schema equivalence.
- [Brave payment proxy schema](brave-payment-openapi.json) is a distinct shallow
  OpenAPI for eight paid GET/HEAD paths and advisory x-payment-info, not an
  underlying result/Answers contract. Public metadata GETs are not product quotes
  or payments. Published proxy notice explicitly deprecates Summarizer.
- [PR history](pr-history.json) contains authorized GitHub metadata for merged
  #50–#57. Private repository links fail unauthenticated public GET; that failure
  does not contradict verified GitHub merge records.
- [integrity.json](integrity.json): offline hashes of all closure artifacts and new
  narrative dossiers. The verifier does not perform any network request.

## Gaps and reproducibility

Guessed Exa Team JSON and Parallel `/privacy`, `/terms` and
`/resources/zero-data-retention` URLs returned 404.
Use the indexed Team YAML, actual `/privacy-policy` and `/customer-terms`, and
the documented ZDR glossary/statefulness/Marketplace pages.
Source/link validation failures and any canonical redirects remain explicit in
sources.json; do not interpret HTTP 200 catch-all pages as a feature contract.
Public page hashes detect drift, but cannot recreate omitted copyrighted prose
offline. Functional projections and immutable source pins support repeatable
contract/source inspection. Account-only entitlements, tariffs, invoices, private
betas and executed legal documents remain outside this public inventory.

Run `python docs/research/search-provider-atlas/closure-20261010/verify_closure.py`
from the repository root. The check validates this dated closure against main
baseline `b6a4988d31821b912ac6c7cd05baaf9696bb2d20`; it is intentionally not a
generic monitor of future documentation. For GitHub Actions checkout must fetch
history. Historical provider verifiers are run separately. Neither read performs
billable provider execution. Updating the integrity manifest requires deliberate
review; a hash pass is integrity evidence, not semantic or legal validation.

Root Git attributes preserve exact bytes only for these new closure files and the
new workflow; no historical file pattern or provider artifact is changed. This
prevents Windows checkout conversion from invalidating the offline byte hashes.
