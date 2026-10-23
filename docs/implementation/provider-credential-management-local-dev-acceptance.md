# Provider Credential Management: local DEV acceptance record

Revision: `96e2f2fa0fe4988c00b28b3100993df757114d81`.
Branch: `feat/provider-credential-management`. Date: 23 October 2026.
Owner explicitly approved deployment under the prepared runbook conditions.
**READY FOR OWNER FUNCTIONAL ACCEPTANCE.** The owner explicitly confirmed functional acceptance of the recorded real DEV browser checks and stated navigation-dialog limitation on 23 October 2026. No paid execution or publication authority is granted by this confirmation.

## Deployment and preservation evidence

- Retained PostgreSQL, scheduler and local configuration volumes were present with
  no DEV containers referencing them. No volume was reset, replaced or deleted.
- Cold archives of all three volumes were created in the restricted private backup
  directory and read back fully. PostgreSQL archive: 192,140,985 bytes, 47,675 members;
  SHA-256 `8a7d141257b8b09cbd99bfb49de7a250ce30636e7e3d966b9c99df8920eb3e92`.
- The cold cluster was restored to a new isolated volume with network disabled.
  PostgreSQL 17 started successfully. A custom-format logical dump was then restored
  into a verification database; exact row counts matched across every pii/public
  table. A logical backup is retained alongside the cold archive.
- Only migration 0044 was pending and applied through the packaged launcher.
  Migrations before: 1-43; after: 1-44. The migrator exited 0; PostgreSQL, Dapr sidecar,
  scheduler/placement and runtime became healthy.
- Seven provider configuration values AND versions matched exactly after migration.
  Baseline: all disabled; OpenAI gpt-6-sol, budget 10; all search budgets 5.
  Existing historical table counts did not decrease. Normal background processing
  appended retention/audit/scheduling records; no history was reset.
- All 154 rows across operator_provider_usage and research_budget_operations were
  compared in full against the restored predeployment database and were unchanged.
- A rollback runtime image was rebuilt from accepted baseline ef3245f:
  pii-runtime:rollback-ef3245f-20261023,
  sha256:96e85cbc7e1f2459dbe59906286a036ff7d1f8d62e1d191f9180a17c650af1e5.
  Rollback must retain additive audit schema and never silently enable environment
  credentials or restore financial ledgers to retry an uncertain charge.

Backup and evidence locations are retained in the owner's private local manifest;
machine-specific paths and raw evidence are intentionally excluded from publication.
Windows ACL inheritance was removed; access is restricted to the owner and SYSTEM.
Nonsecret Compose configuration and private research/knowledge/acceptance files
were preserved. Contents, user records, password material and tokens are not in Git.

## Credential provisioning and safety

Two new dedicated external volumes were provisioned without importing environment
keys: pii-local-dev-provider-credentials and pii-local-dev-provider-key. UID/GID
10001, 0700 directories and 0600 files were verified; runtime key mount is read-only.
The initial encrypted data archive is separate from the key backup, which is under
a separate owner-controlled private directory with independently restricted ACLs.
Key bytes were not displayed or written to Git/ordinary logs.

Runtime is explicitly encrypted_file; all seven provider environment keys are empty.
No provider was automatically enabled or model changed by credential provisioning.
The application started with all seven secrets unconfigured and all providers disabled.

Kernel rules in the runtime's network namespace allow only local/Docker dependencies
and approved IAM/STS destinations; other outbound traffic is rejected, including
IPv6 external traffic. TLS validation remains enabled. A temporary root helper with
NET_ADMIN applies those rules without application/key mounts; no production code,
IAM permission or additional secret service is introduced.

Initial IAM DNS rotation caused the one-time page capability request to fail. This
was traced to the acceptance network allowlist, corrected using matching container-
local IAM/STS host pins, and real sign-in was repeated. Provider traffic stayed
blocked and no synthetic credential had yet been entered. Do not remove the outbound
restriction or assume a recreated container retains rules: reapply the private
apply-guard.ps1 procedure after recreation, with every provider disabled throughout.

## Observed real ADMIN browser checks

The owner's own Platform IAM sign-in was used. No bearer/OTP was exported or copied.
The actual page at localhost:5173 talks to the real DEV API at localhost:8123.

- LLM section contains gpt-6-sol/unselected only. Seven-provider table has no Model
  column; Brave remains a single shared provider row. One page-level Save Changes.
- Step 1/minimum 0 inputs: fraction and negative drafts disable Save; zero accepted.
- Staged model/two-provider edits did not mutate stored settings. Single Save updated
  OpenAI and Exa together; both audit rows have the same PostgreSQL xmin transaction.
  Other provider versions were untouched.
- Discard restored saved settings and cleared a synthetic credential draft. Unsaved
  navigation confirmation appeared. A browser automation dialog timeout occurred;
  navigation subsequently left the page without saving. Cancellation semantics for
  that dialog are not claimed as independently verified.
- Synthetic Add succeeded. Entry field was password type and empty initially; after
  save the entry unmounted/cleared. Configured status survived metadata refresh.
- Actual packaged restart-app -ProviderCredentials recreated the application.
  Credential status persisted and the runtime returned healthy. All providers stayed
  disabled; the outbound guard/pins were reapplied before further credential actions.
