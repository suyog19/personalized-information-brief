# PIB Consumer Experience — UX Engineer Design Brief (Draft v0.1)

**Selected landing integration v0.7:** [Option A visual pack and focused checks](landing-option-a-review.md), following [owner decision](landing-option-a-decision.md). Static breadth-first collage, gardening guided sample and unchanged downstream journeys. Pending owner visual review; no full design acceptance.


**Current milestone: Issue #144, interactive example-led onboarding (candidate v0.6).** [Owner visual/product review pack, walkthrough, acceptance matrix and open decisions](onboarding-v0.6.md). Approved concept, design-only prototype; no production implementation or new broad review cycle.

Current onboarding candidate: **DESIGN CANDIDATE — PENDING OWNER VISUAL/PRODUCT REVIEW.** See [R02/R08/R09 corrections](correction-cycle-v0.4.md). Product direction, backend and IAM boundaries are unchanged.

Status: **design proposal only**; Issue #144 approves the interactive onboarding concept. Screen acceptance and production implementation remain pending. Prepared 2026-11-05 against `main` at `137a302642fbdaa46518010b4f8c26eed14524c0`.
Owner decision: proceed with design/discovery; no authority to merge, deploy, run paid research, or change existing product behavior.

## 1. Product idea and intended audience

PIB should feel like a **personal information companion**, not an AI research tool or an operator dashboard.

The three human-centered verbs are **Tell → Discover → Explore**:
1. **Tell:** Explain something to investigate or follow, in everyday language.
2. **Discover:** Read an evidence-backed, accessible result or see a truthful current status.
3. **Explore:** Ask a follow-up, ask for a further investigation when permitted, give feedback, or adjust what is followed.

Design for an ordinary person, irrespective of age, gender, ethnicity, technical knowledge, location, language, or familiarity with chatbots. No default assumption that the user lives in Pune, speaks English, owns a desktop, or understands AI. Explicitly support low digital confidence, intermittent connections, different reading abilities, assistive technologies and one-handed mobile usage. Do not stereotype demographic groups as personas.

**Product promise (draft):** “Tell us what matters to you. Understand what we found, where it came from, and what still isn't known.”

## 2. Non-negotiables

- Think **from scratch**; do not port the current `web/src/App.tsx` layout or use `suyogjoshi.com` as a template.
- User-facing language must hide **PII, agents, canonical intent, run, workflows, models, providers, tokens, cost, internal IDs, tracing**, and admin concepts. Show truthful actionable statuses rather than hiding failures.
- Natural language is the default input. Do not force a category/frequency/source wizard. Ask a clarifying question only when the product backend supplies one; present supplied choices and typed answers without inventing meaning.
- Keep consumer app source, routing, build, tests, dependencies, CSS, deployments and release management separate from admin app.
- Browser-to-application connectivity must work with frontend and backend on different machines/domains. The current Product API remains the domain boundary; no direct Agent/Runtime calls from browser.
- The same browser profile/device should ordinarily stay signed in for 30 days, surviving refresh, tabs and browser restart, unless explicitly signed out. Authentication security and revocation override this promise; never store long-lived bearer tokens in localStorage/sessionStorage.
- Meet **WCAG 2.2 AA** target and test on 360px phones through desktop, keyboard-only and assistive tech. Explicit accessibility and localization acceptance are mandatory.
- Consumer visibility must reflect the real enabled capabilities, rights, source access, cost authority and publication status. A saved interest is **not** proof monitoring is active; a research run is **not** proof a brief is published.
- No weakening of privacy, authorization, evidence/fidelity/publication, financial or safety gates; no extra LLM calls merely to render UI.
- Preserve a modular-monolith backend and allow independent frontend deployments. Avoid extra services/complexity unless justified by audited missing capabilities.

## 3. Information architecture (proposed)

**Anonymous:** Landing → Sign in → Email code → Return to saved pending example/intent (after successful authentication).

**Authenticated:**
- **Home:** primary natural-language composer; new/recent available results if reliably supported; incomplete actions; helpful examples for first-time visitors.
- **Following:** all interests/requests, with current useful status; open a topic; edit request; pause/resume/finish eligible monitoring; remove with confirmation. A one-time question belongs here too until product supports another distinction.
- **Updates:** reading-focused history of published, authorized briefs; latest first; open an item to review evidence, uncertainties, prior editions and follow-ups. **Cross-topic feed requires backend aggregation; currently only topic-scoped brief lists are established.** If unavailable at launch, route “Updates” to a clearly honest topic-scoped view or omit the global nav item pending its API—not N+1 browser scraping.
- **Account & privacy:** personal-context controls, transparent learning and use consent, review/correct/remove remembered information, sign out. Do not use vague “AI knows you” framing.

**Mobile:** compact brand / account entry; bottom navigation Home, Following, Updates only when Updates is real. **Desktop:** same mental model, more breathing room and an optional compact side navigation; no permanent technical dashboard.

Avoid dedicated “Research”, “Agents”, “Workbench”, or “Admin” navigation in the consumer application. Technical diagnostic Workbench stays a separately authorized operator/developer surface, not a consumer back door.

