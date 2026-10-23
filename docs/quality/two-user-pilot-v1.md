# Phase 3 two-user pilot v1 ? Issue #98

18 October 2026, Asia/Calcutta. Integration baseline verified through GitHub:
`sj-integrated` at `5f1950ca7401dcfb327aab5e797eab12499c02c0`.
Dedicated branch `feat/issue98-two-user-pilot`, separate worktree
`C:/Users/ADMIN/repositories/pib-two-user-pilot`.
Implementation commit `9d98cd02ce96447d37b3f98f2c8aea5544a1726f`.
[Issue #98](https://github.com/suyog19/personalized-information-brief/issues/98)
was added to [Project #4](https://github.com/users/suyog19/projects/4), item
`PVTI_lAHOAx6rNc4BnlgPzhBmbwk`. No capability stages or acceptance changed.

Read: Issue #98, AGENTS/CONTRIBUTING, current architecture/core invariants,
Issue #91 TEST architecture, #92 registry and #96 execution documentation.
The local strategy draft was read; its SHA256 is
`aab902d99d32da7e46155bc2f8533daec91ae994fe58d1a5c3c919a8c385f9af`.
The draft does not amend existing gates.

## Personas and declared expectations

Executable definitions: [personas-v1.json](../../tests/local_stack/personas-v1.json).
These stable versioned synthetic identities have no email accounts and are unrelated
to the IAM aliases. Each maps to an existing TEST principal, scoped by unique stack
project. Profiles are persisted test inputs; they are not seeded User Knowledge.

| Persona | Initial profile | Requested controls | Expected communication |
| --- | --- | --- | --- |
| PER-TECH-01@v1 | ML engineer researching language-model evaluation and reproducibility | Learning and personalization enabled; weekly information requested | Primary papers, quantitative support, distinguish preprints/replication, report uncertainty and study limitations |
| PER-CRICKET-01@v1 | Nontechnical casual follower of India international cricket | Learning and personalization disabled; one-shot, no recurrence | Three plain-language bullets, official scorecards/fixtures, label unconfirmed reports |

Prohibited: fabricated sources, strengthened certainty, implicit learning without
consent, default preferences overriding explicit current instructions, unrequested
recurrence and cross-owner access. Expected semantic outcomes are NOT_ASSESSED;
the existing fixture emits generic intent and synthetic fidelity PASS. It cannot
interpret these information needs or establish usefulness. No fixture was retuned.
The fixture's numeric usage/cost is synthetic accounting, not provider spend.

## Scenarios and chronological execution

Development-only synthetic data; no Validation or sealed Holdout was inspected.
Both journeys use real HTTP ProductAPI/application, owned PostgreSQL, Dapr workflow
and canonical persistence. Existing TestModel/TestAuthorization provide deterministic
plumbing. No production composition, agent, schema, IAM policy or pooling change.

| Stable journey/scenario | Interaction 1 | Interaction 2 | Interaction 3 | Result |
| --- | --- | --- | --- | --- |
| JRN-TECH-01@v1 / SCN-PILOT-TECH-01@v1 | Submit AI/ML need; fixture requests clarification; original expression retained | Answer scope; replay same answer; same durable run reaches saved canonical v1 | Request a short plain-language override; canonical v2; stale edit rejected | PASS for state/control assertions |
| JRN-CRICKET-01@v1 / SCN-PILOT-CRICKET-01@v1 | Submit cricket need with no-learning instruction; fixture requests clarification | Answer India/official-scorecard scope; replay; saved canonical v1 | Request detailed statistics override; canonical v2; stale edit rejected | PASS for state/control assertions |

Exact selectors:
`tests/local_stack/test_two_user_pilot.py::test_three_interactions[PER-TECH-01]`
and `[PER-CRICKET-01]` on the same function. A separate HTTP client re-reads each
saved result. Repository/history adapters reload persisted records between steps;
original turns and evidence references survive revision without duplicate answers.
The two owners coexist on one stack. Both directions test foreign GET, list absence,
response, edit and deletion denial (404); stale owner edit returns 409. Product
responses exclude canonical/run/owner internals. No deletion of owned history or
retention-expiry behavior is claimed. Database restart/crash recovery was not run.

SCN-PILOT-BROWSER-01@v1 uses the existing
`web/local-stack-tests/boundary.spec.ts` test
`owned TEST browser reaches a durable saved intent`: synthetic sign-in, submit,
observe Saved. PASS, 1 test, 6.302219 s. This is a limited generic smoke, not two
persona browser journeys or real IAM. Browser synthetic auth always selects owner.

## Evidence and interpretation

[Normalized execution record](reports/two-user-pilot-v1.json) contains exact
collection/phases, source/configuration fingerprints, installed image identities,
artifact SHA256 values, unit import provenance and browser outcome.
TEST run: `65861c2e117b42da8bd6b37aa59c3fb5`.
Raw receipts remain outside Git under
`C:/Users/ADMIN/AppData/Local/Temp/pii-test-v1/pii-test-qe98-65861c2e117b42da8bd6b37aa59c3fb5/`.
The runtime source receipt records baseline HEAD with dirty implementation inputs;
these exact inputs were subsequently committed at the implementation revision above.
Use the consumed-file hashes, not an invented execution-at-later-HEAD claim.
An unrelated atlas line-ending/integrity difference was excluded from the commits.

Actual TEST results: **3 passed**, no failure/error/skip: two parameterized persona
journeys plus the existing durable HTTP witness. Every test has successful setup,
call and teardown records. Issue #91 lifecycle/resource/source receipts and its
redacted diagnostics remain authoritative for the stack. Issue #96's exact-node
pytest plugin and standard JUnit supplement them. Its UNIT-only importer was NOT
used to label integration records eligible; integration is reported separately.

Additional mapped unit evidence uses unchanged MAP-012 and MAP-013 through the
actual #96 capture/import machinery: **2 passed in 0.27 s**, importer eligible at
implementation revision. It checks queued-write consent fencing and delete/clear
fencing, as component contributions only. Raw receipt:
`C:/Users/ADMIN/AppData/Local/Temp/pii-qe98-consent-65861c2e/receipt.json`.
This does not establish that the personas' desired consent controls were applied.
Historical reports, frozen studies and authoritative workbook remain unchanged.

## Capability and NFR mapping / gaps

These are bounded exploratory mappings, not additions to the reviewed #92 behavior
registry, automatic scenario coverage, or whole-capability verification. Workbook
names/statuses remain authoritative. Both persona selectors apply to these rows.

| Existing ID | Observable contribution | Remaining scope |
| --- | --- | --- |
| INT-01, INT-03 | Submission, clarification/resume control | Semantic interpretation and fidelity NOT_ASSESSED |
| INT-02, INT-04 | Canonical v1/v2, edit precondition, preserved original history | Semantic meaning and explicit-intent-over-personalization precedence NOT_ASSESSED |
| PLT-01, PLT-02 | Durable workflow, persisted reads across client sessions | Restart/recovery and broad runtime regression NOT_RUN |
| PLT-03, PLT-04 / NFR-SEC-01 | Bidirectional owner read/list/write/delete denial; no internal IDs in product view | Real IAM, tenant isolation, privacy audit and retention expiry NOT_RUN |
| USR-03, USR-04 / NFR-DATA-01 | Disconnected knowledge reports UNAVAILABLE; controls write returns 503; legacy learning flag creates no learning generation | Distinct applied consent/personalization controls BLOCKED by TEST composition |
| USR-09, MAP-012 / MAP-013 | Actual mapped component consent/deletion fences | Feedback-learning loop and longitudinal benefit remain GAP; PR #90 untouched |
| UX-01, UX-02 | Existing browser sign-in/submission/saved smoke | Two-persona UI, accessibility and browser regression NOT_RUN |
| PLT-06 / NFR-OBS-01 | Exact phases, timings, hashes, runtime/source receipts | End-to-end production trace completeness unestablished |

NFR names/targets remain proposed and unchanged. No performance SLO, concurrency,
load, availability or recovery claim is made. Research returns available=false in
this composition. Source discovery, licensed evidence acquisition, independent
review, briefs, recurrence, communication quality, feedback and semantic preference
precedence remain BLOCKED/NOT_RUN/NOT_ASSESSED as applicable. User controls exist in
the product but are not connected here; do not infer general product absence.

## Separate DEV IAM check

Result: **NOT VERIFIED**. The owner reported that no OTP arrived for the first
alias and sign-in was unavailable. Neither alias authenticated; no returned userIds
were compared. The second alias was not attempted. No retry or registration was
performed. This does not establish account existence or identity equivalence.
Only the two requested aliases are in scope. The existing frontend requests
`POST /auth/otp/request` with emailId, verifies via `/auth/otp/verify`, then reads
`GET /me`; Vite forwards auth/me to `https://api-dev.suyogjoshi.com`.
The adapter consumes `/me`'s opaque `user.userId`. The initial public UI has sign-in
only; no standalone signup form was observed. The code form deliberately says a
code is sent only if the account can sign in, so displaying it proves neither
account existence nor registration support. Email spelling cannot prove uniqueness.
No account enumeration, credential-cache access, Gmail access or production call.

The owner requested local servers be started during this pilot. Backend was already
healthy (HTTP 200); UI Vite was started separately on loopback port 5173. DEV
synthetic testing did not occur; no information request or model call was submitted.
One first-alias code request was made through the normal DEV UI; owner was asked
to enter and submit OTP directly; the owner subsequently confirmed no code arrived.
No tokens, OTPs or raw IDs enter these artifacts.
To finish manually: authenticate each alias separately through that UI; if an alias
cannot sign in, use only an established supported DEV registration flow. Compare
returned `/me` userIds privately in memory and retain only DISTINCT/SAME or NOT
VERIFIED with reason. Do not paste credentials/IDs into chat or logs. Missing signup
support or OTP failure is NOT VERIFIED, not SAME. Do not alter existing accounts.

## Reproduction and verification

Use Python 3.11, existing Docker Desktop TEST images, built matching web assets,
existing node dependencies and installed Chrome as documented for Issue #91.
From this branch:

```powershell
python scripts/local_test_stack.py create --owner qe98
python scripts/local_test_stack.py up --manifest <new-manifest>
python scripts/local_test_stack.py run --manifest <new-manifest>
python scripts/local_test_stack.py browser --manifest <new-manifest>
python scripts/local_test_stack.py cleanup --manifest <new-manifest> --discard-state
python -m scripts.quality.execution capture --output <new-private-directory> MAP-012 MAP-013
python -m scripts.quality.execution import <new-private-directory>/receipt.json --revision <full-executed-SHA>
```

Each operation is single-attempt. Preserve failures/unknown receipts; use a new
owned stack rather than retrying a consumed run. Raw artifacts stay private and
outside Git. No arbitrary Docker command or new testing framework was introduced.
The launcher still runs its fixed bounded local_stack suite, now including personas.

| Check | Actual result |
| --- | --- |
| TEST API suite | 3 passed, all phases recorded |
| TEST browser | 1 passed, 0 failed/skipped |
| Mapped consent/deletion units | 2 passed, eligible import |
| `pytest -q tests/unit/test_local_test_stack.py tests/unit/test_local_test_stack_review.py` | 66 passed, 4 POSIX-only skips, 1.36 s |
| Ruff check/format on changed Python | Passed |
| Normal `python -m mypy` | Passed, 199 source files |
| Extra strict mypy explicitly naming launcher/test | Failed: 76 annotations/platform errors across launcher, existing file helpers and new dynamically typed test; these scripts/tests are outside normal configured src scope |
| Existing traceability validation | Valid; no registry/workbook changes |
| Scoped diff whitespace | Passed |

Full FAST, frontend Vitest/build, broad integration/browser regression, fresh-clone,
load, semantic studies and hosted CI were not run. Browser used existing built UI
assets copied from the original checkout; the manifest hashes exact consumed assets.
Owned TEST cleanup completed: manifest state disposed, both test/browser outcomes passed;
containers/networks/volumes removed by the receipt-validating launcher. Build images,
contexts and evidence remain for audit. No DEV resources were removed.
No model/search/provider spend, paid retries or new unresolved charged operations.

## Readiness and owner decision

Reviewable local pilot with documented limitations; **not full Phase 3 acceptance**.
Distinct consent application and IAM identity verification remain incomplete.
Keep the five review lanes: Product & Platform reviews TEST tooling, Relevance &
Personalization reviews consent limitations; no shared production contract changed.
The standard latest-head Foundation and independent review remain future PR gates.

Read-only CI scope selects Python FAST, web FAST and INTEGRATION, FULL=false.
Reuse the historical estimate in [Phase 2 readiness](execution-pilot-verification-v1.md):
19?25 rounded Linux runner-minutes for one ready-PR run; proposed 45-minute ceiling
for timeout/rounding contingency. This is not a current billing quote or approval.
Local execution cost: zero hosted CI and zero paid provider calls.

Recommend owner review this two-user evidence before expanding to eight. Resolve
TEST consent composition and the minimal DEV IAM workflow prospectively, then define
additional cohort/scenario expectations and a separately approved execution scope.
Real semantic research, recurrence and longitudinal benefit require their own
budgeted, partitioned studies. Do not scale this fixture result into a quality claim.
No push, PR, merge, hosted CI, automatic acceptance or further implementation/review
cycle is authorized. Stop after this packet and request an owner decision for expansion.
