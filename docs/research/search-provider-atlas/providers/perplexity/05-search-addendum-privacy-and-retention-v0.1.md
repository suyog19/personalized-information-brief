# Perplexity — Search API terms and data-governance constraints

> Dated investigation record. Consult the [final capability matrix](09-final-capability-matrix-v0.1.md) and [closure](12-first-pass-closure-v0.1.md) for reconciled current evidence and the sealed-tranche status.

**Checked:** 2026-10-10. **Evidence tier:** published provider legal terms (not negotiated account-specific agreement). Not legal advice. No API execution.

## Separate Search Addendum

**PPL-LEGAL-001:** https://www.perplexity.ai/en-GB/hub/legal/perplexity-api-terms-of-service-search (last updated 2025-09-22; checked 2026-10-10).

Perplexity explicitly distinguishes its **Search Services** from its other API products (including historically Sonar). The Search Addendum states:

1. General API obligations such as zero-data-retention commitments **do not automatically extend to Search Services** unless explicitly set forth for Search.
2. Search Data consists of **Input and Output**. Perplexity reserves the right to retain, copy, distribute and use Search Data for lawful business purposes including product development and improvement.
3. Search Data is not classified as Customer Confidential Information under the addendum, with a limitation on publicly associating it with the customer.
4. Customers must **not submit Personal Data as defined by the DPA** to Search Services without **Perplexity's explicit written authorization** (authorization under a different underlying agreement does not automatically count).
5. Schedule 1 defines /search results as public-web-derived titles, URLs, snippets and metadata, and states the customer does not own Search output. This is NOT a contractual blanket right to persist or redistribute third-party result bodies.

**PPL-LEGAL-002:** https://www.perplexity.ai/en-GB/hub/legal/perplexity-api-terms-of-service (checked 2026-10-10).

The general API terms include other commitments about model training and customer output ownership, but applying them to /search without the separate Search Addendum would be incorrect.

## Practical implications for Atlas verification

- Future POC inputs should be synthetic/non-personal. No user CanonicalIntent, personalization data, emails, histories or names from PII should be sent to /search absent a separate rights/authorization analysis.
- Evidence publication must not assume full provider result ownership. Preserve non-sensitive factual operational metadata, provenance, permitted links and authored observations. Store verbatim result text only if rights/license permit.
- Obtain account-specific Search agreement/retention rights and clarify what “Personal Data” covers for derived personalized queries **before any production integration decision**.
- A general claim like “Perplexity API is ZDR” would be materially misleading for Search under these published terms.

## Verification gaps

The public terms do not resolve whether an individual customer's separate order form or written permission changes these restrictions. They also do not establish a general retention time for every /search input/output type. No account entitlements, actual data handling or contractual amendment was inspected.

This documentation introduces no new budget and no provider requests.
