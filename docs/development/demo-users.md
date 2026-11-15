# Reviewed synthetic Academic Demo users

[Issue #193](https://github.com/suyog19/personalized-information-brief/issues/193)
authorizes this development-only baseline on draft PR #192. After ordinary
Academic Demo startup, run from that installation's source checkout:

```text
python scripts/demo_users.py seed
python scripts/demo_users.py verify
python scripts/demo_users.py reset --seed
```

Use `py -3.11` on Windows or `python3.11` on macOS. Seed uses only the host standard
library and the running installation's application image. It needs no host PIB
packages, user login, provider key, policy changes or restart. The launcher checks
its existing state, resource ownership and installation lock. The container checks
the pinned Academic Demo mode, installation, retained authority, database identity,
restore epoch and ordinary knowledge authorization. It never targets `pib-dev`.

`list` and `validate` are offline commands using the Python 3.11 development
environment (PIB's existing Pydantic dependency). They create no providers or stores.
They expose revision, digest, metadata, statements, settings and experiment definitions.

Users `user1@demo.test` through `user9@demo.test` receive five exact reviewed
first-person statements each, personalization ON and learning OFF. User 10 has
no statements and both controls OFF. These aliases are fixtures, not an email
login allowlist. Any valid email can still sign in; unrelated owners are untouched.
The five authoring kinds are metadata, not a new knowledge taxonomy. Knowledge
uses EXPLICIT basis, area applicability and no invented learning-evidence refs.

The frozen package asset is [users-v1.json](../../src/pib/demo_fixtures/users-v1.json),
SHA256 `12b80cd688bfa1e12bc2afc6285179a8f8b74a2a56c5b88ae3a1dcc70165ce87`.
Schema and exact bytes are validated inside every import/verification. There is
no caller approval flag or arbitrary prose import. Changes require a separately
reviewed version and digest; do not edit v1 to fit an experiment or model answer.

Each owner commits atomically: normal generation/CAS and batch persistence,
normal consent mutation, plus one content-free synthetic import receipt in
`reviewed_demo_fixture_imports` (append-only migration 0062). Receipts bind tenant,
derived owner, version/hash, profile, incarnation, generation, controls revision,
state fingerprint, operation, timestamp and truthful SYNTHETIC_FIXTURE_IMPORT
provenance. This is the exact-byte privacy admission explicitly approved in #193,
not a learning/reviewer acceptance. Ordinary correction, learning/privacy review,
Research and publication paths are unchanged. There is no new endpoint or UI.

Verification reads persisted controls and complete narratives, checking original
content, basis, applicability, version, provenance and receipt/generation integrity.
It also probes the existing AuthorizedKnowledgeCapability under a narrowly scoped
read-only verification task, separately checking authorized consumption. Actual
Research task ownership and consumption are exercised by the combined API tests.

An identical completed seed is a no-op. Unexpected controls, generations, content,
ownership or receipts cause conflict. The tool stops at the first failure and
reports PARTIAL with per-user results; it never reports cohort PASS for nine users.
After an interrupted per-owner transaction, rerunning seed resumes from committed
owners without duplicates. Drift requires an explicit safe reset.

Reset retires currently identifiable fixture narratives through existing batches,
preserves retirement history/tombstones, revokes stale learning admission and
creates new incarnation IDs. It does not call knowledge clear, explicit trace
erasure or reset-data. Existing consent-withdrawal triggers still advance diagnostic
erasure barriers and purge protected diagnostic payloads when a flag is withdrawn;
those privacy guards are preserved. Research/feedback records, financial records,
holds, policies and credentials remain intact. Old personalized context can become
unavailable under the normal generation/revocation guards; history is not made current.
Changed/deleted fixture narratives and controls can be restored; non-fixture IDs
or evidence-bearing narratives cause refusal. Preserve that state and resolve it
through ordinary owner management, or use a fresh isolated installation when a
clean research/feedback history is required. Reset is not a privacy erasure claim.

Optional experiments have separate initially empty owners:

```text
python scripts/demo_users.py seed --cohort user2-off
python scripts/demo_users.py seed --cohort user2-on
python scripts/demo_users.py seed --cohort user2-maintenance
python scripts/demo_users.py verify --cohort user2-off
```

The OFF/ON copies have identical knowledge and differ in consumption consent;
the maintenance variant changes only the experimental interest field recorded in
the frozen definitions. These commands never change primary user 2. Reset is
limited to the ten primary users. Match intent, source release, initial history,
model/prompt/schema and flags in separate instances for semantic comparisons.
The neutral user is not a matched control for every profile. Feedback treatment
preferences and expected answers remain absent from baseline memory. Current
Composer does not directly consume personal memory; fixture success makes no
claim about personalized final prose.

For unpaid combined engineering acceptance:

```text
python -m tests.snapshot_demo_runner --users --api-port 18179 --web-port 15179 --keep-serving
```

This creates separate TEST resources through normal startup and swaps only
model/source transports. Use its printed UUID to stop only those services after
browser checks, preserving all volumes, receipts and accounting. Real model quality,
source truth and personalization benefit require separate approved evaluation;
Epics #188–#191 remain separate.
