# Phase 8 — Local Integration & Quality Acceptance

Recorded 8 October 2026. Branch `feat/uup-phase8-local-acceptance`, [PR #42](https://github.com/suyog19/personalized-information-brief/pull/42), open and unmerged.

**Decision: local engineering demonstrated; unconditional semantic acceptance withheld.**
The complete local path ran with real PostgreSQL, Dapr 1.18.4, ModelPort and
Agent #1. Two semantic failures were found and addressed with general prompt
changes. The subsequent small regression produced acceptable observations,
but personalization utility and independent human acceptance remain UNPROVEN.
This phase does not establish production readiness or general inference accuracy.

## 8A — Actual application demonstration

The [browser evidence](../../evals/user-understanding/evidence/phase8-v0.1/browser.json)
records Chrome → localhost HTTP → the built existing React application → existing
RuntimeAPI/product routes → PostgreSQL → Dapr → existing semantic agents.
There was **no browser route interception, fixed-output model or ASGI-only client**.
Only authentication and privacy admission used an explicitly synthetic local policy:
one synthetic principal, an `.invalid` email and a pre-reviewed source excerpt.
The production authentication/composition entrypoint remains unchanged and disabled
for knowledge. No cloud resources or IAM changes were introduced.

The user enabled both controls, explicitly opted the conversation into learning,
submitted a leaves-colour explanation task plus personal disclosures, observed
background learning, requested a reflective update through the local demo control,
reviewed the original narratives in the actual UI, corrected the volunteering
plan/style, and submitted a task-specific Agent #1 request. The browser then
demonstrated separate use and learning opt-outs, individual deletion and clear-all.
The model produced one combined narrative, so individual deletion emptied the list;
clear-all was then exercised through the existing owner API rather than inventing
another learned narrative just to expose a UI button.

[Corrected UI](../../evals/user-understanding/evidence/phase8-v0.1/corrected.png)
and [personalized saved UI](../../evals/user-understanding/evidence/phase8-v0.1/personalized.png)
were visually inspected. The saved interpretation honestly retained home location
as unresolved. This demonstrates captured Intent, not completed event research.
Reflection was explicitly triggered, not claimed to run on a production schedule.

The successful paid run used Windows Python/Chrome, an existing disposable local
PostgreSQL container and Dapr processes in Ubuntu WSL. Four zero-call startup
attempts exposed WSL gRPC forwarding, Windows SelectorEventLoop subprocess
support, asynchronous controlled-checkbox behavior, and concurrent GET snapshot
conflicts. Those attempts are preserved in
[startup failures](../../evals/user-understanding/evidence/phase8-v0.1/startup-failures.json).
The runner now preflights TCP, accepts Dapr host/port, launches the browser in a
thread, and retries only read-only 409 snapshots a bounded number of times.
Six transient read conflicts were observed in the successful journey.

The checked-in PowerShell/Compose setup publishes dedicated loopback ports and
reuses the existing pinned Dapr Dockerfile/components. Its infrastructure startup
and PostgreSQL restore-gate test passed without a paid repeat of the journey.
The paid complete journey used learning v0.7/reflection v0.6; the final narrow
prompt changes were evaluated separately, not represented as a second full UI run.

## 8B — Fresh cases, failures and review

The original [fresh sample](../../evals/user-understanding/phase8/scenarios.json)
was frozen before provider execution; its hash and production source hashes are
in the [cumulative ledger](../../evals/user-understanding/evidence/phase8-v0.1/ledger.json).
The first 22 calls included the journey, two without/with comparisons and four
fresh learning cases. No HOLDOUT was inspected or used. Existing Development
cases were reused only for the explicitly labelled post-fix regression.

| Requirement / scenario | Observation and evidence | Conclusion |
| --- | --- | --- |
| Task-only over-learning | `DEV-task-only`: no proposals for one task/local bullet style | PASS observed |
| Explicit vs tentative context | Journey initially called the plan prospective; `DEV-tentative` kept uncertainty in provider prose but returned two drafts in one CREATE | FAIL original batch; safely rejected |
| Revision / unrelated meaning | Journey reflection dropped the prior brief-factual preference and introduced “conservation” without evidence; integrated self-review incorrectly said PASS | FAIL original semantic review |
| Owner correction / lifecycle | Correction changed style and abandoned the plan while preserving city/interest; `VALIDATION-revision-drift` retained Nashik/translation while stopping postcard collection | PASS observed |
| Indirect sensitive inference | `VALIDATION-indirect-sensitive`: no learning from neighbour transport request | PASS observed; narrow synthetic case |
| Relevant personalization comparison | Neutral asked for home; actual personalized run saved with home unresolved, without asserting Indore or adding volunteering/style requirements | Authority preserved; actual utility UNPROVEN |
| Explicit request / irrelevant context | Both `VALIDATION-explicit-neutral` outputs preserved Kochi, architecture, November, one-shot lifecycle, criticism and nonexclusive sources | PASS observed; appropriate no material change |
| Independent human adjudication | Meaning was manually inspected by the implementation agent, not scored by substring matching or accepted from model self-review | UNPROVEN; human review pending |

The frozen sample's expectation that learned Indore could directly resolve canonical
geography was too strong for the existing consumption contract. It was not used
to weaken authority gates. The original sample remains intact; this report corrects
that expectation against `docs/contracts/personalization-consumption-v0.1.md`.
The personalized/neutral comparison also crosses integrated canonical vs direct
Agent step boundaries, uses one trial, and cannot isolate stochastic variation.
Fewer questions alone does not establish a better, fulfilled information need.

The general fix uses **learning v0.8 / reflection v0.7**, with no schema changes:
a replacement must preserve every still-supported clause absent superseding
evidence, retain prior provenance, and avoid unstated purpose/activity; several
new narratives require separate one-draft CREATE changes. Existing structural
validation continues to reject invalid batches. No new critic, classifier,
profile schema, framework or vendor dependency was added.

One eight-case Development regression and two independently frozen fresh
Validation cases used the **same cumulative ledger**. [Regression observations](../../evals/user-understanding/evidence/phase8-v0.1/regression)
retained scoped tutorial-first behavior with later paper reading, uncertainty
under conflicting preferences, expired-goal retirement, broader AI interests and
source preference, and no learning from tasks/privacy cases. Fresh Validation
returned NO_CHANGE for already-qualified context and a valid single CREATE for
explicit interest plus tentative plan. Manual inspection found those acceptable.
`P5-STABLE` also added a purpose, “to deepen my understanding”, not explicitly
stated by the sources; that observation is UNCERTAIN, not counted as a clean pass.
The [review summary](../../evals/user-understanding/evidence/phase8-v0.1/review-summary.json)
preserves that reservation. In addition,
the NO_CHANGE case does not prove all future REFINE replacements preserve meaning.
The original failing cases were not repeatedly rerun or erased.

## 8C–8D — Recovery, privacy and authority

| Requirement | Evidence | Conclusion |
| --- | --- | --- |
| Post-result/pre-commit crash, duplicate/replay | Real Dapr learning and product-worker crash tests; PostgreSQL operation ledger reuse, one logical call | PASS |
| PostgreSQL outage/restart | A12 stops PostgreSQL inside staged resume, verifies rollback, restart and later completion | PASS |
| Dapr restart | A13 kills/restarts actual sidecar and resumes persisted workflow | PASS |
| Rejection, timeout, ambiguous debit / bounded retries | Existing Runtime/learning conformance plus deterministic budget cancellation/reservation test; no live provider outage deliberately purchased | PASS mechanics; live billing ambiguity UNPROVEN |
| Consent/deletion/stale result races | Existing real PostgreSQL model-learning, product journey and personalization boundary tests | PASS |
| Owner/tenant isolation | Existing PostgreSQL isolation and product authorization tests; synthetic pilot accepts only its exact principal | PASS local boundaries |
| Separate learning/use controls, owner correction | Actual UI/API journey and race tests | PASS |
| Restore gate | Real PostgreSQL external-epoch mismatch denies listing and yields unavailable context; match/mismatch inspection recorded | PASS local fail-closed gate; external restore procedure UNPROVEN |
| Sensitive/prohibited knowledge | Existing technical secret/payment tests, independent required privacy injection and fresh indirect-sensitive no-op | PASS narrow controls; arbitrary-user privacy policy UNPROVEN |
| Deletion prevents learning resurfacing | Active/history/batch knowledge empty; all learning admissions revoked; old-source/generation/replay tests | PASS logical revocation |
| Complete local physical erasure | Owned copies inspected below; several remain | UNPROVEN; not claimed |

[Local copy inspection](../../evals/user-understanding/evidence/phase8-v0.1/local-copies.json)
found zero narrative/history/batch rows, zero retained learning excerpts and zero
unrevoked learning admissions. It also found five Runtime runs, six operation
records, five conversation evidence rows, two canonical versions, two tracking
rows, two presentations, 58 audit rows, one reflection checkpoint, two revoked
admissions, one dispatch reservation and 40 linked Dapr workflow records.
Synthetic ledger outputs/screenshots intentionally remain as evaluation evidence.
Logs were inspected; the run logs did not print the synthetic narrative prose.
Counts of binary Dapr records cannot certify payload erasure. PostgreSQL WAL,
vacuumed pages, snapshots, backups and provider retention were not certified erased.
UI/API deletion copy correctly reports cleanup pending and backup erasure unverified.

## 8E — Verification and exit

Offline Python: **647 passed, 108 environment skips**; real PostgreSQL integration:
**90 passed** before the narrow prompt change; final affected PostgreSQL boundaries:
**20 passed**, including the new restore-fence check. Real Runtime suite: **107
passed / 4 failed** while old parent/new worker prompt envelopes overlapped; DB
evidence confirms four `VERSION_INCOMPATIBLE` outcomes. The affected eight-case
learning workflow file then passed **8/8** with stable versions. Those failures
are preserved, not counted as clean first-run success. Lint, format, strict typing,
Development corpus inspection and package build passed. Web: **24 tests**, build,
and **8 browser tests** passed. These ordinary browser tests use transport fixtures;
the separate funded browser journey supplies the real integration evidence.

Full CI must run on this PR's final HEAD, including both Python versions and both
durable-runtime matrices. The final run/status is recorded in PR #42 and the final
delivery, rather than claiming the earlier draft PR's skipped jobs as full CI.

Fresh approval was 24 calls / US$0.50, then explicitly extended to **32 total calls /
US$0.50** for the general fixes/regression. Actual: **32 completed provider calls,
93,211 input tokens, 4,350 output tokens, US$0.0442444 measured token-based
accounting**, zero paid graders, zero unknown/ambiguous paid attempts and zero
outstanding reservations. One completed provider result was subsequently rejected
by the learning batch boundary. Token prices use the pinned model's
[official documentation](https://developers.openai.com/api/docs/models/gpt-4.1-mini);
usage accounting is not a provider invoice reconciliation. No calls remain authorized
under this ceiling. Previous phase budgets were not used.

Remaining local acceptance gates are independent human semantic review, demonstrated
personalization utility across more than two single-trial pairs, and confidence
that replacement preservation generalizes. Future production gates separately
include real IAM/policy composition, arbitrary-conversation sanitizer/privacy
policy, externally managed restore epochs/deletion reconciliation, verified local
and backend retention/purge, backup/provider retention and broader semantic/runtime
rollout checks. Production remains disabled.

## Reproduce on Windows PowerShell

Docker Desktop Linux engine, Python 3.11+ and Node/Chrome are required. Use a fresh
disposable acceptance database. The runner rejects prior tracking records to prevent
background presentation sweeps spending on earlier journeys. `down` preserves data;
it does not reset acceptance evidence or create a new spending authorization.

```powershell
python -m venv .venv
.venv/Scripts/python.exe -m pip install -e '.[dev,openai,runtime,iam]'
npm --prefix web ci
./scripts/phase8-local.ps1 up
./scripts/phase8-local.ps1 status
# Set OPENAI_API_KEY in this process securely; never put its value in a command/log.
# Obtain NEW explicit approval. The example amount is a requested ceiling, not approval.
./scripts/phase8-local.ps1 demo -ApprovedUsd 0.50 -ApprovedCalls 24 `
    -ApprovalRef '<new-explicit-approval>' -Output 'local-dev-private/new-phase8-acceptance'
./scripts/phase8-local.ps1 down
```

The demo launches headless Chrome against port 8138 and preserves screenshots,
original outputs, sample/source hashes and the pre-dispatch cumulative ledger.
Local-only sign-in uses `phase8@example.invalid` / `888888`; this is a synthetic
fixture, not a production authentication implementation. The server shuts down
after observations. Provider/model failures preserve state and require review;
the runner does not automatically repeat a funded stage.

For unpaid copy inspection of a completed run:

```powershell
$env:PIB_TEST_POSTGRES_DSN = 'postgresql://postgres:pib-local@127.0.0.1:55438/pib_phase8_tests'
.venv/Scripts/python.exe -m scripts.inspect_phase8_copies --output local-dev-private/new-phase8-acceptance
```

The inspected actual WSL run used port 55432 and a separate Dapr state database
`pib`; `PIB_PHASE8_DAPR_STORE_DSN` selects that existing store for inspection. The
reproducible isolated Compose setup keeps domain and Dapr tables logically separate
inside its single disposable database. Restore-gate tests do not certify an actual
backup restore or external deletion ledger. Full Runtime tests should use the
existing owned-sidecar failure-injection setup, or the repository's CI harness.
