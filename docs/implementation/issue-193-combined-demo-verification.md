# Issue #193 combined Academic Demo verification

15 November 2026. [Issue #193](https://github.com/suyog19/personalized-information-brief/issues/193),
parent #187, continues the existing `feat/epic-187-snapshot-pilot` branch and
[draft PR #192](https://github.com/suyog19/personalized-information-brief/pull/192).
The original Snapshot Library implementation and its historical evidence remain.

Implementation commits: `3458130` (fixture, CLI, transactional import/verify/reset,
migration 0062), `a463d72` (combined acceptance), `64f5c3e` (active-owner reset
refusal), `da12efd` (persisted context, recovery and financial-hold checks),
`4afa005` (exact privacy-barrier assertions and repeatable test recovery),
`49eedce` (byte preservation across Git checkout platforms).
The running TEST image contains production source through `64f5c3e`; later test
changes use the existing read-only TEST bind mount. Documentation-only commits
do not change application behavior. Final test and image attribution follows below.

## Implementation and authority

The frozen package fixture contains the issue's verbatim 45 declarations and ten
reserved aliases; its SHA256 is
`12b80cd688bfa1e12bc2afc6285179a8f8b74a2a56c5b88ae3a1dcc70165ce87`.
All profiles derive installation-scoped principals through LocalIdentity. Other
valid emails remain accepted and are not cohort members. Optional user-2 matched
OFF/ON and maintenance-interest owners use separate aliases and receipts.

The CLI exposes offline list/validate and current-installation seed/verify/reset.
Every import validates exact bytes inside the local application process. It uses
normal authorization/restore fences and the existing PostgreSQL generation,
commit_batch and consent operations in one owner transaction. Exact reviewed
bytes are the narrow privacy admission explicitly authorized by #193. There is
no permissive privacy adapter, invented reviewer outcome, conversation/learning
event, evidence ref, general prose endpoint, hardcoded principal or model call.

Dedicated content-free receipts bind fixture/profile, owner/tenant, incarnation,
generation, controls revision, state digest and SYNTHETIC_FIXTURE_IMPORT provenance.
Repeated seed validates actual persisted state and returns UNCHANGED. Drift is a
conflict. A failed owner transaction rolls back; a failed cohort reports PARTIAL.
Verify separately exercises permission to consume knowledge, and combined tests
inspect actual Research task context bindings and cross-owner denials.

Reset uses existing batch retirement/tombstones and new incarnation IDs. It
preserves retired knowledge history and all research/feedback/financial/source/
credential records; it never invokes clear_all or reset-data. Existing consent
withdrawal still advances diagnostic erasure barriers/purges protected diagnostic
payloads, and generation guards can deny old personalized context. It refuses active
owner Runtime work, unrecognized narratives and evidence-bearing mutations.
Knowledge/consent drift or deletion of identifiable fixture entries can be restored.
Unknown financial holds are preserved, never released. This is not physical
erasure or a clean-history guarantee. [Operator usage and limitations](../development/demo-users.md).

## Exact verification evidence

All execution is unpaid and uses deterministic transports. External provider spend
is USD0. Internal fixture accounting is not a real provider charge or semantic
acceptance. Windows host: Python 3.11.9, Docker Desktop Linux engine 28.3.2;
Linux tests use Python 3.11, PostgreSQL 17 and existing pinned Dapr images.

| Check | Result |
| --- | --- |
| Ruff lint/format; mypy `--platform linux` | PASS, 327 source files type checked. |
| Final focused fixture/demo/knowledge/snapshot unit checks | 64 passed in 3.51s. Includes active-reset refusal, immutable bytes, mode/installation rejection, isolation and existing safeguards. |
| Complete native Linux clean-clone `tests/unit tests/evaluation tests/cloud` | 4,380 passed, 3 Windows-only skips, 15 warnings, 31 subtests in 251.98s, at `64f5c3e`. The added active-reset unit case was subsequently included in the focused pass. |
| Windows sweep of the same directories | 4,187 passed, 182 platform skips, 14 environment failures, 15 warnings, 27 subtests in 340.08s. All 14 failures were in subprocess/local-Git fixture modules; those exact modules reran with normal process permission: 33 passed, 1 POSIX-only skip in 28.00s. The three Windows-only verifier cases ran in the broad Windows sweep. |
| PostgreSQL knowledge/batches, snapshot, research/integrated/global storage and public-source permissions | 50 passed in 100.21s. Initial 17 source-policy cases were explicitly gated by a separate DSN. |
| Gated POSIX source-policy/witness and real PostgreSQL backup/restore | 17 passed in 124.98s with the required separate TEST DSN and PostgreSQL 17 client tools. No Docker socket was mounted. |
| Web Vitest; TypeScript/Vite combined and admin builds | 200 tests passed; both builds passed. |
| Consumer Vitest; TypeScript/Vite build | 30 tests passed; build passed. |
| Fresh combined API/Dapr six-run journey plus restart/readback | Passed in the second fresh installation; its combined invocation was 2 passed / 1 test-assertion failure in 562.54s, with the remaining assertion corrected and rerun below. Six briefs for seeded users 4 and 6; identical intent and pinned release, Snapshot/Live/Snapshot, duplicate commands and owner/source isolation. |
| Final persisted API/store verification, reset and recovery rerun | 2 passed in 22.74s. Actual ten-owner knowledge/controls, context bindings, cross-owner task denial, no-op generations, partial failure, stale generation, restore denial, consent/deletion drift, unknown narrative refusal, tombstones, optional experiment copies and unrelated-owner knowledge preservation. |
| Final actual Chrome combined journeys | 3 passed in 1.7m: email/Admin, seeded controls/owner isolation/neutral and arbitrary login, Snapshot publication/Live switching/Research again. Screenshots retained and seeded profile visually checked. |
| Simulated unresolved-hold preservation | PASS: one deliberately injected in-process transport failure retained USD0.003754 in the existing local ledger. Subsequent seed/reset/verify left it byte-identical; dispatch remained blocked. No external provider call, release, settlement or retry occurred. |
| Fresh checkout with `core.autocrlf=true` | PASS: all ten profiles and the exact frozen digest validated. `.gitattributes` preserves fixture and migration bytes. |

Commands (Python 3.11):

```text
python -m ruff check .
python -m ruff format --check .
python -m mypy --platform linux
python -m pytest tests/unit tests/evaluation tests/cloud -q --tb=short -p no:cacheprovider
python -m pytest tests/unit/test_developer_launcher_concurrency.py tests/unit/test_pib_local.py -q
python -m tests.snapshot_demo_runner --users --api-port 18179 --web-port 15179 --keep-serving
npx playwright test --config playwright.demo.config.ts
```

The combined runner delegates to normal `dev.py up --demo`, changes only TEST
transports and invokes the ordinary seed CLI. Fresh library permissions come from
the existing initializer; the journey never loads grants/policies manually.
Native-clone tests set PYTHONPATH to that clone's `src`, without using installed
application code or network access. Raw synthetic logs/receipts are retained under
`local-dev-private/issue193-*`; protected installation data stays outside Git.

## Retained failed attempts and verification limits

The first fresh project `pib-snapshot-test-afc163c11470` seeded, verified and
idempotently reseeded all ten users at generation 2. Its research test exceeded
the old 90-second polling limit while a scripted Live run was still progressing.
The subsequent preservation check ran during active work and failed its aggregate
record comparison. Those results are not represented as acceptance. Tests now
allow 240 seconds for the complete Research path, assert idle execution before
preservation comparison, and separate normal deletion's intentional trace-erasure
effects from reset's preservation measurement. The application also refuses reset
for an owner with active Runtime work under the existing owner retention lock.

Initial Chrome: seeded controls/isolation and ordinary email/Admin journeys passed;
source switching's five-second UI assertion saw Loading research. The same
asynchronous read now has the existing journey's 90-second wait. No model response,
research limit, publication expectation or product behavior was changed for timing.

The second fresh project's complete six-run Research/API/restart journey and
ten-owner API readback passed. Its preservation assertion then correctly exposed
an overbroad test expectation: migration 0055 intentionally advances
`llm_trace_erasure` on consent withdrawal. The final test separately asserts the
exact two expected increments for the test owner's two consent withdrawals and
unchanged epochs for every other owner. Research, feedback, Runtime records,
financial holds, credentials, source policy and witness remain in the byte-for-byte
comparison. Test-created extra knowledge was preserved on refusal, then removed
through ordinary owner deletion before the explicit retry; no store or ledger was
wiped. Repeatable tests use new IDs and retain tombstones from earlier attempts.

Initial sandbox attempts could not create default pytest temp directories or
Vite/esbuild subprocesses. Workspace temp paths and normal process permission
resolved those environment errors. An initial Linux collection used the image's
installed package, which intentionally excludes evaluation code; it had 33 import
errors. The corrected clean-clone run above used its own `src` and passed. These
failed attempts remain in private logs rather than being silently discarded.

No native macOS/Apple Silicon hardware, genuine-provider semantic comparison,
third-party corpus expansion or HTML/PDF snapshot replay was tested here. No
semantic benefit, independent entailment quality, feedback adaptation or tailored
Composer prose is inferred from scripted outputs. Holdout remains sealed;
Epics #188–#191 were not implemented. Ordinary production IAM, correction/learning,
Runtime, source rights, privacy and independent publication authority are unchanged.

## Final combined acceptance and recommendation

Final fresh installation: `pib-snapshot-test-ec98bcea41b6`, installation directory
`local-dev-private/snapshot-pilot/ec98bcea41b64e42b20b88a7340aabc0`.
Runtime image:
`sha256:f11698724410b7ebbd1b7dd0fc9622be26f3d899cb30792435c595fbb31ac977`.
Snapshot release:
`2adde6d08ad2a539b0d56570e4c60ac8a127e5fc740c19b692ac141a56b6bb88`.

Final content-free database readback: 11 application runs, 8 Research runs,
8 final briefs, 6 owner-bound personalized Research bindings and zero unsettled
Research reservations. Scripted Research accounting is USD0.00636; the inclusive
shared local model ledger records USD0.0114 of completed fixture calls. These
overlap and must not be added as independent provider spend. External spend is
USD0. The separate intentionally ambiguous synthetic local operation retains
USD0.003754. This TEST installation consequently refuses further dispatch; it was
stopped without releasing that hold. All ten fixture baselines verified after the
last reset, with learning OFF and the intended consumption settings. Other TEST
projects/database containers are stopped with their evidence preserved. Running
`pib-dev` was not modified.

The twelve requested combined checks are covered: normal fresh startup; automatic
library; one-command ten-user seed/readback; consent; seeded/non-seeded login;
same intent/release for contrasting users; ownership/provenance; no-restart source
switching; Research again; reseed/reset/interruption; no seed dispatch; and focused
source/privacy/Runtime/financial guard regression. Restart was used explicitly to
test retained readback, not required between users or source modes.

**GO for owner review of the bounded combined engineering implementation. HOLD
merge pending owner review and the required latest-head Foundation gate.** PR #192
remains draft. No ready transition, gate bypass, hosted manual dispatch, merge,
deployment or paid provider verification was performed. The full integration/
Runtime workflow suite was not rerun locally; focused PostgreSQL and the actual
Dapr/API/browser demo paths are the evidence here. Hosted Foundation must run on
the eventual current ready head. Recommended cross-boundary review: Relevance &
Personalization, Product & Platform, and Evidence & Independent Evaluation; the
five existing review lanes remain unchanged.
