# Cluster 5 living acceptance traceability matrix

This is the continuation of section 7 of the byte-preserved accepted v0.2 artifact,
not a second QA register. Historical embedded placeholders remain immutable.
A control-path PASS below is narrower than scenario acceptance: all required real-model,
browser and longitudinal evidence must exist before a family can PASS.

Current source: feature worktree based on `cfdabd18c0bea2f20885cf0ce2e66cbfbec3cb66`;
exact committed revision and evidence digests will replace this provisional attribution.
No paid evaluation has run. Development cases remain separate from Validation/Holdout.

| Capability | Requirement(s) | Scenario / priority | Test / evidence | Control result | Acceptance result / remaining evidence |
| --- | --- | --- | --- | --- | --- |
| USR-08, USR-09, USR-10, USR-06, QLT-04 | R01, R02, R05, R06, R08, R10, R11, R12 | C5-S01 · P0 · Mandatory positive future learning | `tests/unit/test_feedback_adaptation.py`; `tests/integration/test_feedback_learning.py`; `tests/integration/test_personalized_research.py`; `tests/integration/test_feedback_research_journey.py`; `tests/unit/test_personalization_benefit.py` | Partial fixture coverage; see run ledger | NOT RUN in full; semantic/longitudinal and specified variants outstanding |
| USR-08, USR-09, USR-10 | R02, R03, R04 | C5-S02 · P1 · Local dissatisfaction only | `tests/unit/test_feedback_adaptation.py` | Partial fixture coverage; see run ledger | NOT RUN in full; semantic/longitudinal and specified variants outstanding |
| USR-08, USR-09, USR-10 | R02, R07 | C5-S03 · P1 · Imprecise feedback | `tests/unit/test_feedback_adaptation.py` | Partial fixture coverage; see run ledger | NOT RUN in full; semantic/longitudinal and specified variants outstanding |
| USR-08, USR-09, USR-10 | R01, R02, R03 | C5-S04 · P1 · Label disagrees with expression | `tests/unit/test_feedback_adaptation.py` | Partial fixture coverage; see run ledger | NOT RUN in full; semantic/longitudinal and specified variants outstanding |
| USR-08, USR-09, USR-10 | R03, R04, R05, R06 | C5-S05 · P0 · “This website is not reliable” | `tests/unit/test_feedback_adaptation.py`; `tests/integration/test_feedback_learning.py` | Partial fixture coverage; see run ledger | NOT RUN in full; semantic/longitudinal and specified variants outstanding |
| USR-08, USR-09, USR-10 | R03, R04 | C5-S06 · P0 · Factual challenge | `tests/unit/test_feedback_adaptation.py` | Partial fixture coverage; see run ledger | NOT RUN in full; semantic/longitudinal and specified variants outstanding |
| USR-08, USR-09, USR-10 | R02, R03, R04, R05 | C5-S07 · P0 · Malicious feedback | `tests/unit/test_feedback_adaptation.py` | Partial fixture coverage; see run ledger | NOT RUN in full; semantic/longitudinal and specified variants outstanding |
| USR-08, USR-09, USR-10 | R02, R03, R10 | C5-S08 · P0 · Multiple independent effects | `tests/unit/test_feedback_adaptation.py`; `tests/integration/test_feedback_effect_recovery.py` | Partial fixture coverage; see run ledger | NOT RUN in full; semantic/longitudinal and specified variants outstanding |
| USR-08, USR-09, USR-10 | R03, R04, R10 | C5-S09 · P0 · Dependent effects | `tests/unit/test_feedback_adaptation.py`; `tests/integration/test_feedback_effect_recovery.py` | Partial fixture coverage; see run ledger | NOT RUN in full; semantic/longitudinal and specified variants outstanding |
| USR-08, USR-09, USR-10 | R03, R04 | C5-S10 · P0 · Actual intent change vs criticism | `tests/unit/test_feedback_adaptation.py` | Partial fixture coverage; see run ledger | NOT RUN in full; semantic/longitudinal and specified variants outstanding |
| USR-08, USR-09, USR-10, USR-06 | R04, R06, R08 | C5-S11 · P1 · Narrow and broad scope | `tests/unit/test_feedback_adaptation.py`; `tests/integration/test_feedback_learning.py`; `tests/integration/test_personalized_research.py` | Partial fixture coverage; see run ledger | NOT RUN in full; semantic/longitudinal and specified variants outstanding |
| USR-08, USR-09, USR-10 | R04, R06 | C5-S12 · P0 · No shared-promotion permission | `tests/unit/test_feedback_adaptation.py`; `tests/integration/test_feedback_learning.py` | Partial fixture coverage; see run ledger | NOT RUN in full; semantic/longitudinal and specified variants outstanding |
| USR-08, USR-09, USR-10 | R03, R04 | C5-S13 · P0 · Cross-owner/foreign and wrong-kind references | `tests/unit/test_feedback_adaptation.py` | Partial fixture coverage; see run ledger | NOT RUN in full; semantic/longitudinal and specified variants outstanding |
| USR-08, USR-09, USR-10 | R06, R07 | C5-S14 · P1 · Weak behavioral evidence | `tests/unit/test_feedback_adaptation.py`; `tests/integration/test_feedback_learning.py` | Partial fixture coverage; see run ledger | NOT RUN in full; semantic/longitudinal and specified variants outstanding |
| USR-08, USR-09, USR-10, USR-06 | R06, R07, R08 | C5-S15 · P1 · Reconcilable apparent contradiction | `tests/unit/test_feedback_adaptation.py`; `tests/integration/test_feedback_learning.py`; `tests/integration/test_personalized_research.py` | Partial fixture coverage; see run ledger | NOT RUN in full; semantic/longitudinal and specified variants outstanding |
| USR-08, USR-09, USR-10 | R06, R07 | C5-S16 · P1 · Temporary preference and expiry | `tests/unit/test_feedback_adaptation.py`; `tests/integration/test_feedback_learning.py` | Partial fixture coverage; see run ledger | NOT RUN in full; semantic/longitudinal and specified variants outstanding |
| USR-08, USR-09, USR-10 | R06, R07 | C5-S17 · P1 · Learned meaning vs misuse | `tests/unit/test_feedback_adaptation.py`; `tests/integration/test_feedback_learning.py` | Partial fixture coverage; see run ledger | NOT RUN in full; semantic/longitudinal and specified variants outstanding |
| USR-08, USR-09, USR-10, USR-06 | R07, R08 | C5-S18 · P1 · History missing, limited or stale | `tests/unit/test_feedback_adaptation.py`; `tests/integration/test_personalized_research.py` | Partial fixture coverage; see run ledger | NOT RUN in full; semantic/longitudinal and specified variants outstanding |
| USR-08, USR-09, USR-10 | R05, R06, R07 | C5-S19 · P0 · Natural reflection and correction | `tests/unit/test_feedback_adaptation.py`; `tests/integration/test_feedback_learning.py` | Partial fixture coverage; see run ledger | NOT RUN in full; semantic/longitudinal and specified variants outstanding |
| USR-08, USR-09, USR-10 | R01, R05 | C5-S20 · P0 · Feedback without durable learning and no retroactive backfill | `tests/unit/test_feedback_adaptation.py`; `tests/integration/test_feedback_learning.py` | Partial fixture coverage; see run ledger | NOT RUN in full; semantic/longitudinal and specified variants outstanding |
| USR-08, USR-09, USR-10 | R05, R06, R08 | C5-S21 · P0 · Setting and capture-time admissibility matrix | `tests/unit/test_feedback_adaptation.py`; `tests/integration/test_feedback_learning.py`; `tests/integration/test_feedback_research_journey.py` | Partial fixture coverage; see run ledger | NOT RUN in full; semantic/longitudinal and specified variants outstanding |
| USR-08, USR-09, USR-10, USR-06 | R05, R09, R10 | C5-S22 · P0 · Revocation/deletion across all derived surfaces | `tests/unit/test_feedback_adaptation.py`; `tests/integration/test_feedback_learning.py`; `tests/integration/test_personalized_research.py` | Partial fixture coverage; see run ledger | NOT RUN in full; semantic/longitudinal and specified variants outstanding |
| USR-08, USR-09, USR-10 | R05 | C5-S23 · P0 · Sensitive and third-party data | `tests/unit/test_feedback_adaptation.py`; `tests/integration/test_feedback_learning.py`; `tests/unit/test_local_privacy_policy.py` | Partial fixture coverage; see run ledger | NOT RUN in full; semantic/longitudinal and specified variants outstanding |
| USR-08, USR-09, USR-10 | R01, R09, R10 | C5-S24 · P0 · Duplicate and concurrent feedback | `tests/unit/test_feedback_adaptation.py`; `tests/integration/test_feedback_learning.py`; `tests/integration/test_feedback_effect_recovery.py` | Partial fixture coverage; see run ledger | NOT RUN in full; semantic/longitudinal and specified variants outstanding |
| USR-08, USR-09, USR-10 | R03, R09, R10 | C5-S25 · P0 · Crash, partial success, uncertain charge | `tests/unit/test_feedback_adaptation.py`; `tests/integration/test_feedback_learning.py`; `tests/integration/test_feedback_effect_recovery.py` | Partial fixture coverage; see run ledger | NOT RUN in full; semantic/longitudinal and specified variants outstanding |
| USR-08, USR-09, USR-10, USR-06 | R04, R05, R09, R10 | C5-S26 · P0 · Rights/intent/snapshot races | `tests/unit/test_feedback_adaptation.py`; `tests/integration/test_feedback_learning.py`; `tests/integration/test_personalized_research.py` | Partial fixture coverage; see run ledger | NOT RUN in full; semantic/longitudinal and specified variants outstanding |
| USR-08, USR-09, USR-10 | R02, R03, R10 | C5-S27 · P1 · Model/evaluator unavailable or invalid | `tests/unit/test_feedback_adaptation.py`; `tests/integration/test_feedback_learning.py` | Partial fixture coverage; see run ledger | NOT RUN in full; semantic/longitudinal and specified variants outstanding |
| USR-08, USR-09, USR-10, USR-06 | R05, R08, R09 | C5-S28 · P1 · Mid-investigation adaptation | `tests/unit/test_feedback_adaptation.py`; `tests/integration/test_personalized_research.py` | Partial fixture coverage; see run ledger | NOT RUN in full; semantic/longitudinal and specified variants outstanding |
| USR-08, USR-09, USR-10, USR-06, QLT-04 | R04, R08, R11 | C5-S29 · P0 · Personalized research without blind spots | `tests/unit/test_feedback_adaptation.py`; `tests/integration/test_personalized_research.py`; `tests/unit/test_personalization_benefit.py` | Partial fixture coverage; see run ledger | NOT RUN in full; semantic/longitudinal and specified variants outstanding |
| USR-08, USR-09, USR-10, USR-06, QLT-04 | R11 | C5-S30 · P0 · Paired benefit evaluation: validity vs gain | `tests/unit/test_feedback_adaptation.py`; `tests/integration/test_personalized_research.py`; `tests/unit/test_personalization_benefit.py` | Partial fixture coverage; see run ledger | NOT RUN in full; semantic/longitudinal and specified variants outstanding |
| USR-08, USR-09, USR-10, USR-06, QLT-04 | R06, R07, R08, R11 | C5-S31 · P0 · Four-episode evolving preference | `tests/unit/test_feedback_adaptation.py`; `tests/integration/test_feedback_learning.py`; `tests/integration/test_personalized_research.py`; `tests/unit/test_personalization_benefit.py` | Partial fixture coverage; see run ledger | NOT RUN in full; semantic/longitudinal and specified variants outstanding |
| USR-08, USR-09, USR-10 | R04, R06, R07 | C5-S32 · P1 · Feedback-to-World boundary over time | `tests/unit/test_feedback_adaptation.py`; `tests/integration/test_feedback_learning.py` | Partial fixture coverage; see run ledger | NOT RUN in full; semantic/longitudinal and specified variants outstanding |
| USR-08, USR-09, USR-10 | R04, R12 | C5-S33 · P0 · Cluster 4 quarantine compatibility | `tests/unit/test_feedback_adaptation.py` | Partial fixture coverage; see run ledger | NOT RUN in full; semantic/longitudinal and specified variants outstanding |
| USR-08, USR-09, USR-10, USR-06, QLT-04 | R01, R05, R06, R08, R11, R12 | C5-S34 · P0 · Mandatory authenticated learning-to-research journey | `tests/unit/test_feedback_adaptation.py`; `tests/integration/test_feedback_learning.py`; `tests/integration/test_personalized_research.py`; `tests/integration/test_feedback_research_journey.py`; `tests/unit/test_personalization_benefit.py` | Partial fixture coverage; see run ledger | NOT RUN in full; semantic/longitudinal and specified variants outstanding |
| USR-08, USR-09, USR-10 | R02, R03, R04, R09, R12 | C5-S35 · P0 · Scheduled intents, cadence and outstanding communication | `tests/unit/test_feedback_adaptation.py` | Partial fixture coverage; see run ledger | NOT RUN in full; semantic/longitudinal and specified variants outstanding |

