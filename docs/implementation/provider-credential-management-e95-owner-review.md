# Provider Credential Management v0.1: committed owner review

Historical review of e95db01. Its two blockers are resolved by the subsequent
[bootstrap correction and independent review](provider-credential-management-blocker-resolution.md),
which supersedes the readiness verdict below. Preserve this original evidence and
deployment runbook; use the corrected reviewed revision for any approved deployment.

Review date: 2026-10-23. Verdict: **BLOCKED** at
`e95db016299d063e58920738aff319a3bb257116` on `feat/provider-credential-management`.
This is a review of the committed implementation, not functional DEV acceptance.
No implementation corrections were made during this review.

## Revision and independent inspection

Fetched `origin/sj-integrated` during review. Both local and remote integration refs
resolve to `ef3245f65fc0fa29a2306870910eef9b3276c309`. The complete committed
comparison contains 47 files, 3,464 additions and 176 deletions. Two independent
reviewers inspected the security/runtime and UI/configuration boundaries, including
unchanged callers outside that diff. They did not implement these changes.

The core design is sound for the stated Linux local DEV boundary: a provider-neutral
async contract, AES-256-GCM, fresh random nonces, authenticated provider identity,
separate master-key volume, authenticated store marker, CAS revisions and deletion
tombstones, stable process lock, atomic replacement and file/directory fsync. File
corruption is not reset. ADMIN endpoints return metadata only. PostgreSQL audit
witnesses precede and follow secret mutation; ambiguous completion is explicit.
Compromised application processes or privileged hosts can read credentials; this
is encryption at rest, not protection from those actors. Old backup restoration
can resurrect credentials and requires audit/external revocation reconciliation.

## Blocking findings

1. `src/pib/bootstrap/model.py:19-21` still requires `OPENAI_API_KEY` before
   constructing `DatabaseControlledOpenAI`. With encrypted mode and a configured
   OpenAI secret, the semantic/model CLI entrypoint fails with an environment-key
   error. The overlay deliberately empties that environment variable. Correct this
   entrypoint to use the selected backend without adding an environment fallback.
2. `src/pib/bootstrap/research_preflight.py:100-103` determines OpenAI and Exa
   credential presence exclusively from environment variables. Encrypted-only
   configuration produces false-negative readiness diagnostics; stale environment
   values can also misrepresent stored-key absence. Read backend status metadata
   and distinguish unavailable from unconfigured without returning credentials.

Both false negatives were reproduced with a real encrypted store and networking
**disabled**. The tests assert the defects, so their two passes are reproduction
proof, not successful feature acceptance. Main application dispatch paths use the
store correctly; these findings concern supported operational entrypoints. Do not
work around them by duplicating credentials into environment variables. Correct,
commit, independently review and rerun the focused helper tests before approval.

## Exact UI requirements and save semantics

All four requested changes are present:

- LLM Configuration contains only the OpenAI model dropdown (`gpt-6-sol` or
  unselected). Provider Configuration has seven providers and no Model column.
- Budgets use step 1, reject fractions/negative entries and preserve zero. The
  backend rejects fractional/negative new submissions without rounding. Historical
  fractional values are preserved if their field is omitted from a patch.
- There are no row-level or LLM Save buttons. Edits share page draft state.
- One page-level Save Changes submits edited fields, with clean/invalid/busy
  disabling, Discard Changes, navigation warning and explicit conflict feedback.

`PUT /api/v1/admin/providers` accepts `{updates: [...]}` with a provider,
expected_version and only edited fields per item. Validation and every version
check precede mutation. Stable row locking, updates and per-provider audit writes
share one PostgreSQL transaction. Unchanged fields and no-op versions are preserved.
Existing individual-provider updates remain available.

Credential GET/PUT/DELETE endpoints under
`/api/v1/admin/providers/{provider}/credential` are separately ADMIN-controlled and
use expected_revision. Page Save commits the configuration batch first, then staged
secret operations sequentially. A configuration failure submits no secrets. A
secret failure stops later submissions, reports completed versus unresolved work,
clears the attempted credential input, preserves unsubmitted drafts and requires
metadata refresh/review before retry. There is no cross-store atomicity claim.
A completion-audit failure can mean a new credential is already active; never
blindly resubmit an apparently failed rotation. Informational budgets, financial
authorization, provider enablement, model selection and rights/tariff vetoes remain
separate. Saving credentials does not make paid calls.

