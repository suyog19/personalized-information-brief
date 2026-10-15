# Cluster 2 historical review correction and evaluation

Date: 15 October 2026. Source revision: `38c65159bd8ae404a285b8f25251c26ed2ec47c7`.
PR [#84](https://github.com/suyog19/personalized-information-brief/pull/84) remains
unmerged at `bbb68d1`. This correction, verification and report are local only.
No push, hosted CI, FULL run, deployment, IAM grant or main-branch change occurred.

## Cause and minimal correction

The [previous continuation](cluster2-catalogue-correction-and-continuation-2026-10-15.md)
exposed an asymmetric review input. Research received authorized prior findings,
uncertainties, limitations/unresolved questions, observation dates, source/rights
attribution and previous published briefs. Independent review received current
observations, the proposal and the current investigation's action log only.
It could not check an accurate assertion about what earlier research had reported.

`ResearchExecution` now passes its existing `context.historical_context` directly
to `ResearchReviewer.review`. It does not select different evidence or introduce
a second history assembler. The same owner/tenant/tracking, rights, retention and
freshness checks remain in `ResearchHistory`. History is reassembled/fingerprint
checked around model calls and before publication; a changed or revoked context
blocks completion rather than being silently replaced.

Review version **independent-research-review-v0.2** adds that context as a separate
model-input field, distinct from current `observations` and `observed_history`.
Existing review instructions are retained, with one appended boundary clarification:
prior records can substantiate attribution of past reporting, including uncertainty
and times, but cannot prove current-world facts. Missing, fabricated, misleading or
stale historical attribution remains subject to the existing material criteria.
Historical references cannot enter current finding/observation issue-reference
fields as if they were current evidence.

The application computes a bounded historical-context digest and binds it into
the review input fingerprint. The v0.2 review record retains that digest; publication
storage checks it against the admitted Runtime snapshot under the existing owner/
tracking/run lock. A forged or mismatched history digest is rejected. A v0.2 run
cannot commit a downgraded legacy review. Legacy v0.1 records retain their original
serialized shape and fingerprints; no historical record or migration is rewritten.

Bounds remain three prior investigations and 24 KB per context record. Current
evidence closure, independent material/critical vetoes, composition, fidelity and
immutable final-brief persistence are unchanged. No Fulfilment Agent, mandatory
semantic pipeline, new workflow engine or additional execution authority was added.
CanonicalIntent and Agent #1 behavior remain unchanged.

## Unpaid verification

| Check | Result |
| --- | --- |
| Python 3.11 FAST | Ruff, formatting, mypy; **1,036 passed**, two existing Pydantic warnings; Development corpus inspection: 34 |
| New historical review unit coverage | **7 passed** |
| PostgreSQL/Dapr recurring workflow, research storage/history and final-brief integration | **33 passed** in 67.43 seconds |
| Existing on-demand Runtime journeys | **4 passed** in 63.01 seconds |

New positive coverage checks that exact prior findings, brief content, timestamps,
source attribution and uncertainty reach independent review separately from current
evidence. Negative coverage includes fabricated prior reporting, erased historical
qualifications, stale-to-current promotion, historical-only current citations,
changed/removed history, duplicate/oversized context, forged commit bindings and
legacy-review downgrade. Material objections still veto a false ACCEPT label.

The adverse semantic responses in unit tests are explicit fixtures: they establish
input and veto behavior, not real-model adversarial accuracy. No evaluation criterion
was weakened and no reviewer change was made during the paid continuation.

Representative commands:

```text
python scripts/verify.py fast --part python
python -m pytest tests/unit/test_research_historical_review.py -q
python -m pytest tests/runtime/test_recurring_fulfilment_workflow.py tests/integration/test_integrated_research_storage.py tests/integration/test_research_history_context.py tests/integration/test_final_briefs.py -q
python -m pytest tests/runtime/test_integrated_research_workflow.py -q
```

Integration used the owned disposable PostgreSQL/Dapr environment, synthetic models
and no provider credentials. No frontend code changed; no new browser run is claimed.

## Bounded semantic continuation

The owner authorized continuation under the existing USD 5 ceiling. The new
segment used a separate ledger, new immutable programme and an isolated clone of
the previous study database. Original ledgers and failed outputs remain unchanged.
The earlier successful correction-subscription first occurrence was retained as
history; it was not needlessly repeated. The withheld second occurrence was
re-evaluated under a new schedule/run identity, followed by the four unrun cases.
Its old terminal occurrence, rejection and accounting were not reopened or replaced.

The frozen expressions, accepted synthetic canonical snapshots, source texts,
expected outcomes, per-investigation USD 0.50/eight-call limits and model configuration
were retained. No planning re-evaluation, paid search or network source fetch was
added. Source data were the previously approved synthetic bulletin snapshots.

The segment cap was USD 2.50 and forty model calls. With prior settled spend of
USD 0.233738, maximum possible cumulative exposure was USD 2.733738, below the
USD 4.20 execution cap and overall USD 5 ceiling. Unknown charges would retain their
reservations. The protected USD 0.80 contingency was never released.

Execution used Python 3.11, the existing ResearchExecution/RuntimeService worker
entry, and real DEV PlatformIAM checks for the established owner via the approved
workload role. This remains a semantic study over synthetic accepted snapshots,
not Agent #1 acceptance or a real-hour scheduling/production uptime test.

Model: `gpt-6-sol`, Standard/default service tier, `store=false`, explicit mode with
no cache-write breakpoints and zero SDK retries. The production ResearchReviewResponse
wire schema is unchanged and its hash matches the original preflight. Model prompt,
schema, input and source versions/hashes, provider IDs, calls and programme receipts
are retained. The tariff is USD 2/M input and USD 10/M output tokens, verified in the
[official model documentation](https://developers.openai.com/api/docs/models/gpt-6-sol).

## Observed longitudinal outcomes

| Case | Result | Cost USD |
| --- | --- | ---: |
| Correction occurrence 2, re-evaluation | Passed; fresh 43 +/- 2, correction from 42, prior brief inspectable, historical reporting distinguished from current evidence; final brief published | 0.052428 |
| Unresolved calibration occurrence 1 | Passed; bulletin reports 17; calibration unreported; PARTIAL/QUALIFIED with unresolved question and limits preserved; final brief published | 0.045680 |
| Unresolved calibration occurrence 2 | Passed; fresh 18; prior 17 treated as historical; calibration remains unresolved in research and final brief; final brief published | 0.058284 |
| Stale context occurrence 1 | Passed; fresh provisional 9, with point-in-time/verification limits; final brief published | 0.043732 |
| Stale context occurrence 2 | Passed; fresh provisional 11; obsolete 9 not treated as current evidence; final brief published | 0.048934 |

All five runs produced final briefs through the existing independent review,
composition/fidelity and immutable persistence path. The evaluator and researcher
received identical historical-context payloads in every case, including empty
context for first occurrences. Stored v0.2 history digests matched the Runtime
snapshots. All five CanonicalIntent comparisons were unchanged. The driver paused
after each outcome for inspection of the retained research, review, composition
and fidelity outputs before proceeding.

In the correction re-evaluation, the evaluator explicitly verified that the earlier
published brief reported 42 +/- 2. In the second calibration occurrence it identified
the earlier run and observation time while keeping that report separate from the
new 18-unit observation. In the final case it accepted 11 from fresh evidence and
the old 9 as obsolete. No further material semantic defect was observed.

These are new adaptive investigations; model proposals are not bit-identical to
the original withheld proposal. The earlier rejection remains evidence of the
original candidate. The successful first baseline occurrence was run under the
prior revision; this segment exercised all five outstanding cases at `38c6515`.

## Accounting and preserved evidence

| Receipt | Result |
| --- | --- |
| New model calls | 30, six per investigation; all completed and settled |
| New input / output tokens | 72,834 / 10,339 |
| Reasoning tokens | 2,164, included in output usage |
| Cached-input / cache-write tokens | 0 / 0 |
| This segment | **USD 0.249058** |
| Prior segments, unchanged | USD 0.233738 |
| Cumulative | **53 calls; USD 0.482796** |
| Outstanding reservations / unresolved exposure | **USD 0 / USD 0** |
| Duplicate paid operation/provider response identities | 0 |
| Paid search/source-provider calls | 0 |

PostgreSQL reconciles thirty model and five zero-cost synthetic inspection receipts
to USD 0.249058 and five new final briefs. Costs use recorded token usage and the
bound tariff; no provider invoice is asserted. Original evidence directories and
ledgers are digest-checked. New raw evidence, canonical comparisons, role inputs,
outputs, versions, run/occurrence/brief associations, programme settlement and the
database snapshot remain in ignored `local-dev-private/cluster2-historical-review-20261015/`.
Raw records include owner attribution and must not be committed wholesale.

## Remaining acceptance risks

The observed review-input defect is corrected, and the paused Development study is
complete. This small synthetic sample is not broad semantic-reliability evidence.
Live-model adversarial historical-fabrication testing, broader licensed real-world
source behavior, and Validation/Holdout promotion are not established by this study.
No sealed Holdout access or tuning occurred.

Independent cross-boundary human review, owner Cluster 2 functional acceptance and
latest-candidate hosted verification remain outstanding. Existing hosted green
checks are for `bbb68d1`, not this local revision. No push, CI, FULL or merge is
authorized by the unused semantic allowance. The capability workbook remains
unchanged and no acceptance is fabricated. Keep PR #84 unmerged pending the owner's
integration decision and the remaining agreed reviews/checks.
