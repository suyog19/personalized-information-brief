# Issue #99 ? mandatory hosted cohort wiring

18 October 2026. Owner-approved narrow continuation from
`879a5ce669abbf921cae597693dc3a6f6325ad89` on
`feat/issue99-eight-user-cohort`, targeting `sj-integrated` at
`5f1950ca7401dcfb327aab5e797eab12499c02c0`.
[Owner authorization](https://github.com/suyog19/personalized-information-brief/issues/99#issuecomment-6249544780)
permits one push, one ready PR and one automatic hosted cycle, capped at 45 rounded
runner-minutes / USD 0.27 estimated compute plus artifact-storage exposure. No
reruns, further pushes, FULL dispatch, paid providers, merge or deployment.

## Correction and safety

Foundation previously selected neither `tests/local_cohort` nor the cohort's
isolated Playwright spec. A separate `cohort` job now uses the existing TEST
launcher and fixed `cohort-v1` profile. Its result is mandatory in Foundation gate
whenever integration is selected; existing FAST, integration/browser and onboarding
checks remain present. No production semantics or existing test selectors changed.

Prerequisites are explicit: Python 3.11, Node 24, Docker/Compose on the hosted
Ubuntu runner, ACL utilities, the existing pinned Dapr image Dockerfile targets,
PostgreSQL 17.6, matching built UI assets and Playwright's installed Chromium.
The cohort's Linux browser config chooses bundled Chromium; Windows retains Chrome.
The new POSIX lifecycle unit check also receives ACL tools in Fast Python.

`scripts/ci_cohort.py` executes create/up, eight journeys, exact native receipts,
64 successful sessions, owned runner stop/start, the restart witness and two browser
checks. Missing/duplicate selectors, setup/call/teardown skips/errors, mismatched
JUnit identities, partial sessions or a browser count other than 2/0/0 fail the
job. It invokes no substitute test runner. Cleanup runs in `finally`, re-reading
manifest authority, checking the daemon and validating exact resource receipts
before disposal; failures remain failures. No Docker socket enters a container.
Hosted job timeout/VM teardown remains the last boundary for abrupt cancellation.

The #98 persona JSON retains its recorded bytes. A path-specific Git whitespace
attribute recognizes its CRLF, retaining trailing-space and space-before-tab checks.
No historical source/evidence digest, workbook byte, fixture meaning or acceptance
status is changed. Original 64-session and #98 reports remain historical evidence;
they are not overwritten with this continuation's results.

## Focused verification

- Windows launcher/selection/count/cleanup tests: 78 passed, 5 POSIX-only skips.
- Native Linux Python 3.11 container, separate operator UID 1000 and fixture UID
  10001: 83 passed, zero skips. Includes actual ACL creation/read/write validation,
  descriptor/race protections, ownership rejection and required-result negatives.
  This container has no network or Docker socket during tests. Its temporary build
  copied only allowlisted test/tool/workflow inputs; no private configuration.
- CI routing tests: 19 passed. Workflow YAML parses and gate requires cohort.
- Cohort Playwright configuration with bundled Chromium selects exactly the TECH
  and CRICKET cases. No email/OTP/login flow is used.
- Ruff check/format and full target-to-feature whitespace checks passed. The
  path-specific CRLF handling preserves the original #98 persona bytes.
- Existing onboarding content/link scan passed before adding this report; it is
  repeated after staging the final tracked inputs.

Local Linux permission/control tests supplement the existing real Linux-container
PostgreSQL/Dapr stack. A complete native Ubuntu-host Docker/Chromium lifecycle is
first established by the authorized hosted cohort job, not claimed from a Windows
host. No WSL integration setting, Docker socket exposure or DEV resource was changed
in order to simulate that environment.

Preflight-only failures were retained in the session: a new synthetic JUnit unit
fixture initially omitted the standard `testsuites` envelope; its fixture was
corrected. The temporary Linux preflight image initially omitted the unchanged
`ci_scope.py` dependency; its allowlisted build context was completed. Final
focused runs above passed. Neither was a cohort application failure or hosted rerun.

## Budget and evidence

Foundation timeout allowances: scope 2, Fast Python 5, Fast web 5, existing
integration/browser 20, cohort 8, gate 2; onboarding adds 3. Total configured
allowance: **45 minutes**. Timeouts are not a billing guarantee: post-job handling
and per-job rounding are recorded from actual run timestamps. Recent standard
Foundation integration took 15m17s; the prior local cohort suite took 237.860s plus
7.868s restart and 2.612s browser. Forecast one standard cycle plus cohort/setup:
approximately **30?33 rounded Linux runner-minutes**, USD **0.18?0.198** using the
owner's USD 0.006/min estimate. Stop on any mandatory failure or budget risk;
no retry or further push is authorized. Actual results are recorded in the PR and
owner report after the single hosted cycle, without another source push.

The cohort artifact contains the manifest and bounded synthetic execution receipts,
not build contexts, credentials or environments. Retention is explicitly 7 days;
expected additional compressed storage is below 1 MiB. Existing runtime artifacts
retain their existing exposure and policy. Actual artifact bytes and expiration
are reported separately from compute; no account-level storage billing estimate is
invented. Both cohort data and browser errors remain synthetic/redacted.

## Interpretation and stop boundary

The [eight-user evidence](eight-user-cohort-v1.md) remains 8 users / 64 local
chronological sessions with consent, persistence, isolation and restart assertions.
Synthetic model responses do not establish genuine AI intelligence, research
semantic quality or longitudinal personalization benefit. Monitoring, final
brief/feedback composition and physical/backup purge remain outstanding. Workbook
status and formal owner acceptance remain unchanged. Gmail aliases and real IAM
are out of scope. No PR #90, DEV pooling or frozen evaluation changes.

Only one initial hosted cycle is authorized. A mandatory failure, unexpected
skip/cancellation, missing cohort case, changed target/source or possible budget
overrun stops this continuation without an automatic correction/review cycle.
No merge is performed; successful checks yield READY FOR OWNER MERGE only.

## Completed local orchestration witness

The one local end-to-end CI-helper verification passed: run
`a7b1ba7bc87643b2bbefdd7aa26f866c`, 8 journeys, 64 completed sessions, 1 restart test,
2 browser tests and zero skips. Owned resources were disposed successfully.
Elapsed from manifest-output creation through final disposal: 325.536 s.
Raw receipts remain outside Git at
`C:/Users/ADMIN/AppData/Local/Temp/pii-test-v1/pii-test-ci99-a7b1ba7bc87643b2bbefdd7aa26f866c`.
The manifest records the original HEAD with dirty CI-wiring inputs; pinned consumed
file hashes identify those inputs rather than claiming execution at a later commit.
CI helper SHA256: `3ccaaac3e48e36d4e7034f96822ae6e211819695ee05c648c5cb26bd5f9e23ca`.
The hosted run still must establish the complete Ubuntu-host/Docker/Chromium path.
