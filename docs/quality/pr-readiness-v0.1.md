# Issue #92 local verification and proposed PR

18 October 2026. Branch `feat/issue92-qe-traceability`; verified implementation
`0aecd6a20e5d4ac5eca5c69e749c37cbaf4fa105`. Target `sj-integrated` resolves locally
to `cfdabd18c0bea2f20885cf0ce2e66cbfbec3cb66`, also the merge base. No remote
freshness or future PR merge-tree verification is implied. This record's commit
contains documentation only; its exact SHA is reported in the delivery message.

## Local environment and invocation

Windows `Windows-10-10.0.26300-SP0`, Python 3.11.9, existing temporary venv
`C:\Users\ADMIN\AppData\Local\Temp\pib-qe92-venv`. From the worktree:

```powershell
$env:PYTHONDONTWRITEBYTECODE = '1'
& C:\Users\ADMIN\AppData\Local\Temp\pib-qe92-venv\Scripts\python.exe scripts/verify.py fast
```

The unmodified authoritative wrapper runs Ruff lint/format, mypy, unit/evaluation
tests, Development corpus inspection, Vitest and TypeScript/Vite build. No stage
was replaced with a narrower command or a failure-masking flag.

Python packages: pytest 9.1.1, Ruff 0.17.1, mypy 1.20.2, jsonschema 4.26.0,
Pydantic 2.14.1, OpenAI SDK 2.54.0, dapr-ext-workflow 1.18.3, psycopg 3.3.6,
botocore 1.43.114. Node v24.15.0; npm 12.0.2. The SDK's installation is a local
test/type-check prerequisite, not a provider/model operation.

Initial FAST attempt exited 1 after **16.1823074 seconds** at mypy because the
temporary venv lacked the already-declared `openai` package. Ruff lint passed and
format reported 1,022 files already formatted. Mypy checked 198 source files and
reported one missing-import error in `src/pib/adapters/openai/model.py:4`.
Pytest, corpus inspection, Vitest and build were not reached. Start/end:
18 October 2026, 11:50:44.868873-11:51:01.059264 IST. This missing prerequisite
is an environment failure; it is not evidence of an Issue #92 implementation defect.

Prerequisites were then installed using the workflow's existing
`python -m pip install -e '.[dev,openai,runtime,iam]'` and `npm ci` in `web/`.
No dependency declarations or lockfiles changed. `pip check` passed. npm installed
155 packages, audited 156 and reported zero vulnerabilities; npm 12 warned that
esbuild's postinstall script was blocked by its install-script policy. That policy
was not bypassed; subsequent test/build results are recorded below.

Local console captures are outside Git under `%TEMP%`:
`pib-issue92-fast-20261018.log` and `pib-issue92-fast-20261018-attempt2.log`.
They are local diagnostic captures, not portable or imported execution receipts.
SHA256 of those captures, respectively:
`2fa2edc5d32f69b0154fab917a31751fd3f4bb25414795b9eca9ba8f227f7bac`
and `6f5fee38c607adc04e2b247e47826f8cf4e63085d4c720ccb49cd5a0eb85720e`.

## Final FAST result

Second authoritative invocation: **PASS, exit 0, 103.5205284 seconds** end to end.
Start/end: 18 October 2026, 11:51:36.620071-11:53:20.156980 IST. These measurements
exclude dependency installation. Stage durations below are the tools' own reported
durations; individual lint/format/mypy durations were not instrumented.

| FAST stage | Exact observed result |
| --- | --- |
| `python -m ruff check .` | All checks passed |
| `python -m ruff format --check .` | 1,022 files already formatted |
| `python -m mypy` | Success, 198 source files |
| `python -m pytest tests/unit tests/evaluation` | 1,513 passed, zero skipped/failed, two warnings, 49.87 seconds |
| `python -m pib.evaluation inspect-corpus --partition development` | DEVELOPMENT, 34 scenarios; inspection only |
| `npm test` in `web/` | Nine test files / 131 tests passed, zero skipped/failed, 27.26 seconds |
| `npm run build` in `web/` | TypeScript build and Vite 7.3.7 production build passed; Vite reported 38 modules and 2.40 seconds |

