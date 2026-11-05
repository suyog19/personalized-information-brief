# Product feasibility and journey coverage — candidate v0.6

**Selected landing integration v0.7:** [Option A visual pack and focused checks](landing-option-a-review.md), following [owner decision](landing-option-a-decision.md). Static breadth-first collage, gardening guided sample and unchanged downstream journeys. Pending owner visual review; no full design acceptance.


**Current milestone: Issue #144, interactive example-led onboarding (candidate v0.6).** [Owner visual/product review pack, walkthrough, acceptance matrix and open decisions](onboarding-v0.6.md). Approved concept, design-only prototype; no production implementation or new broad review cycle.

**DESIGN CANDIDATE — PENDING OWNER VISUAL/PRODUCT REVIEW.**

The [independent v0.4 review](https://github.com/suyog19/personalized-information-brief/issues/141#issuecomment-6655577347) closes R01–R09 within prototype scope. The prior bounded v0.5 correction targeted R10 only; see the [R10 record](correction-r10-v0.5.md). No independent R10 closure or design acceptance is claimed.

Designer audit, 5 November 2026. Not an independent review or proof of deployed availability.
Baseline: `137a302642fbdaa46518010b4f8c26eed14524c0` (the branch's application code and fetched `origin/main` match). All 46 original IDs are retained. No frozen evaluations, private records or live services were read.

## Evidence index

Read these implementations together with the accepted [Product API contract](../../contracts/product-api-v0.1.md), [core invariants](../../architecture/core-invariants.md), [current architecture](../../architecture/current-working-system.md) and [session proposal](architecture-and-session.md). The older API document's suggested routes do not capture every implemented extension.

| Ref | Actual inspected source | Finding |
|---|---|---|
| A | [Product API](../../../src/pib/api/product_api.py), [API types/client](../../../web/src/api.ts) | Bearer authentication; owned tracking GET/list/create/responses/changes/remove; ETag/If-Match on changes; no-store replies. Questions carry `id`, `multiple`, `allow_text`, `allow_skip`. |
| B | [App](../../../web/src/App.tsx) | OTP request/verify followed by `/me`; in-memory session; route/back handling; capture polling; question identity on answers. Existing user and privileged modules share one build. |
| C | [ResearchResult](../../../web/src/ResearchResult.tsx), [research transport](../../../web/src/research-api.ts), A | GET current/exact research; POST start `{}` or `{rerun_of}` with current ETag; cancel exact attempt. Active recovery can be retained; `rerun_eligible === true`, availability and terminal status gate manual reruns. Scheduled terminal attempts have a separate current-request action. |
| D | [BriefInbox](../../../web/src/BriefInbox.tsx), A | Topic-scoped GET briefs, `?before=` cursor, exact brief and `/sources`. `assessment` sufficient/partial/inconclusive; `current_need`, evidence cutoff and retention; validated source links with attribution/license/mapping. No cross-topic Updates route. |
| E | [BriefConversation](../../../web/src/BriefConversation.tsx), A | Topic/brief-scoped conversations GET/list/create, `/turns`, `/cancel`, `/close`, `/remove`. QUESTION/INVESTIGATE/FEEDBACK; expected revision, submission key; historical authorization; `execution_available`; viewing lease `valid_until`/`valid_for_seconds`. |
| F | [BriefFeedback](../../../web/src/BriefFeedback.tsx), A | POST `/briefs/{brief}/feedback`; kind RELEVANCE/USEFULNESS/CORRECTNESS, expression, BRIEF scope, stable idempotency key; receipt `{recorded:true}`. No adaptation guarantee. |
| G | [Monitoring](../../../web/src/Monitoring.tsx), A | GET monitoring and `?before=` history; POST pause/resume/complete/reactivate with `{}` and If-Match. `operator_enabled` is separate from saved schedule status. No service returns NOT_MONITORED. |
| H | [Knowledge](../../../web/src/Knowledge.tsx), [Consent](../../../web/src/Consent.tsx), A | GET knowledge; POST controls/corrections/delete/clear; generation and stable mutation key. Correction returns 202, status read by correction identity. Privacy refusal is a specific 422 admission response; pending is not acceptance. Existing Add information also uses correction review. |
| I | [IAM adapter](../../../src/pib/adapters/platform_iam/authorization.py), B; [issue #143](https://github.com/suyog19/personalized-information-brief/issues/143) | Existing Platform IAM owns session lifecycle. Reuse its OTP, `/me`, `/auth/logout`. 30-day default reported in #143; this audit did not inspect deployed TTL or test the remote service. Browser persistence bridge is proposed, not present. |

## Coverage matrix

Every supported P0 has an inspectable design state. **S** = supported interface, conditional on current server permissions/configuration; **P** = proposal/dependency, demonstrated only as a simulation; **X** = excluded from consumer v1. “Covered” means designed and available in the fixture, never backend or usability validation. Screen names correspond to hash routes and the [wireframe atlas](prototype/wireframes.html). Scenario controls are labelled outside consumer navigation.

| ID | Evidence / capability | Screen and reproducible state | Coverage / remaining dependency |
|---|---|---|---|
| J01 | B / S + synthetic onboarding | landing → example; invented label before selection | Covered; working brand needs owner decision; v0.6 O01-O03 guest sample before sign-in |
| J02 | B,I / S | login → otp; invalid/expired/limited/unavailable scenarios | Covered visually; real IAM and resend timing untested |
| J03 | B / P | guest own-interest draft → sign-in → exact Home draft → explicit Continue | Covered within tab; v0.6 O04-O05 explicit own composer and OTP handoff; across reload needs privacy/storage decision; no automatic create |
| J04 | I / P | privacy session explanation; interruption 401; anonymous reload | Blocked for implementation by #143; 30 days never claimed live |
| J05 | A,B / S | home with pending detail; empty Following → Home | Covered; v0.6 O06 needs-input + authorized per-topic previews; no aggregated latest-result or newness promises |
| J06 | A / S | Home → Continue → capture; one local item | Covered; original text kept; request maximum must match 8,000-character contract; uncertain create reconciliation before repeat remains an integration requirement |
| J07 | A,B / S | supplied clarify; single/multiple/choices-only/text/skip; per-question drafts, error group and focus | Covered; question identity, exact supplied choices and constraints must be transported unchanged; no invented semantic options in application |
| J08 | A,B / S | capture → Request saved → saved understanding → topic | Covered; intentionally no automatic research/monitor activation |
| J09 | A,B / S | capture running → Following, cannot-complete scenario | Covered; actual durable polling/recovery untested |
| J10 | A,B / S | Following cards; empty scenario; needs-input item | Covered; no search/filter API invented |
| J11 | A,B / S | strict required topic/brief/version/thread identities by screen; incomplete/mismatched URL unavailable; Back/Forward | Covered by v0.4 adverse-route regressions; reload anonymous; real session/deep-link restore gated by #143 |
| J12 | A,B / S | topic → edit → capture → saved; 409 retained change | Covered; real CAS and original-expression/version persistence untested |
| J13 | A,B / S | remove confirmation → cancel or remove | Covered; non-erasure caveat; no undo API promised |
| J14 | A,C / S | research available → confirm → queued; unavailable | Covered; current ETag, availability, source/financial gates authoritative |
| J15 | C / S | research queued/running/recovering | Covered; no progress percent or completion deadline |
| J16 | C / S | active research → stop confirmation → cancelled | Covered; usage already incurred is not undone |
| J17 | C / S | failed or completed + eligible checkbox → investigate again | Covered manual rerun; scheduled-terminal fresh-start variant specified in copy catalogue, not separately executable fixture |
| J18 | C / S | failed/cancelled; Check current status | Covered; no false no-change outcome |
| J19 | D / S | topic → Briefs & history → older → brief | Covered; cursor pages synthetic; inaccessible/empty scenarios |
| J20 | D / S | sufficient brief | Covered; invented readable content, no empirical source-quality claim |
| J21 | D / S | partial and inconclusive briefs with visible evidence gaps | Covered; no conclusion is distinct from no publication |
| J22 | C,D / S | attempt withheld/empty/revoked versus separate brief/thread grant scenarios | Covered; conservative published-only reading surface. A current attempt outcome never revokes an independently authorized published brief; selected brief-grant revocation blocks every child surface. Existing authorized research summary is not republished as a final brief |
| J23 | D / S | Show older briefs → earlier request warning | Covered; earlier evidence context preserved; historical follow-up confirmation |
| J24 | C,D / S | brief → source context → unavailable source | Covered visually; no real source opens. URL safety, rights, external new-tab and provenance mappings require integration tests |
| J25 | D / P | Global feed removed from default navigation | No current API. Proposed aggregate deferred for owner/API decision; topic history is supported alternative, not claimed equivalent |
| J26 | E / S | brief → Ask → example thread; expired lease scenario | Covered; real citations and time-bound grants untested |
| J27 | E / S | Look further → review → confirmation → in progress; historical consent | Covered; deliberate separate investigation and allowance notice; v0.5 R10 rechecks Active state/revision at final admission, keeps safe drafts and requires fresh review after restoration; no billing UI |
| J28 | E / S | conversation feedback; explicit 2,000-character validation on mode switch/submit, retained text/error focus | Covered by v0.4 boundary/restore tests; no false receipt or implied learning; real server admission untested |
| J29 | E / S | cancel/close/remove; selected Ask/Look further carried into fresh thread with new consent/draft | Closed v0.3 scope preserved; v0.4 entry/action and stale-confirmation guards tested; real admission remains backend authority |
| J30 | F / S | brief feedback type + expression → receipt | Covered; eligibility comes from `feedback_available`; fixture assumes true; no adaptation claim |
| J31 | G / S | monitor: all nine statuses + global OFF | Covered; planned check only active + operator enabled |
| J32 | G / S | active/assessing/blocked → Pause | Covered; real control may conflict; 409 recovery applies |
| J33 | G / S | paused → Resume; OFF disables resume | Covered; no automatic resume on reload |
| J34 | G / S | active/paused → Finish confirm; completed/blocked → Reassess | Covered; reassessing does not claim active monitoring |
| J35 | G / S | check history → earlier; published linked brief | Covered; failed/cancelled/no-publish distinct; cursors synthetic |
| J36 | H / S | privacy independent learning/use controls, initially off | Covered; unavailable knowledge means choices unconfirmed, not false off |
| J37 | H / S | knowledge inferred basis, applicability; empty/unavailable | Covered; explicit/observed/mixed basis copy specified; fixture shows inferred |
| J38 | H / S | correction → pending; applied/no-change/failed/privacy-refused | Covered; generation conflicts use 409; original expression review remains backend-owned |
| J39 | H / S | remove one / clear all → confirmation → empty | Covered; retained copies caveat and unchanged consent |
| J40 | B,I / S + P | Sign out clears local state; uncertain sign-out copy | Local simulation covered; real revocation/cross-tab/browser-cache proof blocked by #143 |
| J41 | I / P | reload deliberately resets; sign-in required | Not implemented. Browser restart/day 1/29/30/new profile/disable matrix remains #143 acceptance gate |
| J42 | A–I / S + P | review interruption offline/slow/401/403/404/409/429/5xx/capture | Covered as state simulation; real network/unknown-write reconciliation not validated |
| J43 | all / S design | 320/360/1440 reflow; keyboard labels, focus, RTL/expanded fixtures | Deterministic checks recorded separately; manual AT, browser zoom, contrast-mode, translation and empirical usability remain open |
| J44 | none / X | No alerts/email/push settings or delivery promises | Future capability; excluded as original assignment, no owner acceptance of a new feature inferred |
| J45 | none / X | No teams/sharing/billing/search interface | Future capability; excluded as original assignment |
| J46 | A,B / X | No admin/diagnostics navigation or imports | Existing privileged capability excluded; actual independent app builds remain future engineering |

## Audit corrections and implementation dependencies

1. Product API capabilities currently describes privileged surfaces; it is **not** a universal consumer entitlement map. Research, briefs, conversations, monitoring and knowledge each supply their own availability/status. Honor absence, unsupported and server refusals without probing admin endpoints.
2. 403 and 429 are useful transport/IAM/gateway UX cases, not a claim that every Product API route emits them. Many ownership and authorization denials normalize to 404; never disclose whether another person's object exists. Handle safe 400 validation and the specific knowledge 422 separately.
3. Existing create does not expose a client mutation key in its public body. Disabling double-tap is helpful but does not establish exactly-once creation after a lost acknowledgement. Read Following/check the known resource first; if still uncertain, explain uncertainty rather than automatically replay. A stronger recovery receipt would require a separately accepted API change. No such change is made here.
4. Browser-only draft retention proposed here lasts only while the tab is open, and clears at sign-out/session loss. Anonymous example handoff across refresh is not authorized storage policy. No bearer or protected content persistence is added.
5. User/admin separation is a target architecture, not achieved by this docs prototype. Reuse the modular monolith, and prove independent artifacts later. No framework/dependency decision was made.
6. No P0 silently omitted: J04/J41 and cross-tab portions of J40 are explicit integration blockers; J43 manual acceptance is pending. These do not become accepted exceptions merely because a design candidate exists.

Read [verification](verification.md) for exact scope and [workbook](ux-engineer-workbook.md) for decisions and review handoff. All remaining dependencies above need independent challenge; this author issues no ACCEPT/REVISE/BLOCK review verdict.