- Replace opened empty; cancellation cleared input; replacement succeeded without
  changing provider enablement, model or budget.
- A temporary inbound rule rejected only the credential PUT. The configuration batch
  committed; credential PUT did not reach storage. UI correctly reported partial
  success, cleared attempted input, did not claim All changes saved, and required
  explicit current-status reconciliation. The previously confirmed synthetic key
  remained unchanged and no extra credential audit mutation was recorded. The exact
  inbound test rule was removed; ordinary outbound restrictions remain.
- The changed Exa budget was restored through the real ADMIN API/UI afterward.

Evidence includes deployment-checkpoint.json, row-count manifests, complete financial
comparison, egress rules/host pins and partial-save.png in the private evidence root.
No paid provider call or provider validity check was made. The partial failure was
local request rejection, not destructive database/SecretStore fault injection.
Completion-audit/storage failure cases remain covered by the prior isolated tests.

## Completed concurrency, authorization and final-state checks

- In a second independently authenticated real ADMIN session, direct fractional
  and negative batch budgets returned 400. No token was copied between sessions.
- The main page held a two-provider draft while the second ADMIN advanced Exa's
  version. The stale batch returned conflict: OpenAI stayed 10/version 4 and Exa
  stayed at the concurrent value/version 7. No partial configuration write occurred.
  UI retained both drafts, disabled Save and required version refresh/review.
- A concurrent synthetic credential rotation also produced explicit credential
  conflict in the stale page. The attempted secret was cleared, current status was
  shown, and no blind resubmission occurred. The known stale conflict left a
  requested audit witness without a completion, not a false completed rotation.
- After reconciliation, the real ADMIN removed the synthetic credential. Removal
  persisted across a second packaged application recreation with the overlay.
  An unpaid resolver-only process with a stale synthetic environment key still
  returned unconfigured/None from the selected encrypted backend: no fallback.
- The owner's existing real USER account authenticated in the temporary probe;
  it had USER without ADMIN. Direct credential GET/PUT/DELETE and batch PUT all
  returned 404 despite an X-Roles: ADMIN header. Credential responses carried
  no-store. No role/account/IAM changes were made.
- All providers are disabled and all credentials are unconfigured. Baseline model
  and budgets are restored exactly. Configuration versions/audits legitimately
  advanced for accepted test changes; none were rolled back or deleted.
- Final financial comparison again found all 154 rows unchanged. Ciphertext files,
  credential audit and runtime logs contained none of the known synthetic values.
- Master-key backup was verified against the backed-up encrypted identity marker
  in a network-disabled, read-only verification job. Key bytes were never printed.
- PostgreSQL, Dapr, scheduler/placement and runtime remain healthy. The migrator
  exited 0. The frontend remains served on loopback port 5173; runtime port 8123.
- The probe's USER session was cleared, its tab closed and its temporary served
  HTML removed after matching it to the private evidence copy. No test-only code
  was added to the product or runtime image. The ADMIN provider page remains open.

Private evidence adds real-user-denial.json, browser-observations.json,
final-provider-admin.png and final-provider-admin-bottom.png. The bottom screenshot
shows both configuration sections, all seven disabled/unconfigured providers and
the single page Save Changes button. Reported findings are direct observations;
the owner explicitly confirmed the real browser checks after reviewing these results and the stated limitation.

## Ongoing operation, recovery and limitations

At completion of this acceptance exercise, the implementation had not been pushed,
merged or promoted to cloud/hosted CI. Subsequent publication requires separate
owner authorization.
No paid calls occurred. Budgets remain informational. No real credentials were
imported or configured; no paid provider is enabled. Existing Dapr, research,
financial and historical volumes/data were retained, with verified backups.

The runtime currently has temporary acceptance network rules and matching IAM/STS
host pins. Keep them while any acceptance work is pending. Docker restart of the
same container preserves its namespace rules; launcher restart-app recreates the
container and requires reapplying the private apply-guard.ps1 procedure, with every
provider disabled before recreation and before any further credential entry.
DNS host pins and workload credentials are temporary operational state, not a
product dependency or permission to enable paid work. Workload credentials require
the owner's normal SSO refresh/restart procedure when they expire.

A rollback image and original snapshots are retained. Stop dispatch before any
recovery. Do not reset volumes, down-migrate, discard audit witnesses or restore
financial history to retry a charge. Restoring old snapshots can resurrect removed
credentials; reconcile revisions/external revocations before any future dispatch.
Do not revert to environment mode as a recovery shortcut. The separate master-key
backup must remain separately access controlled; never copy it into Git or logs.

Full external credential validity and paid provider execution are intentionally
unverified. Navigation warning appeared, but cancellation behavior of that modal
was not independently verified due browser-control dialog behavior; navigation left
without saving the draft. Full configuration conflict rollback, credential conflict,
Discard and failed-save draft retention were independently verified as above.
Completion-audit/fsync/corruption fault injection was not applied to DEV; prior
isolated Linux/PostgreSQL tests cover those destructive failure cases. The real
mixed-save browser case used only temporary local rejection of a credential PUT.

No remaining observed implementation blocker. Owner functional acceptance was
explicitly confirmed after these results were presented. The separate deployment
approval was not substituted for that functional acceptance decision.
