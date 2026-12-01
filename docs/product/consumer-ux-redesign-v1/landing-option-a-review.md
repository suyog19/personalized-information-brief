# Selected Option A — owner visual review

**DESIGN CANDIDATE — PENDING OWNER VISUAL REVIEW.** [Owner selection, comment 6657355330](https://github.com/suyog19/personalized-information-brief/issues/144#issuecomment-6657355330) and the [integration decision](landing-option-a-decision.md) authorize this focused adaptation, not production implementation or full UX acceptance. Baseline: `49b2d8d1414713450ffb75cf3508c4022e2010c8`; the working prototype at that commit is the v0.6 design. The new immutable SHA is recorded in PR #142 and the Issue #144 handoff.

## See and click

Open [the main prototype](prototype/index.html) locally with its adjacent files. [Side-by-side before/after comparison](landing-option-a-comparison.html) shows the full landing at all three widths; the prior v0.6 images remain untouched.

| Width | Before: three entry cards | After: static breadth-first collage | After: first viewport |
|---|---|---|---|
| 1440 | [v0.6](evidence/v0.6/onboarding-landing-1440.png) | [selected adaptation](evidence/v0.7/landing-option-a-1440.png) | [900px height](evidence/v0.7/landing-option-a-viewport-1440.png) |
| 360 | [v0.6](evidence/v0.6/onboarding-landing-360.png) | [selected adaptation](evidence/v0.7/landing-option-a-360.png) | [900px height](evidence/v0.7/landing-option-a-viewport-360.png) |
| 320 | [v0.6](evidence/v0.6/onboarding-landing-320.png) | [selected adaptation](evidence/v0.7/landing-option-a-320.png) | [900px height](evidence/v0.7/landing-option-a-viewport-320.png) |

Supporting captures: the updated illustrative gardening brief at [1440](evidence/v0.7/gardening-brief-1440.png) / [360](evidence/v0.7/gardening-brief-360.png), and [a draft-only inspiration at 360](evidence/v0.7/inspiration-draft-360.png).

Click **See how PIB works** → sample gardening request → **See what PIB understood** → optional prepared light/container focus → **See the sample brief** → **Explore a sample follow-up**. The existing optional following explanation remains separate and shows no active checks. The tour is anonymous, deterministic, four steps and skippable. Its default question now matches the owner-approved balcony-vegetable wording; that exact update was missing from v0.6 despite the intervening owner decision. The mechanism is retained, not replaced with the MagicPath modal.

**Ask my own question** opens the existing editable composer, blank unless the visitor already has an unsent draft. It never copies the gardening example. Existing open-tab draft → simulated OTP → editable Home → deliberate Continue is preserved. Back, exit, alternate examples, Home revisit and reload semantics remain intact.

## What was adapted

- The [selected MagicPath concept](https://designs.magicpath.ai/v1/crisp-moon-3901) supplied the editorial sans/serif contrast, green/cream palette, rounded stationary pastel cards, explicit one-off/following labels and a contained guided-demo band. The live browser host and web reader could not render the reference; its public HTML, component source and CSS were inspected read-only. No claim of a pixel-for-pixel visual match. No vendor code, scripts, telemetry, external fonts, dependencies or modal were transplanted.
- Plain hero: **Understand a question. Follow what matters.** Both value modes are stated before the collage. Own question and tour actions precede the cards at desktop and phone widths. The working “Your brief” brand is retained; no branding decision is inferred.
- Eight examples span everyday life, money, learning/career, culture, science, technology, travel and non-diagnostic wellbeing information. Four columns on wide desktop, two at intermediate widths, one below 560px. All eight remain stationary and visible in the document; no carousel, rotation, hover movement or motion dependency.
- Gardening, home loans, science and electric cars link to exact existing prepared samples. Food and stories remain in **Browse all prepared examples**. The gardening tour is one entry among many, not a niche hero identity.
- Four new breadth prompts are explicitly **Draft an idea**, not fabricated prepared answers. They open the existing composer with a selectable suggestion. Only **Use this wording in my draft** inserts it, only when the draft is empty; a nonempty draft is kept and the insertion action is absent. The normal sign-in/review boundary still applies. Culture's “Follow over time” describes an interest, not support, an active schedule or notifications. Every inspiration disclaims support/advice/check guarantees.

## Focused verification

Run `node docs/product/consumer-ux-redesign-v1/prototype/check-landing-option-a.cjs` from repository root, using the existing local Chrome and `web/node_modules`. [Results](evidence/v0.7/results.json), [source/evidence hashes](evidence/v0.7/sha256.json), [current verification](verification.md).

At **1440/360/320px**, focused scenarios cover eight cards and both modes; own/tour actions within the 900px viewport; native Tab order, Enter, Space and focus-only Skip; one heading and no horizontal overflow; the four-step garden tour, retained choice and exact alternate samples; all four draft-only ideas; existing-draft non-overwrite; abandoned OTP and exact draft restoration. The existing onboarding compatibility module also checks the six samples, first/returning/no-brief Home, authorized resources, sign-out/reload and deliberate-only capture. Its captures are written to a separate OS-temp folder, not over historical evidence.

Only the expected landing copy/entry assertion in the onboarding test was adapted from three entry choices to eight static cards with both modes. Its remaining checks are preserved. Existing R01–R07, v0.4 and R10 regression modules are unchanged. The correction guard functions are compared against the pre-integration Git bytes separately. This is proportionate compatibility evidence, not renewed independent closure or a broad review. The full 1,717-assertion suite, real application/integration/Foundation suites and real AT/device/localization/usability work are not claimed run. A future optional full-run output is isolated to `evidence/v0.7-full/`, preserving v0.6 evidence.

Author inspected desktop and narrow-phone landing captures, the updated brief and idea-draft boundary. Screenshots blur the active element and reset scroll to the top; keyboard operation is checked separately. HTTP blocking applies to prototype browser tests; the earlier read-only reference-source download is not included in the prototype's zero-request claim. No real API/IAM/provider/model call, paid operation, production code, deployment or merge.

## Owner visual questions — stop here

1. Does the plain two-mode hero plus breadth collage communicate usefulness beyond gardening? Confirm the retained working brand and editorial type treatment.
2. Is the eight-card single-column phone layout readable at the desired density? It deliberately trades vertical length for readable, stationary examples; own/tour actions remain above it.
3. Are **Prepared sample** versus **Draft an idea** clear enough, and does the balcony brief demonstrate useful value without implying a real assessment or monitoring?

Prior API/IAM #143, financial/publication/retention authority, source rights, actual draft recovery, AT/zoom/locales/devices and participant-usability gates remain separate. No new backend capability, global feed, medical advice or supported-monitoring promise is introduced. Keep #142 draft/unmerged. No new unrestricted review loop or implementation starts here.
