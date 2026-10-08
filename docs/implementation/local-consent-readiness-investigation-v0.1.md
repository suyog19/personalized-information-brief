# PR #46: local consent integration evidence

Status on 8 October 2026: the original disappearing-consent failure is resolved in
the normal local application. Real authenticated browser consent, automatic learning,
personalization delivery, correction and deletion have been demonstrated. PR #46
remains draft/open/unmerged. Evidence limits below are not replaced by green tests.

## Existing implementation and earlier demonstrations

The Phase 3–8 architecture supplies PrivacyReview, LearningSanitizer, the technical
secret/card guard, owner controls/generations, minimized evidence, automatic dispatch,
the Learning Agent, privacy gates before ledger/commit/correction, and PostgreSQL
revocation/deletion/restore fences. These are reused. Integrated learner review cannot
replace independent pre-admission minimization or authorize its own proposed prose.
No real-user implementation of the two policy ports was found in source/history.
Suyog confirmed no external module exists and authorized the missing local integration.

Earlier demonstrations supplied dependencies explicitly:

| Demonstration | Supplied configuration | Evidence limit |
| --- | --- | --- |
| Phase 7 run_product_integration_demo.py | synthetic-phase7 principals, exact frozen excerpt, disposable _tests DB and synthetic epoch | Real model/DB/Dapr; synthetic privacy/identity |
| Phase 8 run_phase8_acceptance.py | One .invalid principal, frozen excerpt, synthetic vocabulary policy, disposable DB and epoch | Report marks real-user privacy and independent restore unproven |
| tests.standard_local_server | Two synthetic owners, one disclosure, fixed model/learner and test fence | HTTP boundary regression, not product acceptance |

Normal startup supplied neither policy nor restore configuration. Migration intentionally
left the gate empty. Knowledge returned 503; Consent.tsx swallowed it and rendered nothing.

## Minimal corrections

- Consent displays checking/unavailable/retry states and still expires invalid sessions.
  Failed refresh clears stale projections.
- Compose defaults to local_knowledge_privacy, implementing the existing ports through
  the real shared ModelPort. Approved owner context is minimized; sensitive, third-party,
  task-only and uncertain content is denied. Existing technical guard is reused. Whole
  narrative review permits or denies without repair. The Learning Agent and automatic
  consent-based learning remain unchanged. No manual approval or additional critic.
- Explicit operator initialization permits only empty knowledge state. Independent
  authority outside the PostgreSQL volume is written before the database gate; existing
  controls, evidence, deletion barriers, dispatches, learning runs and gates prevent
  recertification. App cannot write that authority mount or the database gate. The live
  fence checks the file on every verification.
- Local recovery requires authority invalidation BEFORE any restore. Populated restores
  stay quarantined; no certification command is supplied. This is not a full independent
  deletion ledger or production disaster recovery. Out-of-band restores that bypass the
  operator protocol are not automatically detected.
- Preflight separates configuration/restore from authenticated knowledge authorization.
  The existing owner-scoped retention SQL function is granted to the local app; no
  membership, trigger or ownership bypass.
- A persisted, content-free whole-provider ledger enforces the approved 28-call/USD 0.60
  run. Reservation precedes every call; ambiguous failures consume allowance; restart
  preserves it. Screening calls are additional to the existing learner per-run allowance.

## Actual normal local observations

Commands run while preserving existing task data:

```powershell
.\scripts\local-dev.ps1 up
.\scripts\local-dev.ps1 initialize-knowledge
.\scripts\local-dev.ps1 restart-app
.\scripts\local-dev.ps1 up
.\scripts\local-dev.ps1 knowledge-preflight
```

UI runs from `web/` with `node node_modules/vite/bin/vite.js --host 127.0.0.1 --port 5173`.
Backend is ordinary `pii-local-dev` Compose at localhost:8123 with real PostgreSQL,
Dapr 1.18.4, signed DEV IAM and the actual configured OpenAI provider (`gpt-6-sol`).
Chrome used `http://127.0.0.1:5173/knowledge` and normal task screens. The account
was suyog19@gmail.com, authenticated through real Gmail OTP; no fake identity,
fixture server, simulated responses or policy allowlist supplied this journey.

