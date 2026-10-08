# PR #46: local consent integration evidence

Status on 8 October 2026: **incomplete real-user acceptance**. PR #46 remains
open/unmerged. Local privacy and restore dependencies are implemented, but actual
DEV Platform IAM rejects four required actions. No successful real-user consent,
learning, personalization, correction or deletion journey is claimed.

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
- A persisted, content-free whole-provider ledger enforces the approved 12-call/USD 0.60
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

UI runs from web/ with node node_modules/vite/bin/vite.js --host 127.0.0.1 --port 5173.
Backend is ordinary pii-local-dev Compose at localhost:8123 with real PostgreSQL,
Dapr and signed DEV IAM. Existing authenticated Chrome was inspected at
http://127.0.0.1:5173/knowledge, without fake identity or fixture server.
Before correction no consent appeared. Afterwards Personalization unavailable and
Retry personalization are visible; retry enters checking then returns to unavailable.
No consent was changed by this inspection.

Real knowledge tables and gate were empty before initialization. Explicit first
initialization succeeded; preflight reports healthy/configured/restore verified.
App can read the DB gate but cannot update it. This does not grant IAM or consent.

The actual signed DEV /internal/authorization/pii-v0.1 endpoint accepts existing
pii.runtime.status for the actual authenticated owner but rejects pii.knowledge.manage,
pii.knowledge.learn, pii.knowledge.retrieve and pii.evidence.expire with allowed:false,
reason:INVALID_REQUEST. Separate [Platform issue #755](https://github.com/suyog19/suyogjoshi-platform/issues/755)
prepares strictly additive actions under unchanged trusted-workload and ACTIVE USER
checks. Suyog authorized preparation, not merge/deployment. Live acceptance resumes
after separately authorized deployment and signed endpoint verification.

## Regression evidence versus acceptance

Unpaid local checks: Ruff and mypy (140 source files) passed; offline Python suite
665 passed / 119 infrastructure skips; web unit suite 39 passed and build passed;
isolated browser suite 11 passed / 1 synthetic HTTP test skipped. New actual-PostgreSQL
initialization regression passed in a separately created disposable database, verifying
existing-state refusal, no recertification and independent invalidation.
Mocks/fixtures prove regressions only. Current-head CI evidence belongs on the PR.

No real-model semantic acceptance/evaluation is claimed. Approved ledger remains
0 provider calls / USD 0 spent. Real onboarding accept/decline, login/refresh,
independent controls, automatic learning, personalization, correction and deletion
remain pending deployed IAM and the actual-browser run. PR remains open/unmerged.
