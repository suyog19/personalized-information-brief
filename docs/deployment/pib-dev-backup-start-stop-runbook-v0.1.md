# PIB DEV backup, restore and on-demand operations — runbook v0.1

Status: **DESIGN RUNBOOK ONLY — DO NOT EXECUTE ON EXISTING DEV OR AWS**. See [architecture](pib-dev-ec2-architecture-v0.1.md).

## Protection boundary: treat the installation as one unit

Restore must preserve correlated state, not only PostgreSQL tables:
- application PostgreSQL (canonical user/intent/tracking, evidence and research, immutable reviews, persisted brief, retention, financial ledgers/reservations and Dapr workflow store);
- Dapr scheduler/embedded state, workflow identities and replay history;
- encrypted provider credential store **and its distinct matching encryption key**;
- private installer/launcher identity, configuration, ownership and rights/financial admission files;
- protected audit/tracing/restore markers under their existing retention/privacy rules;
- source image/code SHA and matching schema/migration revision.

The existing local developer launcher warns against recreating one missing key/volume; cloud recovery must be at least as strict. Never silently create a new key, reconcile away an unknown paid hold, replay model calls, reset schema, or claim acceptance from restored files alone.

## Backup policy for an inexpensive DEV host

1. Before a new cloud schema/deployment or an owner-approved destructive action, create a **consistent encrypted point-in-time backup**.
2. On days with meaningful persisted DEV work, perform a bounded logical PostgreSQL backup to **encrypted off-instance storage** with strict IAM, TTL and owner-specific data handling.
3. After safe draining/stopping **all stateful containers**, create an EBS snapshot of the data volume. A raw live snapshot without PostgreSQL/Dapr quiescence is not a proven application-consistent recovery point.
4. Record snapshot IDs, source volume, encryption/KMS key type, creation/completion states, dataset identity, code SHA, schema versions, backup checksum/manifest, retention deadline and estimated incremental storage.
5. Use finite DEV retention, proposed **7–14 days or two verified restore points**; obtain owner agreement before setting any actual expiry or removing historical protected records. Preserve evidence that separately requires longer retention. Snapshot completion is not equivalent to successful restoration.
6. Encrypted PostgreSQL logical backups and EBS snapshots cover **different** recovery scopes. Logical backups alone cannot prove recovery of Dapr scheduler/key/ledger consistency; EBS snapshots alone do not prove logical query health.

No external backup destination, job, cost or retention mutation is authorized by this document.

## Operator start sequence (manual first)

- Confirm instance identity, approved code/image SHA, mounted *expected* encrypted EBS filesystem, filesystem UUID/ownership and required private files before any container starts. Fail closed if absent or mismatched.
- Verify no accidental public ports beyond expected HTTPS/ACME, and SSM management works without SSH.
- Ensure Platform IAM role and outbound auth are available with **refreshable** credentials; no saved personal SSO tokens.
- Bring up PostgreSQL, validate volume and role permissions, verify schema/migration plan; run only approved forward migrations.
- Bring up Dapr placement, scheduler, sidecar; check full workflow readiness, not just ports.
- Start single backend runtime/worker and reconciliation loops; check admitted programme/finance/retention state without triggering unauthorized paid work.
- Start Caddy/public consumer edge and private loopback admin edge; validate DNS, external TLS/cert expiry, exact host/scheme and public route allowlist.
- Run health checks for API, actual Platform DEV authentication, owner isolation, SSM/Admin, database and workflow state. Record truthful READY/DEGRADED/BLOCKED.

Stopping the machine intentionally means the public User sign-in page will be inaccessible until next start.

## Safe stop sequence — fail closed

- Block **new research admission** (operator-controlled and tested) before terminating current work; do not assume a shutdown-safe control exists until independently verified.
- Disable/hold recurring dispatch appropriately without deleting schedules, accepted authority, history or ledgers. Ensure restart behavior remains bound by the existing recurrence contract.
- Enumerate in-flight Runtime operations, pending Dapr workflows, due recurrence, unacknowledged provider calls, and financial reservations; reconcile durable known/unknown outcomes.
- Wait for completion or an explicitly proven durable checkpoint. If cannot determine safe state, **do not stop**; escalate or keep the instance running. Do not cancel paid work just to accelerate a stop.
- Stop application worker, sidecar, scheduler and DB using controlled graceful processes, then sync/verify persistence; optionally snapshot quiescent data.
- Stop EC2 via the authorized control plane **only after** a recorded pre-stop gate. A raw scheduled StopInstances against a live PIB worker is not acceptable.
- Distinguish planned stop from crash/force-stop recovery; no claim that every in-flight operation is resumable or free of financial uncertainty.
- SSM operator session may end on shutdown. Preserve restore/cost evidence outside the instance.

## Recovery/restore acceptance (isolated)

1. Restore encrypted EBS data snapshot into a **separate authorized isolated TEST environment**; retain original instance/volumes untouched.
2. Verify matching key and private identity; refuse startup on any incomplete/mismatched resource set.
3. Start PostgreSQL/Dapr/runtime at the compatible version; check migrations, state integrity, owner authorization, persistent session policy, immutable evidence and financial/usage receipts.
4. Reopen a retained authorized tracking request and published brief (or truthful withheld state). Check resource rights and expiry again; never extend expired source permits.
5. Exercise an unpaid synthetic durable workflow across restart and the approved recurring missed-occurrence recovery control. Confirm **at most latest eligible** recovery, no duplicate dispatch, and no unauthorized paid provider calls.
6. Verify adverse cases: corrupt backup, missing key, unexpected DB schema, uncleared holds and stale session must fail closed.
7. Time the procedure and record the actual recovery point; do not promise an RPO/RTO until measured. Destroy only task-owned TEST resources after preservation/review.

## Restore and operations threat checks

- Minimum IAM, KMS and snapshot access; never public backups, tokens or raw model/provider bodies in GitHub.
- EBS encryption at rest does not replace host access controls, application authorization, or off-instance backups.
- Alert on disk fullness, OOM, unhealthy DB/Dapr, failed TLS renewal, failed backups, unsafe stop, overdue financial reconciliation and unexpected expense.
- Test start after a long stopped period, since certificates, configuration and signed AWS access can change.
- Keep code/image/DB backup generation paired. A mismatched rollback must stop instead of silently downgrading state.

## Deferred recurring window automation

Only after manual start/stop gates pass: use a narrowly scoped AWS scheduler to **start** the instance ahead of a DEV research window. Do **not** schedule an unconditional StopInstances action; use an authorized application-aware safe-stop controller with evidence, or require manual stop.

PIB already stores schedules in PostgreSQL and reconciles missed occurrences. EC2 scheduling governs **host availability only**, not the semantics or cadence of the research programme.
