# CI cost and speed assessment — 14 October 2026

Status: local implementation on `chore/ci-cost-and-speed-optimization`, based on
`sj-integrated` `96410e747c267043f954aed7956499a942e376d2`. No push, new PR,
hosted CI, model/provider operation or merge is authorized/executed by this task.
Python 3.11 is the owner's sole supported baseline; the original dual-version
FULL requirement is superseded by that decision. Historical evidence is intact.

## Observed baseline

Read-only GitHub REST/CLI inspection of PRs #77–#80, Actions jobs/steps/logs and
branch protection on 14 October. These are job elapsed minutes, not an invoice;
rounded minutes sum each executing job rounded up, per
[GitHub billing rules and Linux runner pricing](https://docs.github.com/en/billing/reference/actions-runner-pricing).

| Run / event | Result | Executing jobs | Job elapsed runner-minutes | Rounded minutes | Earliest job start to last completion |
| --- | --- | ---: | ---: | ---: | ---: |
| [#77 final PR run 38542450350](https://github.com/suyog19/personalized-information-brief/actions/runs/38542450350) | Success | 7 | 14.87 | 17 | 6.75 min |
| [#78 final PR run 38550566190](https://github.com/suyog19/personalized-information-brief/actions/runs/38550566190) | Success | 7 | 16.33 | 19 | 7.27 min |
| [#79 final PR run 38559573973](https://github.com/suyog19/personalized-information-brief/actions/runs/38559573973) | Success | 7 | 18.02 | 21 | 18.23 min |
| [#77 merge push 38549550894](https://github.com/suyog19/personalized-information-brief/actions/runs/38549550894) | Success | 7 | 15.43 | 17 | 6.87 min |
| [#78 merge push 38551864373](https://github.com/suyog19/personalized-information-brief/actions/runs/38551864373) | Success | 7 | 18.77 | 22 | 8.10 min |
| [#79 merge push 38562014806](https://github.com/suyog19/personalized-information-brief/actions/runs/38562014806) | Failure | 7 | 17.02 | 20 | 8.18 min |
| [#80 run 38563906035](https://github.com/suyog19/personalized-information-brief/actions/runs/38563906035) | Cancelled | 7 | 26.65 | 30 | 16.38 min |

The #79 successful run has an unusually wide spread of job start timestamps;
the 18.23-minute span includes waiting between jobs, not 18 minutes of test work.
Account-wide runner scheduling/contention is a hypothesis, not confirmed by these
records. Reruns/cancelled intermediate commits add further cost; the sample above
does not claim to account for all monthly usage. Onboarding and provider/atlas
workflows are outside these Foundation totals.

Per-job observed successful PR sample (#77 / #78 / #79):

| Job | #77 minutes | #78 minutes | #79 minutes |
| --- | ---: | ---: | ---: |
| Fast Python | 0.90 | 0.93 | 0.93 |
| Fast web | 0.62 | 0.63 | 0.50 |
| Full Python 3.11 | 0.80 | 0.78 | 0.72 |
| Full Python 3.14 | 0.83 | 0.85 | 0.85 |
| Browser | 1.05 | 1.32 | 1.35 |
| Durable 3.11 | 5.80 | 5.53 | 6.42 |
| Durable 3.14 | 4.87 | 6.28 | 7.25 |

Confirmed duplication: units three times, package build three times, five Python
dependency installations, four npm installs, three browser installs, two PostgreSQL/Dapr setups
and two synthetic consent journeys per ready PR. All seven repeat on merge
pushes. Documentation changes also trigger all Foundation suites.

In #79's successful run, durable test steps take 293 seconds (3.11) and 330
seconds (3.14); environment startup takes 19 seconds each, browser setup 31/36
seconds and consent 14 seconds each. The real failure/recovery suites dominate,
so caching alone cannot deliver five-minute complete integration feedback.

## Proposed matrix and exact changes

| Boundary / operation | Before | Proposed |
| --- | --- | --- |
| Python baseline | 3.11 + 3.14 | 3.11 exclusively, including metadata/Docker |
| Routine source/shared-contract PR | 7 Foundation jobs | Scope + FAST Python + FAST web + INTEGRATION + gate (5) |
| Frontend-only PR | Same 7 | Scope + FAST web + INTEGRATION + gate (4) |
| Ordinary prose PR | Same 7 | Scope + gate (2); onboarding integrity separately |
| Draft | Two FAST jobs; heavy suites skipped | Scope + failing gate only; cannot authorize merge |
| Post-merge push | All 7 repeated | No Foundation run |
| Explicit FULL | Same 7 | All 5 jobs; FAST Python additionally builds package once |
| Unit/evaluation coverage | Repeated in full Python matrices | One FAST execution |
| Integration/runtime coverage | Mock/no-env repetition + two real versions | One real PostgreSQL/Dapr execution, all tests and A1–A14 |
| Browser regression/consent | Standalone regression + consent twice | One combined execution with consent enabled |
| Package compatibility | Three builds | One FULL build; also available locally |

No source-domain changes, semantic retuning, contract amendments or fixture
special cases. Scope uses Git base/head diff with no rename collapsing and no
workflow-level path filter. Shared/unknown paths fail closed to all suites.
The gate checks selected jobs even when another dependency fails or is skipped.
Existing fast names survive; removed matrix check names must not remain required.

Workflow safeguards: read-only contents permission, checkout without retained
credentials, PR cancellation, bounded job timeouts, pip/npm and Playwright caches,
dispatch default FAST, no workflow writes or generated commits, no automatic FULL
or merge-push Foundation run. Onboarding retains its checks with a timeout and
cancellation. Existing unrelated provider/atlas triggers are untouched.

Docker moves to the official Linux amd64 3.11 image pinned by digest
`8a00ecb83ed9d0864dfd102a1bdb2067fda907ceb30bb86d09da9ee558b19590`.
All 42 runtime dependency versions are preserved; platform wheel hashes are
regenerated for 3.11. `requires-python` becomes `>=3.11,<3.12`. Local test helpers
check the image baseline and accept an independently built test-image tag.
Active setup/CI documentation supersedes obsolete dual-version requirements;
historical dated reports remain unchanged.

## Reliability findings and bounded fixes

- #79 merge's 3.14 runtime job: 318 passed, one failure. Workbench diagnostic GET
  in `test_product_http_real_workflow_canonical_and_resume[direct]` returned 503.
  This is not the browser server startup path. Its exact cause is unresolved.
- Earlier #79 PR run 38558552072: 3.11 had 318 passed and one final-composition
  `partial` workflow unexpectedly FAILED. This is a separate unresolved failure;
  a Python 3.14-only cause is unsupported.
- #80's cancelled 3.14 job failed at the last two Dapr-runtime tests (A13/A14)
  then several later suites before cancellation. Sidecar/process recovery or
  test-order effects are hypotheses; no failure summary survived cancellation.
  Its 3.14 artifact contains only placement, scheduler and original-sidecar logs;
  the replacement-sidecar log and JUnit summary are absent. Actor-registration
  warnings occur before termination, but failure injection can produce those
  warnings intentionally, so they do not establish the cascade's root cause.
- Confirmed startup flaw: shell health polling expired without a failing exit.
  It now uses a bounded outbound-health probe and fails on deadline.
- Confirmed restart weakness: A13 assumed readiness after a fixed two seconds.
  It now waits for actual outbound health and fails if the child exits.
  No retry of application operations or assertion is added.
- Capture runtime worker logs with JUnit/sidecar/browser evidence to diagnose
  future failures. Existing artifact retention is preserved.
- The first local synthetic consent run failed when background learning changed
  the knowledge generation during GET, producing the intentional HTTP 409/UI
  refresh prompt (`KnowledgeProduct.view` guards generation consistency). The
  browser test now verifies one explicit user refresh only for 409 and requires
  HTTP 200 afterwards; any other error or second conflict fails. No application
  change, arbitrary delay or application-operation retry loop is introduced.
  The original failure log/context was preserved locally.

No conclusion that these readiness changes fix every 503 is justified.
Resource contention, worker registration and test-order effects remain hypotheses.

## Savings projections (not hosted measurements of this change)

Assume warm-cache Ubuntu Linux jobs, similar test counts and no retries/queueing.
Foundation job rounding produces these planning estimates:

| Run type | Rounded Foundation minutes | Wall clock expectation |
| --- | ---: | --- |
| Ordinary docs | 2 | 0.5–2 min |
| FAST dispatch | 4 | 2–4 min |
| Frontend-only ready PR | 9–11 | 7–10 min |
| Backend/shared/CI ready PR | 10–12 | 7–10 min; FAST feedback 2–4 min |
| FULL dispatch | 10–13 | 7–10 min |
| Merge push | 0 | No Foundation work |

One ready code PR: observed median 19 rounded minutes becomes projected 10–12
(37–47% reduction). Including its formerly repeated merge run (median 20)
reduces 39 to 10–12 (69–74%). Scope/gate are inexpensive but each uses a rounded
runner minute. No security-sensitive suites move to local-only verification;
packaging moves to explicit FULL/local use, not a dropped capability.

Monthly example: 20 PRs, two ready revisions each, one merge each, two separately
approved FULL milestones. Before: `40*19 + 20*20 = 1,160` Foundation minutes.
After, conservative: `40*12 + 2*13 = 506`; savings **654 minutes (56%)**.
At the published baseline Linux rate of USD 0.006/minute, savings are **USD 3.924
per month** for that volume. Onboarding, storage, other workflows, cancellations
and retries are excluded from both sides; actual account billing may differ.

## Local evidence and remaining approval

- Python 3.11.9: Ruff check/format, mypy (179 source files) passed.
- FAST: 992 unit/deterministic evaluation tests passed, two existing serializer
  warnings; Development corpus inspection passed (34 cases).
- Frontend: 114 Vitest tests passed; TypeScript/Vite build passed.
- Browser regression: 18 passed; consent-local and research-local skipped in the
  standalone run pending dedicated fixtures (recorded separately below).
- Packaging: sdist/wheel build passed; local pip dependency check passed.
- Docker: Python 3.11.17 hash-locked build passed under separate
  `pii-ci-python311:local` tag; no running DEV service was replaced.
- Lock comparison: all 42 pinned versions unchanged.
- actionlint 1.7.12 passed for both changed workflows; Bash syntax passed.
- Offline trigger/default/version/permission/timeout checks and 63 gate scenarios
  passed. Integration without explicit disposable configuration fails closed.
- Isolated Linux Python 3.11.17 / PostgreSQL / Dapr 1.18.4 + complete A1–A14:
  **319 passed in 873.49 seconds**, with one expected read-only pytest cache
  warning. Source was mounted read-only and independently named disposable
  containers were cleaned up. Local duration is substantially longer than the
  hosted sample; no profiling claim about that difference is made. Hosted
  projections use observed GitHub durations, not this local environment.
- Full collection: 1,311 tests = 992 FAST + 319 INTEGRATION, with no omitted
  directories or repeated tests. Built wheel declares Python >=3.11,<3.12;
  Docker pip dependency check and both modified PowerShell scripts' parsing pass.
- Dedicated synthetic consent browser: **1 passed in 11.5 seconds** after the
  focused conflict-recovery assertion. Combined regression/consent: **19 passed,
  1 skipped in 24.3 seconds**, driver exit 0. The separate research-local fixture
  remains unrun. Its prerequisite was not enabled in the old automatic suite
  either; this is not claimed as research-local browser coverage.
- Onboarding scanner passed on the final staged candidate: 4,048 tracked paths,
  857 relative Markdown links.
- Fresh-machine onboarding, account-level scheduling and new hosted YAML
  execution have not been verified. Historical evidence isn't new baseline proof.
  The local FULL wrapper was not run end to end in one OS process; its Python,
  package, image, integration and browser component commands were verified as
  described above, with the browser server on Windows and sidecar on Linux.

Representative exact commands (Python commands used Python 3.11):

```text
python scripts/verify.py fast --part python
npm test                                  # web/
npm run build                             # web/
python -m build
python -m pip check
docker build -t pii-ci-python311:local .
python -m pytest tests/integration tests/runtime --junitxml=/tmp/pib-dapr/local-results.xml
npm run test:browser                       # web/, synthetic consent explicitly enabled
actionlint -shellcheck= .github/workflows/checks.yml .github/workflows/onboarding-checks.yml
bash -n scripts/start_runtime_tests.sh
python scripts/check_onboarding_readiness.py
```

Runtime tests ran inside an independently built 3.11 container with read-only
source, explicit test environment and owned PostgreSQL/sidecar processes. No DEV
database, user credential volume or running application was reused. Initial
failure context and local run logs remain under ignored `.git/ci-analysis/`;
they contain synthetic fixture output and are not committed. The pre-existing
Microsoft atlas line-ending modification remains outside this change.

Before first push, obtain owner approval for **one ready PR run only**, expected
**11–13 rounded runner-minutes including onboarding**, with a proposed ceiling
of **35 runner-minutes / USD 0.21** at the cited Linux rate. Configured job timeouts
sum to 29 minutes including onboarding; the ceiling allows startup/rounding margin.
Storage uses existing retention and is separate from runner pricing. Stop for
a decision if this budget is exceeded or any rerun/additional push is needed.
Do not dispatch FULL, change branch protection or merge as part of this approval.

Transition: feature-branch push is not covered by old or new Foundation push
filters; opening the PR starts the new PR workflow. The ready PR's CI/workflow
change routes to all current 3.11 suites. Review the YAML before that push; do not
test syntax via repeated branch updates. Create the PR targeting sj-integrated
only after approval; no PR link exists at this deliberate stop boundary.

Recommended policy: require latest-head Foundation gate and independent review;
require up-to-date PR merge trees and prohibit direct integration-branch writes
when eliminating post-merge checks (a future merge queue needs its own trigger);
run FAST locally before each coherent push, require hosted risk-based integration,
budget explicit FULL at milestones, and investigate failures from retained logs
instead of automatically retrying them. Revisit narrower routing only with
evidence of boundary coverage. Python upgrades need separate owner approval.
