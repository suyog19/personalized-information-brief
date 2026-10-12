# Pricing, privacy and account constraints

Checked 2026-10-10; no account access or settings changes. Numeric tariffs are DOC,
not measured invoice evidence. See [admission tariff snapshot](sources/pricing-admission.json).

| Operation | Published credits / other price |
| --- | --- |
| Search basic/fast/ultra-fast | 1/request; fast modes beta |
| Search advanced | 2/request; automatic parameters may upgrade depth |
| Extract | 1 basic / 2 advanced per five successful URLs; failures uncharged |
| Map | 1 per ten successful pages; 2 with instructions; failed request uncharged |
| Crawl | Mapping + extraction charges; instructions increase mapping component |
| Research | mini 4–110; pro 15–250 per request; dynamic within published boundaries |
| Feedback | Free, still a write/improvement side effect |
| x402 | Advanced Search $0.01 USDC on Base; payment handshake/refund assertions unexecuted |

Free allocation 1,000/month; PAYGO $0.008/credit after plan allowance. Paid plans:
4,000/$30; 15,000/$100; 38,000/$220; 100,000/$500; Enterprise negotiated.
Credits reset monthly. No purchased plan, top-up, payment consent or new cash authority.
Reservations round success buckets upward and never recycle holds on zero usage:
cross-request accumulation may return usage=0 before a threshold. Optional Search
topic/image/answer flags have no separately published surcharge in captured tariff;
that is not measured billing. Search/Research failed/retried/partial-job billing is
not fully specified; a retry may be another charge.

Limits: development 100 RPM; production 1,000 RPM and paid/PAYGO eligibility;
Crawl 100 RPM; Research create 20 RPM (polls ordinary limits); Usage ten per ten
minutes. 429/Retry-After can vary; workbench stops rather than auto-retries.
Keyless quota magnitude is unpublished in captured page; account key takes precedence
over keyless header. Paid Logs, Enterprise keys/org-owner reporting and negotiated
ZDR/DPA are not confirmed account entitlements.

The operative [Platform Terms](https://www.tavily.com/terms), updated **May 4, 2026**,
and [Privacy Policy](https://www.tavily.com/privacy), updated **November 24, 2025**,
were inspected by section. Terms 3.2(x) restrict third-party performance disclosures:
obtain permission before publishing live analysis. Sections 6.5/6.7 permit AI-service
training/retention and third-party processing; 8.2 prohibits specified sensitive inputs.
Sections 9.1–9.2 reserve input ownership while granting broad use/improvement rights;
9.4 treats feedback as nonconfidential with a perpetual license. Output is excluded
from Services ownership; third-party content rights are not granted by that distinction.
Sections 4/14 address fees, termination and lost access, without task deletion guarantees.
Privacy 2.1 permits query improvement and possible index-provider transfer; 3 gives
purpose-based retention, not a Research TTL; 5 addresses international processing;
7 describes subject-rights requests. These standard provisions require account-specific
contract review. FAQ ZDR marketing and Feedback's conditional ZDR wording do not override
them or establish all-product ZDR. Trust portal returned 403; DPA, subprocessor list,
region guarantees and deletion SLA remain unavailable/unconfirmed.

Security decisions for this workbench: synthetic non-personal queries; owned file
attachments only; no user/session identity transmission; no URL/CLI/body credentials
in evidence; no OAuth account selection or key administration. Public wire responses
must be projected to permitted facts; no third-party articles/image bytes/reports
committed. Performance disclosure permission and output/source reuse must be resolved
before public live bundles. Private raw retention also requires a lawful basis and
retention schedule. A source being accessible does not grant republication rights.

The x402 rail is a separate wallet/payment capability, not ordinary free keyless
access. EIP-3009 exact USDC authorization, x402 v2 payment headers and settlement
receipt are documented; no signing, 402 probe, refund test or pricing endpoint call
was made. Additional wallet/gas/refund operational exposure requires separate approval.

Sources: [credits](https://docs.tavily.com/documentation/api-credits),
[rate limits](https://docs.tavily.com/documentation/rate-limits),
[Feedback](https://docs.tavily.com/documentation/api-reference/endpoint/feedback),
[x402](https://docs.tavily.com/documentation/machine-payments/x402),
[FAQ](https://docs.tavily.com/faq/faq).
