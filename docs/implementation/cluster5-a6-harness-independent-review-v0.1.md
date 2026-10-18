# Cluster 5 PR90 A6 harness independent review v0.1

18 October 2026. Separate reviewer `/root/a6_independent_review` reviewed the
working-tree correction against local HEAD `9bb51a6`, AGENTS.md, CONTRIBUTING.md and
the retained [earlier recovery evidence](cluster5-ci-recovery-report-v0.1.md).
The earlier independent review and failed evidence remain unchanged.

**APPROVE the focused test-harness correction. Overall local integration is NOT
PASS: the complete ordered suite has two failures. No push, hosted spending, merge
or functional acceptance is approved by this review.**

## Correction and evidence

Reviewed files are `tests/runtime/test_dapr_runtime.py` and the new
`tests/unit/test_worker_readiness_fixture.py`. The former replaces the fixture's
30-second outer startup wait with a helper using a finite 45-second envelope:
30 seconds for SDK startup plus 15 seconds for process/import/application bootstrap
and marker scheduling. The retained failed ordered run recorded marker creation
31.438 seconds after worker-log creation, beyond the old outer deadline. This
supports correcting the overlapping timeout envelope; it does not explain the
startup delay or prove the original partial-launch 503 cause.

The reviewer independently inspected installed Dapr Workflow SDK 1.18.3. Its
documented `wait_for_worker_ready` default is 30 seconds; `start` raises when stream
readiness fails. See the [versioned SDK source](https://github.com/dapr/python-sdk/blob/v1.18.3/ext/dapr-ext-workflow/dapr/ext/workflow/workflow_runtime.py).
The additional 15 seconds is an explicit bounded harness allowance, rather than
a claim that every host must finish bootstrap within that duration. A slower or
failed worker still fails this test fixture; polling adds ordinary approximately
0.1-second scheduling tolerance.

Success still requires the existing ready marker. Process liveness alone cannot
succeed. The helper checks process exit before accepting the marker, distinguishes
exit from timeout, and retains fixture teardown. Failure diagnostics contain elapsed
time, deadline, exit code, marker presence, log basename and byte count. They do not
print raw logs, environment, full temporary paths, request content or credentials.
No production timeout, retry, SDK, runtime implementation, failure-injection
expectation, canonical semantics or frozen artifact changes are in this correction.

The deterministic regression cases exercise successful marker arrival after the old
30-second cutoff, early exit, exit at SDK timeout, already-exited process with a
marker, and a live process that never produces a marker. They verify bounded waits
and diagnostic privacy. These establish harness control paths, not real-model
quality or semantic reliability.

## Verification checkpoint

The independent reviewer ran
`.venv-ci/Scripts/python -m pytest tests/unit/test_worker_readiness_fixture.py -q -p no:cacheprovider`:
**5 PASS in 12.64 seconds**. The reviewer made no code edits, provider calls, pushes
or CI dispatches. This review document is the only reviewer-owned write.

The implementing agent reports the following local results; the complete ordered
run uses separate fresh disposable PostgreSQL, sidecar and scheduler resources:

- Exact-hosted-dependency isolated A6: **1 PASS in 21.30 seconds**.
- Adjacent complete `test_dapr_runtime.py`: **25 PASS in 172.79 seconds**, zero skips.
- Dependency witness: **57/57 hosted versions match**, Python **3.11.17**.
- FAST: Ruff PASS; format **1103 files PASS**; mypy **210 files PASS**; Python
  **1648 PASS in 68.16 seconds**, with two existing serializer warnings;
  Development corpus inspection **34 cases** (not a semantic quality verdict);
  frontend **131 PASS** and build PASS.
- Complete ordered integration/runtime suite: **462 PASS / 2 FAIL / 0 SKIP**,
  464 total, **1767.061 seconds**. A6 passes in **4.424 seconds**.
- Browser regression with synthetic consent fixture: **23 PASS / 2 environment-gated
  SKIP in 27.9 seconds**. The real HTTP/PostgreSQL/Dapr consent case passes in
  15.1 seconds. Research-local and final-brief-local require dedicated URLs absent
  under the hosted-equivalent prerequisites; they remain unrun in this cycle.
- Final repository-integrity: **PASS**, 4358 tracked paths and 1191 relative links;
  five reviewed patterns and 31 copied-source links. The reviewer inspected private
  `onboarding-final.log`. Implementer reports target-to-working-patch and committed
  branch diff whitespace checks PASS, target ancestry PASS and all 282 preserved
  file hashes unchanged. The staged index is empty, which is not staged-change
  verification credit. Production source, migrations, evaluation and dependency
  changes against the original PR head remain absent.

The reviewer independently read the final private `exact-results.xml` and UTF-16
`exact-suite.log`. They agree on the two failures:

- `tests/integration/test_attention.py::test_attention_reuses_authorized_published_history_and_retains_its_source_dependency`:
  `ValueError: attention technical privacy denied` at
  `src/pib/agents/research/attention.py:452`, in the pre-model technical privacy
  guard. This is outside the changed worker fixture. Its cause is not established.
- `tests/runtime/test_integrated_research_workflow.py::test_api_research_qualified_and_material_review_veto[veto]`:
  initial launch returns HTTP 503 `UNAVAILABLE`, where line 128 expects 202.
  The exact failing await and cause remain unrecovered; no shared cause with the
  original partial-launch 503 is proved.

The full-run A6 pass and unchanged reviewed diff support the narrow harness
disposition; they do not cure these failures. The all-applicable-local-checks-pass
condition is unmet. Retain the patch locally; do not commit/prepare a hosted cycle,
push, rerun speculatively or extend this approval to another source correction.

Closing review also read the final recovery record, README, current status and
append-only continuation of the earlier recovery report. They consistently record
the actual failures, historical evidence and unresolved causes, without claiming a
successful overall local gate. The reviewed test working-byte SHA-256 values remain
`e59c0678c2e9b4d13fe5b910982e8e1c3ed9dbf1b86ef90c9111dba2737cb7e5`
and `37b38c35305d709d387e5de6a3c81bfcbaa82475196e4cdc8e74e1b01692ffe3`,
respectively. No blocking finding applies to this narrow code correction or its
final factual record. The two complete-suite failures continue to block PR
integration and the conditional hosted continuation.

The reviewer independently inspected private `browser.log` and Playwright
`browser-test-results/.last-run.json`: all 23 executed cases pass and the latter
records `status: passed` with no failed tests. The PowerShell wrapper exits 1 after
classifying an npm notice on stderr as `NativeCommandError`. The wrapper failure
is retained and distinguished from the passing Playwright test outcome; it is not
reported as a successful shell command.

Runner setup errors occurred before relevant tests and are retained as evidence;
correcting entrypoint/quoting and Docker CLI availability does not reclassify them
as passing tests. Earlier failed runs, original 503 and unrelated atlas working-tree
change must remain preserved. A passing new run cannot retrospectively change
historical failure disposition.

## Review lanes and remaining authority

This test-only correction belongs to Product & Platform, lane 5. It changes no
shared domain contract, Research Intelligence behavior, Evidence & Independent
Evaluation judgment/publication authority, Ongoing Fulfilment behavior or Relevance
& Personalization consent boundary. No new cross-boundary contract review is
triggered; existing independent and cross-boundary reviews remain necessary for
the overall PR. This review covers the narrow correction only.

The proposed next hosted authorization is **at most USD 0.30 for one ready-PR
cycle**, pending owner approval after all applicable local checks pass. Independent
workflow inspection totals 37 Linux job-minutes (Foundation 34; onboarding 3).
Allowing 43 rounded/setup minutes at USD 0.006/minute yields USD 0.258, plus
USD 0.042 artifact/measurement margin. This is a prospective monitored ceiling,
not an invoice or platform-enforced billing cap; account allowances are unknown.
No FULL dispatch, speculative reruns, model/provider calls or merge authority is
included. Historical local ordered duration exceeded the hosted integration job's
20-minute timeout; shared-host timing does not establish hosted duration, and the
unchanged hosted timeout remains a verification risk. Prior unused estimated
budget does not authorize another run.

Engineering integration into `sj-integrated` remains the objective. Cluster 5
functional acceptance remains pending: Gate C NOT PASS, Gate D BLOCKED/NOT RUN,
integrated C5-BM NOT ESTABLISHED and C5-BE NOT DEMONSTRATED. Original partial-launch
503 causality remains unresolved. No acceptance, semantic or publication-policy
change follows from this harness review.
