# Consumer design system — candidate v0.2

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

## Accessibility and locale design

Target WCAG 2.2 AA, not a conformance claim. Semantic header/nav/main/footer, one h1 per screen, Skip to content, labelled forms and native choices. Focus moves to main on route changes; contextual notices are announced politely. In a production implementation preserve control focus during inline status updates instead of rerendering the full page. Expandable context uses native details/summary; critical caveats remain expanded. Targets are at least 44px in intended controls; spacing separates adjacent choices. Reduced motion removes smooth scrolling. DOM order matches mobile reading order.

All essential text must stay selectable and resizeable. Reflow target includes 320 CSS pixels and 200%/400% browser zoom without horizontal document scroll. Zoom, screen-reader speech, switch input, high contrast and touch targets need actual manual verification. Automated assertions and screenshots cannot establish those outcomes.

Locale readiness: separate strings in implementation, plural-aware messages, no string concatenation of translated clauses, `dir=auto` for user/source content and logical CSS properties. Dates must use the user's locale and include an understandable zone where timing matters; date-only evidence must retain date precision. The fixture intentionally pins English + India time to make screenshots reproducible and labels the zone; this is not a universal locale choice. RTL and larger-text controls exercise layout only; no translated language has been validated. Test 30–50% expansion, long email/source titles, non-Latin input, bidirectional mixed text and locale numerals with native speakers before acceptance.

## Usability research plan — not conducted

Recruit 6–8 consenting participants spanning digital confidence, preferred languages, phone/desktop usage and assistive technology. Do not infer ability from age. Use invented tasks and avoid entering real financial/identity data. Obtain consent for observation and optional recording; specify access, retention and deletion before recruitment.

Tasks: explain the landing promise; choose an example and resume it; clarify/save; find a topic brief; explain partial versus inconclusive versus withheld in their own words; inspect source limits; ask versus investigate; pause a check; correct and clear context; recover an interrupted edit; sign out. Include mobile, keyboard and screen-reader sessions. Capture first action, task completion, obstacles, recovery, understanding and confidence; treat time as diagnostic, not a ranking. Report participant counts and observed problems without invented success percentages. Prioritize publication misunderstanding, unintended investigation, inaccessible task completion and privacy confusion; revise and retest those before owner acceptance.