The two Pydantic serializer warnings are from
`test_final_brief.py::test_material_objection_vetoes_accept_label` (list where a
tuple of FidelityObjection is expected) and
`test_final_brief.py::test_omitted_material_qualifications_fail` (string PARTIAL
where an enum is expected). Those test files are unchanged from the original
reviewed revision; the same warning class was recorded in earlier project FAST
evidence. No Issue #92 regression is established by these warnings. PowerShell's
merged stream also labeled npm notices as NativeCommandError records; all final
child commands and the wrapper exited successfully. These notices are not failed
test assertions. npm's blocked esbuild postinstall did not prevent tests/build.

No FAST stage was skipped in the successful invocation. PostgreSQL/Dapr integration,
Playwright browser execution, packaging/FULL, fresh-clone readiness, NFR measurements
and paid semantic/model/provider evaluations were not run. The Development
inspection and deterministic evaluation tests are not live semantic acceptance.

Recommendation: local FAST and original-review reconciliation conditions are now
satisfied for the reviewed implementation. Proceed only to owner approval for
the proposed push/PR/hosted budget; retain the supplied APPROVE WITH CONDITIONS
disposition and separate domain/owner acceptance. The final added documentation
receives repository-integrity/report/diff checks rather than another full FAST run.

## Registry and preservation checks

The validator returns valid with zero errors. Both committed reports reproduce
exactly, including JSON serialization and Markdown text after platform newline
normalization. No regeneration was necessary. Population: 78/78 capabilities,
three DEFINED subsets / 75 TO_DEFINE / zero exclusions; 12 behaviors, 12 scenarios,
nine mapped behaviors, 15 selector records (14 scenario contributions and one
component-only record). The 17 warnings remain 11 NFR verification gaps, three
semantic scenario mapping gaps and their three behavior gaps. All 11 NFR targets
remain PROPOSED. All four USR-09 scenarios remain GAP.

Current-registry execution/pass counts remain zero. Local FAST results are separate
verification evidence; the registry has no execution importer. Integration remains
NOT_RUN and semantic adequacy NOT_ESTABLISHED.

All 17 distinct pinned reference payloads, including the workbook, original
verification/pilot review, source references, mapped tests and historical evidence,
compare byte-for-byte with `9c90ecd`. This task changes only documentation in
`docs/quality/`; Issue #91 infrastructure, Cluster 5/PR #90, workbook, frozen corpora,
historical semantic evidence and existing QA gates remain untouched.

Final documentation checks: `python -B scripts/check_onboarding_readiness.py`
exited 0 over 4,264 tracked paths and 1,111 relative Markdown links; five reviewed
non-secret patterns and 31 copied-source links. This is working-tree integrity,
not privacy/Git-history clearance. `git diff --cached --check` passed. The staged
set contains only this record, the external-review record and the quality README;
there are no unstaged or unexpected untracked files. Expected ignored caches,
installed dependencies and build output remain local. No registry/report files
were modified, and both reports reproduce after the documentation additions.

## Proposed PR title and body

Target: `sj-integrated`. Title: **Add read-only capability and NFR traceability for Issue #92**.

The workbook alone does not connect capability promises to scenario contributions
and verification gaps. This MVP adds versioned capability/behavior/scenario/test
relationships, an independent proposed NFR inventory, a read-only validator and
reproducible JSON/Markdown reports. It accounts for all 78 workbook IDs and pilots
RES-05, BRF-06 and USR-09 without promoting workbook status or inferring acceptance.