## 4. Main screens and interaction sketches

### A. Landing and guest sample (anonymous)
- Selected Option A: eight static example cards span everyday life, money, learning/career, culture, science, technology, travel and wellbeing information. Plain hero states one-off understanding and following over time. Ask my own question and the gardening guided tour precede the collage. Sign-in stays accessible. Categories are not required input.
- Six finite preauthored samples across everyday domains, clearly sample content, no account required. Four steps: Tell request, plain interpretation with optional prepared focus, Discover a partial brief with visible uncertainty/source placeholder, Explore a prepared follow-up. Following explanation is optional and never starts checks.
- Source cards are illustrative, not fabricated citations. No current numbers, real sources, evidence timestamps, alert promises or live-model claim.
- Try with my own interest opens a blank editable composer. Exact user-entered text stays in the open tab through OTP and returns to Home for explicit review/Continue. Refresh clears it; no persistent anonymous draft or session bridge is added.
- Back, another example, own interest and exit stay available. Actual unsupported/unavailable/inconclusive outcomes and separate research/monitoring activation are explained honestly.

### B. Signed-in Home
- Composer with concise label: **“What would you like to know or follow?”** Example placeholder and clear submit.
- Above-the-fold: one next action, not a large dashboard. If a saved request needs clarification, surface “One more detail needed” prominently.
- Returning users: latest authorized published results and a clear path to Following. First-time users: examples + first-request guidance. Do not show repeated intrusive consent interstitials.
- Empty/loading/error/disabled states are specific to what failed, with Retry or a useful path forward.

### C. Create and clarification
- Keep a draft during navigation and network interruption; do not send a duplicate operation on double tap or retry.
- After submit show **“Understanding your request”** (if still capturing) versus **“Researching”** only when research has actually started.
- Clarifications: one question at a time, large selectable choices, free text/skip only where allowed. Preserve typed answers, show explicit back/cancel and recovery behavior.
- On capture completion: “Saved your request” plus a **human-readable review of what PIB understood**, what remains unspecified, and what can happen next.
- Explicitly distinguish one-off research from recurring monitoring; never infer the latter merely from a frequency string.

### D. Following (collection and individual item)
- Collection: concise title + description + status + latest relevant update/date when available. Search/sort is an enhancement requiring evidence of need; no gratuitous filters.
- Detail: **What you're following**; plain-language request and constraints, open questions; **Latest update**, **History**, and **Controls** grouped, not interleaved with diagnostic output.
- Editing: “What would you like to change?” natural language. Explain when a change supersedes a prior version; history should remain identified as historical.
- Monitoring: “Keeping an eye on this” / “Paused” / “Needs attention” / “Finished” with explanatory text, accurate next check when available and applicable pause/resume/finish actions. If admin disables recurrence, explain “Updates are temporarily unavailable; your request is saved” rather than implying monitoring is running.
- Removal: clear consequence, confirmation and absence from active list; avoid claiming immediate erasure of all stored data.

### E. Updates / Brief reading
- Reading view starts with the brief title, publication timestamp **and evidence-through date**; 2–5 line summary, then most important findings.
- Display enough **sources** to support verification: visible attributed links; make credibility, observation timing and unresolved uncertainty findable. No made-up “confidence score”.
- Surface **partial or inconclusive** result clearly, with specific missing coverage. A withheld result is not “no new developments.” Do not expose unpublished findings.
- Expandable “More detail”, “Sources”, “What remains uncertain”, “Earlier updates”. Never hide required caveats behind optional expansion when they materially alter the headline.
- Follow-up actions: **Ask about this**, **Look into this further** if eligible, **This wasn't helpful / Report an issue**, and historical version notice. No automatic fresh paid run from merely opening a brief.
- When a result is unavailable, revoked, expired, deleted or no longer authorized, show a safe explanation without leaking other users' resources.

### F. Conversational follow-up and feedback
- Present conversation as a readable, evidence-aware thread, with separate, understandable actions for question, deeper investigation and feedback (the underlying API has distinct modes).
- Reflect actual async states; allow cancel/close/remove where supported; no promise of permanent conversation history when server grants are time-bounded.
- Give clear feedback categories (not useful / inaccurate / not relevant), optional explanation, and honest success state “Feedback received”, never “system learned” unless adaptation actually occurred.
- Preserve original brief and its publication date while the user explores.

### G. Account & privacy
- Consent for learning and use must be independently controllable (do not collapse both toggles into one forever because current home prompt does so).
- Provide **What PIB remembers** with readable basis/uncertainty; correct/delete individual items or clear stored context with appropriately specific retention caveats.
- Make access to these controls unobtrusive but discoverable. Destructive actions require confirmation; no unsupported promise of total immediate erasure.
- Account has one obvious **Sign out**, working across tabs and clearing locally retained confidential UI state.

## 5. Proposed content and status vocabulary

