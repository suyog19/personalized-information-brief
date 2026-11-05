# UX Engineer — Prototype Guide, Wireframes & Coverage (Candidate v0.1)

**Status:** UX Engineer first design candidate; **not owner-approved, not independently reviewed, not usability-tested, and not implementation-ready**.
**Date:** 2026-11-05.
**Prototype:** [Open HTML source](./prototype/index.html) — save/open locally in a browser. No network/API calls and no actual login or investigation. Invented examples only.
**Branch:** \`design/consumer-ux-v1-discovery\`.
**Candidate identity:** use the branch's current commit SHA when requesting review; update here when frozen.

## Intended experience in one sentence

> “Tell us what matters to you. Read what we found. Ask more when you need to.”

Avoid chatbot-first chat transcripts or dashboard-first metrics. The user cares about useful information, not the system's internal work.

## Navigation

| Destination | Job | Primary action | Secondary |
|---|---|---|---|
| Landing | Understand value | Get started | Select example |
| Home | Ask or follow | Free-text composer | Return to recent updates |
| Following | Manage existing interests | Open an interest | Create another |
| Topic detail | See understanding and status | Read latest result / answer needed question | Change, pause/resume/finish/remove |
| Updates | See published findings | Open readable brief | Navigate to topic / older version |
| Brief | Understand answer and evidence | Read summary/qualifications/sources | Ask, investigate further, feedback |
| Account & privacy | Own stored context | Learning/use permissions | Review/correct/remove, sign out |

"Updates" is a *consumer IA proposal*, **not proof** of a backend-wide feed. Current source has topic-scoped briefs; aggregated authorized read still requires architecture/product decision.

## Low-fidelity wireframes (responsive mental model)

### Anonymous landing

\`\`\`text
┌────────────────────────────────────────────────────┐
│ ✳ Your brief                                 Sign in│
├────────────────────────────────────────────────────┤
│ Stay informed. Understand more.                    │
│ What you care about, without the noise.            │
│ [ Get started ]                                    │
│                                                    │
│ What could you explore?                            │
│ ┌──────────────┐ ┌─────────────┐ ┌─────────────┐   │
│ │Stay informed │ │Follow things│ │Understand   │   │
│ │loan rates    │ │cultural     │ │gardening    │   │
│ └──────────────┘ └─────────────┘ └─────────────┘   │
│ Summary · sources · uncertainties · follow-ups     │
└────────────────────────────────────────────────────┘
\`\`\`

On mobile: cards stack; one clear Get started; no active composer for anonymous unauthenticated work. Example selection should carry a draft into sign-in without starting paid execution.

### Home / returning

\`\`\`text
┌───────────────────────────────────────────────────┐
│ Home · Following · Updates · Account               │
│ What would you like to know?                      │
│ ┌───────────────────────────────────────────────┐ │
│ │ What would you like to know or follow?        │ │
│ │ Describe it in your own words…                │ │
│ │                                    Continue → │ │
│ └───────────────────────────────────────────────┘ │
│ Prompt examples                                    │
│                                                    │
│ Next useful update (if authorized and available)   │
│ ┌───────────────────────────────────────────────┐ │
│ │ Title · evidence snapshot · Read →            │ │
│ └───────────────────────────────────────────────┘ │
│ Things you follow →                                │
└───────────────────────────────────────────────────┘
\`\`\`

If a clarification is pending, elevate that above older updates. Do not show fabricated “recent” data: initial prototype explicitly labels its cards synthetic.

### Topic detail + reading

\`\`\`text
┌───────────────────────────────────────────────────┐
│ ← Following                                       │
│ Topic title                            [Status]    │
│ What we understood                                │
│ [Change this request]                             │
│                                                   │
│ Keeping up with this (only when really active)     │
│ Next check when supported   [Pause] [Finish]       │
│                                                   │
│ Latest update                                     │
│ Headline / summary / date                         │
│ [Read the brief]                                  │
└───────────────────────────────────────────────────┘

┌───────────────────────────────────────────────────┐
│ ← Updates                                         │
│ Headline                           [Partial/Full]  │
│ Published date · evidence-checked-through date     │
│                                                   │
│ In brief (short, readable)                        │
│ Important findings                                │
│ What is still uncertain (always shown if material)│
│ [Sources and how to check them ▾]                 │
│ [More explanation ▾]                              │
│                                                   │
│ Ask about this / Look further / Give feedback     │
└───────────────────────────────────────────────────┘
\`\`\`

On phone: same sections stack; controls remain large and labelled.

### Account

\`\`\`text
┌───────────────────────────────────────────────────┐
│ Account & privacy                                 │
│ Personalization                                   │
│ [ ] Remember useful context                       │
│ [ ] Use remembered context                        │
│                                                   │
│ What is remembered → review/correct/remove         │
│ Account                                           │
│ Sign out                                          │
└───────────────────────────────────────────────────┘
\`\`\`

## Visual/interaction system (candidate, not final brand)

- Editorial, gentle, calm: warm off-white background, white content panels, deep green-charcoal type and forest-green primary actions. No robot motifs, gratuitous AI sparkles or KPI dashboards.
- Type: system UI font; desktop headline 2–3rem; body 1rem/1.55; line length constrained; headings by semantics; descriptive labels always visible.
- Layout: ~1220px maximum shell, ~850px content, cards 16–22px padding. Desktop side navigation; mobile bottom navigation. On mobile, 1-column content and ~46px+ buttons.
- States: neutral outlined status labels with explanatory text; color is not the only status indicator. Focus outline intentionally visible; reduced-motion respected.
- Useful interaction: one clear primary action per view, discoverable secondary buttons; progressive details for long findings, but material uncertainty visible.
- The prototype is a self-contained HTML/CSS/JS **design fixture** under docs. It has no production dependencies, authentication, backend, session persistence, ingestion, external requests or paid calls.

## Synthetic prototype paths that can currently be clicked

| Representative journeys | Prototype path | Completeness |
|---|---|---|
| J01/J03 | Landing → select example → demo login | Demonstrates candidate flow; no real IAM |
| J02 | Enter email → mock code → simulated sign-in | Visual only; no real OTP |
| J05–J08 | Home → request → clarification → save | Interactive local draft and local Following item |
| J10–J13 | Following → detail → edit / remove | Interactive demo state |
| J19–J24, J25 | Updates → sample full or partial brief | Illustrative; real aggregated endpoint missing; source references not real |
| J26–J30 | Brief → follow-up or feedback | Simulated acknowledgment; no conversation model |
| J31–J34 | Topic detail → pause/resume/finish | Only sample local state, no schedule |
| J36–J40 | Account → independent toggles → knowledge example → sign out | Simulated local state |
| J43 | Compact mobile layout, labels, focus states | Code-level initial intent, **not audited** |

## Still-to-design P0 states (review blockers)

These are **explicit gaps**, not implicitly accepted omissions:
1. J09/J14–J18/J22: full research progress, failure, cancel, rerun eligible, withheld vs inconclusive vs no published result, conditional access.
2. J21/J23: sample truly inconclusive brief, old-version notice and honest absence of sources.
3. J26–J29: detailed conversation lifecycle (active, expired grant, cancel/close/remove, feedback vs new investigation).
4. J31–J35: admin-wide recurrence disabled, blocked/unsupported/expired schedule, historical monitoring timeline, next-check meaning.
5. J38–J39: knowledge correction and deletion confirmations, asynchronous review and retention caveats.
6. J04/J41: 30-day session is a backend/IAM+secure browser-transport task; **cannot** be demonstrated as real by this synthetic demo.
7. J42: explicit network, 401, 403, 404, 409, 429, 5xx recovery screens and stale-edit handling.
8. J43: independent accessibility audit, keyboard/screen reader/400% zoom tests, localization/reflow testing.
9. J25: a cross-topic updates list is a **proposal**; ensure owner approves API scope or defer this navigation before implementation.

Senior reviewer should not issue ACCEPT until the above P0 gaps are designed/prototyped, or the owner explicitly authorizes documented deferrals.

## Proposed real usability study (not conducted)

Recruit ~6–8 people with varied **digital confidence, age ranges, languages and mobile/desktop habits**, using consented synthetic tasks; do not infer skills from demographic characteristics. Include keyboard/screen reader participants and participants who prefer regional languages where available.

Tasks: understand value; use an example; clarify a request; find a recent update; distinguish partial vs withheld; inspect source evidence; pause monitoring; correct remembered information; sign out and return.

Measure task completion, confusion points, first-click location, time only where useful, explanations in users' own words, recovery behavior and confidence in sources. Discuss privacy tradeoffs. No fabricated success percentages.

## Decision register (owner/security/API pending)

D1. Proposed cross-topic Updates feed: approve server-side authorized aggregate read or defer global nav.
D2. 30-day retention: **reuse existing Platform IAM 30-day default server session**, with narrowly scoped secure browser cookie bridge, verify actual deployed TTL, cookie and CSRF design; do not copy website sessionStorage.
D3. Separate user/admin UI builds: target \`apps/user-web\` + \`apps/admin-web\`, shared pure transport contracts only.
D4. Brand: working UI text “Your brief” is a placeholder. Product-facing brand must be approved separately; avoid premature rebranding.
D5. Decide whether the global Home requires an aggregated lightweight read, or whether existing owner-scoped list plus conditional latest-brief read is sufficient; avoid N+1 and extra model calls.
D6. Clarify copy/notification expectations: in-app published briefs supported; no blanket promise of emails/push/predictive monitoring.

## Explicit handoff

Proceed from this initial candidate to high-risk state prototypes and coverage completion, then freeze exact revision, request a **separate Senior UX Engineer** review according to [charter](./senior-ux-review-charter.md). No self-certification and no implementation merge.
