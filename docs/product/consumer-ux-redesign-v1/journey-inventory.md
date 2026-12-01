# Consumer UX Journey Inventory & Acceptance Matrix (Candidate v0.6)

**Current milestone: Issue #144, interactive example-led onboarding (candidate v0.6).** [Owner visual/product review pack, walkthrough, acceptance matrix and open decisions](onboarding-v0.6.md). Approved concept, design-only prototype; no production implementation or new broad review cycle.

**DESIGN CANDIDATE — PENDING OWNER VISUAL/PRODUCT REVIEW.**

Prior correction history: [v0.4 record](correction-cycle-v0.4.md), [R10 record](correction-r10-v0.5.md) and [bounded R10 behavioral verification with provenance limitation](https://github.com/suyog19/personalized-information-brief/issues/141#issuecomment-6656112171). R01–R09 closures are preserved. No independent acceptance is newly claimed for this onboarding design.

The original 46-journey discovery inventory below is preserved for traceability. Its “redesign/new” dispositions describe the original assignment, not current completion. The authoritative updated screen/state mapping and capability audit for every J01–J46 is [candidate coverage](api-journey-audit.md). Read that table for designed coverage, remaining gaps and implementation dependencies. No independent acceptance is inferred.

Prepared 2026-11-05 against PIB `main` `137a302642fbdaa46518010b4f8c26eed14524c0`.
**Purpose:** inventory observed product contracts/components and identify UX coverage. Code paths establish **implemented interfaces**, not live availability, independent semantic quality, or production readiness. Different authorization/capability switches can hide controls; API acceptance remains authoritative.

Legend: **E** = existing code/product-contract-supported journey; **G** = UX/API or deployment gap to design/implement; **C** = conditional on backend settings, owner rights, research and finance gates; **F** = future enhancement, not existing capability. **P0** = essential before consumer UI replacement; **P1** = polish after core UX acceptance.

| ID | Journey / event | Baseline & source | UX disposition | Acceptance / edge cases |
|---|---|---|---|---|
| J01 | Anonymous landing & examples | E — App.tsx | P0 redesign | Simple promise; examples across domains, no live-output impression |
| J02 | OTP request, code verify, IAM /me | E — App.tsx | P0 redesign | Error, 429, expired/invalid code, unregistered status, keyboard OTP |
| J03 | Preserve pre-sign-in chosen example | G | P0 new draft-only UX | Draft resumes post-login, no automatic paid execution |
| J04 | 30-day same-browser session | G — existing memory bearer only | P0 auth/API change | Refresh, tab/browser restart, revoked session, logout, cross-tab invalidation |
| J05 | Home (new/returning/empty) | E — App.tsx; proposed home improvements | P0 redesign | Composer, pending clarification, meaningful next action, no phantom results |
| J06 | Create free-text information request | E — Product API | P0 | Single submit, loading/error, durable item, length & duplicate behavior |
| J07 | Multiple questions, choices, typed answers/skip | E — App.tsx | P0 | No invented choices, exact option constraints, interrupted/retry/stale question |
| J08 | Intent capture succeeds | E — App.tsx, product API | P0 | Human title/description/details/unresolved; never call it monitoring automatically |
| J09 | Capture running/fails/unavailable | E — App.tsx | P0 | No infinite spinner; recover via item deep link; no accidental new run |
| J10 | Following list, empty and in-progress | E — App.tsx | P0 | Cards summarize status; sorting without losing pending items |
| J11 | Open item/deep link/back/forward | E — App.tsx | P0 | Accurate navigation, refresh and ownership denial |
| J12 | Edit request using natural language | E — App.tsx | P0 | Confirm updated understanding; stale If-Match/409; old briefs marked historical |
| J13 | Remove item with confirmation | E — App.tsx | P0 | Clarify non-erasure; current work/control access changes; accidental tap |
| J14 | Request research now | E/C — ResearchResult.tsx | P0 | Eligibility/403/404, no automatic start from read, accurate timing language |
| J15 | Read research state while queued/running | E/C — ResearchResult.tsx | P0 | Pending/retry, safe refresh, do not invent progress percentages |
| J16 | Cancel eligible research | E/C — ResearchResult.tsx | P0 | Correct state after cancellation, no implication all external work unspends |
| J17 | Rerun or retry only when eligible | E/C — ResearchResult.tsx | P0 | Respect rerun_eligible, budget and authorization; do not offer blanket retry |
| J18 | Research fails or is cancelled, no brief | E/C — research result contract | P0 | Failure different from no change; useful supportable status |
| J19 | Published brief list/read | E/C — BriefInbox.tsx | P0 | Latest, older, pagination, access/retention end, topic context |
| J20 | Sufficient result | E/C — BriefInbox.tsx | P0 | Clear headline, summary, findings, source references, evidence cutoff |
| J21 | Partial or inconclusive result | E/C — BriefInbox.tsx | P0 | Missing evidence and qualified answer conspicuous |
| J22 | Unpublished/withheld/revoked result | E/C — ResearchResult + API | P0 | Never expose rejected content; no false “nothing changed” |
| J23 | Older brief for superseded need | E/C — BriefInbox.tsx | P0 | Historic version warning and preserved source context |
| J24 | Follow sources and provenance links | E/C — BriefInbox.tsx, ResearchResult.tsx | P0 | Safe URLs, attribution, broken link, licensing/mapping as necessary |
| J25 | Read all-Topics Updates feed | G — only scoped `/tracking/{id}/briefs` list seen | P1 or P0 if nav present | New authorized aggregated endpoint, pagination, consistent ordering; no browser N+1 |
| J26 | Ask question about a brief | E/C — BriefConversation.tsx | P0 | Active/expired grants, answer qualifications, citations, long responses |
| J27 | Investigate a follow-up | E/C — BriefConversation.tsx | P0 | Deliberate cost-bearing action, eligibility, in-flight controls |
| J28 | Give conversational feedback | E/C — BriefConversation.tsx | P0 | Clear mode, feedback vs question, receipt and no implied learning |
| J29 | Cancel/close/remove conversation | E/C — BriefConversation.tsx | P0 | Respect time-limited access, protect drafts and avoid double effect |
| J30 | Give structured brief feedback | E/C — BriefFeedback.tsx | P0 | Relevant/useful/correctness, short friendly wording, exact receipt |
| J31 | Monitor status/next investigation | E/C — Monitoring.tsx | P0 | Recurrence active/assessing/off/unsupported/blocked/expired/ended |
| J32 | Pause monitoring | E/C — Monitoring.tsx | P0 | Pausing no future scheduled publish; already published retained per rights |
| J33 | Resume monitoring | E/C — Monitoring.tsx | P0 | Only when eligible; operator switch may prevent it |
| J34 | Complete / reactivate monitoring | E/C — Monitoring.tsx | P0 | Completed distinct from paused; reactivation can require reassessment |
| J35 | Read monitoring history/older pages | E/C — Monitoring.tsx | P0 | Latest-first; open linked published briefs; no fake publication |
| J36 | Consent to personalization | E/C — Consent.tsx | P0 redesign | No dark patterns, off default, separate learning/use permissions |
| J37 | Review stored personal knowledge | E/C — Knowledge.tsx | P0 | Read basis/uncertainty/limitations, explicit vs inferred distinction |
| J38 | Correct stored personal knowledge | E/C — Knowledge.tsx | P0 | Pending/accepted/no change/failed, CAS conflicts, no instant claim |
| J39 | Delete one / clear all knowledge | E/C — Knowledge.tsx | P0 | Confirm with retention caveats; no promise total erasure |
| J40 | Sign out | E — App.tsx; auth backend | P0 | Server revocation, same-browser tabs, sensitive content cleared |
| J41 | Restart browser without re-login | G — session architecture | P0 | Secure session persistence and resume of last safe route |
| J42 | Offline, slow, 401, 403, 404, 409, 429, 5xx | Partly E, UX G | P0 | Distinct recoverable states without technical/internal error leakage |
| J43 | Accessibility and localization | Partly E | P0 | Screen reader, keyboard, responsive, zoom, time zone, translation expansion |
| J44 | Aggregated alerts/push/email digests | F — in-app only | Deferred | Never show as supported/active without explicit new feature contract |
| J45 | External sharing, teams, billing, advanced search/filtering | F | Deferred | Exclude from v1 redesign absent owner scope decision |
| J46 | Admin/technical execution traces | E, privileged | Exclude consumer | Separate admin UI, authorization; no consumer diagnostic route |

## Grouped acceptance journeys

### Core new-user happy path
1. Land anonymously; know what the product is for in <30 seconds during a usability study (target, not measured).
2. Choose an example or compose a free-text need; OTP sign in; preserve the draft.
3. Submit exactly once. Answer backend-supplied clarifications or skip only if allowed.
4. View accepted human-readable request, see if research/monitoring is available, and act deliberately.
5. Later receive an **in-app** published brief when one truly exists; read summary, qualification, date and sources.

### Core returning-user path
1. Reopen same browser within the month; session restored unless signed out/revoked.
2. Home identifies recent authorized updates or clarifications; no duplicate requests on restore.
3. Open a brief; ask a question; optionally start another eligible investigation.
4. Review older brief and distinguish current request version from superseded one.
5. Manage monitoring, correction, feedback, consent and removal without technical terminology.

### Failure and privacy path
1. Expired/revoked IAM/session → authenticate again, preserve only safe local draft and route; no protected cached contents leaked.
2. Scheduled monitoring globally OFF → honest “not running” with preserved schedule/history; never silently resume.
3. Research WITHHELD/PARTIAL/INCONCLUSIVE → different visible semantics; cannot mistake no publish for “no change”.
4. Wrong-owner deep link / deleted / retention-expired → bounded unavailable response without disclosing existence.
5. Stale user edit/knowledge generation → refreshing view and retry with no lost-ack side effects.
6. User signs out → invalidate server session, clear browser-held protected state, block Back from revealing prior data.
7. Reopen same browser with multiple tabs and changing privileges → consistent new permission state.

## API and release notes

- Use the existing Product API read/write contracts for user operations and keep identity/ownership checks server-side.
- Existing `web/src/App.tsx` includes privileged Admin and Workbench routes; these are **not** consumer features. Do not merely hide via navigation; remove their code from the new consumer build.
- Screens for conditional capabilities should support **Unavailable**, **Unsupported**, **Blocked**, **Operator disabled**, and **Not yet researched** distinctly, but map them to ordinary language.
- Release readiness requires tests using synthetic fixtures and independent review; do not use paid real-model execution as a UX smoke test by default.
- Product API responses may need a small consumer-facing projection or authorized aggregated brief listing for the proposed Home/Updates. Audit and justify; no new LLM rendering calls.
- **Unverified**: this inventory does not prove live Production/DEV readiness. Current DEV can be blocked by credentials/config independently of UI.

Source references: [design brief](./design-brief.md), [architecture/session](./architecture-and-session.md), [existing UX contract](../user-experience-v0.1.md), [Product API](../../contracts/product-api-v0.1.md); `web/src/{App,ResearchResult,BriefInbox,BriefConversation,BriefFeedback,Monitoring,Knowledge,Consent}.tsx`.
