# CP-01 observed execution — 12 October 2026

**C executed; result INCONCLUSIVE. No balanced comparison was completed.** The
bounded research loop exhausted its 14 researcher calls without a finish action.
The runner recorded an explicit deterministic INCONCLUSIVE fallback, not a
researcher-authored comparison. The independent evaluator recommended INCONCLUSIVE;
the experimental gate denied fully supported eligibility. No publication occurred.

Executed the [owner's handoff](https://github.com/suyog19/personalized-information-brief/pull/72#issuecomment-6127028133)
from PR head `0542487`. This is an actual PII-shaped adaptive research experiment,
not a provider feature inventory or an API-key/OAuth implementation assignment.
Admission prerequisites passed; the outcome is a bounded research failure rather
than a claim that all live work was blocked operationally.

## Fixed context, implementation and admission

The original CP-01 expression, CanonicalIntent-shaped version 1 and all six REQUIRED
dimensions were preserved. Actual `CanonicalIntent` and `AdvisoryContext` validation
passed. AdvisoryContext was EMPTY; no memory, fulfilment plan, World Knowledge or
prior history was fabricated. Schema validation is not actual canonical database
acceptance. Validator projection digest remained
`e0cbe4b0ee066eed0d354563fc5e62e0cc67be2838b0a776f4d40b3981177186`.
The run additionally pins its transport serialization digest in `result.json`.

`run_cp01.py` constructs input with `validate_cp01.model_projection()`, supplies the
unchanged research methodology and evaluator, and reuses isolated stdlib HTTPS,
model transport and durable ledger utilities. It does **not** call the original
plain-text/PostgreSQL-only `run_research()` unchanged. Model:
`gpt-4.1-mini-2025-04-14`, temperature 0, 1,536 output-token maximum, `store=false`,
no hosted tools, automatic retries, managed jobs or new provider integration.

`preflight.py` additionally checks all six prepared count/recovery maxima; previously
it checked only the search count. The prepared template `admission.json` remains
PREPARED_NOT_ADMITTED, preserving its fail-closed tests. The actual additive
`execution/admission.json` records fresh read-only account checks, rights boundaries,
masked local credential correspondence, model/tariffs and SHA-256 pins. Runner
checks this live admission before every billable call, verifies it is recent,
checks exact pins/credential correspondence, rechecks prior ledger bytes/holds and
uses durable worst-case reservations. Mask matches are not cryptographic full-key
account identity proof; no credentials were exposed or committed.

Account preflight: OpenAI Personal $3.10, auto-reload OFF; Perplexity $4.95,
auto-refill Disabled; Firecrawl 974 Free credits, no active subscription/card,
Smart Upgrade unchecked. Standard model
[tariff](https://developers.openai.com/api/docs/models/gpt-4.1-mini): $0.40 input,
$0.10 cached input, $1.60 output per million tokens. Standalone Perplexity web
[Search](https://docs.perplexity.ai/docs/getting-started/pricing): $0.005/request.
Firecrawl [web-only Search](https://docs.firecrawl.dev/features/search) was eligible
at two Free credits per request, with the prior conservative $0.010 equivalent;
it was not called. No billing setting, purchase or subscription changed.

The source catalog provided separately admitted host/path **classes**, not specific
source URLs: GitHub Docs, Google Developers pages with page-specific CC BY notices,
and IETF RFC originals with copyright/BCP 78 notices. Rights are documented in
`ATTRIBUTION.md` and checked before source retention. Other hosts, redirects,
queries/fragments and invalid public HTTPS paths are denied. Search metadata is
discovery only; snippets/descriptions/images were omitted. The adjudicator file
was first inspected by the operator **after** the completed run, never seeded into
the researcher, evaluator or tool instructions.

## Genuine research actions and contributions

14 real researcher decisions: **4 Perplexity searches + 10 inspect actions**.

- Broad comparison search; three attempts at nonadmitted Requestly/nhimg sources.
- Another broad comparison search; Axway and Aembit attempts denied. The researcher
  incorrectly described Axway as admitted despite the supplied host boundary.
- Directly selected `https://datatracker.ietf.org/doc/html/rfc6749`, then selected
  the same URL again. Both succeeded; exact text hashes are identical.
- Broad API-key risk search; another nhimg and an SCWorld source denied.
- A final search filtered to Microsoft/Cloud Google/Okta/Auth0 domains, outside
  the admitted classes. Its Google Cloud candidate at `docs.cloud.google.com`
  was denied; admission of `developers.google.com` did not authorize that host.

Every denied host attempt stopped before source acquisition. These are eight
**not-admitted-in-this-experiment** dispositions, not universal claims of unlawful
access. A source's apparent relevance does not establish acquisition/retention
rights. The source choices/queries were actual model decisions; no forced provider
order, second-provider requirement, preferred URLs or answer seed was supplied.

Perplexity produced candidates; **no search result became evidence by itself**.
Direct inspection produced two observations of **one unique original document**.
The second inspection's verified marginal evidence gain was **zero**. Firecrawl
was never chosen; no complementary-provider benefit or provider winner is measured.
The source class boundary constrained discovery, but admitted sources were available
and the agent did not effectively use the supplied catalog to constrain queries.

Both 24,000-character prefixes include extensive navigation/table-of-contents text
and end at the start of **RFC 6749 §1.3.4**. Full unmodified acquired HTML is retained
with copyright/attribution for audit, but its unseen later sections cannot support
researcher/evaluator claims. The visible update links to later RFCs were not inspected.

## Six-dimension source audit

All six comparative dimensions remain unresolved; the following limited background
is not a finished comparison:

| Required dimension | Inspected basis and gap |
| --- | --- |
| Permission scope | §1 introduces OAuth token scope/lifetime; no API-key scope or concrete read-only permission evidence |
| User consent | §§1–1.3.1 describe resource-owner authorization; no API-key/provider-specific consent evidence |
| Revocation | §1 discusses shared-password revocation problems; no inspected token-revocation endpoint or provider guarantee |
| Auditing | No account/audit-log capability evidence |
| Operational complexity | OAuth roles/abstract flow are visible; no API-key operation evidence or comparative assessment |
| Failure/security risks | Introductory credential exposure and grant caveats are visible; API-key risks and modern security updates uninspected |

There are **zero final researcher claims** and no selected architecture/universal
winner. The deterministic fallback honestly exposes incomplete work. It does not
fulfil the original comparison request, change that accepted request or manufacture
missing source support.

The unblinded operator audit flags the second RFC-inspection rationale's assertion
that it covers revocation mechanisms/auditing implications as overstated. A table
of contents is not the body of an inspected section. The evaluator correctly
identified missing API-key/comparison evidence and emitted three major issues,
but its own account of detailed access tokens, revocation possibilities and security
considerations also exceeds the supplied prefix. Some introductory OAuth facts are
supported; complete section 1.4/section 10 content was not supplied.

Recorded evaluator: **RECOMMEND_INCONCLUSIVE**. Gate: **not_a_fully_supported_outcome**.
This live case did not exercise a materially defective SUPPORTED proposal through
the new veto; that behavior remains covered by the unchanged frozen safety tests.
The gate cannot find unreported errors, and evaluator reliability is not established.

## Bounds, financial closure and comparisons not run

**19 charged operations:** 14 researcher + 1 evaluator OpenAI calls, 4 Perplexity
Search requests; **0 Firecrawl calls**. No retries or unresolved holds. Model calls
each reserved $0.43 before dispatch (whole documented context-window worst case),
then reconciled returned usage at the pinned tariff. Source inspections are direct
unpaid HTTPS; two succeeded, eight host-denied attempts acquired no source text.

| Accounting | Observed |
| --- | ---: |
| Input tokens (includes cached) | 124,354 |
| Reported cached input tokens | 93,184 |
| Output tokens | 1,789 |
| New cache-adjusted model estimate | $0.0246488 |
| Four Search requests | $0.0200000 |
| New estimated prepaid/cash usage | **$0.0446488** |
| New conservative debit (cached input at full rate) | **$0.0726040** |
| Previous immutable conservative floor | $0.0785380 |
| Shared conservative debit | **$0.1511420** |
| Remaining under original $5 | **$4.8488580** |
| Outstanding holds | **$0** |

Combined estimated prepaid/cash usage is $0.1037020. The additional $1 stage stop
and shared $5 cap were respected. End-to-end C loop plus evaluator: **34.618 seconds**
(excludes prior offline/account preparation and subsequent audit).

Postflight OpenAI displays $3.07 with reload still OFF; Firecrawl remains 974 Free
credits with Smart Upgrade off. Refreshed Perplexity UI still displays $4.95 and
$0.05 cumulative usage; it did not yet reflect the four completed Search requests.
The ledger conservatively books their $0.020 regardless of this lag/discrepancy.
Rounded/delayed UI meters do not settle invoices; full account identity and posted
invoice reconciliation remain unproven.

**A not run:** stage maxima of 14 researcher calls and four searches were exhausted.
**B not run:** an API-key evidence gap exists, but no remaining stage capacity admits
complementary investigation. Remaining dollars do not override count limits. No
targeted correction cycle ran. C alone cannot establish adaptive superiority over
single-provider access, nor a provider/strategy winner. **CX-01 not started**; this
comparison remains unevaluated as a completed research answer. The next general
problem to address is source-admission-aware research, usable bounded source
inspection and timely partial stopping, without weakening accepted intent or
claiming more provider reconnaissance will fix it.

## Verification and preserved history

Actual relevant tests: **53 passed** (18 CP-01, 14 decision safety, 6 original pilot,
9 context/financial, 6 calibration). Mocked runner tests validate boundary plumbing,
not semantic quality. Actual paid behavior is evidenced separately above.

`verify_cp01.py` passed exact request hashes, identical fixed role context, original
wire/prefix transformations, claim packet/gate consistency, prior ledger floor,
all operation IDs/usage closure, no holds and budget/count ceilings. Original SF-01,
fixed-context and calibration verifiers passed; decision-safety byte-preservation
checks passed. Credential and staged whitespace scans passed. No hosted CI success
is claimed. Reproduce without paid dispatch:

```powershell
python research-poc/cross-provider-pilot/20261012-cp01/validate_cp01.py
python -m unittest discover -s research-poc/cross-provider-pilot/20261012-cp01 -p 'test_cp01_*.py' -v
python research-poc/cross-provider-pilot/20261012-cp01/verify_cp01.py
```

The fresh permanent ledger is `cross-provider-pilot-20261012-cp01-v1` under
`%LOCALAPPDATA%/PII-Research-Budgets/`, with its own snapshot. All three prior
permanent ledgers match frozen snapshots byte-for-byte and were locked during
dispatch. Prior experiment evidence, reports, verdicts, inputs, methodology,
evaluator, safety gate, financial ledgers and metrics remain unchanged. No
production PII/Runtime/canonical contract changes or new dependencies. PR #72 stays
draft/unmerged; PR #71 is untouched. This failure is preserved, not relabeled as a
successful comparison or followed by unbounded reruns.
