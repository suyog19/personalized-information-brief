# PR #125 focused integration remediation - 24 October 2026

Local-only continuation from published `819760146c24b05737501779f92f214ea4ca56aa`
on `feat/epic117-admin-capability-controls`. PR #125 and Epic #117 remain subject
to separate publication, hosted verification, human review and owner decisions.
The final local revision is the commit containing this report, supplied in the
handoff. No production code, migration, workflow, dependency or nine-switch design
was changed.

## Exact failure evidence and reconciliation

The retained Foundation run is
[40091956857](https://github.com/suyog19/personalized-information-brief/actions/runs/40091956857),
at the published baseline and synthetic merge
`fd81be465a5b4fd44e24aa47ede635f2529420e8`. All 185 retained log/artifact files
were checked against their recorded SHA-256 values. Cancellation prevented final
pytest tracebacks/JUnit. Its progress markers are partial outcomes: 588 pass,
27 fail, one skip and eleven without outcomes, from 627 collected cases.

[Versioned per-case reconciliation](evidence/epic117-pr125-integration-remediation-v0.1.json)
records every formerly failing node and each of the eleven unfinished nodes,
with its root cause and targeted passing result. Local tracebacks and relevant
production paths were examined before correction; these are not all the same
obsolete-fixture issue.

| Former failures | Cause and correction |
|---|---|
| Conversation feedback: 4 | Installation adaptation OFF leaves capture at CAPTURED. Enable adaptation through the existing trusted Admin repository helper before capture. Existing user-consent epochs, financial sponsorship, source checks and off/on non-replay assertions remain. |
| Initial migrations: 2 | Endpoint/user hard-coding rejects the hosted disposable database before migration assertions. Validate explicit TEST target identity and binding, then original and unique child database ownership. Fresh and pre-epic upgrade assertions remain. |
| Feedback/research journey: 2 | Published default-disabled reader suppresses personal context; original code indexes advisory unconditionally. Use persisted settings and explicit composition/personalization availability; verify actual consent ON/OFF behavior. OFF has no personal binding/fingerprint or learned checkpoint prose; ordinary public checkpoint fields remain valid. |
| RES-05 longitudinal: 1 | Already-completed recovery was selected with tools=None, instead of the intended unfinished pre-dispatch history fence. Admit a distinct unfinished launch before withdrawal. Preserve committed historical completion/review bodies and the no-model-dispatch assertion. |
| Final brief workflow: 10 | Shared fixture readers default OFF while supported enabled-feature journeys expect composition/World/Attention. Wire the current PostgreSQL reader into application, execution, World and Attention; each journey enables its required subset. Withholding and quarantine tests remain. |
| Portfolio workflow: 4 | Candidate admission now awaits access_for; the old grant_for-only double lacks it. Use the real PublicSourceInspector with a bounded synthetic original-source grant. No public Admin source permission, external fetch or evidence eligibility is fabricated. |
| Recurring workflow: 4 | Recurrence OFF and default-disabled readers prevent dispatch/publication, then polling waits 180s. Explicit recurrence/composition/optional World flags are shared with workers. OFF and completed research without required publication now fail promptly; completed planning remains a legitimate asynchronous stage. |

The initial DB and portfolio diagnostic commands overlapped a Dapr worker. Logs
are retained, but resulting TEST_PRINCIPAL errors are not asserted to be hosted
root causes. The published personalization test bytes were rerun serially, on a
fresh database with equivalent published DisabledCapabilities behavior and no
Python Dapr worker. Both cases failed with KeyError advisory. Corrected targeted
and full verification are sequential. The published test-copy hash and raw logs
are retained privately.

## Default OFF, authority and worker consistency

No global all-nine-ON fixture was introduced. These corrections never enable the public-source switches. Explicit existing
synthetic source rights authorize the targeted source operations; the metadata
inspection fixture uses default-OFF public availability.
Enabled brief, recurring, World, legacy Attention, personalization and adaptation
paths set their required fields through existing set_capabilities/Admin persistence.
Both worker and test process read the same uncached settings repository.
Production compose_research already wired these readers correctly; inspection
and reproductions did not require production changes.

Negative tests retain default-OFF, user-consent vetoes, experimental Attention
quarantine, funding denial, source withdrawal, independent reviewer withholding,
foreign-owner denial and immutable history. The existing real-Dapr Admin test
still covers OFF, worker restart OFF, bounded latest-only ON resume, stable
occurrence identity, no duplicate/backlog dispatch and simulated settlement.

## Migration safety

Migration witnesses accept an explicit PIB_TEST_POSTGRES_DSN and selected TEST
container, not an arbitrary remote endpoint. Guards reject alternate libpq routes,
owner Compose/launcher labels, non-TEST database names, mismatched host ports or
bound interfaces and unlabelled local containers. Hosted disposable containers
and labelled task containers remain supported. The selected image must be PostgreSQL.
Current database, current login and database ownership are checked before creating
a uniquely named child; the child identity/owner are checked before migrations.
The existing startup helper now labels its disposable container, and CI/onboarding
notes require the selected container for the migration witnesses. Bash syntax
validation and the safety unit cases cover this metadata-only compatibility change;
the full pytest run uses the equivalently labelled task-owned stack.
Child databases and prior attempts are retained, not erased. Ten focused unit
cases exercise portability and rejection of unsafe targets.

## Verification

- Fresh/upgrade and the other affected SQL/API paths: all nine distinct original
  failures pass with latest-result reconciliation. One consent-OFF assertion was
  refined after an intermediate 8/9 pass; both final personalization cases passed.
- Affected real-Dapr modules, all eleven unfinished RES-module cases and existing
  Admin OFF/restart/ON control: **33 passed, zero failed/skipped, 869.98 seconds**.
- The eleven unfinished cases cover five skill/provider cases, three platform-policy
  cases, one disabled-legacy-grant negative and two complete planning/Attention/brief flows.
- All 27 formerly failing plus 11 unfinished cases pass; four additional control cases
  make 42 distinct targeted cases. Selected counts overlap full-suite evidence.
- Four corrected recurring cases: **196.833 seconds combined**, versus 193.79 seconds
  for one representative blocked baseline case and over 12 minutes for the hosted group.
  Positive 180s bounds were retained, not raised.
- Complete FAST Python: **2,916 passed, zero failed, 51 skipped, 10 warnings, 150.69s**
  using approved Python 3.11.9 on Windows. The 51 skips are platform-specific, matching
  the prior local suite; no new skip was added.
- Ruff check/format: PASS, 1,441 files formatted; Linux-targeted mypy: PASS, 274 source files.
- Development corpus inspection: PASS, 34 scenarios; sealed Holdout was not inspected.
- Final onboarding integrity: PASS, 4,821 tracked paths, 1,799 relative links,
  six reviewed non-secret patterns and 40 copied-source links. Staged diff whitespace: PASS.
- Registry integrity: VALID, zero errors and the same 33 gap warnings. Registry inputs,
  current derived coverage and historical evidence were not edited.

The single full integration/runtime invocation completed with **626 passed,
zero failed/errors, one skipped, 627 final outcomes and zero unknown outcomes**.
Pytest elapsed **2,297.50s (38m17.50s)**; process wall time **2,299.75s**.
The sole skip is the explicitly opt-in developer-stack smoke; no new skip was added.
All 27 formerly failing nodes and all 11 unfinished nodes are present and PASS in
this complete JUnit, rather than inferred from selected runs. The ten corrected
Python test/helper files remained byte-identical throughout the full run; their
SHA-256 inventory is in the manifest. There was no second full-suite invocation.
Private raw logs/JUnit, original reproductions, TEST database names, exact invocation,
durations and file digests are retained in local-dev-private/epic117-integration-remediation.
The Linux test environment uses Python 3.11.17, pytest 9.0.2, psycopg 3.3.6,
PostgreSQL 17.11 and real Dapr 1.18.4 with SDK 1.18.3. The existing test image and Dapr
components were used; no repository test framework was added. The worktree mount
is read-only in the TEST container; all output stays in the task evidence directory.

## Timing blocker and minimal recommendation

Correctness is locally clean. **HOLD publication/hosted-readiness claims for timing**:
the measured local full command exceeds the existing 30-minute hosted job before
setup, browser regression and artifact overhead. No timeout, gate, test selection
or workflow was changed. These are Docker Desktop/Windows-bind measurements, not
proof that a hosted Linux runner must take the same time.

| Measured workload | Cases | Seconds |
|---|---:|---:|
| PostgreSQL integration directory | 471 | 1,043.115 |
| Dapr/runtime directory | 156 | 1,243.707 |
| Final brief workflow | 11 | 261.793 |
| RES-module workflow | 11 | 223.351 |
| Recurring workflow | 4 | 205.340 |
| Cluster 6 readiness | 22 | 192.897 |
| Core Dapr failure injection | 25 | 147.278 |

Directory/module values sum JUnit case times; they overlap and are not added to
wall time. The corrected recurring group no longer spends twelve minutes waiting
for disabled features. Remaining time is distributed across actual SQL and durable
positive/negative journeys. A read-only microbenchmark of 490 SQL-file reads took
1.555s through the Windows bind versus 0.00570s in a Linux-native temporary copy.
That establishes file-read overhead, not a whole-suite speedup forecast.

The minimal CI recommendation, requiring separate owner authorization, is to split
the existing tests/integration and tests/runtime invocations into two required
Foundation jobs with independent disposable databases; keep browser regression once
with Runtime and require both results at the Foundation gate. Retain existing
30-minute job limits and every test. The measured directory totals suggest useful
per-job margin, but fixture independence and hosted performance must be verified
before treating this as accepted. A Linux-native checkout is the smaller environment
check before adopting a workflow change. No new framework or YAML change was made.

At the [published Linux planning rate](https://docs.github.com/en/billing/reference/actions-runner-pricing)
of USD 0.006/minute, one unchanged standard cycle is estimated at 45-48 rounded
Linux runner-minutes / USD 0.35-0.37 including a conservative USD 0.08 artifact/storage
allowance, but its timeout risk remains unresolved. A two-job partition is a separate
proposal: approximately 56-62 rounded minutes / USD 0.416-0.452 including that allowance,
based on local directory times plus prior FAST/cohort/onboarding and setup overhead.
It may exceed the previous 60-minute / USD 0.45 ceiling; a fresh ceiling and exact-head
authorization are required. No hosted spend occurred in this local task.

## Review and remaining acceptance boundaries

Independent agent integration_review authored none of these corrections and
reported **zero Critical/Major findings**, including final evidence consistency review. Its endpoint-binding concern was
resolved with HostIp compatibility and a negative regression case. The review confirmed all 627 final outcomes, all 27+11 PASS dispositions,
retained hashes and measured runtime. A directory-count typo was corrected; no
test rerun was needed. This is not human
GitHub approval in the five review lanes.

Experimental Attention remains quarantined; Feedback effectiveness remains unproven.
No full semantic, live IAM/provider, benefit or production acceptance is inferred.
Privacy, consent, IAM, source safety, funding and independent evaluator vetoes remain.
Original source/evidence bytes, their hashes and prior failed execution records remain
intact. Existing green frontend/cohort evidence remains attributed to its original
revision. The cohort fingerprint includes the changed shared test-helper file, so
its prior green receipt is historical rather than a new exact-head cohort result.
No additional frontend/cohort/browser campaign was run in this task.

Only newly created, labelled TEST PostgreSQL and test-process containers were used,
on the existing Epic TEST network because Docker's address pool was exhausted.
Original task and owner DEV containers/volumes/configuration were not modified.
No push, PR update, hosted workflow/rerun, paid provider/model call or merge occurred.
The pre-existing Atlas integrity.json change remains excluded.

The two new task-owned TEST containers were stopped after evidence capture; their
volumes and uniquely named databases were retained. No owner resources were stopped.

## Changed-file inventory

Ten Python test/helper files, the existing TEST startup label, two TEST prerequisite
documents, current project status, this report and its per-case evidence manifest
comprise the sixteen-file correction. No src/, SQL, workflow, frontend, dependency
or unrelated Atlas changes are included. The manifest enumerates the ten Python
paths and three bootstrap/prerequisite paths; the remaining documents are this
report, its manifest and docs/status/current-project-status.md.
