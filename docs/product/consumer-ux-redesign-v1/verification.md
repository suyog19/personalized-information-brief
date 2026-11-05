# Designer verification — bounded R10 candidate v0.5

**DESIGN CANDIDATE — PENDING INDEPENDENT RE-REVIEW AND OWNER APPROVAL.**

5 November 2026. Author QA for [owner assignment](https://github.com/suyog19/personalized-information-brief/issues/140#issuecomment-6655679891), addressing only R10 from [independent v0.4 review](https://github.com/suyog19/personalized-information-brief/issues/141#issuecomment-6655577347). R01–R09 remain closed within that review's synthetic prototype scope. No independent verdict or owner acceptance is claimed here. The immutable new SHA is recorded in PR #142 and the #140/#141 handoff.

## Reproduction and commands

With the existing `web/node_modules`, local Chrome and original Git object, from repository root:

```powershell
node --check docs/product/consumer-ux-redesign-v1/prototype/prototype.js
node --check docs/product/consumer-ux-redesign-v1/prototype/check-prototype.cjs
node --check docs/product/consumer-ux-redesign-v1/prototype/r10-regressions.cjs
node docs/product/consumer-ux-redesign-v1/prototype/r10-regressions.cjs --record
node docs/product/consumer-ux-redesign-v1/prototype/check-prototype.cjs
git diff --check
```

The standalone R10 script extracts immutable v0.4 Git bytes at `9773ed1f0fa0d54e80de4058160bf700de43c8ae` into a checked OS temp directory, reproduces all three stale-state failures at all three widths, and removes only that temporary directory. No installs or service calls. [Before report](evidence/v0.5/r10-before.json): nine traces of one finding, 11 assertions, zero external requests/page errors.

## Corrected-candidate results

- **1,532 browser assertions PASS = 185 original + 605 correction + 548 targeted v0.4 + 194 focused R10**, Chrome **156.0.8078.81**, widths **1440, 360, 320**. All previous 1,338 assertions and their expectations retained. [Combined results](evidence/v0.5/browser-results.json).
- R10 group verifies Closed / Execution unavailable / In progress after confirmation, immediate removal of stale eligibility, redelivery of the old DOM action, no new turn/receipt or state overwrite, safe draft recovery, restoration to Active still requiring fresh review, and exactly one valid renewed request.
- Direct negatives preserve Removed / Expired / Revoked / brief loss / topic loss clearing. Positive historical investigation still requires explicit consent; repeated confirmation cannot create another turn. Existing suites retain exact cross-resource identity, text/mode limits, navigation, input preservation and monitoring history checks.
- Syntax, whitespace, all 46 journey IDs exactly once, local Markdown targets, no network/persistent-storage APIs, all 22 wireframe compositions, reflow/single-heading/RTL/expanded-text checks pass. Static checks are separate from the assertion count.
- **Zero external HTTP requests and zero JavaScript page errors.** Source/evidence SHA-256 manifest: [hashes](evidence/v0.5/sha256.json). New evidence is isolated to v0.5; prior evidence remains unchanged. [Prior verification](verification-v0.4.md) is archived unchanged.

The [R10 correction record](correction-r10-v0.5.md) maps root cause, correction, tests and limitations. The first mobile reproduction probe was intercepted by fixed navigation; it now redelivers the stale DOM event without pointer-layout dependence. An initial after-run probe incorrectly searched page text for a textarea value; it now checks the actual input value. Neither test-tool issue was treated as a candidate defect. The complete suite was rerun after corrections.

## Visual inspection and limits

Author inspected blocked-confirmation captures at [1440](evidence/v0.5/r10-blocked-1440.png) and [320](evidence/v0.5/r10-blocked-320.png): truthful closed-state explanation, safe question text, no confirmation action, readable wrapping and a return control. A [360 capture](evidence/v0.5/r10-blocked-360.png) is also recorded. Full-page mobile screenshots place fixed navigation at the viewport boundary; they do not establish physical-device or keyboard usability.

This is an in-memory synthetic fixture, not proof of server authorization, actual concurrency, durable idempotency, revision conflict handling, retention, real API/IAM, financial admission or provider behavior. No paid/provider operation, production data, backend/admin/IAM change, deployment or merge. Real #143 session integration and security gates remain separate. No participant usability study, screen-reader speech, switch input, high-contrast/zoom, touch keyboard, Safari/Firefox or translation validation is claimed. Application Ruff/mypy/pytest/Vitest/TypeScript, PostgreSQL/Dapr, Foundation and fresh-clone readiness suites were not run for this prototype-only correction.

## Bounded handoff

Ready to request separate **R10 verification and directly impacted regressions only**, under #141. Preserve R01–R09 closure unless contrary evidence appears. Critical new evidence must be visible; noncritical polish belongs in the product/implementation backlog. After that check, stop prototype iteration and move to owner-led hands-on product/visual UX review of first-time understanding, navigation, trust, readability, clarity and mobile use. Keep #142 draft/unmerged. This is not acceptance or production implementation approval.
