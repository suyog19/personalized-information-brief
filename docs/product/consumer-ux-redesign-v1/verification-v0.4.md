# Designer verification — targeted correction candidate v0.4

**DESIGN CANDIDATE — PENDING INDEPENDENT RE-REVIEW AND OWNER APPROVAL.**

5 November 2026. Author QA responding to [independent targeted REVISE](https://github.com/suyog19/personalized-information-brief/issues/141#issuecomment-6654967243) for `6bda8a12e0acd1b3c4d36668c07bb28195c1e513`; not an independent verdict. That reviewer closed R01/R03–R07 within prototype scope. This cycle preserves those dispositions and targets R02/R08/R09. New immutable SHA is linked in PR #142 and #140/#141; no self-approval or implementation authority is granted.

## Commands and environment

From repository root with existing `web/node_modules`, local Chrome and the original Git object available:

```powershell
node --check docs/product/consumer-ux-redesign-v1/prototype/prototype.js
node --check docs/product/consumer-ux-redesign-v1/prototype/check-prototype.cjs
node --check docs/product/consumer-ux-redesign-v1/prototype/correction-regressions.cjs
node --check docs/product/consumer-ux-redesign-v1/prototype/targeted-regressions-v0.4.cjs
node --check docs/product/consumer-ux-redesign-v1/prototype/reproduce-v0.3.cjs
node docs/product/consumer-ux-redesign-v1/prototype/reproduce-v0.3.cjs --record
node docs/product/consumer-ux-redesign-v1/prototype/check-prototype.cjs
git diff --check
```

No package install or external service is needed. The before script extracts exact original Git bytes into a checked OS temp directory, runs browser fixtures and removes only that directory. `--record` writes the new v0.4 before JSON. The complete runner retains the original and v0.3 suites, adds the targeted suite and writes only `evidence/v0.4/` results/screenshots/digests. Original v0.2/v0.3 evidence is preserved. The prototype itself remains local HTML/CSS/JS without test dependencies, API calls or persistent browser storage.

## Results

- Before: **R02/R08/R09 reproduced at 1440/360/320**, nine finding/width groups. Five adverse observations repeat across three widths; these remain three findings. Zero external HTTP requests and page errors. [Original v0.3 reproduction](evidence/v0.4/v0.3-reproduction.json).
- After: **1,338 browser assertions PASS = 185 original + 605 v0.3 + 548 v0.4**, Chrome **156.0.8078.81**, 1440/360/320 CSS-pixel widths. All **790 prior assertions retained**, with no new changed expectations. Original seven groups run at all widths plus three new groups at all widths. Zero external HTTP requests and JavaScript page errors. [Combined results](evidence/v0.4/browser-results.json).
- New named groups: `UX-R02-strict-routes`, `UX-R08-mode-length`, `UX-R09-entry-action` in [targeted-regressions-v0.4.cjs](prototype/targeted-regressions-v0.4.cjs). Each uses user-visible input/navigation and separate browser contexts, not test-only state mutation.
- Syntax and whitespace pass. Static checks validate all 46 journey IDs exactly once, local Markdown targets and no network/persistent-storage API calls in prototype JS. Source/evidence SHA-256 digests recorded in [manifest](evidence/v0.4/sha256.json); static checks are separate from the browser assertion count.
- All 22 desktop/mobile wireframe compositions render; original single-h1/reflow/RTL/expanded-text checks and new adverse-sequence reflow checks remain.

The first targeted test run exposed a previous success banner remaining after an invalid mode switch; the implementation clears that stale receipt when input/action changes or validation fails, then the complete suite was rerun. This is designer correction history, not a fabricated independent acceptance.

## What the new checks establish

R02 tests the same missing-identity URL after selecting different briefs/threads, 33 malformed/missing/wrong-context variants, exact valid resource routes, drafts and Back/Forward. Required resource identities are explicit and validated before restoring selection; no inferred version or last-thread fallback. Non-thread reading screens can omit only their optional thread suffix when topic/brief/version are explicit; a provided wrong thread is rejected.

R08 exercises feedback at 2,000/2,001/2,500, Question↔Feedback, inline associated error/focus, complete text/mode retention, keyboard/form submission, Back/offline restore, isolated briefs/threads, explicit 8,000 limits for Question/Investigate and Unicode code-point counting. Invalid submission creates no new turn, receipt or success. Text is never silently truncated.

R09 exercises closed/removed × Ask/Look further × current/historical context. New thread retains the explicit action, carries no old draft/turns/consent, and still requires historical permission and investigation confirmation. Neutral creation may default Question. Changing text/action invalidates an old confirmation; resource revocation prevents its action.

The [correction record](correction-cycle-v0.4.md) contains root causes, before/after traces, route policy, exact test mapping and remaining limits. [Archived v0.3 verification](verification-v0.3.md), prior correction records, independent reports and all old screenshots/results/digests remain historical evidence unchanged. They are not retroactively labelled accepted.

## Visual inspection

Author inspected current feedback-limit captures at desktop and mobile widths, with complete text retained in the scrollable textarea, visible limit/alert and readable wrapping. Existing Home, historical brief, monitoring/global OFF, privacy, choice-error and atlas captures are generated under v0.4; semantic content and navigation direction remain Tell → Discover → Explore. These are designer visual checks, not participant usability research or AT certification.

| View | Evidence |
|---|---|
| Feedback length error | [1440](evidence/v0.4/feedback-limit-1440.png), [360](evidence/v0.4/feedback-limit-360.png), [320](evidence/v0.4/feedback-limit-320.png) |
| Historical brief | [1440](evidence/v0.4/brief-1440.png), [360](evidence/v0.4/brief-360.png) |
| Choice error | [1440](evidence/v0.4/choice-error-1440.png), [320](evidence/v0.4/choice-error-320.png) |
| Atlas | [22-pair HTML](prototype/wireframes.html), [capture](evidence/v0.4/wireframes-1440.png) |

Full-page mobile captures place fixed bottom navigation at the original 1,000px viewport boundary; content remains scrollable. They do not establish physical-device or virtual-keyboard usability.

## Remaining limits

No live API/IAM, provider/model/semantic evaluation, real OTP/source/license/rights/financial admission or production data was used. Route and grant fixtures do not prove server ownership, retention, revocation, durable idempotency or real interrupted-write recovery. No paid operation, deployment, migration, application/admin/backend/IAM change or merge.

#143 existing-session secure browser bridge/deployed TTL/CSRF/TLS/restart/day 1/29/30/cross-tab logout remains separate. So do aggregate Updates decision, unknown-create/reload draft policy, separate user/admin builds and version skew. No new session issuer/store or product capability is proposed here.

Actual screen-reader speech/switch/high-contrast/200% or 400% browser zoom/touch keyboards/Safari/Firefox/translations/native-speaker or participant studies remain unvalidated. Focus/error semantics and layout fixtures are partial checks only. No application Ruff/mypy/pytest/Vitest/TypeScript/PostgreSQL/Dapr/full application browser/Foundation or fresh-clone readiness evidence is claimed; design/prototype files only changed.

Ready to request independent targeted re-review of R02/R08/R09 and preservation of previously closed findings against the new immutable commit. Keep #141 open and #142 draft/unmerged. Owner design approval remains separate; do not begin implementation.
