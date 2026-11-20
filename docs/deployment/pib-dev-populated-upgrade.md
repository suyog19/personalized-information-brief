# PIB DEV application-only populated upgrade

**8 November approved execution attempt:** reviewed tooling `3b21ee3` stopped at
source verification, before image builds, admission fencing or service replacement.
The exact approved archive includes `web/src/ExecutionTraceAdmin.test.tsx`, which
the original prefix classifier incorrectly counted as an additional production
module. Its bytes matched the pinned inventory. The correction classifies only
frontend `.test.ts`, `.test.tsx`, `.spec.ts` and `.spec.tsx` files as tests; every
file remains subject to exact inventory/hash checks and the four production
module allowlist remains unchanged. The corrected tool requires its own reviewed
revision approval before operational use. Existing DEV remains on `e13e840`.
Focused verification: 134 source/assessment tests pass, including hash-tampered
test files and test-like backend/ordinary frontend negatives. Against both actual
479-file approved source archives, the original guard reproduces the refusal and
the corrected guard accepts the unchanged inventory SHA256. Independent runtime
and financial/security agents reviewed the correction with no unresolved findings;
required CI must pass before a new tool revision is proposed for approval.

This is the operational continuation of PR #163. It replaces the earlier
assessment-only disposition in [the financial investigation](pib-dev-terminal-financial-handoff.md).
It does **not** reconcile, refund, release or retry the historical USD0.255726
obligation. All financial and execution records remain retained.

No AWS handoff has been executed for this engineering change. Owner approval of
the final tools revision, CI evidence and commands below is required first.

## Bounded scope

- Application: `e13e840e7a0c95cafbaef1f6d255a74061b5eafa` to
  `f5e7f5f86d2aa0f758b6a75ccc67b9c52ba88900`.
- Target: existing `pib-dev`, AWS account 533267271027, ap-south-1,
  instance `i-0c486f7aa13ee4121`; existing SSM/operator/Compose machinery.
- Replace Runtime and Admin images only. Stop/restart both existing edge services
  for the maintenance window. PostgreSQL, Dapr sidecar, placement, scheduler and
  retained volumes must retain their exact container/image/start identities.
- No migration, IAM expansion, dependency, provider execution, financial
  reconciliation, ledger restore, force kill or production deployment.

The operator commands are `prepare-populated`, `accept-populated` and
`rollback-populated`, implemented through the existing `cloudctl` mount/installation
lock and Compose helper. The operator tool revision is separate from the approved
application image revision; do not build the application from PR #163 accidentally.

## Effective admission fence

Both public and private edges are gracefully stopped first. New HTTP requests
cannot enter. Existing Runtime claims, outbox messages, interactions, incomplete
presentation leases (including expired claims), recurrence schedules/occurrences,
conversation work, learning/feedback work, advisory locks and prepared transactions
must drain to zero. Bounded failure leaves the previous backend alive and ingress
closed; it never force-stops active execution or fabricates settlement.

A short PostgreSQL SHARE lock on every `pii` table stabilizes admission state.
The real existing local model dispatch flock is also acquired, allowing any
already-dispatched model call to finish and persist its receipt. Contention is
bounded; locks are released between unsuccessful drain attempts. File-ledger
calls must all be complete with known nonnegative usage/cost before continuing.

Two persistent fences are then installed, with their exact originals saved in a
durable protected journal **before** either change:

1. `ALTER ROLE pii_app IN DATABASE pii_dev SET default_transaction_read_only=on`.
   Existing application DB sessions are retired under the SHARE lock after zero
   active claims, so fresh/recovered sessions use the read-only default. This is
   reversible database-role configuration, not a new privilege or financial write.
2. Under the existing `model-ledger.dispatch.lock`, remove all write bits from
   the UID10001-owned acceptance directory. `LocalAcceptanceBudget` must durably
   create a reservation before provider dispatch; its atomic save cannot succeed.
   This also covers background privacy/sanitizer calls made before a DB claim.

The temporary locks can disappear if SSM/controller/DB connections fail. The role
setting and directory mode remain, so new DB and file-backed provider dispatch
remain denied. The original lock inode, directory ownership/mode and all ledger
bytes are preserved. No replacement lock is silently created.

This fence is bound to the reviewed application code and unprivileged UID10001
container. It is not an adversarial SQL sandbox: a different application could
explicitly request READ WRITE or chmod owned directories. Source inventory,
image IDs, user, PGOPTIONS and pool settings are checked; an unreviewed financial,
recovery or runtime change is refused. The normal application security boundaries
remain mandatory.

## Drain, witness and acceptance

Terminal FAILED/UNRESOLVED MODEL records with a coherent FAILED parent and exact
owner/run/operation/fingerprint/research reservation linkage are preserved rather
than treated as active work. Strict shared validation rejects missing/nonfinite
costs, fractional tokens, insufficient parent reservations, conflicting owners,
settled or mismatched research records and unsupported states.

