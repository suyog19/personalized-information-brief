# Cluster 1 integration and acceptance review packet v0.1

Current follow-up authorization: four real-model fidelity reviews completed under
a new journal ($0.015274, zero unresolved exposure); the narrow false withholding
case now ACCEPTS and adverse controls materially REJECT. The owner renewed the
documented Cluster 1 review exception for one normal CI-verified integration,
subject to applicable GitHub protections. PR #80 is closed as superseded with
identical correction/evidence retained. This does not constitute final Cluster 1
acceptance or permit manufacturing a populated real-IAM browser dataset.

Latest local review packet: [Cluster 1 closure report](cluster1-closure-report-v0.1.md).
Fidelity v0.3 clarifies composition versus eligible research insufficiency, and
same-ID inbox selection plus typed synthetic reference defects have local fixes.
Actual-HTTP populated browser coverage uses synthetic IAM/model adapters. Real-IAM
populated A–F and new semantic verification remain open. The prior owner review
exception is historical; it does not waive new review/protection requirements.
Current recommendation: **DO NOT ACCEPT for closure**, with all four statuses Partial.

Later reconciliation decision: PR #77 merged as `76f07c6`. The owner accepted the
[Cluster 1-only review exception](https://github.com/suyog19/personalized-information-brief/pull/78#issuecomment-6166243089)
and authorized PR #78 merge after current-head verification, without bypassing
GitHub protections. This supersedes the earlier merge blocker below; it does not
constitute independent security review or normal-browser functional acceptance.
The separate `gpt-6-sol` semantic budget is approved (38 calls/$6), not executed.

14 October 2026. Author/AI-assisted review, **not independent approval**.
This packet supplements the [delivery report](cluster1-delivery-report-v0.1.md)
and [security checklist](cluster1-security-review-v0.1.md).

## Repository and integration gates

Both [PR #77](https://github.com/suyog19/personalized-information-brief/pull/77)
and [PR #78](https://github.com/suyog19/personalized-information-brief/pull/78)
target `sj-integrated`. The inspected integration HEAD was
`8a9fff99cd601a64b2156d1593326bdd4113d19f`. No merge or direct integration push
was performed. GitHub reports this branch unprotected, with no required checks
configured; repository review policy still applies. Neither PR had reviews,
inline review comments or unresolved discussions at inspection. Only `suyog19`
was listed as a collaborator; an authorized independent reviewer is not designated.

#78 contains #77's foundation commits. The cited fidelity v0.2 fix was also
applied to #77 (`9466a89`) and merged into the #78 feature branch without conflicts.
No force push, history rewrite, unrelated refactor or original-checkout edit was
needed. Latest HEAD/check URLs belong in each PR description and the final report;
checks at earlier commits are not approvals for later revisions.

Merge sequence remains #77, then reconcile #78 with updated `sj-integrated`,
rerun affected checks and obtain applicable renewed independent review before
merging #78. Repository policy in `CONTRIBUTING.md` says: "Do not merge your own
unreviewed architectural/security changes" and "shared contract/security/migration
changes need cross-capability review." The owner has separately required an
independent security/privacy reviewer. No absence of branch protection substitutes
for these gates.

## Focused review findings

| Boundary | Author findings and deterministic evidence | Remaining review obligation |
| --- | --- | --- |
| Owner/tenant isolation | Tagged tenant/user owner hash; parent and run scoped SQL; foreign owner/tenant API and repository tests deny reads/writes/revocation | Independently review all SQL predicates and trusted application-role boundary; no database RLS claim |
| Historical authorization | Current parent ownership/IAM, live deadline and current source grants checked; original intent/run associations immutable | Review grant withdrawal/outage distinctions and checks around projection |
| Edit/removal | Existing edit revokes research; separate immutable final snapshot survives. Removal denies reads immediately and controlled purge removes bodies | Review the approved narrow exception, including active-worker purge deferral |
| Retention/purge | Found composition deletion ran before v17 source-expiry revocation. Added assertion reproduced a retained composition after first purge. Additive migration 0019 runs v17 before composition deletion | Confirm same-operation deletion, preserved pending-worker/financial barriers and operator follow-up for pending copies |
| Source rights | Minimum licensed source metadata, supporting passages and permits; no full acquired excerpts. Rights revocation creates non-content replay barrier and invokes existing lifecycle | Legal/licensing grant scope and backup physical erasure remain outside demonstrated evidence |
| Stale publication | Tracking-first locks, current version/edit token, live run/programme/permit checks, research eligibility, bound independent fidelity and immutable completion transaction | Review transaction and direct database application trust assumptions |
| Privacy | Composer has bounded semantic intent/evaluated evidence, no memory/tools/original conversation. Ordinary APIs omit raw model replies, assessment passages and diagnostics. React escapes text and restricts link schemes | Technical secret filtering is not proof against arbitrary personal information in authorized source text; review approved purpose/retention and deployment logging |
| Migration compatibility | 0018 adds snapshots; 0019 replaces only new purge wrapper ordering. 0001–0018 unchanged by the fix; existing data is not backfilled or rewritten. Existing 18 database upgraded to 19 in tests | Review lifecycle function owner/ACLs, public execute denial and forward-only deployment |
| Idempotency/concurrency | Concurrent completion attempts serialize, produce one final ID; changed composition conflicts; recovery reads durable completion; purge receipt idempotent | Review interleavings with edits, removal and source expiry; source grant checks have existing external-state race limits |

The initial regression run recorded **1 failed, 18 passed**: final content was
removed on source expiry but `brief_compositions` remained. The assertion was
retained, not weakened. Migration 0019 fixes that ordering while preserving
original evidence, ledgers and lifecycle authority. Independent review must inspect
both migrations and the reproduced failure, not just green tests.
Existing immutable purge receipts are preserved on upgrade: use a fresh governed
purge operation to clean outstanding expired copies; replaying a completed older
operation returns its original receipt. Active-worker copies still require a later
operation after the worker is quiescent. No ledger/audit reset is permitted.
The inbox also hid its older-history control when source-rights checks filtered
every first-page entry. The control now remains available for a nonempty cursor;
a frontend regression verifies that an older authorized brief can be opened.
Refresh/need changes cancel pending older-page requests rather than append stale
pagination results. Authorization and current-rights checks are unchanged.

## Capability and scenario evidence

| Area/scenario | Permitted evidence | Acceptance state |
| --- | --- | --- |
| BRF-02 / A: successful brief | Core structural/citation/qualification tests; supported/partial/inconclusive HTTP-over-Dapr modes; browser title/findings/source/limitations | Implemented and deterministic; real-model factual fidelity pending |
| BRF-03 / B: historical access | PostgreSQL duplicate/recovery/chronology/cursor tests; browser bookmarked history across refresh/sign-out/relogin | Implemented and deterministic; normal real-IAM demonstration pending |
| BRF-03 / C: revision | Edit retains original snapshot after original research purge; durable HTTP original-version history and superseded run; stale edit/removal writes rejected | Implemented and deterministic; merged-branch normal-browser demonstration pending |
| BRF-02 / D: rejection | Missing/foreign citations, lost qualifications, uncited/foreign fidelity objections, material veto, bounded revision, exhaustion, provider failure and research veto | Implemented and deterministic; semantic misleading-summary cases not executed live |
| BRF-03 / E: privacy/lifecycle | Foreign user/tenant, IAM denial, removed need, expiry, minimum snapshot, rights revocation and replay barrier; same-operation composition purge regression | Implemented and deterministic; independent security/privacy review pending |
| BRF-04: inbox/detail | Existing sign-in UX, mobile/desktop history/citations/limitations, unavailable/removal handling and keyboard selection | Implemented and deterministic using routed test fixtures; no real IAM claim |
| ADM-02 / F: admin journey | Real persisted attempt/review/event/history associations over Dapr/PostgreSQL; existing allowlist/IAM restrictions; five-view browser regressions | Cluster 1 extension implemented and deterministic; human admin demonstration pending |
| Regression/CI | Ruff/format/mypy, Python unit/build, frontend unit/build, browser and full isolated PostgreSQL/Dapr hosted jobs | Must be green at current PR HEAD; no merged-commit evidence while PRs remain open |
| Semantic/cost | [Development plan v0.3](../../evals/briefing/development/plan-v0.3.json); no Validation/Holdout inspection/tuning | Not authorized/executed; paid model/provider spend $0, new unknown-charge exposure $0 |

Synthetic model/IAM/source/browser fixtures establish control paths and persistence,
not semantic quality, real platform authentication or user acceptance. Live and
merged-branch A–F demonstrations cannot be claimed before the merge gates pass.
No paid calls or research reruns are authorized by this packet.

## Baseline update proposal and final owner acceptance

Retain **Partial** for BRF-02, BRF-03, BRF-04 and ADM-02 now. After independent
review, integration and the owner's normal-browser demonstration, prepare a
baseline PR against `sj-integrated` with exact merged commits and evidence:

- BRF-02 components: `BriefComposer`, independent fidelity v0.2, provenance and
  qualification gates, atomic final publication. Note paid semantic evaluation
  state separately and preserve any broader personalization/change-aware scope.
- BRF-03 components: `PostgresFinalBriefs`, migrations 0018/0019, history APIs and
  lifecycle tests. Record immutable original lineage, edit/removal/rights/expiry
  behavior and pending backup-erasure limitations.
- BRF-04 components: `BriefInbox`, authenticated detail/source APIs, browser
  history/relogin/mobile tests. Include actual owner demonstration evidence.
- ADM-02 components: existing Workbench evaluation/final views and persisted
  attempts/events/history. Do not claim future scheduling/learning/delivery views.

The XLSX is unchanged. Implemented, deterministically verified, real-model evaluated,
user-accepted and production-ready are separate states. Cluster 1 is a development
review candidate; final acceptance requires explicit owner approval after the normal
browser demonstration. Comprehensive production resilience is out of scope.

For unpaid reproduction use the documented unit/frontend/browser commands and
`scripts/test-local-dev.ps1 -FinalBriefing -TestDatabase pii_cluster1_review_tests`.
Use a fresh isolated database for migration replay; never delete real user or
financial data. After reviewed merges, use the standard developer startup and
personal real DEV IAM. Retrieve authorized existing briefs without new research;
creation of a live brief additionally requires a separate approved immutable
composition budget. Record A–F outcome, original/final IDs, intent versions, run
associations and access denials in a privacy-safe acceptance record. Do not record
bearer tokens, private source text or model reasoning.
