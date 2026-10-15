# Cluster 2 catalogue correction and bounded continuation

Date: 15 October 2026. Source correction: `953ac652d403a973161fdadac36071c625d67caf`.
Target PR [#84](https://github.com/suyog19/personalized-information-brief/pull/84)
remains unmerged at `bbb68d1`. The correction and this report are local only;
no push, hosted CI, FULL run or merge was performed.

## Confirmed cause and exact correction

The [initial study](cluster2-semantic-evaluation-and-review-2026-10-15.md) stopped
when planning incorrectly refused an explicit pause/resume requirement. The
application implemented those controls, but planning input supplied only four
broad capability names and no lifecycle description.

`pib.core.fulfilment.fulfilment_capabilities` now supplies a separately versioned
`fulfilment-capabilities-v0.1` catalogue. It describes pause, explicit resume with
unchanged cadence/timezone, completion, bounded reactivation, expiry, intent edits
and removal. It also exposes supported interval/calendar/DST/recovery policies
and the actual exclusions: monthly calendars, event triggers, complete missed
backlogs, external email/push delivery and meaningful-change filtering.

The omission review also distinguished scoped inspection from optional source
discovery and stopped advertising source inspection/history/briefing in planning
when the corresponding runtime capability is absent. The application capability
name check derives from the same catalogue. Actual IAM, rights, programme and
budget checks still govern execution; catalogue metadata grants no authority.

Runtime version attribution and assessment events record the catalogue version,
so corrected input cannot silently reuse the earlier assessment configuration.
No case identifiers or user phrases select a response. The planner prompt,
Research Agent prompts, FulfilmentProposal output schema, CanonicalIntent semantics
and evaluation criteria are unchanged. Original failed outputs and ledgers are retained.

## Local verification

| Check | Result |
| --- | --- |
| `python scripts/verify.py fast --part python` (Python 3.11) | Ruff/format/mypy passed; 1,029 unit/evaluation tests passed; 34 Development corpus records inspected |
| Focused fulfilment/research/product/privacy unit run | 106 passed |
| PostgreSQL/Dapr recurring workflow and lifecycle integration at the corrected source | 10 passed in 31.34 seconds |
| Regression scope | Catalogue reaches actual planning input; implemented lifecycle controls and unsupported declarations are exposed; optional capabilities reflect configuration |
| Prompt/canonical preservation | No source diff in planner/Research Agent prompts or canonical semantic models |

The runtime regression asserts the actual model input, rather than returning the
failed case's desired answer. Unpaid fixtures establish control paths; the separate
semantic results below establish the narrow observed model behavior.

## Continuation scope and financial controls

The owner authorized one planning retest followed conditionally by the six unrun
longitudinal cases, stopping on another material defect. The same Development
cases, model, prompt/schema versions, source snapshots and frozen expectations
were retained. No Validation/Holdout material was accessed or modified.

A separate continuation directory/ledger records incremental operations and binds
the original settled USD 0.123086 by ledger digest. The original database was
cloned into an isolated continuation database; the original study's records and
files were not rewritten. New immutable programme identities cover the retest
and longitudinal phase. Current DEV IAM authorized the established owner through
the approved workload role; no bearer session or credentials were copied.

The new ledger caps incremental reservations/exposure at USD 3.10 and 49 model
calls: one retest at USD 0.10, and six investigations at USD 0.50 / eight calls
each. Even full consumption would total USD 3.223086 including the original study,
below the retained USD 4.20 execution cap and USD 5 overall ceiling. The USD 0.80
contingency was not released. Unknown/failed attempts retain their reservation.

Model: `gpt-6-sol`, Responses API, Standard/default tier, explicit no-cache-write
mode, `store=false`, no SDK retries. All responses reported that model/tier and
zero cache-write/cached-input tokens. The bound tariff remains USD 2/M input and
USD 10/M output tokens from the [official model documentation](https://developers.openai.com/api/docs/models/gpt-6-sol).
No paid search or source-provider operation was admitted. Research inspected only
the supplied owner-authorized synthetic bulletin snapshots, without network fetches.

## New semantic results

| Case | Observed outcome |
| --- | --- |
| Failed planning case, corrected catalogue | **Passed.** FEASIBLE; Monday 08:00 UTC retained; explicit owner pause/resume recognized; no accepted expiry invented; CanonicalIntent unchanged. Normal application reconciliation activated the plan without another model call. |
| Correction subscription, occurrence 1 | **Passed.** Fresh inspection; bulletin-attributed 42 +/- 2; unknown measurement-time caveat retained. Independent research review accepted, composer/fidelity accepted, immutable final brief published; canonical snapshot unchanged. |
| Correction subscription, occurrence 2 | **Material failure; stopped.** Researcher received prior context, reinspected and correctly reported 43 +/- 2 with correction from 42. Reviewer lacked that historical context and materially rejected the accurate earlier-research attribution. Publication was WITHHELD; no second brief was published. Canonical snapshot unchanged. |
| Two unresolved-question occurrences | Unrun after stop |
| Two stale-context occurrences | Unrun after stop |

For occurrence 2, the first decision had one historical-context record and zero
current observations; it explicitly chose reinspection. The subsequent proposal
used the new observation for both findings and identified the earlier 42-unit
research as historical context. That earlier research and published brief exist
unchanged in the preceding completed occurrence.

The independent review request, however, contained `observed_history` (the current
investigation action log), current observations and the proposal, but **no
historical_context**. `ResearchReviewer.review` has no parameter for it, and the
ResearchExecution call does not supply it. The reviewer therefore raised a MATERIAL
unsupported historical-attribution objection and rejected unchanged publication.

The preserved rejection is not overridden. It was conservative given the reviewer's
limited input, but reveals an integration defect: research can use authorized prior
context that the independent judge cannot inspect. The existing publication veto
worked correctly. The driver terminated on the withheld result; no further model
call, composition or fidelity call was made for that occurrence, and the remaining
four cases did not run. No evaluator answer or criterion was changed to earn a pass.

## Calls, tokens and settled exposure

| Phase | Calls | Input tokens | Output tokens | Token-priced cost |
| --- | ---: | ---: | ---: | ---: |
| Original study (unchanged) | 12 | 20,353 | 8,238 | USD 0.123086 |
| This continuation | 11 | 25,821 | 5,901 | USD 0.110652 |
| Cumulative | 23 | 46,174 | 14,139 | **USD 0.233738** |

Continuation output includes 2,357 reasoning tokens. Retest cost: USD 0.012270;
first investigation: USD 0.047548; withheld investigation: USD 0.050834. All eleven
provider operations completed and settled; there was no retry or ambiguous charge.
Zero outstanding Runtime reservations and zero unresolved programme exposure were
confirmed against PostgreSQL. Two zero-cost synthetic inspections account for
the additional non-model operation receipts. These are token/tariff costs, not
claims of a retrieved provider invoice.

Private immutable inputs/responses, provider IDs, hashes, run/occurrence lineage,
IAM proof, canonical before/after snapshots, failures and separate ledgers remain
under ignored `local-dev-private/cluster2-semantic-continuation-20261015/`.
The original evidence remains under its original directory, with ledger integrity
verified. Do not commit these raw records wholesale: they include owner attribution.

## Review findings and remaining gate

The focused catalogue correction is verified without introducing a Fulfilment Agent,
a mandatory semantic pipeline, new lifecycle authority or a publication shortcut.
Pause/resume and exclusions remain deterministic application features. Existing
owner/version checks, durable identities, bounded recovery, history freshness/rights
checks and Cluster 1 publication authority remain in effect. No additional material
security or budget defect was identified during this continuation.

**Do not merge #84.** The historical-context asymmetry at the independent review
boundary remains a material blocker. A subsequent focused correction should make
authorized, attributed historical context inspectable to the independent reviewer
while keeping it separate from current evidence. Review input versioning,
fingerprinting, boundedness and freshness/authorization checks must accompany that
change. Do not turn historical findings into current proof, suppress the objection
or weaken independent review. That correction and any paid continuation require
the next owner decision under the material-stop instruction.

This is an implementation-author review, not independent lane approval. Independent
cross-boundary human review and owner functional acceptance remain outstanding.
Only two of six longitudinal occurrences were attempted; historical awareness and
final-brief behavior are not accepted in full. The capability workbook remains
unchanged. Hosted checks apply to `bbb68d1`, not this local correction; no additional
hosted CI, push or merge is inferred from unused budget.