The journal records full-row SHA256/count witnesses for **all `pii` tables** and
sequence counters, plus protected ledger/settings/key/credential file hashes.
Payloads and credentials stay on the host; only hashes/counts enter receipts.
Witnesses are captured while DB/file dispatch locks are held, compared after
graceful shutdown, and compared again after read-only candidate startup and before
activation. Any difference blocks acceptance; no old DB/ledger snapshot is restored.

Dapr coordination tables are outside the `pii` witness: terminal workflow delivery
may append coordination state. Dapr processes/volumes stay running unchanged, and
application execution claims/outbox/queued work must be empty. Do not describe
this as a byte-for-byte freeze of PostgreSQL physical storage or Dapr internals.

Backend shutdown uses SIGTERM and bounded polling. There is no SIGKILL fallback.
The new exact image starts with fresh read-only DB sessions and the persistent
file fence. Checks include health/worker readiness, unauthenticated Admin/Runtime
denial, actual DB read-only mode, expected image/user identity, unchanged protected
witnesses and unchanged stateful services. Admin static packaging and Caddy config
are validated in a disposable network-disabled container before activation.
These checks supplement, not replace, authenticated Admin/User and Explorer
acceptance after the owner-authorized rollout.

`prepare-populated` ends at `CANDIDATE_ACCEPTED_READ_ONLY`; it does not reopen
admission. `accept-populated` requires a recorded acceptance reference, repeats
verification, stops the read-only backend and durably records the acceptance
decision. Only then does it restore the exact directory mode and role setting,
restart with fresh sessions, verify writable health, promote the release manifest
and reopen the existing edges. Autonomous admission reopens at this explicit
accepted restart; HTTP ingress reopens last.

## Exact source preparation and planned commands

Use the existing authorized AWS CLI/SSM operator identity. Before operational
execution, repeat account/instance/mount/installation/resource health checks and
confirm remote main still equals the approved application SHA; do not silently
substitute a newer main.

The historical deployment used a 479-file deployable archive. Its missing
evaluation modules are not runtime inputs. `scripts/cloud_handoff_sources.py`
reuses that path inventory, requires every runtime source outside evaluation and
every migration, and derives both release archives directly from Git. It does not
copy a working tree or inspect evaluation corpora. The retained prior archive is
verified, never overwritten just to pass a source check. Historical generated
`__pycache__/*.pyc` files are excluded from that source inventory; all other extra
files are refused. These archive paths are never imported by the new operator or
mounted into the candidate/rollback images. Run the reviewed operator with Python
`-B` to avoid generating new bytecode in its source tree.

Local preparation already produced inventory SHA256
`50a76b8f4dbd552b1cba3dd121f1eee94f4a4b1cb16dd2284c99d336b7096c09`.
The candidate Runtime and Admin images built locally from those approved source
bytes. Before handoff, use the established SSM source-transfer/build process to
stage the archives and reviewed operator tools, build only the two required images
and record their resulting IDs. Unchanged Consumer/Dapr tags must reference their
retained image IDs. No new deployment service, bucket or IAM role is needed.

The operator tool archive contains `infra/cloud/pib-dev` and the unchanged
`migrations` tree from the final reviewed PR revision. Stage it under
`/opt/pib-dev/operator-releases/<REVIEWED_TOOL_SHA>`. Stage application sources at
`/opt/pib-dev/releases/<APPLICATION_SHA>`. The inventory file must match the
owner-reviewed SHA256. Complete deployed archive inventories and configuration/
migration/image IDs are checked before changing admission.

Run these commands through the existing SSM shell after explicit owner approval,
using the same common arguments each time:

```text
python3 -B /opt/pib-dev/operator-releases/<REVIEWED_TOOL_SHA>/infra/cloud/pib-dev/cloudctl.py <COMMAND>
  --root /srv/pib-dev
  --filesystem-uuid 149b9cd3-55ff-4fd1-a168-80f998ce9b4b
  --installation pib-dev-20261106-empty
  --previous-tag e13e840e7a0c95cafbaef1f6d255a74061b5eafa
  --tag f5e7f5f86d2aa0f758b6a75ccc67b9c52ba88900
  --source-manifest /root/pib-handoff/source-inventory.json
  --source-manifest-sha256 50a76b8f4dbd552b1cba3dd121f1eee94f4a4b1cb16dd2284c99d336b7096c09
  --workload --private-auth --live --public --drain-seconds 120
```

1. `<COMMAND>=prepare-populated`. Preserve `/srv/pib-dev/populated-handoff.json`
   and service/operator logs. Review read-only acceptance, fences and witnesses.
