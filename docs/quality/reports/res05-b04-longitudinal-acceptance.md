# RES-05 B04 longitudinal acceptance — 20 October 2026

**RES-05 READY FOR OWNER ACCEPTANCE — browser confirmation outstanding.**
TC-RES05-007 and TC-RES05-008 PASS for the approved deterministic/longitudinal
verification scope. All 12 behaviors now have adequate development-stage evidence
in the [scoped matrix](res05-scoped-acceptance-issue107.md). No remaining B04-specific
gap was found. The owner still decides capability acceptance; no workbook promotion.

One [reproducible integration test](../../../tests/integration/test_res05_longitudinal.py)
and its [synthetic execution receipt](res05-b04-longitudinal-witness.json) connect
the complete sequence. Starting branch: `feat/res05-functional-acceptance` at
`f8ab4a6576bb4579d19a72d2e9857460f1489e86`, preserved as an ancestor, descending
from integration `c04a2425d6d22b975e50174a4f7ba5e396d21d3f`. No production code changed.

| Case | Persisted witness and actual controls | Result |
|---|---|---|
| 007: T0 versus current T1 | T0 gauge R reports 7 units on 1 October; its inspected source, independent sufficiency review and published brief persist. Canonical version 2 appends the T1 question for 8 October using `commit_next` and the tracking projection. `ResearchHistory.assemble` returns T0 with original time and `HISTORICAL_CONTEXT_ONLY` authority, separately from current observations. | PASS |
| 007: missing versus current support | With only historical context, T1 is INCONCLUSIVE/QUALIFIED with an explicit unverified requirement, no findings and no assessments, recovered from PostgreSQL. A T1 claim citing T0 is rejected for missing current source before reviewer dispatch. Eligible independent T1 evidence reports 11 units; only that observation is loaded into the T1 run and its supported proposal/review persist. An authored MATERIAL temporal objection also withholds an adversarial T0-to-T1 promotion despite ACCEPT. | PASS |
| 008: changed history | The TEST rights fixture reports withdrawal; the actual brief service/repository appends one `final_brief_revocations` row. Fresh database/repository reconstruction excludes that history even after the fixture's denial is cleared. T0 source, completion and final published body are compared against their originals and remain unchanged. | PASS |
| 008: stale review rejection and new binding | The exact stored T1 review fails production validation against reconstructed history. `ResearchExecution.step`, using fresh persisted Runtime state, raises `RESEARCH_HISTORY_EXPIRED_OR_CHANGED` before dispatch/recovery. A coherent review of the revised proposal bound to old history raises `RESEARCH_REVIEW_HISTORY_MISMATCH` at `sessions.finish`; fresh reload confirms no completion. A newly bound independent review succeeds, persists and reloads. | PASS |

The receipt contains synthetic source bodies and effective measurement dates,
retrieval times, tracking/run references, the persisted T1 missing result, historical
snapshot, old/new history fingerprints and review fingerprints. The
`same_proposal_old_context_review` and `revised_review` pair isolates the history
change for the *same* revised proposal and sources, rather than relying on a
changed run identity to make an old fingerprint fail. Both fingerprints and the
original stored T1 review are retained. Source measurement time is explicit in the
authored passage; the observation contract stores retrieval time, not a separate
machine-inferred measurement-time field.

The database, canonical CAS, source/permit persistence, history assembly, revocation,
review schemas/fingerprints, sufficiency gates, Runtime history guard and commit
fence are production implementations, not mocked successes. Accepted-intent input,
TEST authorization/source-rights responses, researcher output, independent semantic
judgments and initial composition/fidelity are scripted fixtures. Production agents
build and validate their real requests and responses. No arbitrary natural-language
temporal inference or real-model reliability is established by this witness. The
adversarial material judgment is authored; its publication veto is production code.
This follows the approved deterministic/longitudinal case modalities without
relaxing their conditions or repeating semantic campaigns.

Executed in disposable TEST project
`pii-test-res05b04-dec2b12aef6b4d9483575fa043db46f5`, using the existing
`scripts/local_test_stack.py create/up` isolation and synthetic credentials. The
owned runner was stopped before the test; pytest used a separate container on the
owned internal network, current source/tests mounted read-only, and the existing
TEST image `sha256:e91b6d6731bfe34f8d5d63e63e1458211e779b1e2d8f25d26d1a79e085a28ed6`.
The environment and lifecycle manifest are retained under the existing TEST temp
root; owned containers were stopped after verification, with TEST volumes retained.
No DEV app/browser or DEV research was started. No model/search transport,
financial reservation or settlement was invoked. Each of the four TEST runs has
zero billable operations, settled cost and unresolved cost; the receipt includes
the production financial-status reads. All 340 historical campaign seals and 76
prior acceptance artifact seals were rechecked unchanged.

SHA-256 attribution: test file
`2e3de94a5b9f890dd0dbde040cabeb98c6de5a923e5c94d2ec4f47ea896efdc9`;
synthetic receipt `c07eb79dd5b739063b2b9e4b6540a2e70823068c1daa75c20cfec65e19f8f2ee`.

Focused verification:

- PostgreSQL: `python -m pytest tests/integration/test_res05_longitudinal.py tests/integration/test_research_history_context.py tests/integration/test_integrated_research_storage.py::test_review_history_commit_binding_and_legacy_downgrade_fence tests/integration/test_final_briefs.py::test_final_publication_is_immutable_idempotent_recoverable_and_minimal -q -p no:cacheprovider --tb=short` — **6 passed**, 12.37s.
- Unit: `.venv-ci/Scripts/python.exe -m pytest tests/unit/test_research_historical_review.py tests/unit/test_research_sufficiency.py -q -p no:cacheprovider` — **43 passed**, 1.77s.
- Ruff check/format for the new integration test: PASS. Focused mypy of `core/research_review.py`, `application/research_history.py`, `adapters/postgres/research_execution.py` and `bootstrap/research_execution.py` with `--follow-imports=silent`: PASS. Exploratory strict mypy of the test itself reported untyped fixture/test definitions and fixture-only optional dependencies; tests are outside the repository's configured `files = ["src"]` type-check scope. No suppressions or typing configuration changes were added.

To reproduce, create/up another owned TEST environment with the existing lifecycle,
stop its runner, and execute the PostgreSQL command above in the TEST image with
current `src`, `tests` and `migrations`, `PYTHONPATH=/workspace/src:/workspace`, and
`PIB_TEST_POSTGRES_DSN` from that TEST manifest. Optionally set
`PIB_TEST_B04_WITNESS` to a writable receipt path; otherwise pytest writes the JSON
to its temporary directory. UUIDs and their fingerprints vary across runs; dates,
claims, assertions and rejection reasons are stable. No private DEV configuration
or external provider credentials are prerequisites.

Two initial fixture-construction failures (source URL/permit lineage and an
unvalidated copied URL) were corrected in the new test before the complete passing
run. Final fixture serialization warnings were also removed. These were not
production defects. No Task Privacy/Issue #107 code, approved cases, frozen
evaluations, financial history, capability workbook or unrelated files changed.
Broad CI/frontend/browser suites were not run for this test-and-evidence-only scope.
Owner browser confirmation remains pending; the existing safe-serving prerequisite
and separate Cluster 6 denial remain as previously recorded in the scoped report.