| Situation | Consumer language | Required nuance |
|---|---|---|
| Intent capture working | Understanding your request | This is not yet active research |
| Need clarification | One more detail | Exact question from the backend |
| Captured | Request saved | Does not mean monitoring or brief delivery |
| Research queued/running | Looking into it | Show progress only when grounded; no fictional percent |
| Published brief | New update / Latest findings | Source-backed and authorized |
| Partial result | Some questions remain | Important limitations visible |
| Inconclusive | We couldn't establish an answer | Don't imply there was no change |
| Withheld publication | No publishable update available | Do not leak rejected evidence |
| Recurrence active | Keeping an eye on this | Only if active schedule and operator allow |
| Monitoring blocked/off | Updates aren't running right now | Preserve user request and next allowed action |
| Paused / completed / expired | Paused / Finished / Monitoring period ended | Respect eligibility for resume/reactivate |
| Resource no longer accessible | This item isn't available | No identity/existence disclosure |
| Access expired | Please sign in to continue | Return to safe location and recover the journey |

Avoid empty promises such as “we'll notify you,” “always up to date,” “verified facts,” or “we found nothing new” without the relevant backend basis. In-app delivery is the currently described mechanism; external notification channels are not established.

## 6. Inclusive design and interaction standards

- WCAG 2.2 AA acceptance target; semantic structure; screen reader names/states; visible keyboard focus; controlled focus on route/clarification transitions; escape routes from dialogs.
- 200%/400% zoom reflow, 360px minimum layout target, >=44px preferred pointer targets and large form labels. Support reduced motion, high contrast and a low-bandwidth fallback.
- Content readability: plain language, expandable long text, concise paragraphs, functional headings, no gendered default examples and no cultural/regional assumption.
- Localization readiness (not a promise to ship all locales): locale-aware date/time with clear zone, numerals, long translations, languages with different text direction, and no hard-coded city.
- Always visually distinguish user content, system action, source content, uncertain statements and consent controls without relying on color alone.
- No dark pattern or forced personalization. Do not pre-check optional learning or analytics consent.

## 7. Scenarios the UX Engineer must prototype

1. Anonymous first visit → example → OTP → prefilled draft → authorized create.
2. Authenticated first visit → free-form request → clarification → saved → research available/unavailable.
3. Returning user with updates, pending question and multiple topics.
4. Read a full/partial/inconclusive published brief, inspect sources, compare older brief/version.
5. Ask a follow-up; request further investigation; supply feedback; cancel/close a conversation.
6. Pause/resume/complete recurring item; operator-wide recurring OFF; unsupported or blocked plan.
7. Edit an interest; navigate older result; remove an item safely.
8. Choose independent personalization options; inspect, correct, remove/clear knowledge.
9. Refresh, Back/Forward, tab/browser restart, device/browser switch, session expiry, explicit sign-out.
10. Offline/intermittent network, denial/404, stale edit token/409, pending work, revoked resource, results withheld, unexpected partial outage.
11. Keyboard-only/mobile with low vision or screen reader; changed language/timezone; long translation.

## 8. UX Engineer deliverables

Candidate v0.4 artifacts and completion limits are indexed in the [workbook](ux-engineer-workbook.md), with [all 46 journeys audited](api-journey-audit.md) and [recorded deterministic checks](verification.md). Acceptance, real IAM integration and empirical validation remain pending.

- Short design rationale, primary navigation and complete task maps.
- Low-fidelity mobile and desktop wireframes of every top-level screen and high-risk edge state.
- Interactive prototype with realistic **synthetic** data only.
- Design tokens, typography scale, spacing, color/contrast, component states and responsive rules.
- Content/copy catalogue including partial, unavailable, paused and interrupted conditions.
- Complete coverage mapping to `journey-inventory.md` with explicitly unsupported/deferred capabilities.
- Accessibility and quick moderated usability test plan across varied digital confidence; report observations, not invented user-test results.
- Explicit backend/Product API gaps and their proposed mitigation, without feature creep.

## 9. Workflow and governance

The designer authors the candidate. A **separate senior UX reviewer** must review a frozen candidate using a documented rubric and reproduce critical interaction paths. A reviewer must not self-certify their own designs. Record objections with scenario, severity and proposed correction. After corrections, request **owner approval** on the revised design before coding.

No unapproved application changes, paid provider invocations, production sessions, migrations or deploys are authorized by this document.

## 10. Source baseline

- [Existing accepted v0.1 UX contract](../user-experience-v0.1.md) — historical initial scope, not new end-state requirements.
- [Product API contract](../../contracts/product-api-v0.1.md).
- [Current App](../../../web/src/App.tsx), [BriefInbox](../../../web/src/BriefInbox.tsx), [BriefConversation](../../../web/src/BriefConversation.tsx), [BriefFeedback](../../../web/src/BriefFeedback.tsx), [Monitoring](../../../web/src/Monitoring.tsx), [Knowledge](../../../web/src/Knowledge.tsx), [Consent](../../../web/src/Consent.tsx), [ResearchResult](../../../web/src/ResearchResult.tsx).
- [Recurring fulfilment contract](../../contracts/recurring-fulfilment-v0.1.md).
- [Journey inventory](./journey-inventory.md) and [architecture/session decisions](./architecture-and-session.md).