2. `<COMMAND>=accept-populated`, adding `--acceptance-ref <OWNER_APPROVAL_REFERENCE>`.
   This is the explicit activation decision. Verify public HTTPS, real Admin/User
   authentication/session behavior and Issue #161 filtering/order/pagination/
   originals/privacy with authorized existing records; do not create paid research.
3. Retain the complete receipt under `release-history`; report exact image/source
   IDs, UTC times and post-deployment acceptance. Keep diagnostic capture/accounting
   limitations separate from deployment success.

The displayed multiline command is a parameter checklist, not shell syntax to
paste unchanged. Use a structured SSM commands file with actual line continuations
or one complete invocation. Never include credentials/session tokens in receipts.

## Rollback and interrupted execution

Before acceptance, invoke `rollback-populated` with the common arguments. It
verifies/reinstalls both persistent fences as needed, gracefully stops the candidate,
checks the frozen witnesses, and starts the retained previous image read-only.
Only `accept-populated --acceptance-ref ...` may restore normal previous-service
admission. No financial or execution data is rewritten.

If preparation failed before either persistent fence changed, rollback verifies
the unchanged old application and restores only its ingress, archiving the aborted
journal. If a crash left only one fence installed, rollback completes the safe
fence before selecting the old image; it does not mistake partial setup for a
healthy unfenced installation.

After explicit activation, legitimate new work may have been admitted. A later
failure closes ingress and records that draining is required. It reestablishes
the full fence only after active claims and file dispatch are quiescent. It never
terminates an active provider attempt, clears a reservation or falsely labels
running work frozen. If history changed since the frozen baseline, pre-accept
rollback refuses; use a newly reviewed drain/handoff preserving that newer state.

On any timeout, unexpected source/image/configuration, missing fence, witness drift
or uncertain process exit: preserve data, journal and running work; HOLD. Do not
delete the journal or rerun initialize/promote-empty/restore to get past a guard.
Full populated cold recovery and fresh off-host backup remain existing limitations;
this application-only procedure relies on retained encrypted EBS and same-state
code rollback, not an old financial snapshot.

## Verification and review record

The focused suite uses actual PostgreSQL and process termination, tests role-fence
survival after controller loss, validates malformed terminal obligations and
active/pending/lease/recurrence blockers, and proves actual UID10001 local-budget
dispatch is denied before provider invocation. In-flight file calls can finish
before the dispatch lock is acquired. Journal/ordering fault injection complements
these real component tests. Coordinator success and rollback process tests and
Foundation CI are required before the final GO recommendation.

Independent Runtime/deployment and financial-integrity/security reviewers inspect
the implementation and tests. Their early Critical/Major findings (lock-loss
reopening, the pre-DB sanitizer path, post-accept failure semantics, source/image
identity and malformed financial evidence) are tracked and corrected before final
review. Independent agent review is identified separately from human approval.

Local final evidence (Python 3.11):

- Real PostgreSQL/component/process/financial-corruption cases: **44 passed**.
- Actual UID10001 local-budget file-fence/operator-loss/in-flight-call cases:
  **2 passed** in Linux with network disabled and source mounted read-only.
- Coordinator with real PostgreSQL, role/file fences, terminal Runtime recovery,
  local model budget, backend/edge OS processes and HTTP probes: **2 passed** for
  candidate acceptance and failed-candidate rollback/acceptance. Docker/Compose
  routing is a fixture adapter; this is not a live Caddy/Dapr/AWS handoff.
- Linux operator, assessment, source-inventory, ordering and existing accounting/
  ledger checks: **182 passed**. PostgreSQL incomplete-response/fresh-repository
  regression: **9 passed** in the preceding assessment verification.
- Ruff check/format, operator/helper Linux-target mypy and Git whitespace checks:
  **PASS**. Both approved application images built locally; Admin Caddy validation
  and static-file presence checks pass without network/provider access.

Independent financial-integrity/security review ran the 44+2+2 real cases and
reported no unresolved Critical/Major/Minor findings. Runtime/deployment review
independently passed both coordinator cases from a fixed source snapshot.
Hosted latest-head Foundation
must pass before merge recommendation; CI links belong in the PR and final report.

During fixture development, an absent role-setting SQL NULL representation was
fixed, and an independent synthetic worker exceeded its initial 10-second startup
budget. Readiness now has a bounded 30-second budget and child diagnostics, versus
the actual operator's 120-second startup allowance. Final coordinator runs pass;
no financial, drain, authorization or CI assertion was removed to obtain a pass.
One earlier mutable-source accepted-startup run surfaced only the operator's
secret-safe generic error, so its original cause was not retained. The fixture now
captures causal diagnostics and runs from a stable source snapshot; final independent
coordinator runs pass. This failed development evidence is not represented as a pass.
