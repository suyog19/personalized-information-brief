# Targeted UX correction record — candidate v0.4

**DESIGN CANDIDATE — PENDING INDEPENDENT RE-REVIEW AND OWNER APPROVAL.**

Responds to [assignment 6655022252](https://github.com/suyog19/personalized-information-brief/issues/140#issuecomment-6655022252) and [independent v0.3 REVISE review 6654967243](https://github.com/suyog19/personalized-information-brief/issues/141#issuecomment-6654967243), against frozen `6bda8a12e0acd1b3c4d36668c07bb28195c1e513`.

The independent reviewer closed **R01 and R03–R07 within synthetic prototype scope**. Those dispositions remain; their regressions are retained, not reopened without evidence. **R02 Major, R08 Major and R09 Minor** are designer-corrected here, with independent acceptance pending. No new review verdict, owner approval or production implementation authority is claimed. The new immutable SHA is linked in PR #142 and the #140/#141 handoff; a commit cannot embed its own SHA in its tree.

## Reproduction and corrections

Before changing the prototype, [reproduce-v0.3.cjs](prototype/reproduce-v0.3.cjs) extracted the exact three original assets from Git into checked OS temp and reproduced all three findings at 1440/360/320px. [Before JSON](evidence/v0.4/v0.3-reproduction.json) records nine finding/width groups, zero external requests/page errors. Five adverse observations repeat at three widths; they are **three findings**, not fifteen distinct defects. Original v0.2/v0.3 records and evidence remain unchanged.

| Finding | Original failure and general root cause | Implemented correction | Exact regression / result | Remaining limitation |
|---|---|---|---|---|
| R02 Major; J11/J19/J26–J29 | Same `#brief/loan` displays whichever brief was last selected; a missing-thread conversation URL adopts whichever thread was last selected. The parser treated absent segments as permission to retain mutable selections and inferred missing version. | Explicit per-screen route validation before selection restoration. Brief/source/feedback require exact topic, brief and need version; conversation also requires its exact thread. Incomplete, mismatched, malformed and surplus segments go to the existing unavailable view. No inferred version or private-screen redirect to last selection. Valid full routes retain scoped drafts and history. | `UX-R02-strict-routes` in [targeted-regressions-v0.4.cjs](prototype/targeted-regressions-v0.4.cjs): same incomplete URL after two briefs/two threads; 33 malformed/missing/wrong-context cases; valid explicit reading routes; Back/Forward, draft isolation and signed-out Back. Pass at all three widths. | Synthetic route/resource projection only; real ownership and API authorization remain server authority. Public entry without a fragment deterministically opens Landing/Home, not private last content. |
| R08 Major; J26/J28/J42 | A 2,500-character question switched to feedback is prefilled into a 2,000-max textarea whose native validity still reports valid; Send records false success and clears input. Native `maxlength` was incorrectly treated as restored-state validation. | Explicit selected-mode length and required-text checks on every message submit and mode switch, matching existing service limits: FEEDBACK 2,000, QUESTION/INVESTIGATE 8,000 Unicode code points. Associated visible alert, invalid input state and relevant focus. Complete text/mode retained; no implicit truncation or acceptance. Old success banner clears when current text/action changes or fails validation. | `UX-R08-mode-length`: 2,000 pass; 2,001/2,500 reject on switch, keyboard and form submit; complete text/mode through Back/offline; question↔feedback; brief/thread isolation; 8,001 rejection for other modes; Unicode boundary; no false new turn or receipt. Pass at all three widths. | No live service called. Python service validation remains unchanged. Alert speech, actual input methods and real HTTP errors need later manual/integration tests. |
| R09 Minor; J27/J29 | Close/remove → Brief → Look further → New conversation resets action to Question. Explicit entry action was written onto an unusable old thread; every new thread defaulted Question. | Store pending entry action only on the exact selected brief/version. New-thread creation consumes that action, starts a fresh draft and consent, and never starts an investigation. Neutral new-thread action may default Question. Existing allowance confirmation, historical consent and resource guards remain; stale confirmation cannot submit a changed message/action. | `UX-R09-entry-action`: close/remove × Ask/Look further × current/historical brief; fresh draft/history and ungranted historical consent; neutral Question; confirmation/cancel; stale changed-mode/text confirmation; revoked brief blocks confirmation. Pass at all three widths. | Session/access authority and real cost admission remain backend responsibilities. Creating a thread in this demo performs no real work. |

## Route identity policy

No new URL capability or backend contract is introduced. These are local fixture routes, with synthetic opaque IDs and no credentials/content in URLs. Missing identity is rejected rather than guessed or canonicalized from prior navigation.

| Screen family | Required identity after screen | Policy |
|---|---|---|
| Landing/login/OTP/Home/Following/Account/privacy knowledge/correction/error | None | Public or authenticated collection/task entry as appropriate; no private child selected merely because it was visited before. Existing authentication guard still applies. |
| Topic/capture/clarification/saved/edit/research/topic briefs/monitoring | Topic | Missing/unknown topic unavailable; state derives from that exact item. |
| Brief/source/structured feedback | Topic / brief / need version | Exact matching brief required. Thread suffix is not required for these non-thread views, but if present must belong to that brief. |
| Conversation | Topic / brief / need version / thread | Every segment required and associated; never infer version or last thread. |
| Confirmation | Originating screen's required identity plus existing confirmation snapshot | Current resource identity/grants remain checked. Focused investigation also binds text and mode; changed input/action requires review again. |

Positive safe integer version with canonical decimal spelling, valid synthetic identifier segments, valid escapes and at most five route segments are required. Unknown screens, malformed encoding, missing segments, wrong versions/threads and extra segments render the same safe unavailable outcome. The route guard does not erase another resource's scoped draft; valid Back/Forward can restore it while authorized. Real legacy URL migration, if later required, must be specified separately rather than silently selecting cached content.

## Input/action behavior

The conversation textarea deliberately has no native `maxlength` that could truncate pasted/restored text differently from the backend's character count. Explicit code-point validation, limit help and an associated error handle every mode. Mode changes revalidate retained input; invalid mode switch focuses the textarea; choosing a mode where the draft is valid removes the length error without losing text. Validity never grants server execution or publication authority.

Pending Ask/Look further belongs to the exact brief, and is consumed when its new thread is created. It carries **only the chosen action**, never an old draft, historical authorization, grant, published result or implicit investigation. A stale confirmation snapshot cannot override a later action/text edit. The known six closed findings retain their regression coverage and independent disposition.

## Files and verification

All changes stay under `docs/product/consumer-ux-redesign-v1/`: fixture JS, deterministic runner, new reproduction/targeted tests, 22-pair atlas annotations, current workbook/design/copy/coverage/charter, this correction record, current verification and byte-identical v0.3 verification archive, and new `evidence/v0.4/` screenshots/JSON/source and evidence digests. No `web/`, `src/`, backend, IAM, admin, infra, migration or dependency change.

Full result: **1,338 browser assertions PASS = 185 original + 605 retained v0.3 + 548 new v0.4**, all 790 previous assertions retained. [Current verification](verification.md), [combined results](evidence/v0.4/browser-results.json), [SHA-256 manifest](evidence/v0.4/sha256.json). No external HTTP requests or JS page errors. The original three failures and their adverse variants were reproduced separately from the new tests; this is designer QA, not independent acceptance or participant research.

## Remaining gates and re-review

Request independent targeted re-review of R02/R08/R09 and preservation of closed findings against the new immutable SHA. Do not self-approve, mark ready, merge or begin application implementation. #143 existing Platform IAM bridge/deployed TTL/CSRF/TLS/restart/cross-tab logout, aggregate Updates decision, ambiguous create/reload draft recovery, independent frontend builds/version skew, real AT/zoom/locale/usability validation and owner acceptance remain separate gates. No paid/provider execution or deployment occurred.
