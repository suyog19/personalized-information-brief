# Provider Credential Management v0.1

The [LLM selection extension](../contracts/llm-provider-selection-v0.1.md) adds
Anthropic to the same provider-neutral credential and audit workflow. The seven
provider identities described in the historical scope below become eight; no
secret-storage, ADMIN, consent, retention or financial authority changes.

Engineering implementation for the integrated DEV application, extending Provider
Administration v0.1. This is not a production deployment or functional acceptance.

## Contract and authority

`application/provider_credentials.py` defines the provider-neutral async `SecretStore`:
internal `get`, metadata-only `status`, and compare-and-swap `put`/`delete` using
`expected_revision`. The existing seven provider identities are the entire scope.
Values use `SecretStr`; ADMIN JSON contains only provider, configured status,
opaque random revision and last-change time. No saved-value read API exists.
The in-memory adapter is for synthetic TEST only; deployment configuration cannot
select it. A future AWS adapter can implement this contract without changing the UI.

The existing authenticated Platform `/me` ADMIN claim authorizes every route. The
application service repeats that check. Credentials confer no dispatch permission,
budget, model selection, source rights or tariff authority. Existing controls and
financial wrappers remain authoritative. No Agent #1 semantic behavior changes.

## Encrypted local adapter

`EncryptedFileSecretStore` targets Linux local Docker volumes and uses maintained
`cryptography` 50.0.2 AES-256-GCM. A separately provisioned, random 32-byte master
key is read from a separate read-only mount. Every replacement uses a fresh
12-byte OS-random nonce and full authentication tag. The provider and format
identity are associated data; revision, timestamp and credential are encrypted.
An authenticated `.identity` marker is provisioned once and checked before every
operation, including an absent provider, to detect wrong keys without mixing stores.
The envelope is versioned and bounded to 16 KiB. Unsupported formats, malformed
payloads, bad tags, missing markers/keys, wrong ownership/modes and inaccessible
storage all fail closed. Nothing automatically resets or imports credentials.

The data directory must be owned by runtime UID 10001 with mode 0700; key, marker,
lock and record files use 0600 and a single hard link. Final component symlinks
are rejected. A stable `.lock` inode and bounded Linux `flock` serialize multiple
processes/threads; async methods offload blocking filesystem work. Revisions are
random metadata unrelated to key material. Deletes persist encrypted tombstones,
preventing stale delete/recreate writes. Both mutations require the current revision.

Writes encrypt in memory, create a 0600 ciphertext-only temporary file, flush and
fsync it, atomically replace the target, then fsync the directory. Exceptions remove
the current temporary file. Process-death orphans are ignored, never promoted.
Failure after replace/fsync and coroutine cancellation can leave an applied write;
clients must refresh status, never blindly retry or restore the old credential.
There is no automatic rollback of a possibly durable replacement.

## Two durability boundaries

Migration 0044 adds an append-only-for-application metadata audit table. The real
application login has SELECT/INSERT only; local bootstrap reapplies these grants
after its broad legacy grant phase. No existing table/data/financial history changes.

Before a mutation the service commits a `requested` audit witness with operation
ID, provider, actor, action and expected revision. Only after file persistence does
it commit `completed` with the resulting revision. Audit records have no value,
recoverable fragment or credential-derived digest. Failure before intent commit
prevents mutation. Failure/cancellation afterward can leave only a requested witness.
The API returns generic 503 `CREDENTIAL_CHANGE_UNCONFIRMED` for an uncertain change,
including audit completion failure; it never claims complete success. A requested
witness without completion is unresolved, not proof of an applied rotation. It can
also represent a rejected stale write. Operators reconcile using metadata status,
audit timing and revisions; old requested witnesses remain historical. No distributed
transaction or automatic audit reconciliation service is claimed.

## API and UI

All operations use `/api/v1/admin/providers/{provider}/credential`:

| Method | Request | Response |
| --- | --- | --- |
| GET | no body | metadata status; 503 when store unavailable |
| PUT | `expected_revision`, `credential` | persisted metadata after both commits |
| DELETE | `expected_revision` | encrypted tombstone metadata after both commits |

Closed JSON schemas, the existing 32 KiB body bound and a 1–4096 printable ASCII
token limit reject extra fields, control characters and oversized input. Parse errors
are generic. Unknown providers are rejected. Stale revisions return 409. All responses,
including errors, use existing private/no-store controls. USER receives the existing
404 authorization-denial convention. Neither status nor credential changes alter
Enabled, Model or Budget. No validity check or external call occurs on save.

The page separates **LLM Configuration** (OpenAI model only, including unselected)
from **Provider Configuration** (seven rows, Enabled, whole-dollar Budget and
Credential, with no Model column). Zero remains the explicit unset budget.
Budgets remain informational; fractional/negative new values are rejected on both
configuration APIs without rounding. Historical fractional values are preserved
when omitted from a patch; no migration rewrites them. The UI identifies legacy
fractions and requires whole dollars only when that budget itself is edited.

