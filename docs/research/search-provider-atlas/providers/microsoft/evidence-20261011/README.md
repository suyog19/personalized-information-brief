# Microsoft public evidence bundle

Captured **2026-10-11** using anonymous public HTTP and public Git checkouts. No Azure, Foundry, Graph, M365, or hosted MCP service invocation occurred. Public documentation fetches are DOC; Git/specification inspection is SRC, never DISCOVERED or EXECUTED.

- [docs-register.json](docs-register.json): 67 official references, resolved redirects, retrieval HTTP status, full fetched HTML fingerprint, section headings and limitations. Full articles remain outside Git; their fingerprints cannot be recomputed by the offline verifier. MS-DOC-071 uses the discovered working knowledge-base creation locator; MS-DOC-072 through 075 add Work IQ conversation, A2A and streaming contracts.
- [source-manifest.json](source-manifest.json): exact source URL/revision, SHA-256, reuse/auth/redaction and limits for every captured source artifact.
- [contracts/operations.json](contracts/operations.json): all 122 versioned methods/paths/parameters/responses derived from the two complete OpenAPI specifications. Original definitions/descriptions/constraints/security and examples are retained in those specifications.
- MCP .cs, SDK .txt and skills files are licensed static source, not installed/executed code. Selected SDK classes retain exact source but are not a complete importable module. The four upstream licenses are preserved.
- No request.json or response.json is supplied: there are no executed provider calls to preserve. Proposed fixture bodies belong in the offline workbench, labeled synthetic.

Run `python docs/research/search-provider-atlas/providers/microsoft/verify_integrity.py`. It verifies source hashes, full contract local references, operation-index correspondence, dossier relative links and the documentation-register structure without network or credential access. This proves preservation/consistency, not current upstream availability or provider capability execution.

Source pins: Azure REST specifications `65eb9311d304dcf9874d05fdec39ea65baae8db8`; official Azure MCP `406c2dbd3b7ef1e4341e449103732f0cb7b59c47`; Azure Python SDK `9ecc26194268d26a377f0ca133eb3e88d526fc24`; official Azure skills `0727d81638d64b6888f796287ee00baecfb08ced`.
