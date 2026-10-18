# Issue #92 review corrections and local verification

18 October 2026. Starting revision: `9c90ecd7336462ad3e7a85dc23622a2709395c78`.
Branch: `feat/issue92-qe-traceability`. Implementation revision is the local commit
containing this record; its exact SHA is returned in the delivery message. This is
author verification of the requested corrections, not independent approval of the
corrected delta or owner acceptance. The original independent review returned
CHANGES REQUIRED. Original [verification](verification-v0.1.md) and
[author pilot review](pilot-review-v0.1.md) are preserved byte-for-byte.

## Reproduction before correction

At the starting commit, two in-memory registry mutations used `unittest.mock.patch`
on `read_json`; inputs were not modified:

1. Append `SCN-RES05-SEMANTIC-03@v1` to MAP-001's scenario IDs, leaving its behavior
   RES-05-B01 unchanged. Observed `valid=True`; the semantic scenario's missing-map
   warning disappeared despite disjoint behaviors.
2. Change INT-01 to OUT_OF_SCOPE with review ID REV-PILOT-01. Observed `valid=True`,
   although the review covers only RES-05, BRF-06 and USR-09 and grants no exclusion.
3. Inspect MAP-014's actual test and instantiate its existing `attention_fixture()`
   and default proposal. Observed policy UNRESOLVED, protected `finding:1`, action
   SEND. This does not exercise the OPTIONAL policy required by its former scenario.

## Finding closure

| Finding | Correction and regression evidence |
| --- | --- |
| Scenario integrity | Check each mapping/scenario edge for a shared declared behavior, as well as the existing union check that accounts for every mapped behavior. Reject unrelated extra edges. Only structurally valid mappings with current test digests and existing selectors contribute coverage or suppress gap warnings; an invalid edge conservatively excludes the whole mapping. Tests reproduce the exact extra-edge defect, assert JSON counts and Markdown warnings, preserve legitimate many-to-many links, and reject stale selector/digest coverage. |
| OPTIONAL SEND fidelity | MAP-014 is COMPONENT_ONLY, capability BRF-06, without behavior/scenario edges. It retains its native selector and purpose but cannot contribute coverage. MAP-006 covers OPTIONAL DEFER/SUPPRESS/RESEARCH. New MAP-015 references the existing PostgreSQL recovery-publication selector for OPTIONAL selective SEND/DEFER. No existing production test was edited. Tests ensure component-only records cannot claim edges or hide a missing scenario, and integration mapping limits remain UNVERIFIED/NOT_RUN. |
| Exclusion review scope | Review records now declare capability IDs, scope kind, descriptive reviewed scope and decision. OUT_OF_SCOPE requires an attached record covering the capability with CAPABILITY_EXCLUSION and EXCLUDE_FROM_SCOPE; mismatched scope/decision and unknown capability references are errors. Tests reject unrelated reviews, wrong capability/scope/decision and absent review, and accept a matching digest-pinned synthetic receipt without removing the capability from the denominator or recording acceptance. No real exclusion decision was created. |
| Reviewer attribution | Author and method are nonempty strings; independence explicitly permits INDEPENDENT or NOT_INDEPENDENT. A disposable synthetic human-review receipt exercises independent attribution. The registry retains the original Codex self-review and does not invent independent approval. |
| Scenario dimensions | Replace mutually exclusive category with orientation and multi-valued dimensions. A negative semantic longitudinal case is schema-valid and retains all three characteristics in the report. Existing IDs, sequences and expectations are unchanged. |
| Whole-file hash churn | Deferred technical debt in README. No digest algorithm change or automatic refresh; original evidence and test-source hashes are retained. |

The unaccepted v0.1 registry/schema now explicitly declare `schema_revision: 2`.
The starting commit remains the reproducible prior draft. This metadata correction
does not revise frozen semantic study expectations. Descriptive orientation and
dimensions express scenario needs, not executed evidence. The validator checks
recorded relationships; it cannot authenticate reviewers, prove independence or
adjudicate whether prose in a receipt supports the declared decision. Independent
review must inspect the pinned receipts and selector assertions.

## Selector inspection

MAP-014 still points to
`tests/unit/test_attention.py::test_holistic_two_calls_and_input_identity_minimization`
(line 145). Its no-override fixture (line 25) uses the UNRESOLVED default and
conservative protection in `src/pib/core/attention.py` (lines 81 and 91). Its
assertions check call counts, prompt versions, identity minimization and selected
finding references, not OPTIONAL SEND. MAP-006's parametrization (line 192) is
DEFER/SUPPRESS/RESEARCH, with explicit OPTIONAL policy (line 194).