One **Save Changes** action commits the common page draft; no row/LLM Save exists.
Credential Add/Replace/Remove buttons only stage changes. The empty password entry
is held in memory until its operation is submitted, cancelled, discarded or the
session/view ends. The browser never fetches a saved value, shows a saved-key mask,
or writes entry to browser storage. Session remounts, epoch checks and navigation
guards prevent drafts or delayed old-session callbacks crossing sessions.

`PUT /api/v1/admin/providers` accepts a closed `updates` array with 1–7 unique
provider patches. Each includes `provider`, `expected_version` and only edited
`enabled`, `budget_usd` or OpenAI `model_id` fields. Omitted fields stay unchanged;
explicit null clears only the OpenAI model. Complete validation, stable row-lock
ordering and every expected-version check precede updates. All configuration rows
and per-provider audits commit in one PostgreSQL transaction. Invalid/stale batches
roll back completely. No-op fields produce no new version/audit. The response's
`items` contains changed rows with their committed versions. The individual PUT
endpoint remains compatible, with the new whole-dollar input validation.

Save ordering is intentionally explicit: validate the complete local draft; submit
the atomic configuration batch; then submit each staged credential sequentially
through its existing secured endpoint. A configuration error submits no credentials
and retains the draft. Refresh reads current values/versions and rebases only the
explicit local edits for review; it never updates a staged credential's CAS token.
A credential success removes that pending operation. A credential failure stops
the remaining operations, clears that submitted plaintext, refreshes metadata when
possible and reports confirmed configuration/credential outcomes separately.
Unsubmitted credential drafts remain pending. The failed operation is never retried
automatically; the administrator must review status/audit and explicitly accept
the current credential status before making another change. A final configuration
refresh follows full success. No whole-page atomic transaction is claimed across
PostgreSQL, multiple secret records and completion audits. Confirmed changes are
never rolled back to accommodate a later failure. Discard clears local pending
edits only, not already committed outcomes or unresolved audit witnesses.

## Runtime boundary

OpenAI resolves its credential at each `DatabaseControlledOpenAI.generate` attempt,
then performs the existing final enable/model checks and uses a scoped client.
The existing financial, usage-accounting and dispatch-scope wrappers remain outside it.

In encrypted mode, authorized search adapters register credential-free configuration
prototypes even when a provider has no key. Async catalog refresh combines enabled
providers with authenticated store status. `ResolvingDiscoveryAdapter` resolves
again on each actual attempt, rechecks current enablement, copies the prototype and
assigns a credential only to that attempt. Missing/unavailable credentials deny
dispatch even through an earlier retained catalog/adapter. Brave Web and News
share `brave`. Existing source configuration, rights and tariff checks remain in
the original adapters and orchestrator. Search results containing an exact admitted
credential are withheld with known cost retained; checks inspect decoded string
leaves and keys so quotes/backslashes cannot defeat them. OpenAI output/metadata
echoes are withheld before diagnostic fingerprinting, retaining safe numeric usage
through existing AFTER_RESPONSE evidence. Existing financial wrappers still decide
how much exposure remains reserved; withheld output does not release money.
Provider exception text/chains are suppressed with ambiguous classification preserved.

Successful `get` admits an attempt's credential snapshot. Rotation/removal after
that resolution may leave that admitted/in-flight attempt using its old snapshot;
it does not cancel a remote request. Each later attempt resolves again and cannot
use the removed key. Catalog metadata may lag until refresh but never grants key
reuse. Already retained evidence remains governed by its original rights checks;
credential availability does not manufacture or revoke source rights.

## Deployment selection and threat boundary

`PIB_SECRET_BACKEND=environment` is the compatibility default. Existing research
bootstrap behavior remains in that mode. `encrypted_file` requires explicit DEV;
it never falls back to environment, including after ADMIN removal. Unknown backend
names fail startup. The opt-in Compose overlay clears legacy provider environment
values and mounts independent external data/key volumes. Existing installations
and volumes are unchanged until the separately approved deployment step.

Encryption protects an encrypted-data volume or backup obtained without the key.
It does not protect against a compromised application process, Docker administrator,
privileged host, memory inspection or an attacker with both volumes. Python/SDK
memory cannot guarantee zeroization; references may exist during admitted attempts.
There is no hardware key isolation, anti-rollback ledger, secure disk erasure,
master-key rotation or enterprise key recovery in v0.1. Trusted Linux volume/mount
administration is required. Loss of the master key means loss of recoverability;
restoring old snapshots can restore old keys/revisions and needs explicit review.

See [setup, backup and acceptance](../development/provider-credentials-local-dev.md)
and [independent security review](../implementation/provider-credential-management-v0.1-security-review.md).
