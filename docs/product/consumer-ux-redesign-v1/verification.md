# Focused author verification — selected landing Option A (v0.7)

**DESIGN CANDIDATE — PENDING OWNER VISUAL REVIEW.** [Decision](landing-option-a-decision.md), [visual pack and before/after comparison](landing-option-a-review.md). This is the selected direction's prototype adaptation, not full design acceptance or production implementation. Stop at owner review.

Run from repository root with existing `web/node_modules` and local Chrome:

```powershell
node --check docs/product/consumer-ux-redesign-v1/prototype/prototype.js
node --check docs/product/consumer-ux-redesign-v1/prototype/check-landing-option-a.cjs
node --check docs/product/consumer-ux-redesign-v1/prototype/onboarding-regressions.cjs
node docs/product/consumer-ux-redesign-v1/prototype/check-landing-option-a.cjs
git diff --check
```

**PASS**, Chrome **156.0.8078.81**, **1440/360/320px**. [Actual results](evidence/v0.7/results.json) record the focused checks and separately reused onboarding compatibility checks. **Zero external HTTP requests and zero JavaScript page errors** in these local prototype browser runs. The read-only public MagicPath reference-source inspection occurred separately; it is not included in that zero-request claim. No provider/model API, paid operation or live application service was used.

Meaningful focused acceptance scenarios:

- Eight stationary topic examples, explicit one-off and ongoing-interest labels, plain hero, own question and demo actions within the first 900px viewport. No auto-rotation or animations. Single h1 and no horizontal document overflow at all widths.
- Native Tab order through hero controls and all eight cards, Enter into gardening, Space on prepared choices, and Skip-to-content preserving the URL while focusing main.
- Existing four-step guest tour with updated owner-selected balcony question, optional prepared light/container focus, meaningful uncertainty, explicitly non-citation source presentation and a prepared follow-up. Back/Forward retains choice. Optional following explanation enables nothing. Home-loan, electric-car and science samples retain exact identity; food/stories remain in the prepared gallery.
- Four draft-only breadth prompts clearly have no prepared answer. Nothing is copied until explicit wording use; existing text is never replaced. Own question does not inherit gardening. Abandoned OTP and successful simulated sign-in preserve the exact editable draft for deliberate review, with no automatic create/research/monitoring.
- The existing onboarding compatibility module continues to exercise all six prepared examples, first/returning/no-brief Home, exact available resources and revocation, sign-out/reload and explicit-only capture. Only its landing-entry expectation and reload headline were adapted to the owner-approved collage. Other assertions remain intact. Its screenshots go to a fresh OS-temp folder, not historical evidence.

The focused runner generates new landing full-page/viewport, gardening-brief and idea-draft captures under `evidence/v0.7/` and a [source/evidence digest manifest](evidence/v0.7/sha256.json). Author inspected desktop and narrow-phone captures. The [preservation check](evidence/v0.7/preservation.json) compares pre-integration guard functions, unchanged correction modules, archived v0.6 verification and all prior evidence against the baseline Git bytes. Original [v0.6 verification](verification-v0.6.md) and evidence remain historical results, not a claim to have rerun that suite on v0.7.

The full 1,717-assertion suite was intentionally **not rerun**, following the owner's focused visual-integration scope. Its future output path is `evidence/v0.7-full/`, so an optional later run cannot overwrite v0.6. No application Ruff/mypy/pytest/Vitest/TypeScript, PostgreSQL/Dapr, Foundation or fresh-clone check is claimed. No independent acceptance, real concurrency/authorization, retention, financial admission, live source rights, actual IAM #143, persistent draft/session, AT/switch/high-contrast/zoom/device/locale or participant-usability outcome is established by this fixture.

No production `web/`, `src/`, backend, IAM, admin, config, dependency or migration changed. No production data, deployment or merge. R01–R09 prior closures and R10's bounded behavioral PASS/provenance limitation remain unchanged; this pass does not reopen or certify them. Owner visual review is the next step.
