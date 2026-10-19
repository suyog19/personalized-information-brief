# Cluster 6 — Development-stage engineering closure (owner acceptance)

**Date:** 19 October 2026  
**Decision:** **ACCEPTED / CLOSED for development-stage engineering integration only.**  
**Owner authorization:** Explicit approval in the Cluster 6 PR #108 acceptance discussion.  
**Integration:** [PR #108](https://github.com/suyog19/personalized-information-brief/pull/108), merged into `sj-integrated` at `698eb014669afbbbabad7f37be21a4d672d8dd34`.  
**Feature HEAD:** `cd97bc53efeab24965b81099095692dbff6e248d`.

## Accepted engineering scope

The reviewed Cluster 6 implementation integrates Brief Inbox conversations, owner-scoped durable threads/turns and lifecycle, contextual Conversational Intelligence, evidence-dependent generated answers with independent final-text review and release vetoes, separately admitted focused child investigations, governed Runtime/PostgreSQL execution and recovery, and appropriate delegation to supported Cluster 5 feedback/learning paths. Task Privacy v0.2, source-rights and release controls, aggregate financial accounting, immutable parent need/brief protections, and Cluster 4 quarantine remain in force.

Five append-only migrations (0036–0040) are included. No production deployment or broad enablement is approved by this record.

## Actual acceptance evidence

Latest-head [Foundation](https://github.com/suyog19/personalized-information-brief/actions/runs/39266632418) and [Onboarding](https://github.com/suyog19/personalized-information-brief/actions/runs/39266632443) succeeded before merge. Foundation recorded 2,053 Python tests passed, 134 web tests passed, 509 PostgreSQL/Dapr integration tests passed, and browser regression 23 passed / 2 prerequisite-gated skips. The eight-user cohort passed 8 journeys, 64 sessions, one restart and two browser cases without skips. Prior actual Chrome/HTTP/PostgreSQL/Dapr synthetic journeys covered conversational and focused child flows. Independent engineering/security/privacy/financial review evidence reported no unresolved Critical/Major findings in the reviewed engineering scope. These tests and reviews are not substitutes for real-model semantic quality or real-IAM successful full journeys.

The authoritative evidence remains the [28-scenario matrix](cluster6-gate-a-scenarios-v0.1.md), [integrated engineering report](cluster6-engineering-report-v0.2.md), [stopped real-model financial record](cluster6-terminal-accounting-and-acceptance-v0.1.md), and [Task Privacy v0.2 report](issue107-task-privacy-v0.2.md). Preserve historical failures and their original scope and dates; this closure must not rewrite them as PASS.

## Explicit exclusions and continuing limitations

- Successful real-model generated conversation answers, actual final-answer independent semantic evaluation, and completed real-model focused child investigations **are not demonstrated**.
- In controlled real-model testing, question privacy returned PERMIT but the admitted public-research context returned `DENY / THIRD_PARTY_PRIVATE`; the exact content trigger is unconfirmed. The veto must remain enforced.
- [Issue #107](https://github.com/suyog19/personalized-information-brief/issues/107) is offline corrected/reviewed but **remains OPEN** pending successful semantic privacy calibration or separately authorized disposition.
- Complete real-IAM browser/owner functional acceptance, semantic Gate C/D evidence, broader functionality, and production readiness **are not accepted**.
- Unsupported conversational handoffs remain unavailable. Cluster 4 experimental semantic path stays quarantined. Cluster 5's existing accepted engineering scope and limitations remain unchanged.
- `UX-04`, `UX-05`, `RES-05`, `RES-07`, and `RES-08` retain **Partial** classifications in the authoritative capability workbook; this engineering closure does not promote them to Complete.

## Financial and release record

Prior Cluster 6 real-model execution: six completed calls, USD **0.068334** estimated metered usage, USD **0** recorded unknown-charge exposure, USD **3.72736** aggregate retained financial exposure under the existing USD 5 cap. The study remains stopped and no new calls or reservation releases are authorized by this closure.

Pre-merge hosted CI: 39 rounded runner-minutes, USD **0.234** estimated compute plus USD **0.01** conservatively reserved storage (total USD **0.244** against the separately authorized USD 1 hosted ceiling); these are estimates, not invoice-final charges.

This closure records the **owner's development-stage engineering acceptance only**. It does not authorize further paid provider execution, production deployment, or stronger functional/semantic acceptance. Retain all original financial ledgers, Atlas/unrelated work, and adverse evidence. Future Issue #107 resolution and end-to-end semantic evaluation should be tracked separately.
