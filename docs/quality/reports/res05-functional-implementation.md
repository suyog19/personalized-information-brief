# RES-05 functional implementation candidate

19 October 2026. Owner-authorized implementation from
`8cb17c3fdcfdd0e0232e8a03b603b84c9884a3cc`, branch `feat/res05-checkpoint1`.
Tests ran against the dirty source; the delivery message identifies its commit.
**RES-05 remains Partial. No real-model semantic acceptance is claimed.**

Research agent/prompt v0.7 adds coverage, bounded-report omission, measured-zero,
source dependence, contradiction and useful-stopping guidance to the same adaptive
loop. Zero remaining actions finish without a model decision call. Actual tool
statuses are retained rather than inferred from narrative summaries.

New executions require `evidence-sufficiency=v0.1` in the existing independent
review call: reconstructed requirements, exact finding support, summary and
qualification fidelity, source-origin groups and stopping judgments. The gate
rejects incomplete/foreign audits and withholds material negative judgments even
with ACCEPT or removed issue entries. Correctly qualified unknowns and sufficient
bounded reporting omissions remain permitted. Investigation metadata is bound to
review fingerprints. World continuity and exact child targets retain their separate
contracts; focused output privacy admits only issued observation references.
[Additive implementation contract](../../contracts/research-sufficiency-v0.1.md).

## Verification

| Check | Result | Elapsed |
| --- | --- | --- |
| 38 focused research/World/privacy/qualification/child unit files | 736 PASS, 0 FAIL/SKIP | 13.72 s |
| QE registry/execution/TC integrity | 110 PASS, 0 FAIL/SKIP | 63.37 s |
| PostgreSQL missing-information, financial/budget and World reconciliation | 20 PASS | Within initial 82.29 s integration run |
| Isolated focused-child PostgreSQL regressions | 7 PASS, 0 FAIL/SKIP | 132.61 s |
| Existing real Dapr parent research/replay/restart/veto regressions | 4 PASS, 0 FAIL/SKIP | 74.26 s |
| Ruff lint/format | PASS, 24 relevant Python files formatted | No separate benchmark |
| Whole production-source mypy | PASS, 231 files | No separate benchmark |
| Registry/schema/source hashes | VALID; existing honest gaps retained | No semantic promotion |

New tests: `tests/unit/test_research_sufficiency.py` contains 33 controlled-source,
scripted-review and negative-control cases. TC-010 uses an explicit official-report
non-collection statement and contrasts reporting sufficiency with missing actual
measurement. TC-014 actually retrieves the useful second source window. TC-018
retains copied evidence in one originating group and rejects double accounting.
These exercise real contracts/adapters, **not model recognition accuracy**.

The focused unit command used Python 3.11.9 and existing pytest:
`python -B -m pytest -q -p no:cacheprovider` with all `tests/unit/test_research*.py`,
`test_world*.py`, `test_missing_information*.py`, plus `test_res05_foundation.py`,
`test_typed_task_privacy.py`, `test_task_privacy_v02.py`, `test_final_brief.py`,
`test_cluster6_probe_offline.py`, and `test_conversation.py`.
QE used the same command with `test_quality_traceability.py`,
`test_quality_execution.py`, `test_res05_traceability.py`.
Mypy: `python -B -m mypy --no-incremental --cache-dir=nul src`.

Integration used the existing isolated TEST images/manifest, installed production
source and pytest, with no DEV credentials or live providers. The standard boundary
image omits the selected integration dependencies, so tracked Python test/script
dependencies and the existing Development missing-information fixture were supplied
as a hashed, private test overlay. No Holdout was loaded or changed. All 278 image
production-source files matched the current checkout. The first combined run had
20 PASS / 11 FAIL because the gateway's background worker competed for the standalone
tests' records (fixture authorization/version errors before research). After stopping
that owned TEST worker, a one-shot pytest container on the same isolated PostgreSQL/
Dapr network passed all seven child and four parent cases. No authority check was
disabled, record reset, expected outcome changed or production workaround introduced.
The failed run and raw diagnostics are retained, not recategorized as passing.

The six PostgreSQL/Dapr test files were:
`tests/integration/test_missing_information_fidelity.py`,
`test_focused_investigations.py`, `test_research_financial_status.py`,
`test_research_budget_freeze.py`, `test_world_reconciliation_revision.py`, and
`tests/runtime/test_integrated_research_workflow.py`. They were invoked with
`python -B -m pytest -q -p no:cacheprovider` and JUnit output, with the exact TEST
manifest DSN and `PIB_TEST_DAPR=1`, `PIB_TEST_DAPR_HOST=sidecar`. Synthetic model
usage/costs establish financial control paths, not actual provider charges.

## All 24 approved cases: evidence boundary

Original descriptions/identities remain in the approved Checkpoint 1 case record.
The following are demonstrated contributions, not blanket functional TC passes.

