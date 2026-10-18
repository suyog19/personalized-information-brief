# Cluster 5 PR #90 unpaid engineering CI recovery v0.1

17 October 2026. **Engineering merge blocked; functional acceptance pending.**
Owner authorizes narrow unpaid diagnosis/correction and local verification of the
three failures. No new hosted cycle, push, semantic change or model call is authorized.
PR #90's preserved head is `2f731f39ad0aeee6307855752d9abc7e1d0e006e`;
local role correction is `e8dcf7865023b070f9b75023291560225c308905`.

## Confirmed PostgreSQL causes and correction

Original [Foundation run 39037532798](https://github.com/suyog19/personalized-information-brief/actions/runs/39037532798)
reported 461 PASS/3 FAIL. Original logs/JUnit/artifact and
[failure report](https://github.com/suyog19/personalized-information-brief/pull/90#issuecomment-6234770153)
remain unchanged. A fresh isolated PostgreSQL 17/Dapr 1.18.4 Linux reproduction
captured the suppressed psycopg exception context without altering public errors,
database behavior, test expectations or request inputs.

| Failure | Actual local underlying evidence | Classification |
| --- | --- | --- |
| Restricted feedback application-role capture | UndefinedObject, SQLSTATE 42704, at test_feedback_learning.py:271, `GRANT USAGE ON SCHEMA pii TO pii_app`; role catalog shows pii_app absent | Missing disposable CI role precondition, before the application feedback call |
| Recorded earlier-schema ACL upgrade | UndefinedObject, SQLSTATE 42704, at test_lifecycle_acl_upgrade.py:63, post-migration `has_function_privilege('pii_app',...)` inspection | Same missing role precondition; not proof that 0035 widened ACLs or failed to migrate |

The original hosted error hid SQLSTATE; the 42704 evidence is from reproducing the
same statements in fresh vanilla PostgreSQL. `infra/postgres/init.sh` creates
application/Dapr login roles for DEV. Hosted `scripts/start_runtime_tests.sh`
previously created only vanilla PostgreSQL/database; C5 migrations grant narrowly
only when pii_app already exists. The three environments were not equivalent.

The only production-harness correction is five lines in
`scripts/start_runtime_tests.sh`: create pii_app after disposable database creation
and before migrations, with NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE
NOREPLICATION NOBYPASSRLS and ON_ERROR_STOP=1. Role creation must fail on an unexpected
existing role/setup error; it does not conditionally accept or promote one.
No password, privileged membership, blanket grant, production IAM change or SQL
migration is added. Existing migrations and the test's pre-C5 baseline grants retain
their own authority. Exact catalog witness after correction: all six privilege/login
flags false and lifecycle-role membership false. Both original SQL tests pass on
fresh resources when the role is present before migrations.

## Separate partial research-launch failure

Original failure: initial POST /research returns 503 instead of 202 in
`test_durable_final_composition_history_and_withholding[partial]`, before final
composition/fidelity assertions. The worker log is empty. Database state/SQLSTATE and
the exact failing application await were not uploaded; the disposable hosted database
was removed by the existing workflow cleanup. No exact original exception is recovered.

Source inspection distinguishes admission, Runtime creation, outbox delivery and
post-admission research read. Expected Dapr dispatch PortError is already caught
after durable start. Worker start already waits for stream readiness. A generic 503
does not prove failed admission, missing role, slow worker readiness or an evaluator
problem. No extra sleep, retry, broad exception suppression or changed 202 expectation
is justified by these facts.

Original-case timing is near the preceding A13-owned sidecar replacement. The new
sidecar's warning about actor-rebalance lock claims is a temporal lead, not proof of
cause; cumulative JUnit timing is approximate and the warning does not identify a
failing request. No readiness or sidecar lifecycle change is made on that basis.

Observation-only private diagnostics record safe exception types, code/SQLSTATE and
source frames, then rethrow the original exception. They never replace results or
modify canonical inputs/publication decisions. A single bounded 12-request concurrent
partial-launch probe returned twelve 202 responses. That probe covers admission
responses, not completed research; its retained pending rows are preserved in the
stopped original disposable database. It is not a semantic or general reliability PASS.

**The original 503 remains unresolved unless an actual causal diagnostic below
establishes otherwise. Passing reruns are not a correction or proof of root cause.**

## Environment and local verification attribution

Fresh stacks use PostgreSQL 17 and Dapr 1.18.4 with separate owned databases, scheduler,
placement, sidecar and worker processes. Database-stop targets only the explicitly
named disposable PostgreSQL; sidecar termination targets only its owned PID. Shared
DEV/C4 resources are untouched. No real provider credentials are supplied.

An initial FAST invocation using the default .venv was rejected before checks
because it is not Python 3.11. It was corrected to .venv-ci (Python 3.11.9); no
supported-version gate was bypassed.

Two integration dependency environments are deliberately distinguished:

- Runtime-image baseline: Python 3.11.17, Pydantic 2.13.5/core 2.46.5, pytest 9.0.2.
- Exact hosted install receipt: Python 3.11.17, Pydantic 2.14.1/core 2.50.1, pytest 9.1.1;
  all 57 installed dependency versions reproduced in a separate venv/stack.

Each stack was created afresh for this investigation. Focused tests preceded its
complete suite; their retained rows were not reset or deleted. This is not a claim
that the ordered suite began with an empty database.

Both complete ordered runs began at role-only revision e8dcf786, before the
separate observer change; observer-module and final FAST checks bind2174aa39.
Both use dapr/dapr-ext-workflow1.18.3, grpcio1.84.0, psycopg3.3.6 and httpx0.28.1.
The dependency difference is reproduction context, not a demonstrated dependency
defect. No repository dependency, lockfile, prompt or evaluator is changed.

| Local check | Actual result / scope |
| --- | --- |
| Before correction, original SQL tests individually | Both FAIL with 42704; original logs preserved |
| Restricted-role capture, corrected baseline | 1 PASS/6.03s |
| ACL upgrade, corrected baseline | 1 PASS/16.54s; all role flags and lifecycle membership false |
| Original partial case alone, baseline environment | 1 PASS/23.32s; does not establish its original cause |
| Neighboring final-briefing module, baseline | 11 PASS/323.82s; no test expectation changes |
| Observer-enabled neighboring final-briefing module at 2174aa39 | 11 PASS/361.61s; original assertions unchanged |
| Bounded concurrent partial launch probe | 12/12 HTTP202, probe1 PASS/34.21s; no completed-outcome credit |
| Exact-hosted partial case individually | 1 PASS/34.97s |
| Exact-hosted role capture individually | 1 PASS/3.84s |
| Exact-hosted ACL upgrade individually | 1 PASS/2.63s |
| Complete ordered baseline PostgreSQL/Dapr | 464 PASS/1665.90s; real A12/A13 enabled, no skips |
| Complete ordered exact-hosted PostgreSQL/Dapr at e8dcf786 | 463 PASS/1 FAIL/1717.03s; no skips; only A6 readiness fixture fails; all three original tests PASS |
| Windows Python 3.11.9 FAST at 2174aa39 | 1,643 PASS/50.20s; two existing warnings; Ruff/format 1101/mypy 210 PASS; Development corpus inspection 34 cases |
| Frontend FAST | 131 PASS; TypeScript/Vite build PASS/3.84s |
| Default browser regression | 22 PASS/47.3s;3 integration-URL cases skipped; actual partial-final HTTP case separately executed below |
| Actual HTTP partial-final browser at 2174aa39 | 1 PASS/45.2s (test38.7s); real PostgreSQL/Dapr, synthetic IAM/model/source; history/relogin/revision/Workbench |
| Base-to-head formatting | PASS at 2174aa39; frozen artifact attributes unchanged |
| Closing onboarding | PASS:4,355 tracked paths/1,185 relative links; 5 reviewed non-secret patterns/31 copied-source links |

Private reproduction evidence is retained under
`local-dev-private/cluster5-ci-recovery-20261017/`. Original CI evidence remains under
`local-dev-private/cluster5-engineering-integration-20261017/`. No local ledger,
credential, private export or raw provider response is committed.


## Test-only diagnostic preparation and new readiness blocker

Local diagnostic commit `2174aa39cd1190916928f4467704c31e351cd8f8` adds a
module-scoped wrapper around ResearchApplicationService.start in the existing final
brief workflow test. It emits only bounded exception class names, SQLSTATE and
relative PII source locations, including suppressed context; then rethrows the same
exception. No messages, locals, payloads, credentials, retry, fallback or assertion
change. Diagnostic failures are suppressed only within the observer so they cannot
mask the original launch exception. Three deterministic tests establish return and
argument fidelity, identical original exception propagation and message privacy,
including a deliberately broken diagnostic output stream. Separate review approved
the actual correction after identifying and resolving the observer-failure masking
issue. This prepares diagnosis; it is not a 503 correction.

The exact-hosted-dependency ordered run has additionally failed
`test_A6_simultaneous_resumes_one_transition` in its worker fixture, before the A6
body. Read-only filesystem timestamps show the worker log was created at
14:40:11.642041567UTC and its ready marker at 14:40:43.079597301UTC, approximately
31.438s later, after the fixture's 30s deadline. Sidecar work-item stream establishment
at 14:40:43.08183892UTC corroborates eventual readiness. Worker log is empty. This
establishes late readiness, not why it was late, and does not establish the cause of
the original 503. Two stacks and host verification shared this local machine; no
claim of hosted-equivalent load or timing is made. No timeout adjustment, retry,
SDK change or speculative correction/rerun is made. The new failure remains an
additional engineering verification blocker. Final exact ordered result: 463 PASS,
1 FAIL in 1717.03 seconds; the three original tests pass in this run. Independent
inspection of the exact installed SDK confirms wait_for_worker_ready returns false
on its 30-second timeout and WorkflowRuntime.start then raises RuntimeError. The
marker therefore witnesses eventual successful startup, not a silent SDK timeout.
The outer fixture's 30 seconds include interpreter/import/application bootstrap plus
the SDK's independently allowed 30 seconds: its deadline envelope cannot accommodate
the full SDK interval plus bootstrap. This is a confirmed harness inconsistency, but
no correction is verified and the reason that this startup took 31.438 seconds is
not proved. A separately reviewable bounded lifecycle correction would need its own
regression evidence; no retrospective PASS or explanation of the original 503 follows.

## Hosted boundary and contingent estimate

No push, new hosted run, rerun, PR comment or merge has occurred in this recovery.
PR #90 still points to2f731f39; e8dcf786 and2174aa39 are local only. The new A6 failed
local check and unrecovered original 503 prevent a claim that the local integration
gate is ready. No new hosted authorization is requested on a false passing premise.
A separately scoped diagnostic continuation would require an owner decision after
these findings; it must not authorize automatic merge merely on a green rerun.

If later justified, a single ready-PR diagnostic cycle is estimated atUSD 0.16-0.22
including browser/storage, with a proposed maximumUSD 0.30. Workflow timeouts total 37
Linux job-minutes; allowing 43 rounded/setup minutes atUSD 0.006/minute givesUSD 0.258
runner exposure andUSD 0.042 storage/measurement margin. Prior 20 rounded minutes
costUSD 0.120 before allowances. This is a prospective estimate, not spending approval,
actual invoice or platform-enforced cap. Monitor/cancel unexpected work, preserve
failures, no FULL dispatch or speculative reruns. Included account allowances are
unknown. Official [runner pricing](https://docs.github.com/en/billing/reference/actions-runner-pricing)
and [storage accounting](https://docs.github.com/en/billing/concepts/product-billing/github-actions)
were checked 17 October 2026. This estimate remains entirely separate from model funds.

## Independent review and readiness

Separate reviewer `/root/independent_reviewer` independently confirmed42704 at both
role-dependent SQL statements, approved the actual five-line least-privilege harness
diff, and challenged unproved readiness/SDK/race explanations for503. It requires
causal evidence and does not infer resolution from successful isolated reruns.
The [independent closing review](cluster5-ci-recovery-independent-review-v0.1.md)
approves the two narrow changes, but does not approve merge or all-three-cause
resolution. The exact ordered suite is complete and NOT PASS because of A6. Its successful
partial launch does not establish the original 503 cause. Prior independent
cross-boundary/attribute approvals remain preserved; production source, migrations, frozen artifacts and workbook remain unchanged.
The test-only observer described above is separately reviewed.

No new hosted cycle or source push occurs before the applicable independent/local
gates and renewed separate financial approval. The previous USD 0.50 cycle was
consumed: estimatedUSD 0.14 including storage margin, invoice unavailable. Its unused
estimated balance is not rerun authority. Model/search accounting stays 27 COMPLETED,
USD 0.144314 settled, USD 0 unresolved/reserved, USD 9.855686 remaining under USD 10.

PR #90 remains OPEN/NOT MERGED; no merge SHA. No main modification/deployment.
The intended development disposition remains **Integrated for development;
functional acceptance pending**. Gate C NOT PASS; Gate D BLOCKED/NOT RUN;
integrated C5-BM NOT ESTABLISHED; C5-BE NOT DEMONSTRATED. C4 execution quarantine,
CanonicalIntent/World/publication authority, privacy and Partial workbook statuses
are unchanged. No new semantic evaluation or architecture amendment is implied.

## Closing disposition

All three original tests pass individually and in the two complete local runs.
The role precondition corrects the first two failures; the third has no demonstrated
behavioral repair. The exact-dependency full suite is NOT PASS because of the new A6
fixture failure. No additional correction, timeout increase, speculative rerun or
hosted dispatch follows. Engineering merge remains BLOCKED. The closed independent
review approves only the two narrow reviewed changes and preserves these blockers.

Both newly owned running test stacks and the loopback browser bridge were stopped
on completion. Their PostgreSQL data/volumes, original failures, JUnit, safe exception
receipts, dependency versions, sidecar/worker logs and browser screenshots remain
retained privately. Shared DEV/C4 services were not stopped. The pre-existing dirty
atlas integrity file is excluded from every commit. The remote source remains
2f731f39 and the target remains cfdabd18; target ancestry is preserved. No push,
merge, deployment, model/search call or new hosted spending occurred.

## Commands and private receipts

Individual unchanged cases were invoked with `python -m pytest <node> -q` in the
isolated containers, using these exact nodes:

- `tests/integration/test_feedback_learning.py::test_restricted_application_role_can_capture_origin_atomically`
- `tests/integration/test_lifecycle_acl_upgrade.py::test_recorded_earlier_schema_acl_is_repaired_by_append_only_upgrade`
- `tests/runtime/test_final_brief_workflow.py::test_durable_final_composition_history_and_withholding[partial]`

Complete ordered invocation: `python -m pytest tests/integration tests/runtime -q
-p diagnostics -p no:cacheprovider --junitxml=<owned-output> --basetemp=<owned-output>`.
The exact-hosted run uses `/tmp/hosted-ci/bin/python`; the baseline uses the image's
Python. The private diagnostics plugin observes and rethrows; it does not retry or
change test decisions. Neighboring observer run: `python -m pytest
tests/runtime/test_final_brief_workflow.py -q -p no:cacheprovider`.
Windows FAST: `.venv-ci/Scripts/python scripts/verify.py fast --part python`.
Frontend: Vitest plus TypeScript/Vite build. Browser: `npm run test:browser`, then
`npm run test:browser -- final-brief-local.spec.ts` with the owned fixture URL.
Preflight: `bash -n scripts/start_runtime_tests.sh`, `git diff --check
origin/sj-integrated...HEAD -- . ':!archive/implementation-handoffs/**'`, staged
`git diff --cached --check`, and `.venv-ci/Scripts/python
scripts/check_onboarding_readiness.py`. All commands are unpaid fixture execution.

Stable private receipts include `baseline-results.xml`, `exact-results.xml`,
`exact-A6-stat.log`, `exact-test-evidence/`, `python-fast-with-observer.log`,
`web-fast.log`, `observer-final-module.log`, `browser-default.log`,
`browser-partial-real-http.log`, `browser-test-results/` and `onboarding-final.log`.

## 18 October focused A6 continuation: local gate still NOT PASS

The owner subsequently approved only the focused A6 worker-readiness harness
recovery and unpaid local checks. The [new focused record](cluster5-a6-harness-recovery-v0.1.md)
and [independent review](cluster5-a6-harness-independent-review-v0.1.md) retain this
report's historical failures unchanged. The fixture now budgets the SDK's internal
30-second readiness wait plus 15 seconds of bounded process/bootstrap overhead,
requires the same marker and reports safe failure metadata. Production behavior,
failure-injection assertions, frozen expectations and privacy gates are unchanged.

Isolated A6 passes; the adjacent module passes all 25 cases. Complete fresh-state
exact-hosted-dependency verification records **462 PASS / 2 FAIL / 1767.06s**, zero
skips, including A6 and all three original failed cases passing. The new failures
are Attention-history context privacy rejection and research-veto launch 503,
before their intended model/veto assertions respectively. Neither failure is
corrected or reclassified; the original partial 503 cause remains unresolved.

FAST and browser evidence is recorded in the focused report. The all-pass condition
for preparing a push is unmet. The reviewed patch remains local without a new
commit, push, hosted cycle, semantic change or functional acceptance. USD 0.30 for
one future hosted cycle remains a conditional proposal, not an approval request on
a failing local gate. Further corrections need a separate scope decision. Both
newly owned stacks are stopped with failed data/logs retained; prior receipts,
financial ledger and unrelated atlas changes remain intact.