## Fresh checkout and focused verification

A detached worktree created directly from the commit at
`local-dev-private/or-e95` was clean before and after verification. No untracked
source files or development-machine credentials were copied. An initial longer
worktree path exceeded Windows path limits; the shorter path with
`git -c core.longpaths=true worktree add --detach` succeeded.

| Check | Result |
| --- | --- |
| Python 3.11 runtime Docker build, `docker build --no-cache` | Passed; hash-locked dependencies downloaded afresh |
| Fresh npm install using empty user npmrc/new cache | Passed; 155 packages, zero reported vulnerabilities |
| `npm run build` (TypeScript and Vite) | Passed |
| Focused ProviderAdmin/ProviderCredential Vitest | 12 passed |
| Focused Linux storage/API/runtime/PostgreSQL selection | 119 passed, 22.93 s; no skips |
| Actual Dapr canonical completion, process-kill recovery, context denial | 3 passed, 11.17 s |
| Additional real Dapr credential lifecycle/process-restart witness | 1 passed, 4.96 s |
| Network-disabled helper defect reproductions | 2 passed, 3.16 s; defects confirmed |
| Chromium complete-page tests | 2 passed, 5.8 s; one controlled response, one real encrypted-store/PostgreSQL server |
| Ruff check / format check on fresh committed source | Passed / 1,388 files already formatted |
| `mypy --platform linux src` | Passed, 264 source files |

Native Windows mypy reports 14 absent POSIX OS/flock attributes in the deliberately
Linux-only adapter/provisioner; Linux-target mypy passes. This is a platform
limitation, not evidence of Windows encrypted-store support. The entire long Python
suite was not repeated. Fresh-checkout verification here covers the committed build
and focused tests, not a newly installed DEV environment or live IAM session.

Runtime image: `pii-owner-review-e95:local`,
`sha256:fe56b12861858c842c307a6da8f6c68df8ea780a497676a2d45c331ffa9c75f0`.
TEST image: `pii-owner-review-e95-tests:local`,
`sha256:6512d1dacc201ce6ac792eea46d4c3340026966a48edbc0d93e43702226afd05`.
The TEST image adds only hash-locked requirements-test.lock to that runtime image.

The 119-test selection is recorded in `focused.xml` and covers:
`test_encrypted_secret_store`, `test_provider_credentials`,
`test_provider_configuration_batch`, `test_credential_runtime_rotation`,
`test_openai_credential_exposure`, `test_provider_credential_storage`,
`test_provider_configuration_batch_postgres`, `test_provider_administration`,
`test_provider_administration_privileges`, `test_guarded_model_accounting`,
`test_discovery_financial_batch_postgres`, `test_model_capacity_runtime`, and
`test_openai_adapter`. Commands used pytest `-q -p no:cacheprovider --junitxml=...`,
read-only fresh source mounts and disposable Linux PostgreSQL 17.6 with restricted
pii_app/credential-audit permissions. Dapr was 1.18.4 with PostgreSQL state and
placement/scheduler, not a fake sidecar. No hosted CI ran.

The additional witness executes real credential service mutations, PostgreSQL
controls/audits and a long-lived DatabaseControlledOpenAI inside Dapr activities.
It proves add, replace, remove, disabled/model-selection denial, regular-USER denial
and reading a credential after killing/restarting its worker process. Provider
transport is replaced with a synthetic method; no financial semantics are changed.
Only stage names enter workflow input; no credential enters Dapr history. A scan
of both public Dapr tables (162 rows at scan time) found none of the synthetic
credential values. All seven provider rotation/discovery and rights/tariff veto
paths are covered by the focused controlled-transport tests; the new Dapr witness
specifically exercises OpenAI, not seven real external services.

The browser fixture uses synthetic authentication through the real application
API and real PostgreSQL/encrypted storage. It is not real Platform DEV acceptance.
The Platform /me adapter authorization path is separately exercised with controlled
HTTP responses in the API tests. Real Platform ADMIN/USER sessions remain required
in the later owner-approved browser acceptance.