| Cases | Current demonstrated contribution | Still unverified |
| --- | --- | --- |
| 001–002 | Honest Partial/Inconclusive and no invented findings; storage/Dapr qualification | Model recognition of actual insufficiency |
| 003–004 | Material veto, fresh proposal/source/context binding, replay/restart | General semantic issue accuracy |
| 005–006 | Inspection provenance fences, typed acquisition status, technical failure distinction | Discoverable evidence missed versus genuine absence |
| 007–008 | Historical-only fence, changed history/child target invalidation, historical child storage | Full T0/T1 semantic longitudinal sufficiency |
| 009–010 | Undeclared material-gap audit veto; legitimate bounded report omission accepted | Automatic complete inventory and scope judgment |
| 011–012 | Exact claim/provenance, per-claim audit completeness and unsupported-support veto | Numerical/causal/temporal entailment accuracy |
| 013–014 | Single-source support permitted; useful second-window access; premature-stop veto | Choosing genuinely sufficient/high-value actions |
| 015–016 | Authored zero/unreported fixtures preserved; uninspected passage cannot support a claim | Zero/absence and whole-report silence recognition |
| 017–018 | Conflicted partials allowed; common-origin grouping and no double accounting | Contradiction reconciliation and syndicated-origin detection |
| 019–020 | Denial/unavailability, charged failure/ambiguity/no retry, zero-action stop, financial integration | General truthful limited-operation conclusions |
| 021–022 | Independently supplied undeclared-gap judgments veto ACCEPT; faithful partial and child-specific scope accepted | Actual reviewer omission detection and false-rejection rate |
| 023–024 | Exact qualification/publication/composition guards and undeclared-gap audit veto | Undeclared omission detection and semantic fidelity |

All 18 cases requiring semantic verification remain **real-model NOT_RUN**.
Deterministic safeguards are exercised for 003/004/007/008/019/020; that does not
establish every integration/longitudinal or meaning-dependent expectation. No paid
model/provider call, provider reconnaissance, new evaluation platform, full-suite
Docker campaign, deployment, hosted CI or workbook promotion occurred.

## Failures, preservation and remaining limits

Development failures were corrected rather than hidden: prompt-version pins and
zero-action call-count expectations changed with v0.7; archived study tests now
verify their frozen v0.6 attribution and refusal of current-source drift. Two new
fixture errors (an unvalidated copied URL and a non-matching synthetic secret marker)
were corrected. A QE run recorded 34 FAIL / 76 PASS due to the newly extended child
test's unreconciled whole-file hash; the hash was reconciled and all 110 then passed.
No production guard was relaxed to resolve these failures.

Checkpoint 1 reports/results, frozen corpora/studies, accepted cluster records,
original review identities and workbook bytes are unchanged. Only current registry
source/test hashes and derived coverage were reconciled. The Checkpoint 1 execution
test now checks its recorded mapping version rather than falsely rebinding old
evidence to new code. IAM, consent/retention, Task Privacy policy, financial safeguards,
Agent #1 and publication/parent authority are unchanged. Shared child changes only
carry the sufficiency version and project the new review's admitted source refs.

Real models still own materiality, complete requirement inventory, entailment,
report-scope completeness, common-origin interpretation and stopping value. Local
scripted judgments cannot establish their competence. Provider schema acceptance,
calibration/false-rejection rates and real end-to-end semantic behavior need a
separately authorized budget and independent adjudication before full acceptance.
No frozen evaluation or paid-study authorization was refreshed for this candidate.

## Raw evidence (local, excluded from Git)

Host TEMP JUnit: `res05-functional-regression-verified.xml` SHA256
`c786c3882164c82d72f71c2569b07008f0e5ccb3f91dd986200faece2ee18f2f`;
`res05-functional-qe-final.xml` SHA256
`b13505a3d2ae6019c2c533f8ca8ad6025096e7390a4288f12acf70af57367251`.

TEST artifacts live under
`%TEMP%/pii-test-v1/pii-test-res05final-7fbd2016ab994b79be75fe7f15be425e/evidence/`:

- `res05-integration-v2.xml` (initial 11 failures):
  `b9a9f56a774a3a5bb372ba23a1465a42d403fbd2a5ee28e9d60d62d071ad5c30`.
- `res05-focused-isolated.xml`:
  `c3f68b8e758cb0b13c1dc118debb3acaf78cd9b7bd14309f29ef230a25b86d42`.
- `res05-dapr-isolated.xml`:
  `606462a9e93c4f3d0822c23793fece3ff25524abdb890ce24af55d78b2d54e39`.

Original logs, test-overlay hashes, image/context fingerprints and disposal receipts
remain local. This report is an author verification summary, not independent or
signed attestation. Raw evidence requires separately authorized access and retention.

## Changed files

```text
README.md
docs/architecture/current-working-system.md
docs/contracts/research-sufficiency-v0.1.md
docs/onboarding/developer-setup.md
docs/quality/registry-v0.1.json
docs/quality/reports/coverage-v0.1.json
docs/quality/reports/coverage-v0.1.md
docs/quality/reports/res05-functional-implementation.md
docs/status/current-project-status.md
src/pib/agents/research/agent.py
src/pib/agents/research/models.py
src/pib/agents/research/skills.py
src/pib/agents/research/sufficiency.py
src/pib/application/task_privacy_outputs.py
src/pib/bootstrap/focused_investigations.py
src/pib/bootstrap/research_execution.py
src/pib/core/research_review.py
src/pib/core/research_sufficiency.py
tests/integration/test_focused_investigations.py
tests/runtime/integrated_research_support.py
tests/unit/test_cluster6_probe_offline.py
tests/unit/test_missing_information_fidelity.py
tests/unit/test_missing_information_study.py
tests/unit/test_res05_traceability.py
tests/unit/test_research_agent.py
tests/unit/test_research_reconciliation_revision.py
tests/unit/test_research_sufficiency.py
tests/unit/test_research_wire_schema.py
tests/unit/test_world_comparative_findings.py
```
