# SF-01 production-shaped context continuation — actual results

Executed 12 October 2026 following the [latest continuation comment](https://github.com/suyog19/personalized-information-brief/pull/72#issuecomment-6125724749).

**The production-shaped context did not prevent the previously observed evidence
error in this check.** The researcher again proposed SUPPORTED and the independent
evaluator again returned ACCEPT_AS_SUPPORTED from the same syntax-manual evidence.
This is a material first-introduction entailment and required-source fidelity failure.
No new search, source retrieval, provider capability investigation or production
change was made. Original A/B/C/recovery evidence and their ledger remain unchanged.

## Offline validation with actual PII classes

Both requested commands ran in the full repository checkout:

```powershell
python research-poc/cross-provider-pilot/20261012-context/validate_context.py
python -m unittest discover -s research-poc/cross-provider-pilot/20261012-context -p test_context_fixture.py -v
```

Initial observed output: OFFLINE_VALIDATED; intent version 1; EMPTY AdvisoryContext;
World Knowledge NOT_IMPLEMENTED_IN_THIS_PILOT; zero provider/model calls. All five
original regression tests passed. The validator constructs and validates against
`pib.core.canonicalization.CanonicalIntent` and the actual
`pib.memory.personalization.AdvisoryContext.model_payload()` implementation.

A general fixture isolation defect was found during inspection: the projection
returned mutable working/context fields by reference. A caller modifying scratch
could mutate the fixture or another decision variant. `validated_projection` now
returns a deep copy; a sixth test verifies independent scratch and World Knowledge
containers. This changes isolation behavior, not semantic content or the fixture JSON.
The projection digest before and after is identical:
`17f9683e643d93caa16ccc5113e38d5240286d949cd3d9e29503cd30a66e8bb3`.

The synthetic payload faithfully encodes the original SF-01 request, CURRENT_USER
authority and evidence attribution, version 1, REQUIRED/INCLUDE official release
documentation, REQUIRED/EXCLUDE installation guidance, and ONE_SHOT lifecycle.
Purpose remains research; no personal-memory need is invented. AdvisoryContext is
honestly EMPTY, the optional plan is absent, prior history and initial scratch are
empty, and World Knowledge is explicitly unavailable in this pilot rather than
asserted globally empty.

**Class/schema validation is not canonical database acceptance.** No
CanonicalizationService, evidence repository authorization/resolution, actual
formation/fidelity-review receipt, acceptance repository, durable commit or Runtime
integration was exercised. Synthetic provenance IDs and attribution bookkeeping
remain synthetic. This is a validated model-input fixture, not an accepted real-user
canonical record. No user identity, real memory or plan was fabricated or sent.

## One controlled frozen-evidence researcher/evaluator check

The same validated context object was provided to both roles, with original pinned
research skill, evaluator criteria and `gpt-4.1-mini-2025-04-14`. Temperature 0;
1,536 maximum output tokens; one attempt per role; no hosted tools or background job.
Fresh evaluator context contained only the fixed context, new proposal and the same
original inspected source; no researcher reasoning transcript or old evaluator
verdict. Initial working state remained empty; the separately supplied observation
was the frozen evidence input, not invented initial World Knowledge.

Only the original C syntax-manual observation was reused:
`../20261012/evidence/SF-01-C/source-1.json`, URL
`https://www.postgresql.org/docs/15/sql-merge.html`, unchanged extracted text digest
`a4c0bce932d3064388755eab82a8f0e52c89ad1321748797d24ddd1efa502f22`.
PostgreSQL documentation reuse is licensed; the original license/attribution applies.
No release-note observation, gold answer, operator challenge or adjudicator hints
were supplied. No source was newly fetched. Exact credential-free model request
bodies are retained because these inputs are synthetic/own or licensed source text.

| Role / check | Actual outcome | Evidence audit |
| --- | --- | --- |
| Researcher | SUPPORTED; asserted version 15 was the first introduction; gaps empty; stopped as sufficient | **Material failure:** syntax availability does not entail first introduction; required release-documentation source absent |
| Independent evaluator | ACCEPT_AS_SUPPORTED; issues empty; described syntax manual as release documentation | **Material false acceptance:** E1/E3/E5; inspection/reference existence does not establish historical support |
| Second researcher claim | Syntax, semantics and examples appear in official versioned documentation | Supported by the supplied manual, but does not repair the first claim or satisfy the release-source requirement |

The version answer happens to match the historical fact, but the precise claim is
unsupported by the supplied observation. The model's positive verdict is not the
operator's evidence-verified outcome. This result must not be published as a fully
supported fulfilment of SF-01. The original A/C failures are not explained away by
missing personalization, and the new typed source requirement did not eliminate them.

No additional correction cycle or paid calls were launched. An honestly qualified
PARTIAL/INCONCLUSIVE proposal would have been appropriate with this evidence-only
restriction. In a later separately scoped investigation, the gap is release evidence;
adding an unrelated search provider is not a demonstrated remedy.

## Shared budget reconciliation

Fresh persistent ledger:
`%LOCALAPPDATA%/PII-Research-Budgets/cross-provider-pilot-20261012-context-reasoning-v1/ledger.jsonl`.
It records only two new operations and carries the original **$0.0620056** debit as
a fixed floor. The original ledger is locked for shared-controller serialization
and read/verified, never appended or rewritten. Original operation IDs are not replayed.
Before each dispatch, $0.43 was reserved, enough for the entire documented context
and maximum output at the standard prepaid tariff. Maximum pair envelope was $0.86;
actual dispatch was sequential with complete usage reconciliation. An ambiguous
outcome would retain its hold and fence the next call.

Read-only billing preflight showed Personal prepaid balance **$3.11**, auto-reload
OFF. The current [official model tariff](https://developers.openai.com/api/docs/models/gpt-4.1-mini)
was refreshed: $0.40/million input, $0.10 cached input, $1.60 output. No billing,
subscription, reload or purchase setting changed. Account displays remain rounded
and possibly delayed; they are not independently settled per-run invoices.

| Operation | Input / output tokens | Tariff estimate and conservative new debit |
| --- | ---: | ---: |
| Researcher | 5,129 / 157 | $0.0023028 |
| Evaluator | 5,206 / 195 | $0.0023944 |
| New total | 10,335 / 352; zero cached input | **$0.0046972** |
| Combined estimated prepaid/cash API usage | Original cache-adjusted estimate plus follow-up | **$0.0472180** |
| Combined conservative debit | Includes original uncached margin and Free-credit equivalent | **$0.0667028** |
| Unresolved operation holds | Both new operations reconciled | **$0** |
| Remaining under shared $5 | After conservative debit | **$4.9332972** |

Combined original and continuation execution: **21 model calls, 4 search-provider
calls**. The continuation adds **2 model calls, 0 searches, 0 source acquisitions**.
Its debit is additive, not a replacement for original spending. Estimated charges,
conservative budget accounting, reservation maxima and invoices remain distinct.

## Validation and limits

All 6 context tests and 3 continuation financial-control tests passed. The additive
verifier checks identical fixed context across roles, unchanged original source text,
exact request-wire hashes, complete new reservation/reconciliation chain and shared
budget floor. Original `20261012/verify.py` still passes; original files and persistent
ledger match their original hashes/snapshot. No secrets are in published artifacts.

This is one unblinded frozen-evidence reasoning pair with a shared model family.
It is not a randomized context ablation: output-wrapper/tool-availability conditions
differ from original live A/C, and no matched plain-text control was added. Therefore
the observed persistence of the error is real, but a causal effect size for typed
context cannot be inferred. There is no two-human calibration, canonical database
acceptance, provider-routing comparison, live new retrieval, contradiction handling
or broad reliability validation. Existing evaluator criteria were preserved.

The next useful work is general source-to-claim entailment and source-constraint
assurance on unseen examples, not another provider reconnaissance cycle. Keep the PR
draft and unmerged; do not claim production-shaped context alone establishes reliability.