A separately provisioned pair of TEST Docker volumes verified UID/GID 10001,
0700 directories and 0600 key/marker/lock/record files. The key mount is read-only;
an attempted write was denied. Restarting the browser-server container retained
configured status and the same revision; deletion afterward succeeded. The Linux
storage tests also prove different ciphertext, wrong-key/tamper/schema/provider
rejection, no corruption overwrite, four-process CAS serialization, interrupted
replacement recovery, orphan handling and ambiguous post-replace fsync failure.
Real PostgreSQL trigger fault injection verifies requested audit survives a failed
completion audit while the replacement can already be current. Credential values
are absent from API status, audit records, exceptions and captured test logs.

## Evidence and reproducibility

Private synthetic evidence is under `local-dev-private/provider-owner-review/`:
`evidence/focused.xml`, `dapr.xml`, `credential-dapr.xml`, `helper-findings.xml`,
`credential-dapr-result.json`, `container-restart.json`, `browser-last-run.json`
and `combined-page.png`. The fresh web test output also retains its last-run record.
These ignored artifacts are not runtime/build inputs or machine secrets.

The additional review-only harnesses are outside the reviewed source commit:

- `credential_dapr_witness.py`: SHA-256
  `87a495d38a8fd386d30bdfff8593dad034ca03ca7f1e2c81d5ab33f4f11946f8`.
- `helper_findings.py`: SHA-256
  `4ced6cfdae5ed4c5d56fceb083d6a5ca431a6aa7eb2fcb076fcab013bcec70a1`.

They run with the fresh TEST image, fresh source mounted read-only at /workspace,
PYTHONPATH=/workspace/src:/workspace, synthetic TEST DSN and /evidence write mount.
The helper harness runs with `--network none`. The Dapr harness shares only the
new TEST PostgreSQL container network namespace. Provisioning runs with network
none; the main TEST processes run as UID 10001. This preserves evidence of what
was actually tested without presenting new harnesses as committed product tests.

## Owner-approved deployment sequence (prepared, not executed)

Do not execute this sequence until the two findings are corrected and the new
revision has passed focused review. See also
[credential operations](../development/provider-credentials-local-dev.md).
The following are the exact state-changing steps requiring separate owner approval:

1. Approve the corrected revision/image digest, maintenance window, private backup
   destination and temporary dispatch suspension. Record existing image IDs,
   provider settings/revisions, migration versions and volume identities using
   metadata-only inspection; never dump Compose environment/session values to logs.
2. In the existing application, use the owner's real ADMIN session to record and
   disable all seven providers through the audited configuration API. Drain or
   cancel existing work according to established operation/ledger handling. Stop
   application admission and workers. Establish an owner-reviewed provider-egress
   block during acceptance while retaining PostgreSQL, Dapr and Platform IAM access.
   Do not create IAM permissions or release financial reserves. An uncertain paid
   attempt must be reconciled, not retried. Do not proceed if quiescence/egress
   isolation cannot be established.
3. Stop existing application/sidecar/scheduler/PostgreSQL services for a consistent
   cold backup, without removing any container or volume. Back up the existing
   PostgreSQL volume (including Dapr state/audit/financial/research data), scheduler
   volume, local configuration volume, private research/knowledge/acceptance files,
   and required deployment metadata to owner-approved restricted storage. Preserve
   owner/modes; verify archives and perform a disposable restore check before
   modifying DEV. Keep backups outside Git and ordinary logs. Never use reset,
   down -v, volume prune or a database replacement. Record exact resolved volume
   IDs from this installation rather than guessing them.
4. Build the corrected reviewed image using `./scripts/local-dev.ps1 build` only
   after preserving the old local image under an immutable rollback tag. This
   changes local image tags but does not start DEV. Confirm the image digest.