The correction validates every mapping/scenario edge, separates MAP-014's default
SEND component contribution from MAP-015's existing OPTIONAL SEND/DEFER integration
selector, and requires capability-specific exclusion decisions. Independent reviewer
attribution and multidimensional scenario classifications are representable.

Verification: see the final FAST table above and [correction verification](corrections-v0.1.md).
The prior focused independent review reported 45 validator tests and 28 mapped unit
cases passed, two integration selectors collected only, and no new blocking defect.
The [externally supplied review](independent-delta-review-v0.1.md) remains
APPROVE WITH CONDITIONS; all three original major findings are FIXED and original-
review reconciliation is satisfied. Recording this evidence does not create a new
reviewer identity, hosted approval, semantic assessment or owner acceptance.

Coverage remains partial: nine of 12 behaviors have contributing static selectors;
15 selector records do not establish complete behavioral coverage. All 17 warnings
remain visible (11 NFR + three semantic scenario + three behavior gaps), with the
other 75 capabilities retained as TO_DEFINE. Zero registry executions/passes are
imported. Integration/browser execution, NFR measurements, fresh-clone readiness
and real-model/evaluator studies are unverified. Whole-file hash churn is deferred.
The eight-user / 48-64-interaction cohort remains an unexecuted follow-on.

Scope is `docs/quality/`, `scripts/quality/traceability.py` and its dedicated unit
tests. No runtime, shared fixtures, CI workflows, dependency declarations, workbook,
historical evidence or QA authority changes. No migrations. Rollback is a narrow
revert of these additions. Applicable five-lane/cross-boundary review and owner
acceptance remain required; no merge is authorized.

## Proposed hosted CI budget (not authorization)

Read-only local routing command:
`python scripts/ci_scope.py --base sj-integrated --head HEAD` selects Python FAST,
web FAST and INTEGRATION, with FULL false. Although this task runs no integration,
the eventual ready PR selects it under the unchanged conservative router. The
documentation paths also select onboarding integrity. No provider/atlas workflow
path matches the current branch diff. No hosted run was started by this task.

Read-only observation of existing successful [Foundation run 39016679370](https://github.com/suyog19/personalized-information-brief/actions/runs/39016679370)
on target-parent revision `6dec504989d5f5aa902e68dbb106d2257c991a0e`:

| Job | Elapsed seconds | Rounded runner-minutes |
| --- | ---: | ---: |
| Scope | 7 | 1 |
| Fast Python | 44 | 1 |
| Fast web | 38 | 1 |
| Integration and browser | 836 | 14 |
| Gate | 4 | 1 |
| [Onboarding run 39016679374](https://github.com/suyog19/personalized-information-brief/actions/runs/39016679374) | 11 | 1 |
| Total | 940 | 19 |

This is elapsed-job evidence, not an invoice or a new execution for Issue #92.
Plan **19-25 rounded Linux runner-minutes** for one ready PR run including onboarding,
assuming similar caches/workload and no retries. The current configured timeouts
sum to 37 minutes (2 + 5 + 5 + 20 + 2 + 3), so propose a conservative **45 runner-
minute / USD 0.27 ceiling**, allowing startup/rounding margin. The historical
11-13-minute projection is not used as the current estimate.

[GitHub's runner pricing](https://docs.github.com/en/billing/reference/actions-runner-pricing),
checked 18 October 2026, lists standard Linux x64 at USD 0.006/minute and rounds
each job up to whole minutes. Expected paid runner equivalent: USD 0.114-0.150,
before included allowance/public-repository treatment; account billing was not
audited. Existing cache/artifact storage is separate from this runner ceiling.
This proposed operational ceiling is not a configured billing enforcement limit.

Owner approval should explicitly cover one coherent branch push and ready PR
creation targeting `sj-integrated`, including the automatically selected integration
job, within that ceiling. No FULL dispatch, rerun, extra revision push, merge or
changed retention is included. Additional execution or expected overrun requires
a new decision. Stop before push/PR until that approval is supplied.
