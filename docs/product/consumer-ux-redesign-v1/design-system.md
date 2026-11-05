# Consumer design system — candidate v0.6

**Selected landing integration v0.7:** [Option A visual pack and focused checks](landing-option-a-review.md), following [owner decision](landing-option-a-decision.md). Static breadth-first collage, gardening guided sample and unchanged downstream journeys. Pending owner visual review; no full design acceptance.


**Current milestone: Issue #144, interactive example-led onboarding (candidate v0.6).** [Owner visual/product review pack, walkthrough, acceptance matrix and open decisions](onboarding-v0.6.md). Approved concept, design-only prototype; no production implementation or new broad review cycle.

**DESIGN CANDIDATE — PENDING OWNER VISUAL/PRODUCT REVIEW.**

Prior correction history: [v0.4 record](correction-cycle-v0.4.md), [R10 record](correction-r10-v0.5.md) and [bounded R10 behavioral verification with provenance limitation](https://github.com/suyog19/personalized-information-brief/issues/141#issuecomment-6656112171). R01–R09 closures are preserved. No independent acceptance is newly claimed for this onboarding design.

Design intent: a calm reading experience organized around Tell → Discover → Explore. A visible next action takes priority over counts or diagnostics. “Your brief” remains a working name. This is a proposed consumer system, not a change to `web/` or the admin UI.

## Tokens and layout

| Token | Value / usage |
|---|---|
| Ink | `#1e3433`, headings and body on white/paper |
| Secondary text | `#5b6c68`; body-size explanatory copy, never the sole status signal |
| Accent | `#245f58`; primary buttons with white text, links, source edge |
| Paper / surface | `#f7f8f5` / `#ffffff` |
| Soft surface | `#edf2ed`; neutral status and disabled control fill |
| Divider | `#d7e0d9`; decorative grouping only |
| Input boundary | `#73897e`; inspect contrast separately for component boundaries |
| Caution | `#fff8e7` background with ink text and explicit heading |
| Destructive | `#8c3d38`; confirmation language, never color alone |
| Focus | 3px accent/ink outline, 4px offset plus white separation |
| Type | System sans; 16px/1.55 body, 1.18rem lead, 1.5rem h2, 1.12rem h3; h1 fluid 2–3.1rem, 1.14 line height |
| Space | 4/8/12/16/24/32/48px intent; 14px grid gaps; 16px mobile shell; 24px desktop shell |
| Shape | 18px panels, 12px controls, thin dividers, subtle panel shadow |
| Measure | Shell 1,220px max; content 850px, reading roughly 65–75 characters per line; no full-width paragraphs on large monitors |

Guest onboarding exceptions: landing/ideas use a three-card desktop entry composition, stacked below 560px; sample reading is bounded to 760px. Guest screens hide the rail/bottom bar even when revisited signed-in; Exit sample returns to Home. Native radio choices and prepared-answer buttons retain per-sample state; do not connect them to conversation submission. See O01-O08 in the review pack.

Mobile is the primary composition. Up to 560px, all content stacks; controls wrap without truncation; confirmations can occupy full width. Between 561–840px, shell stays one column, example grid may have two columns. Above 840px, a 204px side navigation and 30px gap appear. No separate semantic model at desktop widths. On mobile, bottom navigation exposes Home, Following and Account & privacy. Reserve 96px bottom space and safe-area inset; actions stay in flow so the software keyboard does not cover a sticky submit bar. The header's demo badge moves to its own row on narrow screens.

## Component contract

| Component | Specification / states |
|---|---|
| Primary action | 46px minimum height, descriptive verb; full label wraps; one dominant action per task; disabled action has adjacent explanation |
| Secondary action | White outlined button; same target and focus treatment; no icon-only essential controls |
| Topic card | Entire card is one button; title, saved/needs-detail status, approved description; no nested link/button; saved status never implies active monitoring |
| Status | Text heading + plain explanation; distinguish request, investigation, publication and ongoing checks; no color-only semantics or fabricated percentages |
| Composer | Persistent visible label; original text retained in open-tab state; required nonblank text; explicit submission; 8,000-character request limit matches current application contract |
| Clarification | Fieldset/legend; radio/checkbox semantics match supplied single/multiple constraints; free text and skip only if allowed; no selected default; preserve question identity, original text and option IDs |
| Brief | Title, topic, assessment, publication time, evidence cutoff, current/earlier notice; material limitations before expandable context; source-to-finding context and attribution; unavailable links labelled |
| History | Topic scope, latest first, explicit Load older, terminal end label; retain loaded rows on recoverable page failure; never imply a missing page is the end |
| Conversation | Separate intent selector, message label, evidence-aware response, pending state, cancellation, close/remove confirmations; expired view clears messages/drafts; recheck on focus |
| Consent | Two independent labelled checkboxes, off by default; explain stopping writes versus stopping use; do not optimistic-claim a successful save after an uncertain write |
| Confirmation | Full-page route, heading and consequence before primary action; neutral cancel first; Back behaves like cancel; previous form draft preserved where safe; no modal focus trap needed |
| Notice / error | Polite live announcement for receipt; interruption heading and specific recovery; no stack traces or raw error identifiers in consumer heading; errors should use alert semantics at actual validation boundary |
| Source link | Descriptive title + “opens in new tab”; validate HTTP(S), `noopener noreferrer`; rights/attribution/license/original mapping where allowed; unavailable mapping remains explicit |

## Correction-cycle interaction rules

Skip to content is a focus-only button; it does not change the hash route, resource selection, history or draft. Clarification errors name the missing answer, use an alert inside the labelled fieldset, associate via `aria-describedby`, set invalid state and focus the group. Choice IDs and typed drafts are separate per tracking/question identity; a visible answer-path selector chooses which is submitted. No default answer or old-question selection is applied to a new question.

Topic cards show the actual synthetic capture state, not a boolean approximation. Working, delayed, needs-input and error reopen the same item; a question exists only after a simulated supplied-question event. Brief, source and conversation context show the selected brief title and topic. Brief/thread selection and current-versus-historical need context persist in routes and Back/Forward. Each accepted change makes all prior versions historical; a new current publication is a different synthetic record.

Resource availability is hierarchical and specific: unavailable topic or selected brief blocks its child screens and actions; a conversation viewing grant can end while its parent brief remains available. Attempt revocation is independent of retained published history. Removal clears local active child views without claiming server erasure or a retained-history feature. No source/context/draft is rendered from an unavailable resource. The re-review must challenge direct URLs and stale history, not only visible navigation.

Each topic owns cadence, monitoring status and check history. History reading actions require the exact corresponding available brief/version. New and one-shot topics have no inherited recurring history. Feedback kind and expression are one draft belonging to the exact brief; receipts name that category and brief. See the correction record for acceptance checks and remaining real integration limits.

## Targeted v0.4 interaction rules

Private reading routes require topic/brief/need version; conversation additionally requires thread. Topic-only `#brief/loan` and missing-thread URLs are unavailable, never a request to restore last selection. A non-thread reading route may omit its optional thread suffix only when its topic/brief/version are explicit; a supplied wrong thread is rejected. See the [route policy table](correction-cycle-v0.4.md) for all screen families and malformed input handling.

Conversation validation counts Unicode code points to match the existing application service: feedback 2,000, other modes 8,000. The textarea preserves full input instead of silently truncating it. Visible limit help and an alert are associated with the field; invalid mode switch/submit focuses it. Revalidate on mode switch, safe restore and every submit; native `maxlength` alone is insufficient for prefilled content. Invalid input must not create a turn, success banner or receipt. Editing an invalid draft updates the error without route changes.

Ask/Look further selected on a closed/removed thread carries only its explicit action into the fresh thread for that exact brief. No old draft/turn/consent/grant transfers. Neutral New conversation may default Question. An investigation still requires explicit confirmation and historical context permission where applicable. If text/action changes after opening confirmation, it cannot submit the old request.

## Accessibility and locale design

Bounded R10 addition: final investigation confirmation rechecks Active/execution availability, exact identity/revision, viewing grant, text/mode and historical consent. A changed thread state/revision removes the action and explains that nothing was sent; keep safe unsent text only while viewing is authorized. Restoring eligibility requires a fresh deliberate review, not replay of the old confirmation. Existing loss/removal clearing is unchanged. See [R10 record](correction-r10-v0.5.md); no broader redesign is introduced.

Target WCAG 2.2 AA, not a conformance claim. Semantic header/nav/main/footer, one h1 per screen, Skip to content, labelled forms and native choices. Focus moves to main on route changes; contextual notices are announced politely. In a production implementation preserve control focus during inline status updates instead of rerendering the full page. Expandable context uses native details/summary; critical caveats remain expanded. Targets are at least 44px in intended controls; spacing separates adjacent choices. Reduced motion removes smooth scrolling. DOM order matches mobile reading order.

All essential text must stay selectable and resizeable. Reflow target includes 320 CSS pixels and 200%/400% browser zoom without horizontal document scroll. Zoom, screen-reader speech, switch input, high contrast and touch targets need actual manual verification. Automated assertions and screenshots cannot establish those outcomes.

Locale readiness: separate strings in implementation, plural-aware messages, no string concatenation of translated clauses, `dir=auto` for user/source content and logical CSS properties. Dates must use the user's locale and include an understandable zone where timing matters; date-only evidence must retain date precision. The fixture intentionally pins English + India time to make screenshots reproducible and labels the zone; this is not a universal locale choice. RTL and larger-text controls exercise layout only; no translated language has been validated. Test 30–50% expansion, long email/source titles, non-Latin input, bidirectional mixed text and locale numerals with native speakers before acceptance.

## Usability research plan — not conducted

Recruit 6–8 consenting participants spanning digital confidence, preferred languages, phone/desktop usage and assistive technology. Do not infer ability from age. Use invented tasks and avoid entering real financial/identity data. Obtain consent for observation and optional recording; specify access, retention and deletion before recruitment.

Tasks: explain the landing promise; choose an example and resume it; clarify/save; find a topic brief; explain partial versus inconclusive versus withheld in their own words; inspect source limits; ask versus investigate; pause a check; correct and clear context; recover an interrupted edit; sign out. Include mobile, keyboard and screen-reader sessions. Capture first action, task completion, obstacles, recovery, understanding and confidence; treat time as diagnostic, not a ranking. Report participant counts and observed problems without invented success percentages. Prioritize publication misunderstanding, unintended investigation, inaccessible task completion and privacy confusion; revise and retest those before owner acceptance.
