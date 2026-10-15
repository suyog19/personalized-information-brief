# Cluster 2 — Recurring Fulfilment with Historical Awareness: Owner Functional Acceptance

**Accepted:** 15 October 2026 (IST)
**Target branch:** `sj-integrated`
**Decision authority:** Product owner, explicitly stated in conversation
**Status:** **ACCEPTED — development-stage functional scope only**
**Final correction:** [PR #86](https://github.com/suyog19/personalized-information-brief/pull/86), exact approved HEAD `eb3d2e21a72f8313fa0a76c737cfc20f86e9f8ed`.
**Integration:** PR #86 merged into `sj-integrated` at `651842d3b8d127b61786911a32f04d3c74d69c74`, confirmed against GitHub and the fetched integration branch. This repository closure does not claim a new DEV deployment or real-IAM retest of the correction.

## Accepted capability scope

| ID | Capability | Accepted assessment |
| --- | --- | --- |
| INT-06 | Full Intent Lifecycle | Complete for Cluster 2 development scope: pause/resume, completion, expiry, reactivation and version fences |
| INT-07 | Intent Feasibility Assessment | Complete for Cluster 2 development scope: semantic assessment with deterministic capability, permission and operating checks |
| FUL-01 | Adaptive Fulfilment Planning | Complete for Cluster 2 development scope: versioned accepted executable plans independent of planning Runtime retention |
| FUL-03 | Recurring Research Execution | Complete for Cluster 2 development scope: automatic accepted-cadence execution through the shared Runtime |
| FUL-05 | Recurring Execution Lifecycle | Complete for Cluster 2 development scope: durable occurrences, idempotent dispatch, bounded recovery and accounting |
| FUL-06 | Historical Research Context Assembly | Complete for Cluster 2 development scope: authorized historical findings, briefs, limitations, timestamps and evaluator context |
| FUL-07 | Cross-Capability Orchestration | Complete for Cluster 2 development scope: recurring research, independent evaluation and Cluster 1 publication |
| FUL-08 | Investigation History | Complete for Cluster 2 development scope: retained occurrence, investigation/review and brief lineage, including the approved PR #86 correction |

The [capability baseline](../product/pii-functional-capability-baseline.xlsx) marks these eight entries Complete for this explicitly accepted development-stage scope. Broader wording in the baseline does not extend acceptance to full World Knowledge, change detection, relevance, learning, external delivery, future clusters or production readiness. Other capability rows are unchanged.

## Acceptance evidence

- Cluster 2 implementation [PR #84](https://github.com/suyog19/personalized-information-brief/pull/84) merged at `3e3e16b6a55a38b03bd7cf4905f4dee796f0bd45`; accepted-plan lifecycle correction [PR #85](https://github.com/suyog19/personalized-information-brief/pull/85) merged at `d2045eea7965aea2c581fd098c86c8dfb3eb9928`. The real demonstration used `d2045ee` and migrations through 0021.
- **One real automatic occurrence:** 15 October 2026, **14:25 IST**, normal DEV IAM and scheduler dispatch, existing Research Agent/shared Runtime, one dispatch attempt, zero retries. No Research Now/internal manual start or synthetic DEV publication. Independent evaluator QUALIFY/QUALIFIED; Cluster 1 brief fidelity v0.3 ACCEPT with no objections; qualified final brief published at **14:26:43 IST**. Inbox retrieval, source citations and timestamps were inspected through the normal application.
- Content-free lineage: occurrence `occ_fd8b6c3c3f2022edbf2eeb1770e45511`; research `res_a822b15e7c8e0ce85a3c5662b4342e45`; final brief `brf_ace9bc2c4aa986a6469f2a90bb5ec480`. Private raw evidence remains outside tracked documentation.
- Normal UI pause/resume exercised accepted-plan durability across planning Runtime retention cleanup without another planning call. The disposable need was paused at **14:27:10 IST**; the second hourly occurrence was deliberately not executed under revised owner instructions. Both original recurring needs and the original configuration were restored.
- Cross-occurrence historical awareness was verified through longitudinal Development model evaluation and deterministic PostgreSQL/Dapr integration, **not two real-IAM occurrences**. Researcher/evaluator context identities matched; historical attribution was distinguished from current evidence; unresolved questions and observation timestamps were retained. The actual first occurrence correctly had empty prior context.
- PR #86 separates retained-history read authority from new-execution authority. Existing focused evidence: **133 unit tests and 40 PostgreSQL/Dapr tests**, including paused Workbench HTTP 200, denied execution/reservation and owner/tenant/revocation/removal/edit/expiry negatives. Ruff/format, mypy and onboarding checks passed. No new tests were run for this acceptance decision.

## Owner review/check exception

The owner explicitly approved exact-HEAD merge and a documented exception to the failed draft Foundation gate, skipped hosted tests and absent independent human cross-boundary review required by [CONTRIBUTING.md](../../CONTRIBUTING.md). Focused AI-assisted inspection is not independent human certification. The exception does not authorize bypassing GitHub protections, additional CI or a different implementation HEAD.

- PR #86 Foundation run `38712814080`: scope passed; FAST Python/web and INTEGRATION/browser skipped; gate failed at `test "$DRAFT" != true` with `DRAFT=true`. This is an expected draft guard, not a failed implementation test, and is **not green CI**.
- Onboarding run `38712813873`: repository integrity and diff checks passed.
- The initial normal exact-HEAD merge attempt was rejected with `Pull Request is still a draft`; that historical failure is preserved. The owner subsequently confirmed integration at `651842d3b8d127b61786911a32f04d3c74d69c74`. This closure does not relabel the original draft gate as green or independently certify the later merge procedure.

## Financial accounting and evidence preservation

| Scope | Model calls | USD |
| --- | ---: | ---: |
| Actual automatic investigation alone | 8 | 0.161908 |
| Cumulative acceptance authority usage, including formation/planning | 20 | 0.455292 |
| Separate existing unresolved reservation | — | 0.105736 |
| Total conservative acceptance exposure | — | **0.561028** |
| Separate completed Development semantic study | 53 | 0.482796 |

The investigation amount is included in cumulative acceptance usage. Development study expenditure is separate, with zero unresolved exposure. No new unresolved charge/reservation, paid search/source-provider call or new model call was incurred for this correction/closure. Recorded token/tariff accounting is not an independently reconciled provider invoice. The old reservation remains unresolved; acceptance does not settle it or release reserves.

Original failed evaluations, the failed CI assertion, local receipts, financial ledgers and immutable publication fingerprints remain preserved under their existing policies. Prior read-only receipts covered 269 indexed evidence artifacts and 121 DEV financial rows. No database reset, historical rewrite, retention extension or reconstruction of purged plans/material was performed.

## Explicit limits and retained risks

- PR #85's unexplained hosted **180-second first-brief timeout remains an open reliability concern**. Successful local repetitions and the actual automatic run do not establish that it was harmless or resolved.
- Corrected paused-history access has deterministic HTTP/PostgreSQL/Dapr evidence and PR #86 is integrated. Deployment/re-demonstration of that correction through real DEV IAM is not established by this closure. Edit/removal/expiry adverse paths rely on deterministic tests. Fresh reauthentication of this newly published brief was not demonstrated.
- The real programme/brief/raw-diagnostic deadline remains **15:48:13 IST on 15 October 2026**. Continued access beyond original authorization/retention is not promised. Do not reconstruct purged material; financial/control proofs and historical studies retain their own policies.
- This small Development sample is not broad semantic reliability, Validation/Holdout promotion, independent human security certification or production-readiness certification. Source-provider breadth, operational reliability and broader resilience remain outside this acceptance.
- No capability outside the eight accepted Cluster 2 entries is promoted. `main` is unchanged. No further research, paid calls or testing programme follows implicitly from this decision.

References: [retained-history correction](../implementation/cluster2-retained-history-read-correction-v0.1.md), [accepted-plan lifecycle correction](../implementation/cluster2-plan-lifecycle-correction-v0.1.md), [historical review and Development evaluation](../implementation/cluster2-historical-review-correction-and-evaluation-2026-10-15.md), [Cluster 2 implementation](../implementation/cluster2-recurring-fulfilment-v0.1.md). Earlier preparation reports retain their original pending-acceptance statements as historical evidence; this explicit owner decision supersedes those statements.
