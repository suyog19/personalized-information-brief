# Execution-prerequisite evidence

This additive bundle preserves the previous evidence-20261011 unchanged. Anonymous public pricing-catalog requests are **DOC metadata**, not authenticated subscription discovery or paid service execution. Raw rate responses include all returned tier rows, effective dates and pagination metadata; none has a next page. Retail prices are not a tenant price sheet, tax-inclusive quote or entitlement check.

- [retail-eastus2.json](retail-eastus2.json): USD Search meters; successful public capture.
- [retail-centralindia-inr.json](retail-centralindia-inr.json) and [retail-japaneast-inr.json](retail-japaneast-inr.json): INR regional meters. All full query URLs and UTC capture timestamps are inside the files.
- [search-management-2026-03-01-preview.json](search-management-2026-03-01-preview.json): exact licensed ARM source at Azure/azure-rest-api-specs revision `65eb9311d304dcf9874d05fdec39ea65baae8db8`, path `specification/search/resource-manager/Microsoft.Search/Search/preview/2026-03-01-preview/search.json`. [Upstream source](https://github.com/Azure/azure-rest-api-specs/blob/65eb9311d304dcf9874d05fdec39ea65baae8db8/specification/search/resource-manager/Microsoft.Search/Search/preview/2026-03-01-preview/search.json), [MIT license](../evidence-20261011/licenses/rest.txt). Common-type and example references are retained as locators, not claimed to be closed in this additive bundle.
- [execution-plan.json](execution-plan.json): frozen **synthetic proposal**, not execution evidence. Exact body hashes and request bounds; actual tenant/subscription IDs remain null.
- [execution-plan.sha256](execution-plan.sha256): SHA-256 of canonical JSON (sorted keys, compact separators, UTF-8, no NaN). Bindings or body edits require a new reviewed digest. A Git commit pins this proposal; these files are not an approval signature.
- [manifest.json](manifest.json): exact byte hashes for these captures. `.gitattributes` preserves bytes on Windows checkout.

Public Foundry-model pricing fetch returned HTTP 429; South Central US pricing fetch timed out. No rates are fabricated for either. The first basket excludes model/tool meters. No credentials, subscription state, role assignments, M365 licenses or tenant content were inspected.

Run `python docs/research/search-provider-atlas/providers/microsoft/verify_prerequisites.py` for additive byte/body/hash checks. POC PR #66 also validates setup/retrieval bodies against a separate transitive subset of the already pinned stable Search contract, with no network. JSON Schema checks do not establish Swagger discriminator/service acceptance.
