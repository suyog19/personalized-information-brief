# Version, source integrity and execution handoff

2026-10-12. Read 03–07 as the current dossier; 01–02 remain dated initial inventory.
The original Atlas charter, v0.2 preservation protocol and Microsoft/Exa/Brave/
Parallel/Perplexity closure records informed the completion standard. No historical
provider evidence, ledger or production PII code changed.

## Product/version/deprecation register

| Surface | Captured version / release | Lifecycle distinction |
| --- | --- | --- |
| Gemini Developer REST | Public v1beta discovery; model IDs independently versioned | generateContent differs from Interactions managed research. Preview declarations do not prove rollout. |
| Gemini models | Current public docs include 3.8 Flash/3.6 Flash/3.5 Flash-Lite; proposed 2.5 Flash | Time-sensitive rates/retirement must be refreshed before any future approval. No model availability call performed. |
| Discovery Engine | v1 and v1alpha, pinned repository revision | Agent Search marketing rename does not rename REST service/resource IDs. Some allowlist fields are absent from published reference. |
| aiplatform | v1 discovery + Tool/RAG protos | Current Vertex docs redirect to Gemini Enterprise Agent Platform; preserve old and final URLs. v1beta1 examples require exact version selection separately. |
| Gen AI Python | v2.29.0 release tag + captured HEAD commit | Release commit and inspected HEAD stored separately; do not imply equality. |
| Gen AI JS | v2.28.0 release tag + captured types | Python/JS backend parity remains unexecuted. |
| Discovery Engine Python | google-cloud-discoveryengine 0.20.5, 2026-10-01 changelog | Monorepo latest release belongs to unrelated package; corrected to package-specific tag. |
| ADK Python | v2.11.0 | Framework tool declaration, no independent hosted Search API. |
| Genkit | genkit-cli@1.44.0 | CLI release in multipackage repo is not every plugin version. Corrected googleai/vertexai source captured after guessed standalone search path failed. |
| Gemini CLI | v0.63.0 + pinned web-search source | Local CLI tool authority and subscriptions separate from REST tariff. |
| MCP Toolbox | v1.14.0 | Self-hostable bridge; hosted Cloud MCP is separately documented. |
| Cloud Search / Drive | v1 / v3 | Tenant/user OAuth and edition prerequisites; no data access. |
| Places / Document AI / BigQuery | v1 / v1 / v2 | Specialized billing/persistence and product policies. |
| Developer Knowledge / Knowledge Graph | v1 / kgsearch v1 | Restricted documentation/entity corpora, distinct search/answer/quota contracts. |
| Custom Search JSON | v1 | Closed to new customers; existing transition deadline 2027-01-01. Historical schemas/free limits do not grant access. |
| Maps widget context | SDK field explicitly deprecated | Do not rely on widget context token being returned; links and model/source attribution remain distinct. |
| Answer asynchronousMode | Captured field deprecated | Use documented streaming alternative; no inferred lifecycle compatibility. |
| Deep Research | deep-research-preview-04-2026 and additional preview IDs in reference | Separate Interactions create/get/cancel/delete/storage; not generateContent. |
| Cloud CLI remote MCP | Public preview announcement 2026-09-30 | Infrastructure mutation possible; no discovery/operation authorized. |

Full repository and release commit IDs are in
[revisions.json](evidence-20261012/revisions.json). Release tags were resolved to
immutable commits, not installed/executed. Selected licensed source files retain
copyright/license headers; license texts included. Machine contracts are preserved
as published, not normalized into invented OpenAPI. No third-party source imported
by production or evaluated as repository implementation.

## Evidence and coverage audit

[sources.json](evidence-20261012/sources.json) records public URL, final redirect,
UTC access timestamp, received-byte digest, link inventory and explicit errors.
Full documentation HTML was transient and not redistributed. Hashes describe
received bytes, not a reproducible immutable official page or evidence of behavior.
Some sites return HTTP 200 soft-404: nonexistent Enterprise pricing URL is marked
INCONCLUSIVE; actual starting seat price uses the product page.

[source-files.json](evidence-20261012/source-files.json) links exact preserved
schema/protobuf/client bytes to immutable source URLs and SHA-256. Public Developer
discovery has a received-byte hash rather than a Git commit. The operation inventory
lists **2,093** published methods across the captured REST surfaces, including
adjacent administrative/specialist methods; it is not 2,093 executed capabilities.

[navigation-coverage.json](evidence-20261012/navigation-coverage.json) classifies
family references versus adjacent/navigation links. This investigation traverses
identified material product families and relevant contracts; it does **not** claim
every language mirror, every Cloud product navigation entry or all private betas
was individually inspected. General Cloud operations, nonretrieval media
generation, marketing/download duplicates and private console/account documents
are outside this assignment. Newly found specialist offerings are included rather
than hidden by the initial inventory.

## Offline verification and future closure

`inspect_contracts.py --verify` validates membership/digests, source-file linkage
and immutable revisions. `inspect_contracts.py` deterministically regenerates the
REST method inventory; it makes no network request. `capture_public.py` is an
explicit public source acquisition utility, excluded from ordinary CI execution.
Ruff targets owned scripts and excludes exact third-party captured bytes. Google
source integrity is verified independently with the command above; Foundation CI
checks owned script lint/format. The existing Atlas workflow and verifier are
themselves hash-frozen historical evidence and remain unchanged. The separate POC
workflow checks frozen proposed bodies, typed accounting controls, failure/recovery/
redaction/lifecycle tests and integrity on Windows/Linux.

No Google API workload, model/tool call, resource provision, billing activation,
free-quota consumption, connected Workspace read, permission change or credential
acquisition occurred. Only public unauthenticated documentation/schema/source
downloads occurred; public `$discovery` describes an API and is not invocation of
its search/model/resource operations.

The next gate requires actual sandbox/account eligibility, exact model/tool/region
tariffs, permitted evidence retention/publication, finite fan-out and independent
cleanup. The first proposed financial target is $5 gross USD with zero assumed
credits; current authorization is $0. After explicit authorization and admission,
obtain real permitted machine/readable evidence, verify resource cleanup and billing
limits, then reconcile this draft matrix and produce formal Atlas closure. Do not
claim closure from documentation or simulated engineering tests alone. Neither PR
may merge automatically, and neither authorizes subsequent provider execution.