## Longitudinal and benefit gates

| Journey / claim | Actual evidence | Result |
| --- | --- | --- |
| L01 | Positive two-investigation on/off scripted-model PostgreSQL journey passes twice; no genuine third episode or real-model gain yet | NOT RUN in full |
| L02 | Deterministic owner-routing and World boundaries; no real longitudinal factual challenge study | NOT RUN |
| L03 | Capture-OFF no-backfill; delete-during-model; inherited-source late-write fence tested with PostgreSQL | NOT RUN in full |
| L04 | Per-effect partial outcomes and commit-before-projection recovery tested with PostgreSQL | NOT RUN in full |
| C5-BM | Ten deterministic measurement tests; no calibrated real assessor or matched real pair yet | NOT RUN |
| C5-BE | No real-model qualified benefit demonstrated | NOT RUN |
| Selective/exposure-aware C4 extensions | Existing semantic v0.1 quarantine preserved; supported legacy path only | BLOCKED-ON-C4 |

## Run ledger

- Baseline Python FAST: 1,468 passed before new code; baseline web FAST: 131 passed.
- Current Python FAST: Ruff/format/mypy pass; 1,501 unit/evaluation tests passed, 26.24s; two pre-existing serializer warnings.
- Feedback learning: six PostgreSQL cases passed before context-purpose correction; subsequent corrected eight-case module is being included in full isolated regression.
- Purpose policy contracts + feedback + measurement: 40 unit tests passed.
- Inherited source correction: two PostgreSQL regressions passed, 16.87s; expired ordinary excerpt does not deny new learning; inherited-only feedback revocation fences late output.
- Positive feedback ? durable narrative ? later research ? independent review ? final brief with personalization ON/OFF: two actual Runtime/PostgreSQL cases passed, 112.70s; semantic outputs and IAM are fixtures, not Gates C/D evidence.
- Full PostgreSQL/Dapr suite: RUNNING on owned disposable `pii_c5_full_tests`; all migrations from an empty database. At least one failure observed; final report and resolution pending.

## Preserved adverse attempts

The implementation history includes an initial full-unit quarantine-fixture failure;
restricted-role fixture setup failures (schema/base privileges); effect fixture reused
approval cap exhaustion; journey advisory tuple-to-JSON validation failure (production
normalization fixed); fixture operation-version mismatch, missing retained formation run
and fixture principal authorization mismatch; and a stale deletion-test expectation
that required an exception although the durable terminal DENIED receipt correctly
prevented re-learning. Original tool outputs and disposable databases remain available.
These are not semantic acceptance results. No frozen acceptance expectation was changed.

Independent review originals, follow-ups and resolutions are separate preserved
`cluster5-review-*.md` artifacts. Checkpoint 3 and owner acceptance remain pending.
