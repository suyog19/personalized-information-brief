# Issue #226: bounded privacy screening during retained correction

This change is stacked on [PR #227](https://github.com/suyog19/personalized-information-brief/pull/227)
at `45961013d16b7d728c7c564117d17cc1065ffa7f`. #225 was implemented, locally
verified and passed exact-head Foundation/Onboarding before #226 started. Neither
PR is merged by this task.

## Before and after

Previously, authorized advisory context always caused retained correction admission
to return `PRIVACY_WRAPPER_CAPACITY_UNKNOWN`. Individual screening profiles existed,
but nested calls bypassed the correction Runtime envelope and their complete count
was not certified. The conservative refusal was correct.

The new optional contract derives a privacy slot for every possible remaining
substantive response. It admits correction only when the whole finite tail fits
existing authority. Standard context readers add zero model calls. Every actual
screen still applies the existing policy and technical filter, using the same
funded ModelPort through an enforced one-call dispatcher and durable child identity.
Opaque wrappers, insufficient authority and ambiguous charges still refuse.

The implementation reuses ResearchSequence, RemainingSequence, OutputCapacityPolicy,
ResearchBudgetOperations, DurableModelGateway and the existing PostgreSQL programme /
Runtime locks and provider ledger. Runtime adds a domain-neutral post-response child
binding because an unchecked parent response cannot be stored as successful merely
to make nested screening affordable. Its reservation remains intact while the
bounded child executes. No new service, table, migration, funding mechanism, semantic
stage or model role is introduced. The [contract](../contracts/research-correction-privacy-v0.1.md)
specifies the formula, enforcement, uncertainty and replay rules.

## Exact version mapping

| Component | Before | After |
| --- | --- | --- |
| Optional Research correction privacy | absent | research-correction-privacy:v0.1 |
| Runtime capability | absent | model-post-response-child:v0.1 |
| Scoped funded-ledger demand | absent | prospective-model-tail-v0.1 |
| Owner-scoped DEV admission | v0.1 / v0.2 | retained; explicit v0.3 adds the new pin |
| Research agent / decision / synthesis | v0.17 / v0.16 / v0.17 | unchanged from #225 |
| Task privacy policy | local-task-privacy-v0.2 / typed-task-privacy-v0.2 | unchanged |
| Privacy decision schemas | raw v0.1 / typed v0.2 | unchanged |
| OutputCapacityPolicy / RemainingSequence | v0.1 / v0.1 | unchanged |

`tests/fixtures/correction_privacy_versions.json` records complete synthetic raw and
typed privacy-request hashes independently captured from the #225 head, unchanged
instruction/schema hashes and capacity/sequence source digests. Tests compare the
new default routes to those exact legacy bytes. The new scoped route changes only
its admitted child operation identity and ordinary profile preparation. Root version
equality rejects silent cross-version continuation; old records remain readable.
An absent optional pin retains the observed historical privacy-capacity refusal.
No frozen rubric, corpus, baseline, historical receipt or original denial is changed.

## Deterministic evidence

New unit controls cover all optional finishing-role combinations, full token/cost
ceilings, nested parent reservation accounting, unused producer pruning, cold replay,
cache reuse, one-call enforcement, missing policy/pins and retry rejection. Existing
DEV admissions keep their original flags; v0.3 uses an explicit one-attempt profile.

Real isolated PostgreSQL tests cover admission, successful correction and fresh
review, calls/tokens/cost/steps/programme insufficiency, opaque wrappers, historical
refusal, stale consent/generation/source authority, orphaned financial exposure,
privacy DENY, unknown parent/child charges, successful and rejected replay,
concurrent child claims, owner/version fences and exact settled accounting. A funded
transport control matches each child receipt to exactly one content-free entry in
the existing LocalAcceptanceBudget ledger, including normal privacy-veto handling.
No existing ledger is reset; fixtures create exclusive new synthetic allowances.
Separate controls prove funded USD/call headroom must cover the entire tail before
correction, even when Runtime and programme headroom fit. Unit controls exercise
activity role quotas, expiry, unknown/malformed authority and an intervening spend
between lookahead and the dispatch lock, with no unsafe call or ledger amendment.

The positive PostgreSQL fixture uses its existing 500,000-token / 24-model-call /
USD 2 / four-step synthetic run limit, an admitted privacy profile of 56,000 input
bytes and 4,096 output tokens, one configured Composer/Fidelity attempt, and disabled
optional reference/audit repairs. The full remaining envelope is eight model calls
(four privacy), 456,960 tokens and USD 1.2416, plus one future step. A completed
synthetic run has 12 model receipts, two tool receipts, modeled USD 0.01716 and zero
remaining token/USD holds. Earlier original privacy screens remain in the funded
transport ledger rather than being retroactively added to Runtime usage. These are
scripted accounting amounts, not provider spending. Enabled extra finishing roles
retain their complete additional ceilings and may correctly make another programme
unaffordable; the unit matrix covers every optional-role combination.

The combined sanitized scenario uses a fictional current-status requirement and
an inspected measurement. Its investigation acknowledges the gap. An intentionally
invalid SUFFICIENT proposal is independently rejected. A funded, screened correction
retains the measurement/citation and explicit gap as PARTIAL, receives fresh QUALIFY,
and passes the existing Composer, Fidelity and durable publication checks. A second
scripted proposal asserts unsupported universal stability and remains WITHHELD after
fresh review. Honest initial partial and unchanged personalized Attention/gap refusal
controls ensure the new pin grants no sibling recovery authority.

Actual Dapr Workflow + PostgreSQL tests exercise qualified partial publication and
privacy-denied non-publication. Semantic choices and source/provider/privacy
responses are authored fixtures, not live-model competence evidence. The native
fixture starts its worker before scheduling, matching the existing worker contract.

Final local Windows Python 3.11.9 unit/evaluation/cloud run: 4,599 passed, 183
explicit platform skips and 27 passed subtests (351.53 seconds).
Linux Python 3.11.18 container PostgreSQL and real Dapr evidence is separate; no macOS
hardware acceptance is claimed. Ruff/format and Linux-target mypy pass. Latest-head
Foundation/Onboarding results and exact final test counts are recorded in the PR.

## Limits and independent review

No paid provider call, real case payload, deployment, running-demo amendment,
financial reserve release or merge occurs. Existing eligibility classifiers and
all material review/publication vetoes remain unchanged. Real-model synthesis and
correction quality still need separately approved semantic evaluation. Actual future
inputs, competing spend or authority changes may refuse after conditional admission.
Focused, opaque and separately unbounded recovery paths remain unavailable.

Cross-boundary review is recommended from Research Intelligence, Evidence /
Independent Evaluation, and Product / Platform reviewers familiar with Runtime,
privacy and financial accounting.