The bounded search inspected OPTIONAL occurrences in the existing Attention unit
and integration tests. MAP-015 points to
`tests/integration/test_attention.py::test_recovery_publication_cannot_fulfil_a_different_decisions_unpublished_findings`
(line 676). It explicitly sets OPTIONAL and empty protected refs (lines 709-714),
constructs selective SEND/DEFER candidates (lines 730-756), evaluates both decisions,
publishes the first, and asserts only its selected finding was exposed while the
other remains pending (lines 764-777). This is a meaningful deterministic
contribution, not a test that merely mentions SEND. It does not prove semantic
appropriateness, full optional-policy coverage or real-model reliability. No
dedicated OPTIONAL SEND unit selector was verified in that bounded inspection.

## Verification performed

Windows, existing temporary `pib-qe92-venv`, Python 3.11.9. Commands run from this
worktree with `PYTHONDONTWRITEBYTECODE=1`; no pytest cache provider. No new
dependencies, IAM, provider/model calls, PostgreSQL, Dapr or Docker execution.

| Command/check | Observed result |
| --- | --- |
| `python -B -m pytest -q -p no:cacheprovider tests/unit/test_quality_traceability.py` | 45 passed: original 31 plus 14 new regression cases across nine test functions; includes read-only repeatability and exact JSON/Markdown report reproduction |
| `python -B -m ruff check --no-cache scripts/quality tests/unit/test_quality_traceability.py` | All checks passed |
| `python -B -m ruff format --check --no-cache scripts/quality tests/unit/test_quality_traceability.py` | Two files already formatted |
| `python -B -m mypy --no-incremental --cache-dir=nul --explicit-package-bases scripts/quality/traceability.py tests/unit/test_quality_traceability.py` | Success, two source files |
| Execute all 13 declared UNIT selectors using `python -B -m pytest -q -p no:cacheprovider <nodes>` | 28 parametrized cases passed, including component-only MAP-014; fixture results are not imported as current-registry scenario passes |
| Collect both declared INTEGRATION selectors using `python -B -m pytest -q -p no:cacheprovider --collect-only <nodes>` | Two collected; neither executed |
| Validator JSON and Markdown CLI | Exit 0; zero structural errors; reports match the regenerated snapshots |
| Starting-revision comparisons | All 78 capability entries, all 12 behavior definitions and all historical evidence records unchanged; all scenario IDs, expectations, sequences and evidence/acceptance states unchanged. Exact-byte SHA256 checks passed for 12 workbook, evidence, original review/verification and referenced test files. |
| `git diff --check` | Clean |

During development, 42 tests passed with report reproduction deliberately deselected
before snapshots were regenerated. After regeneration and the remaining regression
cases, the complete focused set passed as recorded above. No stale report was
accepted as final evidence.

## Coverage and remaining limits

78/78 functional capabilities accounted for: 3 DEFINED subsets, 75 TO_DEFINE,
zero OUT_OF_SCOPE. Workbook statuses remain 40 Complete, 24 Partial and 14 Not
Started. Twelve behaviors and twelve scenarios; 9/12 behaviors have valid static
scenario-contribution selectors. Fifteen selector records comprise 14 scenario
contributions and one excluded component-only contribution. All selectors exist.
Eleven separately counted NFRs remain PROPOSED with no approved targets.

Seventeen warnings remain: eleven NFR behavior/verification gaps, three unmapped
semantic scenarios and their three behavior gaps. The other 75 capabilities remain
visible in the denominator, not hidden in this warning count. All four USR-09
scenarios remain GAP. RES-05's source-inspection quality, BRF-06 semantic continuity,
bundling and broader USR-09 reversible feedback learning are not established by
these component assertions. OPTIONAL SEND integration execution remains NOT_RUN.

Current-registry executions/passes remain zero: this read-only registry has no
execution importer. Local component runs above are separate verification evidence.
No semantic acceptance, independent approval of this delta or owner acceptance is
inferred. Existing accepted scopes and blocked/incomplete Cluster 4/5 evidence remain
authoritative. Unrun: PostgreSQL integration execution, full FAST/regression suites,
browser/frontend, fresh-clone readiness, NFR measurements and real-model/evaluator
studies. No Validation or sealed Holdout inspection occurred.

Independent review must assess the corrected edge semantics and warning behavior,
review-decision scope/receipt fidelity, OPTIONAL SEND mapping and schema metadata
before owner acceptance. No push, PR, hosted CI or merge is authorized/performed by
this correction. Issue #91 infrastructure and application/QA authority are unchanged.

## Verified payload SHA256

- `scripts/quality/traceability.py`: `4e72cccd8d7b59f43fe237f973ff7343317fd466faa468075f570c383fbff493`
- `tests/unit/test_quality_traceability.py`: `b03722f9d22f3c2748c15f964000f84078a63850d62d648e6a013068ded519c8`
- `docs/quality/registry-v0.1.json`: `a7a552024bb55591638effecbe8d02936713f505e2990e41e15ae0dfb7dd2485`
- `docs/quality/schemas/registry-v0.1.schema.json`: `c0a98381f97c5cb4d864bcdcb593db5f0319353b926560f99f50c2bc75181bef`
- `docs/quality/reports/coverage-v0.1.json`: `a004874e96e2643a563f0e4c92b07b696fbb5b476e1693b449d709e904e4d4d7`
