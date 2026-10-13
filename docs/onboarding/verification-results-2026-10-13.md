# Repository onboarding verification results ? 13 October 2026

Branch: `chore/repository-team-onboarding`; PR #74 remains draft and unmerged.
Reviewed starting head: `c2be8850418e6662fb286e4d8c41073e5f9aad5f`.
Application baseline: `fb6997d05934fbc5e693792931da6e60ecf40a44` (PR #73).
The fixes and this report form the verification commit; exact hosted commit/results are recorded in PR #74 after execution.

## Scope and preservation

No changes to application source, prompts, accepted semantics, migrations, evaluation corpora, financial ledgers or captured provider evidence. No paid model/provider requests, IAM changes, permission changes or production deployment. The pre-existing local modification to `research-poc/search-provider-atlas/microsoft/integrity.json` is excluded from this commit.

Local verification used a fresh local Git clone without private files or caches, a new Python venv and `npm ci`. This is a same-machine source/install check, not independent GitHub access or five-developer acceptance. Fixture suites used new `pii_onboarding_*_tests_20261013` databases on the existing local PostgreSQL server, with separate test sidecars and no provider credentials. Existing application volumes and private evidence were retained. Test databases are not evidence of semantic quality.

Environment: Windows PowerShell 5.1.26100.9549; Python 3.11.9; Node 24.15.0; npm 12.0.2; Docker client/server 28.3.2. PostgreSQL/Dapr tests execute Linux Python 3.14 with pytest 9.0.2; local Python uses pytest 9.1.1. The test image uses the existing pinned dependencies and mounts current source read-only. A separate image was built as `pii-onboarding-runtime:20261013` without replacing the running application image.

## Local results

| Command/check | Exact outcome |
| --- | --- |
| Python fresh venv + editable dev/openai/runtime/iam/evaluation install | PASS |
| `npm ci` | PASS; 0 reported vulnerabilities |
| `python -m ruff check .` | PASS |
| `python -m ruff format --check .` | PASS; 872 files formatted |
| `python -m mypy` | PASS; 170 source files |
| Initial `python -m pytest tests/unit -q` | 903 passed in 31.29s before scanner regression tests |
| Final `python -m pytest -q` | 1021 passed, 205 skipped in 20.75s; includes five new scanner tests |
| `npm test` | 106 passed, 5 files; 25.80s |
| `npm run build` | PASS; TypeScript + Vite |
| `python -m build` | PASS; sdist and wheel |
| `docker build -t pii-onboarding-runtime:20261013 .` | PASS |
| `scripts/local-dev.ps1 config` | PASS; six normal services validated; no resolved secrets printed |
| `scripts/test-local-dev.ps1 -FullRuntime -TestDatabase pii_onboarding_tests_20261013` | 298 passed, 2 skipped in 539.10s |
| Final launcher cleanup regression, `-IntegratedResearch` | 38 passed in 89.01s; runner/sidecar cleanup verified |
| Final `npm run test:browser` | 16 passed, 2 skipped in 18.1s |
| `scripts/test-research-browser.ps1 -Case supported -TestDatabase pii_onboarding_browser_tests_20261013` | 1 passed in 18.8s |
| Same browser fixture, `-Case partial` | 1 passed in 18.0s |
| Same browser fixture, `-Case source-only` | 1 passed in 15.4s |
| GitHub rendering of current architecture | Both Mermaid diagrams rendered; diagram labels and relative guide links inspected |

Full Runtime includes PostgreSQL transaction, ownership, migration, durable workflow, research budget/financial status and recovery tests. Migration 17 compatibility tests passed against an isolated legacy-marker database and preserved its prior admissions, observations and publications. No historical SQL was rewritten.

The two local runtime skips are A12 (stop disposable PostgreSQL container) and A13 (kill/restart explicitly owned sidecar process). The local test launcher uses a shared PostgreSQL service and a Docker sidecar, so these injection prerequisites are absent. They must be exercised in the existing disposable Linux CI job, not by stopping the shared local database.

The two browser-suite skips are `consent-local.spec.ts` and `research-local.spec.ts`, which require explicitly started unpaid boundary servers. Research was subsequently verified independently for all three modes above. A temporary Docker adaptation of the consent fixture failed readiness because `tests.standard_local_server` listens on container loopback; its supported Linux CI topology runs the server and browser on the same host. No consent application change was made to force this fixture to pass.

## Security and documentation

Gitleaks 8.30.1 with default rules and redacted output scanned 482 commits / approximately 460.61 MB: 140 candidates, exit 1. Review classified 104 artifact SHA-256 hashes, 18 upstream curl placeholders, 16 upstream example pagination tokens and 2 synthetic rejection fixtures. Exported tracked tree: 60 candidates, exit 1; 42 hashes, 9 curl placeholders, 8 example pagination tokens and 1 synthetic fixture. No candidate was confirmed as a credential. This is a reviewed scanner result, not a claim that the scanner returned zero findings. The value-free [triage record](security-scan-triage-2026-10-13.json) preserves candidate paths, lines, commits and classifications.

The repository checker covers tracked text and relative inline Markdown links, now including links with spaces. Two reviewed non-secret matches are bound to exact line/match hashes; four immutable upstream Markdown snapshots have explicit content digests and 31 source-relative links. Snapshot changes require a new review, and snapshots still undergo credential scanning. Two first-party relative links were corrected. Three archive bodies are compared with the merged baseline, allowing only link-destination relocation. Their historical Markdown hard-break whitespace is preserved and excluded from the formatting-only diff check.

Fresh Windows Python tooling initially produced 20 advisory entries in pip 24.0/setuptools 65.5.0 (including duplicate IDs). Updating only venv tooling to pip 26.2.1/setuptools 84.0.0 removed these findings. `pip-audit` then reported no known vulnerabilities; the editable project itself is not on PyPI and is explicitly skipped by the advisory service. `pip-audit -r requirements-runtime.lock --no-deps --disable-pip` found no known vulnerabilities in the 42 pinned entries. Normal Windows lock resolution correctly failed Linux-wheel hash validation; hashes were not weakened or replaced. The Docker build validated the intended Linux lock. npm reported zero known vulnerabilities. These audits query advisory registries, not paid APIs.

## Genuine onboarding issues fixed

- New readiness script failed Ruff and treated immutable copied-source links and exact non-secret fixtures as repository failures; added scoped digest-bound review records and five regression tests.
- Two maintained documentation links pointed to absent paths.
- Windows PowerShell 5.1 treated pip/npm/Compose stderr notices as fatal errors despite successful process status; launchers now use native exit codes and restore their error preference. The runtime test runner is named, checked for conflicts and stopped on cleanup, preventing abandoned test processes after launcher errors.
- Research browser tests selected every alert instead of the research error, conflicting with the separately displayed personalization alert; the assertion now targets the intended error.
- Browser fixture database name could not be overridden; added a validated disposable database option.
- Setup omitted current Node requirements and venv tooling upgrades; documented Node 24 and the platform-specific runtime lock.

## Checks not established by this work

- Independent new-user GitHub access, approved IAM assignments, personal DEV OTP login and authorized normal saved-item CRUD.
- Fresh-machine `up`, credential refresh, `down/up` persistence and five independent developer setups. The existing local stack was not stopped, reset or reprovisioned.
- Live model/source semantic Development, Validation or Holdout acceptance: deliberately unrun under the no-paid-call constraint.
- Human privacy/rights/retention signoff for all historical evidence, semantic PII review, provider-side credential validity, binary OCR, or unrelated remote branch history. Automated scans do not prove these.
- CODEOWNERS identities and branch-protection configuration: actual team identities/access decisions are absent; no settings changed.

Hosted full-suite execution and exact-head checks are recorded on PR #74. Any failed, skipped or unavailable hosted check must remain explicit; this report does not authorize merge or declare complete independent onboarding.
