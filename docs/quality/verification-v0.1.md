# Issue #92 local verification evidence v0.1

18 October 2026. Baseline/target revision:
`cfdabd18c0bea2f20885cf0ce2e66cbfbec3cb66`, fetched from `origin/sj-integrated`
before creating branch `feat/issue92-qe-traceability` in a separate `pib-issue92`
worktree. No intervening target change was observed at creation. The original
Issue #91 checkout and its existing modified atlas integrity file were left alone.
Implementation revision is the local commit containing this report; its exact SHA
is returned in the delivery message. The payload hashes below identify the verified
code/data without a self-referential commit hash.

Environment: Windows, Python 3.11.9 in a newly created temporary venv; pytest 9.1.1,
Ruff 0.17.1, mypy 1.20.2, jsonschema 4.26.0; repository
`.[dev,runtime,iam]` dependencies installed without changing dependency declarations.
No real IAM, model, provider, database, Dapr, Docker or hosted CI execution.
`core.autocrlf=false`; source/test hashes use exact checkout bytes. Frozen Attention
artifacts retain their repository CRLF bytes via existing attributes. A checkout
with different text normalization must be reconciled explicitly, not silently rehashed.

## Commands and observed results

All commands ran from the Issue #92 worktree with the temporary Python 3.11 interpreter.

| Command | Result |
| --- | --- |
| `python scripts/quality/traceability.py --format json` | Exit 0; 78/78 accounted, 3 DEFINED, 75 TO_DEFINE; 12 behaviors/scenarios; 9/12 with contributing selectors; 14 existing selectors; 17 explicit gap warnings; no structural errors |
| `python scripts/quality/traceability.py --format markdown` | Exit 0; same derived population and findings |
| `python -m pytest -q tests/unit/test_quality_traceability.py` | 31 passed; final repeat after report/newline reconciliation also passed |
| `python -m ruff check scripts/quality tests/unit/test_quality_traceability.py` | All checks passed |
| `python -m ruff format --check scripts/quality tests/unit/test_quality_traceability.py` | Two files already formatted |
| `python -m mypy --explicit-package-bases scripts/quality/traceability.py tests/unit/test_quality_traceability.py` | Success, two source files |
| `python scripts/check_onboarding_readiness.py` | Exit 0; 4,261 tracked paths, 1,101 relative Markdown links; five previously reviewed non-secret patterns and 31 copied-source links |
| `git diff --cached --check` | Clean after normalizing only new generated files |

The focused tests mutate disposable input copies to challenge missing/duplicate IDs,
workbook drift, stale rows/files, absent selectors, broken many-to-many edges,
unknown parents/scenarios/evidence/reviews, unsupported PASS/acceptance/status claims,
unreviewed exclusions, unsubstantiated assessment, unapproved NFR target states,
orphan evidence and path traversal. They verify repeated read-only reports leave
inputs unchanged, declared modules are parsed without import, corrupt-workbook CLI
failure is nonzero, and checked-in JSON/Markdown reports reproduce their source.

Earlier local tooling attempts: the pre-existing main-checkout venv reported Python
3.14, so it was not used for verification; a separate Python 3.11 venv was created.
Initial lint found long lines and initial mypy found namespace ambiguity; formatting
and `--explicit-package-bases` corrected them. A subsequent strict test-helper return
type issue was fixed with an explicit cast. These were tooling/development failures,
not semantic or application results. The first staged whitespace check identified
Windows CRLF in newly generated JSON/reports; only these new files were normalized
to LF and reports regenerated. No historical evidence bytes were normalized.
All final checks above passed after correction.

## Interpretation and unrun verification

The 31 passing tests validate **this traceability tool**, not the 78 capabilities.
Pilot selector inspection is AST existence only; pytest collection, fixture setup and
execution of the 14 mapped selectors are deliberately unverified/NOT_RUN here.
No current-registry scenario PASS, semantic adequacy or new owner acceptance is claimed.
Two immutable historical context artifacts retain original source/run identity,
blocked results, independent objections, failed admission and unknown-charge exposure.
The workbook and all existing evidence, test infrastructure and acceptance files
remain unchanged. Independent mapping review is outstanding, as recorded in the
[pilot review](pilot-review-v0.1.md).

Unrun: full FAST/Python suite, existing mapped component suites, integration/runtime,
browser, Vitest, TypeScript/Vite, real-model/evaluator campaigns, Development semantic
corpora, Validation and sealed Holdout. No production or frontend behavior changed;
no stack was needed for the read-only validator. This record makes no full regression,
fresh-clone environment installation, capability execution, real-user utility,
independent-review or production-readiness claim.

The 17 warnings are 11 NFR behavior/verification gaps, three pilot behaviors without
executable verification paths, and their three scenarios without mappings. They do
not include the wider 75 TO_DEFINE capabilities, which remain explicit in the main
denominator/table. All USR-09 scenarios remain GAP despite partial component mappings.

Outstanding: define the other 75 capabilities' behavior subsets; review all pilot
mappings independently; design RES-05 controlled-corpus attribution; resolve BRF-06
reference/version defects through separately authorized work; keep Cluster 5 learning
deferred; characterize and approve NFR baselines; then consider a reviewed run-evidence
importer, additional selector adapters and the proposed eight-user/48–64-interaction
cohort described in the [README](README.md). No follow-on execution is approved here.

Push, PR creation, hosted CI and merge remain pending separate owner approval and a
scoped hosted runner-minute/cost ceiling. Existing policy currently routes scripts,
tests and schemas conservatively; no lower-cost CI routing is assumed or modified.

## Verified payload SHA256

- `scripts/quality/traceability.py`: `64c178b162cc12f4e885bd6574373b64b793b76805404c5470b9c72b5af65993`
- `tests/unit/test_quality_traceability.py`: `bc760e43d12030eee2a5a2dcef04bd4e194b2bfc1ce1c90b4c06f89efe044a01`
- `docs/quality/registry-v0.1.json`: `230ce9f462f4b70608ecc7f58addb6b66a1463984b95f11312ff98df629b19ad`
- `docs/quality/nfr-v0.1.json`: `2e4c764ae48f4cab47f65444c7b375655d40fe477132249a3ce59d8feac7211b`
- `docs/quality/reports/coverage-v0.1.json`: `835bd5664cd247e4de0e0f341be218ee6f1847e1188869505c5799fb8a445864`
