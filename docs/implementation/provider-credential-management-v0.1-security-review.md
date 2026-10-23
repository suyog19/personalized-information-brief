# Provider Credential Management v0.1 — independent security review

Date: 2026-10-23. Review target: the uncommitted implementation on
`feat/provider-credential-management`, based on
`ef3245f65fc0fa29a2306870910eef9b3276c309`. This report must be refreshed if
material security behavior changes before review or commit.

## Scope and independence

A separate reviewing agent inspected the application contract, encrypted-file
and memory adapters, provisioning, backend selection, API, UI, PostgreSQL audit
migration, runtime composition and synthetic tests. The final pass also covers
the owner-requested two-section page, staged page Save, whole-dollar budget inputs
and atomic configuration batch endpoint. The reviewer did not implement
the capability, access credential material, make provider calls, mutate running
DEV, or execute deployment. This is an independent engineering review within the
same collaboration session; it does not replace owner or cross-capability review.

The review applies repository authorization, financial, immutable-evidence and
deployment constraints. It does not approve changes to those boundaries.

## Architecture and security assessment

- The async `SecretStore` contract is provider neutral and limited to the seven
  existing identities. Only internal execution calls `get`. ADMIN responses
  contain status, opaque revision and timestamp metadata, never saved values.
- AES-256-GCM uses a fresh 96-bit random nonce for each replacement. Provider and
  format identity are authenticated; revision and timestamp live inside the
  authenticated ciphertext. A separately provisioned authenticated identity marker
  detects a wrong key even when the requested provider has no existing record.
  Accepted credentials are bounded printable ASCII; even worst-case JSON escaping
  of a 4096-character token fits within the adapter's 16 KiB envelope read bound.
- The Linux adapter validates ownership, exact file/directory modes, regular-file
  type, link count, envelope bounds/schema and authentication before use. Final
  file opens reject symlinks. The dedicated data volume and separate read-only
  key-volume mount match the stated local DEV boundary.
- A stable lock file serializes application processes. CAS revisions and encrypted
  delete tombstones prevent stale replacement and delete/recreate ABA. Temporary
  files contain ciphertext, replacement uses file fsync plus atomic replace and
  directory fsync, and abandoned temporary files are not canonical state.
- Ambiguous persistence is reported as unconfirmed rather than rolled back.
  PostgreSQL records a metadata-only requested witness before file mutation and a
  completed witness afterward. Audit failure does not falsely report a complete
  rotation. Credential values, fragments and credential-derived hashes are absent
  from the audit contract and migration.
- Server-side ADMIN checks occur before credential body parsing/storage access;
  the application service repeats authorization. The API bounds and sanitizes
  input and uses existing no-store response behavior. Ordinary USER calls cannot
  manage credentials through direct endpoints.
- The UI uses an empty password input, clears component state on submission or
  cancellation, and does not persist input in browser storage. Credential edits
  are staged with configuration edits behind one page Save. Configuration commits
  atomically first; secrets then commit separately and sequentially. Failed
  configuration submits no secrets. A failed credential stops subsequent submissions,
  clears the submitted entry, retains later drafts and requires explicit review.
  No transaction across configuration and encrypted records is claimed.
- Configuration batches validate the entire closed request and unique supported
  providers before mutation, acquire rows in stable order, check every expected
  version and commit configuration plus audits in one PostgreSQL transaction.
  Only explicitly changed fields are patched. Whole-dollar validation applies to
  newly submitted budgets; unchanged historical fractional values are retained.
- Session remounts and async epoch guards clear drafts across sessions, prevent
  obsolete callbacks from affecting a later session and stop subsequent requests
  after a view ends. Navigation guards warn before discarding unsaved work and
  prevent ordinary navigation while a Save is running.
- OpenAI resolves a fresh credential per external attempt and retains final model
  and enable checks. Search adapters retain credential-free prototypes and resolve
  an attempt-local snapshot. Brave Web/News use the same provider identity.
  Fresh resolution never falls back to environment credentials in encrypted mode.
  Rights, tariff and existing financial wrappers remain outside credential authority.
- Exact-credential exposure checks inspect decoded string leaves and dictionary
  keys rather than serialized JSON. Quotes and backslashes cannot evade the
  check through JSON escaping. OpenAI checks output and response metadata before
  fingerprints or validation diagnostics are retained; withholding preserves safe
  numeric usage through existing `AFTER_RESPONSE` evidence and removes unsafe
  response identifiers. Search withholding likewise preserves known cost.

## Findings corrected during review

1. **Wrong-key mutation on an absent provider.** Per-provider authentication alone
   could allow a different provider to be created with a misconfigured master key.
   The authenticated store identity marker now fails closed before any operation.
2. **Dispatch-check ordering.** Resolving storage can wait on a process lock.
   Final enable/model checks now follow credential resolution, preserving dispatch
   vetoes after that wait.
3. **Composition dependency direction.** Backend selection moved out of bootstrap
   into `adapters/secrets/configuration.py`, avoiding a model adapter importing
   application bootstrap.
4. **Exception and response exposure.** The resolving search boundary suppresses
   unsafe provider exception chains and withholds exact credential echoes while
   preserving a known completed cost. Errors remain generic and ambiguous charged
   attempts retain reconciliation semantics.
5. **Nondeterministic tamper test.** Ciphertext mutation now guarantees a different
   encoded character rather than occasionally leaving the original unchanged.
6. **Session draft and callback lifetime.** The revised page initially retained
   secrets on a token change, and delayed metadata failures could invoke expiry
   callbacks after the originating session ended. Session remounts, draft reset
   and epoch guards now prevent those cross-session effects.
