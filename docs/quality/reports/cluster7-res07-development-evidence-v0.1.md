# RES-07 Development evidence v0.1

Date: 2026-10-20. Capability status is unchanged pending owner acceptance.

## Scope and evidence kinds

The implementation extends existing Research Agent and independent reviewer
instructions with a bounded comparison/investigation policy. Existing evidence,
history, World revision and sufficiency contracts remain the representation.
The [behavior specification](../../implementation/cluster7-res07-behaviors-v0.1.md)
maps expected behaviors to scenarios, tests and evidence categories.

`tests/unit/test_research_contradictions.py` supplies synthetic accounts modeled
as separate original reports for differing populations, an explicit correction,
and unresolved competing measurements. Scripted model output flows through the
actual Research Agent synthesis, declared-publication citation projection and
independent Research Reviewer, including the existing deterministic material-gap
publication gate. These tests prove control paths, exact attribution and review
disposition given the script. They do not prove the model can choose the script.

The existing RES-05, historical-review and World tests provide complementary
coverage of origin grouping, stale review rejection, prior-context freshness,
exact revision lineage and qualified publication. Existing Validation V04 and B04
records remain historical evidence with their original scope; they are not rerun
or silently relabeled as RES-07 live acceptance. The prior
`qualified-contradiction-1` semantic mismatch remains intact.

## Execution record

Focused commands and exact outcomes are recorded below once coordinator wiring
is complete. Integrated module PostgreSQL/Dapr journeys, consolidated checks,
revision identities and independent architectural review belong to the final
Cluster 7 report rather than duplicate executions here.

- Ruff check and format of the two new Python files: passed; unchanged formatting.
- Initial pre-wiring check, `.venv-ci/Scripts/python.exe -m pytest
  tests/unit/test_research_contradictions.py -q`: 1 passed, 6 failed (all missing
  guidance assertions while shared agent integration was still in progress).
  This is a retained red integration baseline, not a semantic experiment.
- Post-wiring focused command: `.venv-ci/Scripts/python.exe -m pytest
  tests/unit/test_research_contradictions.py tests/unit/test_research_sufficiency.py
  tests/unit/test_research_historical_review.py tests/unit/test_res05_foundation.py
  tests/unit/test_world.py -q`: **82 passed in 2.05s**. This includes all seven new
  contradiction controls and the existing adjacent-capability regressions.
- Mypy of `src/pib/agents/research/contradictions.py`: passed (one source file).
- Real-model/provider calls: not run, not authorized by this assignment.
- Actual expenditure attributable to this work: 0; no live reservation or dispatch.

## Acceptance boundary

No frozen corpus, Holdout, accepted RES-05 evidence, browser deferral, financial
history, independent publication authority or workbook status was changed.
Fresh semantic evidence for scope classification, justified evidence preference
and cross-run reconciliation needs a separately authorized bounded live run.
The present evidence supports Development control-path readiness, subject to the
consolidated integration report and owner review.
