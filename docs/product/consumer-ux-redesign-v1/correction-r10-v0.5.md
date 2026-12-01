# Bounded R10 correction — candidate v0.5

**DESIGN CANDIDATE — PENDING BOUNDED INDEPENDENT R10 VERIFICATION AND OWNER HANDS-ON REVIEW.** No design acceptance or production implementation approval.

Scope follows [owner-aligned assignment 6655679891](https://github.com/suyog19/personalized-information-brief/issues/140#issuecomment-6655679891). [Independent review 6655577347](https://github.com/suyog19/personalized-information-brief/issues/141#issuecomment-6655577347) closes **R01–R09 within prototype scope** on `9773ed1f0fa0d54e80de4058160bf700de43c8ae` and identifies R10 Major. Those closures are preserved. This is author remediation, not independent R10 closure. The new frozen SHA is linked in PR #142 and #140/#141.

## Failure, correction and evidence

Before: open an investigation confirmation, then project the same thread as Closed / Execution unavailable / In progress. Final confirmation in v0.4 accepted all three, overwrote the state as Running, added a turn and cleared the question. Initial submit checked Active; final confirmation did not. The [before report](evidence/v0.5/r10-before.json) reproduces those three states at 1440/360/320 from exact original Git bytes, with zero external requests/page errors. These are nine repeated traces of **one finding**, not nine defects.

Correction: one shared current-state admission rule is used by initial submission and the final investigation guard. Final admission checks current resource identity, permitted viewing/execution projection, **Active** state, matching synthetic thread revision, retained text/mode/length and historical consent. The thread revision advances on projected lifecycle/turn changes; confirmation captures that revision. It is a fixture counterpart of the existing application's ACTIVE/expected-revision admission—not new runtime or server behavior.

A stale state/revision removes the confirmation action and explains why the question was not sent. Safe unsent text stays in the current authorized view/open tab. Closed conversation recovery exposes that unsent question for copying, without reopening the thread or carrying it automatically into another one. Restoration to Active does not revive the old confirmation: return to the conversation and deliberately review again. Existing Removed/Expired/Revoked and brief/topic-loss clearing remains unchanged. The same final guard also rejects a redelivered old DOM action; hiding a button is not the admission guarantee.

One focused group, `UX-R10` in [r10-regressions.cjs](prototype/r10-regressions.cjs), runs at 1440/360/320:

- Closed / unavailable / running: no turn/receipt, no state overwrite, safe draft kept; restored Active still rejects old revision, fresh review works.
- Removed / expired / revoked / brief loss / topic loss: existing denial and content clearing retained.
- Valid active historical confirmation: explicit consent required, exactly one turn admitted; replay cannot add parallel work. Existing full suites retain changed-text/mode, thread isolation, route, draft and R01–R09 checks.

The test retains the original confirmation DOM element, then redelivers its click after an intervening projection. This is a targeted stale-action probe, not a claim of a real cross-tab race. The first reproduction script placement was intercepted by fixed mobile navigation; the test was corrected to redeliver the DOM event without pointer-layout dependence. No candidate finding was inferred from that test-tool issue.

See [current verification](verification.md), [combined results](evidence/v0.5/browser-results.json), [source/evidence hashes](evidence/v0.5/sha256.json) and blocked-confirmation captures: [1440](evidence/v0.5/r10-blocked-1440.png), [360](evidence/v0.5/r10-blocked-360.png), [320](evidence/v0.5/r10-blocked-320.png). Old verification and all prior evidence remain unchanged. No previously closed regression is removed or redefined.

## Bounded next gate

Request a **separate read-only R10 verification and directly impacted regressions**, not an unrestricted synthetic edge-case campaign. Record any critical new evidence transparently; noncritical prototype polish belongs in the product/implementation backlog. After that bounded check, stop prototype iteration and proceed to **owner-led hands-on product/visual UX review**: first-time understanding, navigation, trust, readability, clarity and mobile use. That process decision is not design acceptance.

No production code, backend/admin/IAM, dependency, paid/provider operation, data, deployment or merge changed. #143 sessions/security, API/recovery, frontend separation, accessibility/locales/usability and runtime integration remain later engineering gates. No live security or admission reliability is established by this fixture.