7. **Legacy budget validation.** Whole-page validation initially blocked unrelated
   saves when a historical fractional budget was loaded. Validation now checks
   edited budget fields while preserving omitted historical values.
8. **Escaped credential echoes and OpenAI diagnostics.** A raw substring check
   against serialized search JSON missed accepted tokens containing quotes or
   backslashes. Decoded recursive checks now cover search results and OpenAI
   output/metadata. OpenAI's guard precedes fingerprint/diagnostic retention and
   keeps numeric usage without a secret-bearing response identifier or digest.

## Verification evidence and open gates

At the final review checkpoint, the implementation agent reported:

| Checks | Reported result |
| --- | --- |
| Final Windows Python 3.11 unit and deterministic evaluation suites | 2676 passed; 21 platform skips (16 Linux storage, 5 existing native); 9 existing warnings; 65.88 seconds |
| Windows-skipped existing native ACL/POSIX cases rerun on Linux with required tools | 5 passed; all 16 skipped storage cases are covered by the combined Linux run below |
| Final Linux UID 10001 combined regression across 13 selected files: storage, runtime, batch, PostgreSQL audit/permissions, financial/model-capacity accounting, OpenAI echo and SDK mock integration | 119 passed; no skips; supersedes the earlier 94-test run |
| Actual Chromium page against isolated encrypted Docker volumes, PostgreSQL and synthetic IAM | 2 passed; screenshot inspected by implementation agent |
| Whole frontend suite and build | 146 passed; build passed |
| Final echo changes: model exposure, runtime rotation, capacity and synthetic OpenAI transport regressions | 45 passed |
| Final Linux Ruff lint/format and mypy | Passed after echo corrections |
| Final pinned Docker runtime image rebuild | Passed |
| Separate-container persistence as UID 10001 with read-only key mount | Passed |

These results were supplied by the implementation agent. The reviewer inspected
the test code but did not independently rerun these commands. Exact commands,
environment and final counts belong in the implementation evidence document.

The previously requested missing/tampered identity, research in-flight removal,
formatted synthetic provider-exception/credential-echo and cancelled-operation
requested-audit cases now have explicit tests. The revised page tests cover
configuration failure retaining drafts without secret submission, partial secret
outcomes, discarded drafts and navigation warnings. Final echo tests include
quote/backslash credentials in output, response identity and unexpected usage
metadata; they assert safe usage evidence and absence of secret-derived response
fingerprints. The final full Python, affected 45-test and combined Linux 119-test
runs all followed these corrections. All Windows platform skips have corresponding
Linux passing evidence. Full Dapr
integration, fresh-clone readiness and hosted CI were
not run; no broader acceptance is inferred from focused tests.

The Platform authorization fixtures exercise the real `/me` adapter through a
controlled transport. They do not establish acceptance with an actual Platform
ADMIN/USER session. Real DEV browser refresh/restart/replace/remove and ordinary
USER denial acceptance remains pending a separately approved deployment step.

## Residual limitations and operational conditions

- This local DEV design does not protect credentials from a compromised application
  process, its effective UID, Docker administrator or privileged host. Python does
  not guarantee secure erasure of immutable strings or SDK/HTTP request buffers.
- Separate Docker volumes isolate storage and key mounts operationally; they are
  not independent enterprise key management. Backups must protect key material
  separately, preserve the identity marker and tombstones, and avoid stale
  restoration that reactivates an old credential. Master-key rotation is deferred.
- Authenticated encryption detects tampering, not rollback of a complete previously
  valid volume snapshot by a privileged actor. Deleting a provider file outside the
  application can also defeat its tombstone. Filesystem administration is trusted.
- A crash after file replacement or before completion audit can leave a pending
  operation whose outcome needs operator reconciliation. Refresh determines current
  status; there is no distributed transaction or automatic blind retry/rollback.
- The immutable credential snapshot is admitted for an attempt at successful
  resolution. Later rotation/removal does not cancel that already admitted attempt;
  subsequent attempts resolve again. Removing a key is not remote provider-key
  revocation and cannot cancel a request already accepted externally.
- Provisioning accepts only empty dedicated volumes and never repairs or overwrites
  partial material. Failed provisioning requires inspection and documented recovery.
  Existing PostgreSQL, Dapr, research and financial data must remain intact.
- No paid provider, real semantic, cloud, hosted CI or functional browser acceptance
  was authorized or performed by this review. No merge or deployment is approved.

## Review conclusion

**READY FOR OWNER IMPLEMENTATION REVIEW.** No remaining security implementation
blocker was identified in the final reviewed tree after the corrections above.
The supplied deterministic, isolated PostgreSQL/Linux and synthetic-browser
evidence supports implementation review within the documented limits. The
reviewer did not independently rerun the reported suites. This is **not functional
acceptance**; actual DEV browser acceptance using real Platform roles and
owner/cross-boundary approval remain open gates.

## Owner-review blocker correction (23 October 2026)

Independent read-only review of the subsequent bootstrap correction found no
remaining blocker. Encrypted diagnostics use metadata-only status and never fall
back to environment keys. Model CLI dispatch retains dynamic resolution and pins;
research IAM, source/programme and owner checks remain unchanged. Local DEV
readiness already selected the backend and now uses metadata only. The restart
verifier refuses encrypted mode without its overlay flag before mutations, and
propagates the flag through down/up. The requested verifier documentation is added.
See [correction tests and limitations](provider-credential-management-blocker-resolution.md).
Verdict: READY FOR LOCAL DEV ACCEPTANCE, pending separate deployment approval and
actual real-session ADMIN/USER browser testing. No paid calls or DEV changes.
