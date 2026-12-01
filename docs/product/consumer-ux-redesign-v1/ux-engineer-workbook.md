# UX Engineer workbook — candidate v0.7

**Selected landing integration v0.7:** [Option A visual pack and focused checks](landing-option-a-review.md), following [owner decision](landing-option-a-decision.md). Static breadth-first collage, gardening guided sample and unchanged downstream journeys. Pending owner visual review; no full design acceptance.


**Current milestone: Issue #144, interactive example-led onboarding (candidate v0.6).** [Owner visual/product review pack, walkthrough, acceptance matrix and open decisions](onboarding-v0.6.md). Approved concept, design-only prototype; no production implementation or new broad review cycle.

**DESIGN CANDIDATE — PENDING OWNER VISUAL/PRODUCT REVIEW.**

The [independent v0.4 review](https://github.com/suyog19/personalized-information-brief/issues/141#issuecomment-6655577347) closes R01–R09 within prototype scope. The prior bounded correction targeted R10 only; see [owner-aligned assignment](https://github.com/suyog19/personalized-information-brief/issues/140#issuecomment-6655679891) and [R10 evidence](correction-r10-v0.5.md). No owner acceptance or implementation authority is inferred.

Prepared 5 November 2026 for #144, following #140, and Draft PR #142. Design only. Includes prior corrections and the bounded R10 correction after independent v0.4 REVISE; this candidate is not independently re-reviewed, owner-accepted, usability-tested or implementation-ready.

## Review pack

1. [Design brief](design-brief.md): product principles and scope.
2. [Journey inventory](journey-inventory.md) and [46-row API audit and coverage](api-journey-audit.md).
3. [Interactive prototype](prototype/index.html): open locally with adjacent CSS/JS. Invented text, no account/API/network/model integration. Reload resets.
4. [Mobile and desktop wireframe atlas](prototype/wireframes.html): all main screens and high-risk state compositions. The interactive Low-fidelity layout control also removes decorative style.
5. [Design system](design-system.md): tokens, components, responsive layout, accessibility, locale design and actual research plan (not conducted).
6. [Copy/state catalogue](copy-state-catalogue.md): language, recovery and specified variants not separately simulated.
7. [Verification](verification.md): reproducible deterministic checks, screenshots and limits.
8. [Architecture/session proposal](architecture-and-session.md) and [independent review charter](senior-ux-review-charter.md).

## Task model and candidate decisions

Tell: guest prepared example without sign-in, or own-interest composer. The prepared sample goes through interpretation, partial brief and deterministic follow-up; optional following explanation starts no checks. Own user-entered draft goes through simulated OTP to editable Home, then explicit Continue to capture, clarification, saved understanding and topic. No example becomes a real request automatically. Capture, investigation and monitoring remain distinct.

Discover: Following → topic → investigation status or topic brief history → sufficient/partial/inconclusive published brief → visible qualifications and source context. Withheld, failed, cancelled, inaccessible and no published result are separate states. Older request context remains visible.

Explore: brief → evidence question, deliberately requested focused investigation or feedback. Pending work, expired viewing permission, closed history and removal differ. Account offers independent learning/use choices, reviewed correction and deletion with retention caveats.

Default navigation is Home / Following / Account & privacy on mobile and desktop. **Global Updates is omitted**, since only topic-scoped collection reads are established. This candidate choice is offered for owner review, not acceptance of an API or abandonment of J25. Home prioritizes pending detail and saved requests instead of promising an unsupported global feed.

Confirmations use full-page routes, ordinary keyboard focus and Back/cancel. Drafts remain in the open tab until submission or session clearing. The fixture has no durable storage. Production recovery must re-read authority/version before retrying a mutation; double-tap prevention alone does not establish exactly-once behavior.

## Walkthrough

Use invented input only. Samples require no login. For a personal draft choose Try with my own interest, enter invented text, Continue to sign in, use `reader@example.test` and any six digits. No email is sent. Home holds the exact user-entered draft; explicit Continue begins capture. For first/returning/no-brief Home comparisons use the labelled synthetic account-content selector on Home. See the current review pack for the full click path.

Following → Home loan interest rates → Check investigation shows no work on read. Expand Design review scenarios to select research, monitoring, question, conversation, information, correction and error states. These controls are not future user settings. A new manual research attempt requires the separate eligible fixture setting. Brief and conversation grant controls are independent of research-attempt status; use the explicit resource controls for revoked/expired access.

Briefs & history contains readable sufficient, partial and inconclusive examples. Show older briefs exposes an earlier-request brief. Accepted request edits mark all pre-edit briefs historical. Reviewer-only Simulate a current published brief adds a separate current-version record; it never retags older evidence. Exact topic/brief/version/thread identity is retained in URLs and Back/Forward. Each thread keeps its own draft, turns and historical consent; feedback category and expression are scoped to the brief. Ask and Look further are different modes; historical investigation asks for explicit context confirmation. Focused investigation stays pending until cancellation or reviewer selection; there is no artificial completion timer.

Manage ongoing updates demonstrates nine statuses and global OFF on topic-specific projections: the loan example has a recurring history, gardening is one-shot, events unsupported, new requests have no schedule. A history link requires its exact authorized brief. OFF preserves history while disabling resume/reassess and suppressing next check. Account demonstrates inferred context, reviewed correction, privacy refusal, remove/clear confirmation and session-loss copy. Sign-out clears protected demo state. Reload resets rather than pretending browser session persistence exists.

## Remaining decisions

| ID | Decision / dependency | Owner / gate | Impact |
|---|---|---|---|
| D1 | Topic-only history for v1 or authorized aggregate | Product owner + API/privacy | J25 enhancement unresolved; no global feed promise |
| D2 | Existing-session cookie bridge, deployed TTL, CSRF, cross-tab sign-out, uncertain logout recovery | IAM/security + architecture, #143 | J04/J41 and portions of J40 blocked in real implementation |
| D3 | Independent user/admin builds and API version skew | Product & Platform + architecture | Target only; no extraction performed |
| D4 | Working brand, example domains, final copy | Product owner | Visual/copy approval pending |
| D5 | Lost create acknowledgement and safe anonymous example reload handoff | API + privacy/product | No public create mutation-key field; no blind replay or durable sensitive drafts |
| D6 | Locale set, accessibility and usability acceptance | Owner + independent UX + participants | Layout fixtures are not translated or empirical evidence |

Reuse Platform IAM OTP, existing session records, `/me`, logout and revocation. The 30-day default reported by #143 does not prove browser restart persistence or deployed TTL. No new issuer, user/session database or refresh subsystem is proposed. Integration stays separately reviewed.

## Freeze and independent handoff

Final bounded R10 cycle: [correction/evidence](correction-r10-v0.5.md). The owner-aligned next step is a separate R10 check and directly impacted regressions, then owner-led hands-on visual/product review. Do not start another broad prototype redesign/review loop. Critical new evidence must remain visible; noncritical polish goes to the backlog. Earlier v0.4 correction details below remain historical context, not the current review scope.

For v0.4, use the [targeted correction record](correction-cycle-v0.4.md): incomplete child URLs are unavailable, mode-specific text limits are explicit and preserve full drafts, and closed/removed-thread entry preserves Ask/Look further in a new thread. All 790 previous assertions remain alongside targeted R02/R08/R09 tests. The independent v0.3 closure of R01/R03–R07 is preserved; this author does not declare the remaining findings independently closed.

The exact candidate is the immutable commit linked in PR #142's updated description. That commit contains this pack and its validation evidence; its own SHA cannot be embedded self-referentially in its tree. Material revisions require another freeze and targeted re-review.

The separate Senior UX Engineer under #141 must walk P0s and adversarial cases, record exact revision and severity-ranked objections, then give their own ACCEPT / REVISE / BLOCK recommendation. This author has not performed that review. IAM/security and architecture are additional gates; owner acceptance and implementation authorization remain separate. Keep PR draft, unmerged and issues open.