Real knowledge tables and gate were empty before initialization. Explicit first
initialization succeeded; preflight reports healthy/configured/restore verified.
App can read the DB gate but cannot update it. This does not grant IAM or consent.

The DEV IAM endpoint initially rejected the four actions with INVALID_REQUEST.
Separate [Platform PR #756](https://github.com/suyog19/suyogjoshi-platform/pull/756)
added only those action names under unchanged trusted-workload and ACTIVE USER
checks. Suyog human-merged it; [DEV deployment](https://github.com/suyog19/suyogjoshi-platform/actions/runs/37808145295)
succeeded. The actual signed endpoint now permits all four for the authenticated
owner (USER_ELIGIBLE), denies all four for an absent USER (USER_INELIGIBLE), and
rejects unsigned workload requests with 403. Website identity health is 200,
unsigned /me remains 401, and fresh OTP login works after deployment.

### Actual browser and persisted outcomes

| Journey | Observed outcome |
| --- | --- |
| Fresh consent | Existing onboarding appeared after Retry; clicked **Not now**. DB OFF/OFF/revision 1. |
| Refresh/login | Refresh required ordinary OTP sign-in (tokens are memory-only); OFF/OFF persisted, onboarding did not recur. |
| Learning only | Settings enabled learning; DB ON/OFF/revision 2. |
| Automatic learning | Real accepted task/edit disclosed a general explanation preference. Automatic learner COMPLETED/COMMITTED without manual approval. Minimized evidence omitted PostgreSQL/Dapr task instructions. |
| Independent choices | Turning learning off retained narrative: OFF/OFF/revision 3. Use only: OFF/ON/revision 4. Both enabled: ON/ON/revision 5. |
| Personalization | New Python-typing task did not repeat the preference. Persisted telemetry reports AVAILABLE/items 1 and both real formation/fidelity operation references carry the admitted personalization fingerprint. Current request cadence/source requirements were preserved. The visible task did not add an explanation preference; this proves delivered advisory context, not a measured stylistic benefit. |
| Correction | Existing browser correction completed with real models: version 2, MIXED basis, requested concise explanations/example while retaining earlier plain-language preference. UI: “Your correction has been reviewed and saved.” Durable outcome COMMITTED. |
| Deletion | With explicit action-time confirmation, deleted only the test narrative. UI confirms removal from active knowledge, truthfully distinguishes residual source/execution/backup cleanup. Active rows 0, tombstone present, generation 9 and evidence cutoff 2026-10-08 16:56:17.997392 UTC. |
| Backend outage | Stopped actual app container; refresh visibly reported unavailable and hid stale controls. Ordinary restart and refresh recovered persisted choices. |
| Missing policy | Ordinary `restart-app` with `PIB_LOCAL_KNOWLEDGE_POLICY_MODULE=pib_local_missing_policy_verification`; Knowledge visibly unavailable, controls hidden. Actual refresh/OTP sign-in showed Personalization unavailable and Retry; retry preserved visible error. Restored default module with ordinary restart. |
| Missing restore authority | Temporarily moved the external authority file aside without changing DB/epoch or performing a restore. Already-running app failed closed; preflight restore_reconciled false, Knowledge unavailable. Returned the exact same file; preflight healthy and browser recovered with ON/ON, active 0. No invalidated epoch or deletion barrier was bypassed. |

Test task IDs: `trk_527045a7f68e4d248c0a7f85fdd87e06` (learning) and
`trk_39905dbc6f424eac9c633d66cb34d98e` (personalization). Deleted narrative:
`knowledge:1c860b65747054b1a386183bdda64ba2`. Correction run:
`knowledge-correction:c28e0d0fffc30ff25c71956b4da459ea72a539457d5a7536ac7ec58076e12b6f`.
Original existing tasks were preserved. Local browser screenshots are retained in
ignored `local-dev-private/`; they are not published as account artifacts.

### Failures discovered by the real run and corrected

The first two automatic learning attempts FAILED/LEARNING_UNAVAILABLE before a
learner provider call. Shared asyncio locks crossed ASGI/Dapr activity event loops.
The new thread-safe async LocalModelLock serializes without orphan executor waits;
regressions reproduce the old failure with independent concurrent thread loops.
One apparent corrected rerun still loaded old code: combined `up --build` left the
app on its prior shared image. Ordinary startup now builds first and starts second;
actual app/image IDs and loaded lock type were checked before the successful rerun.
These failed attempts remain in durable records; they are not rewritten as passes.

The first real correction failed privacy admission before the learner. A separate
real-provider diagnostic also denied the existing correction envelope. Policy v0.2
clarifies that correction directives and opaque narrative handles are metadata;
the entire requested content still receives the same privacy/technical screening.
No handle allowlist, stripping, permissive bypass or new consent workflow was added.
The actual browser retry succeeded. A bounded real-model negative subsequently
denied constructed private-health correction content (no persistence). A separate
real-model adapter check denied the actual Python task-only expression. These two
are semantic adapter checks, not additional browser journeys.

## Regression evidence versus acceptance

Unpaid local checks: Ruff and mypy (141 source files) passed; offline Python suite
669 passed / 119 infrastructure skips; web unit suite 39 passed and build passed;
isolated browser suite 11 passed / 1 synthetic HTTP test skipped. New actual-PostgreSQL
initialization regression passed in a separately created disposable database, verifying
existing-state refusal, no recertification and independent invalidation.
Mocks/fixtures prove regressions only. Current-head CI evidence belongs on the PR.

Full [CI run 37811101419](https://github.com/suyog19/personalized-information-brief/actions/runs/37811101419)
passed all seven jobs on 7884316: full Python on 3.11/3.14, real PostgreSQL/Dapr
durable failure tests, web checks and browser regressions. CI's synthetic HTTP
owner/policy/model journey is explicitly labelled; it is not real-user acceptance.
Final policy-v0.2 code head c128232 also passed all seven jobs in
[full CI 37812489727](https://github.com/suyog19/personalized-information-brief/actions/runs/37812489727):
557 unit tests; full Python 669 passed/119 infrastructure skips on each version;
213 actual PostgreSQL/Dapr boundary/failure tests on each version; synthetic HTTP
browser 1 passed on each version separately; isolated browser 11 passed/1 skipped;
web 39 passed, builds/Ruff/format/mypy passed. The subsequent documentation update
does not change code. No broad Development/Validation corpus run or paid grader
was performed; the bounded live journey and two policy probes are the semantic
evidence, not a substitute for broad privacy qualification.

## Spend and remaining evidence limits

User approval expanded 12 to 24 to 28 calls; total USD 0.60 cap never increased.
Persisted ledger: **28 completed provider calls / USD 0.191324**, no paid graders.
Formation 4, Fidelity 4, presentation rendering 4, presentation fidelity 4,
privacy v0.1 6, privacy v0.2 4, learning 1, correction 1. Failed pre-provider
learning did not consume learner calls. Ledger remains mounted and exhausted;
new paid manual-testing actions need new explicit allowance, not a ledger reset.

Only one real account was available. First-time **Not now** and subsequent settings
enablement were exercised; the first-time **Enable personalization** button was
not exercised with another fresh account. Task-only minimization was checked with
the real adapter/provider; the Python browser task ran with learning OFF, so it is
not evidence of task-only automatic dispatch while learning ON. No broad privacy
red-team corpus or personalization semantic-quality score is claimed. Populated
restore reconciliation remains unsupported/fail-closed as documented above.
PR #46 remains draft/open/unmerged, with these limits explicit.
