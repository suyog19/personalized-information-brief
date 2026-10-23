# Cluster 5 PR90 focused A6 harness recovery v0.1

18 October 2026. Owner approval covers a minimal A6 worker-readiness harness
correction, independent review and unpaid local verification. No push, hosted CI,
model/provider call, semantic change or functional acceptance is authorized.
Engineering integration into `sj-integrated` remains the objective.

**Overall local verification NOT PASS.** The reviewed A6 correction passes its
focused, adjacent and ordered-suite checks, but the complete ordered suite has two
other failures. The all-pass condition for preparing the PR push is not met. The
reviewed patch is retained locally; no new commit, push or hosted run is prepared.

## Correction

The fixture previously allowed 30 seconds for the complete child startup, while
Dapr Workflow SDK 1.18.3 itself permits 30 seconds for stream readiness inside
`WorkflowRuntime.start()`. See the [versioned SDK implementation](https://github.com/dapr/python-sdk/blob/v1.18.3/ext/dapr-ext-workflow/dapr/ext/workflow/workflow_runtime.py).
The preserved failed run's marker appeared 31.438 seconds after worker-log creation.
The SDK raises if its own startup wait fails; the marker is written only after
successful worker startup. This establishes an inconsistent outer budget, not the
cause of the original startup delay or the earlier partial-research launch 503.

`tests/runtime/test_dapr_runtime.py` now uses a finite 45-second fixture envelope:
30 seconds for SDK readiness plus 15 seconds for interpreter/import/composition
and marker scheduling. This bounded overhead allowance accommodates the observed
startup without promising success on an arbitrarily slow host. The unchanged
marker remains necessary; an exited process fails even if a marker exists. Early
crashes, SDK startup failure and a live worker without a marker still fail.

Failure diagnostics distinguish exit from timeout and report elapsed time, outer
deadline, exit code, marker presence and log basename/byte count. They omit raw
logs, environment, full temporary paths and request/connection content. Logs remain
private in pytest evidence. Existing process teardown is retained.

Five deterministic regression cases cover readiness after 30 seconds, early exit,
exit at SDK timeout, an already-exited process with a marker, and a live process
that never becomes ready. Production timeouts, retry behavior, runtime semantics,
failure-injection expectations, dependencies and frozen artifacts are unchanged.

## Local verification

Tested source starts from `9bb51a6e6c7192e1eb96c3ce825cc2590fabeda3` plus the two
reviewed test files. Their working-byte SHA-256 values are
`e59c0678c2e9b4d13fe5b910982e8e1c3ed9dbf1b86ef90c9111dba2737cb7e5`
(`test_dapr_runtime.py`) and
`37b38c35305d709d387e5de6a3c81bfcbaa82475196e4cdc8e74e1b01692ffe3`
(`test_worker_readiness_fixture.py`). No new commit is created on a failed local
gate. Full ordered verification uses a separately created PostgreSQL
17 container, Dapr 1.18.4 sidecar/placement/scheduler and empty scheduler/database
state. The focused A6/lifecycle stack is separate. Both are disposable synthetic
fixture environments, with no supplied model/provider credentials or shared DEV
data. The Python 3.11.17 environment reproduces **all 57 recorded hosted package
versions**, including Dapr Workflow SDK 1.18.3; the original environment is retained.

| Check | Result |
| --- | --- |
| Isolated previously failing A6 | 1 PASS / 21.30s |
| Entire adjacent worker lifecycle module | 25 PASS / 172.79s; zero skips; A1-A14 injection enabled |
| Complete ordered exact-hosted-dependency integration/runtime | 462 PASS / 2 FAIL / 1767.06s; zero skips; A6 PASS / 4.424s |
| FAST Python | Ruff PASS; format 1103 PASS; mypy 210 PASS; 1648 tests PASS / 68.16s |
| Development corpus inspection | 34 scenarios; no Holdout inspection |
| FAST frontend | 131 PASS; TypeScript/Vite build PASS |
| Browser regression with real synthetic consent boundary | 23 PASS / 2 prerequisite SKIP / 27.9s |
| Final repository integrity and formatting | 4358 paths / 1191 links PASS; five reviewed patterns / 31 copied links; target-to-working-patch and committed branch whitespace PASS |

Python FAST retains two existing serializer warnings. Browser skips are the
dedicated research-local and final-brief-local fixtures without their URLs; they
are not execution credit. The real HTTP/PostgreSQL/Dapr consent test passes in
15.1 seconds. PowerShell reports wrapper exit 1 because npm's stderr notice is
rendered as `NativeCommandError`; Playwright records `status: passed` and zero
failed tests. The independent reviewer inspected both receipts. Setup invocation
errors (entrypoint, shell quoting and Docker CLI availability) were corrected
before relevant tests and retained separately; none is counted as a test pass.

Commands use the exact environment's `/tmp/hosted-ci/bin/python` in the owned
containers, with the owned sidecar PID exported from its PID file:

```text
python -m pytest tests/runtime/test_dapr_runtime.py::test_A6_simultaneous_resumes_one_transition -q -p no:cacheprovider
python -m pytest tests/runtime/test_dapr_runtime.py -q -p no:cacheprovider
python -m pytest tests/integration tests/runtime -q -p no:cacheprovider
.venv-ci/Scripts/python scripts/verify.py fast --part python
.venv-ci/Scripts/python scripts/verify.py fast --part web
npm run test:browser -- --output=<new-private-output>
```

Each backend run has a distinct JUnit destination and fresh pytest temporary
directory. Formatting/integrity uses `git diff --check` against the target and
staged changes, plus `python scripts/check_onboarding_readiness.py`. FULL packaging,
fresh-clone requalification, dedicated research/final-brief browser servers and
real DEV IAM/model/source execution are not claimed by this focused correction.
The staged index contains no new content; its whitespace check is empty, not
staged-commit verification credit. The proposed working-patch check excludes only
the pre-existing unrelated atlas modification and the established archived-handoff
exception. The committed branch check uses the existing archive exception.

## Complete-suite failures

1. `tests/integration/test_attention.py::test_attention_reuses_authorized_published_history_and_retains_its_source_dependency`
   raises `ValueError: attention technical privacy denied` at
   `src/pib/agents/research/attention.py:452`. The existing context privacy check
   rejects before model generation. This integration test does not use the changed
   worker fixture. No privacy-policy change, expectation modification or rerun is
   made; the trigger/cause is not established by the exception alone.
2. `tests/runtime/test_integrated_research_workflow.py::test_api_research_qualified_and_material_review_veto[veto]`
   fails its initial launch assertion at line 128: HTTP 503 `UNAVAILABLE` rather
   than 202. It fails before the intended veto assertions. Its underlying exception
   is not exposed by the sanitized response; no causal equivalence with the earlier
   partial-launch 503 is established. The separate research-worker fixture is
   unchanged. No broader exception handling, retry or weaker assertion is added.

The previously failed role-capture, ACL-upgrade and final-composition `[partial]`
cases all pass in this complete run. That remains regression/non-reproduction
evidence, not a demonstrated repair of the original 503. No speculative rerun is
used to replace either new failure. Further corrections require a separate scope
decision beyond the approved A6 harness change; security/privacy and semantic
boundaries remain intact.

## Evidence and independent review

The [focused independent review](cluster5-a6-harness-independent-review-v0.1.md)
approves the narrow correction; the overall local integration gate is NOT PASS.
This test-only change belongs to Product & Platform;
all other capability and shared-contract boundaries remain unchanged. Earlier
independent/cross-boundary reviews remain applicable to the overall PR.

Private receipts are retained under `local-dev-private/cluster5-a6-recovery-20261018/`:
`a6-results.xml`, `lifecycle-results.xml`, `exact-results.xml`,
`exact-package-comparison.json`, FAST/browser logs, Playwright result metadata,
setup-error receipts, `focused-test-evidence.tar`, `exact-test-evidence.tar`,
the focused/exact Dapr log archives and a preservation hash manifest.
Historical failed evidence is neither overwritten nor reclassified. The original
partial-launch 503 remains causally unresolved; later passing fixtures cannot
establish its cause or real-model reliability.

The preservation check covers 282 historical/frozen/migration/ledger/unrelated
files. The unchanged financial ledger digest is
`a9a8c911218f71409c09a488a155ec501573e7e48259eaa2735fd8161dfbfb96`.
Its historical accounting remains 27 completed operations, USD 0.144314 settled,
zero unresolved/reserved and USD 9.855686 remaining. No funds are transferred to CI.
The pre-existing atlas integrity modification is excluded from this correction.
Both newly owned test stacks and the browser bridge are stopped; containers and
PostgreSQL volumes remain retained. Shared DEV services and prior stacks are not
stopped or modified by cleanup.

## Proposed hosted continuation

After all applicable local checks pass, propose **USD 0.30 maximum for one
ready-PR hosted cycle**, subject to renewed owner approval before any push or
trigger. **This is not currently approval-ready: the local integration gate fails.**
Foundation plus onboarding timeouts total 37 Linux job-minutes. Allowing
43 rounded/setup minutes at USD 0.006/minute yields USD 0.258, with USD 0.042 for
artifact/measurement margin. Rates were checked on 18 October 2026 against
[GitHub runner pricing](https://docs.github.com/en/billing/reference/actions-runner-pricing)
and [storage accounting](https://docs.github.com/en/billing/concepts/product-billing/github-actions).
Included allowances/invoice are unknown; this is a prospective monitored ceiling,
not a platform-enforced billing guarantee. Monitor and cancel unexpected work;
no FULL dispatch, speculative reruns or automatic merge is included. The unchanged
20-minute hosted integration timeout remains a risk: historical shared-host local
duration exceeded it, which does not establish hosted duration.

PR #90 remains open at `2f731f39ad0aeee6307855752d9abc7e1d0e006e`; target
`sj-integrated` remains `cfdabd18c0bea2f20885cf0ce2e66cbfbec3cb66` at the read-only
remote checkpoint. No push, hosted run, merge or deployment occurred. Latest-head
Foundation/integrity and existing independent review gates still apply.
Cluster 5 functional acceptance remains pending: Gate C NOT PASS, Gate D
BLOCKED/NOT RUN, integrated C5-BM NOT ESTABLISHED and C5-BE NOT DEMONSTRATED.
