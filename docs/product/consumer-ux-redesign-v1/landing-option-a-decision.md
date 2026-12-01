# PIB Consumer Landing — Owner Decision: Option A

**Decision:** SELECTED for the next PIB consumer **design integration** (owner, 5 November 2026). This decision approves the visual direction, **not** production implementation, a PR merge, or the complete UX specification.

## Selected concept

**Option A — Static Topic Collage**

- Editable MagicPath preview: https://designs.magicpath.ai/v1/crisp-moon-3901
- MagicPath project: https://www.magicpath.ai/files/469057084592369664
- Rejected as primary landing direction: Option B (rotating highlight), retained only as an alternative. Do not automatically rotate or animate topics in the selected version.
- Design baseline in PIB Draft PR #142 before this decision: `b98bbbee4de6deb47e5b0b12c44a1bad31554f6c`.

## Why this direction

- A static, immediately visible collection of diverse topics conveys PIB's general-purpose usefulness more clearly than a single gardening hero or a rotating featured subject.
- Calm editorial typography and simple, stationary cards are appropriate for visitors with varying levels of digital confidence and different devices.
- A one-time question and an interest followed over time should both be represented in the collage.
- **Balcony gardening is the prepared walkthrough, not PIB's identity or an exclusive feature.**

## Adaptation requirements — for the existing PIB UX prototype

1. **Hero:** Use welcoming, plain-language copy that immediately states the product value: understand questions and stay informed about interests. Avoid poetic but vague language as the sole explanation; avoid universal claims such as “anything”.
2. **Static topic collage:** Show 6–8 curated prompts across everyday life, learning/career, money, culture, science, technology, travel and wellbeing information. Mix “explore once” and “follow over time” labels. The collage should look like examples, **not a mandatory subject-category picker**.
3. **Featured demonstration:** Keep the already approved, anonymous, deterministic balcony-gardening guided experience from Issue #144. Present it as one of many examples, with a clear “See how PIB works” entry.
4. **Actions:** “Try an example” and “Ask my own question” / “Start with my own request” must both remain easy to find, especially on a 320–360px screen. Choosing an example never starts research or saves a real request by itself.
5. **Preserve existing UX:** The user-journey contract and all R01–R10 corrections are authoritative. Do not replace the v0.6 working onboarding logic with the MagicPath example modal or strip out guest-to-OTP draft handoff.
6. **Responsive/accessibility:** Mobile-first single-column cards; desktop collage in a scan-friendly grid. Adequate focus, contrast, readable text, larger controls, static reduced-motion fallback (no auto-rotation), keyboard navigation and clear sample labeling.
7. **Content fidelity:** Sample findings are preauthored and unmistakably illustrative. Do not fabricate citations or make claims that monitoring/notifications are operating. No API/LLM/provider/paid calls for onboarding.

## Next design-only handoff

Codex UX Engineer should **adapt the selected Option A creative direction into the existing** `docs/product/consumer-ux-redesign-v1/prototype/` experience, not copy an isolated MagicPath component into the production React application. Retain the v0.6 pathways for anonymous sample, clarification, sample brief/follow-up, deliberate draft sign-in, first-time Home and returning Home.

Deliver a focused visual pack: updated landing at 1440/360/320, comparison to v0.6, a brief note on which Option A elements were adapted, and targeted interactions (example selection, skip, tour, own draft/OTP handoff). Run proportionate regression checks; avoid another broad prototype QA loop. Stop for owner-led visual review.

**Guardrails:** No production `web/` or `src/` changes, backend/IAM/admin changes, deployment, PR merge, new API, paid calls, or automatic execution. PR #142 stays draft; #143 and real accessibility/usability/locale validation remain separate gates.