5. Create ONLY the two new volumes `pii-local-dev-provider-credentials` and
   `pii-local-dev-provider-key`. Verify both are empty and distinct. Run:

   ```powershell
   docker volume create pii-local-dev-provider-credentials
   docker volume create pii-local-dev-provider-key
   docker run --rm --network none --user 0:0 `
     --mount type=volume,source=pii-local-dev-provider-credentials,target=/provider-credentials `
     --mount type=volume,source=pii-local-dev-provider-key,target=/provider-key `
     --entrypoint python pii-runtime:local-dev -m pib.bootstrap.provision_secrets
   ```

   No environment keys are imported. Provisioning refuses existing material. Back
   up the master-key volume separately from data to independently access-controlled
   storage without displaying bytes or mounting the key into a data-only backup job.
6. With fresh owner workload identity and reviewed unchanged research settings,
   run `./scripts/local-dev.ps1 up -ProviderCredentials`. This builds/starts the
   Compose application and runs the additive 0044 migration through its migrator;
   it is a deployment, not a harmless check. Review pending migrations first and
   stop if any unreviewed migration is pending. Existing volumes remain in place.
   The overlay clears provider environment keys and mounts the key read-only.
   Validate migration/grant status, health, mounts, UID/modes and unavailable versus
   unconfigured statuses without issuing external provider requests.
7. Carry out the real-session acceptance below while all external dispatch remains
   blocked. For the restart step use
   `./scripts/local-dev.ps1 restart-app -ProviderCredentials`; do not omit the switch.
8. Remove synthetic credentials, reconcile settings/audits and record acceptance.
   Restoring enabled settings, entering real provider credentials, removing egress
   restrictions and resuming work require a separate explicit owner decision;
   this acceptance does not authorize paid execution.

Cold backups contain sensitive existing data. Commands for their destination and
restore must use the owner-approved storage/tooling and actual resolved DEV volume
IDs, which were deliberately not accessed or changed in this review. Do not print
database passwords, session tokens, key bytes or plaintext credentials to evidence.

## Browser acceptance and rollback

Use the owner's real Platform ADMIN /me session and a separately authenticated
regular USER session; never copied credentials or test identity bypasses. Record
revision, actor metadata, timestamps and value-free screenshots. Confirm seven
rows, LLM-only model dropdown, no Model column, zero/whole-dollar validation,
single Save Changes, draft/discard/navigation behavior and unchanged omitted
fields. Keep saved providers disabled during DEV acceptance. Stage/add a synthetic
credential, Save once, refresh, restart with overlay and confirm persistence.
Replace/cancel/discard, replace/save, test stale ADMIN tabs, remove/save and verify
absence after refresh/restart. Confirm no saved value/mask or browser-storage copy.
Verify direct ordinary-USER GET/PUT/DELETE credential and batch requests are denied.
No research/model action, credential validity probe or paid provider call is part
of acceptance. Mixed-store fault injection belongs in disposable TEST, not DEV.

On deployment/acceptance failure, retain volumes, audit witnesses and logs; stop
application dispatch. Do not silently switch back to the environment backend.
Restore the preserved application image only after reviewing backend compatibility
and ensuring every provider remains disabled and work quiescent. Keep additive
0044 schema/audits; no down migration or ledger deletion. If a backup restore is
necessary, restore PostgreSQL/Dapr/scheduler at a consistent checkpoint and matching
credential-data/key snapshots, then reconcile resurrected revisions, audit gaps,
in-flight operations and external revocations before enabling anything. Restoring
an old environment image can reactivate old keys and is not a safe automatic rollback.

## Boundaries and remaining acceptance

No paid calls, push, PR, hosted CI, cloud deployment, IAM change, DEV migration or
DEV restart was performed. Only newly named `pii-owner-e95-*` TEST resources were
created/started/stopped. No pre-existing DEV container or volume was started,
stopped, recreated or removed. The unrelated atlas integrity.json modification
was left untouched. The source commit remains e95db01; this review document is
additional uncommitted review evidence.

Remaining gate: correct and review the two operational entrypoints, then obtain
separate approval for the deployment/backup/restart steps above and complete real
Platform-session DEV browser acceptance. The successful synthetic tests do not
remove that gate. Hosted CI remains unrequested: estimated expenditure for this
review is $0 in provider/hosted-CI charges; any future hosted run needs its own
approval and runner-duration estimate.
