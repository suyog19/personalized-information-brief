# Author verification — example-led onboarding v0.6

**DESIGN CANDIDATE — PENDING OWNER VISUAL/PRODUCT REVIEW.** Issue #144 approves the onboarding concept, not these final screens or production implementation. No new broad independent review is requested. [Visual pack, walkthrough, O01–O08 matrix and four owner decisions](onboarding-v0.6.md).

## Commands and results

From repository root, using existing `web/node_modules` and local Chrome:

```powershell
node --check docs/product/consumer-ux-redesign-v1/prototype/prototype.js
node --check docs/product/consumer-ux-redesign-v1/prototype/check-prototype.cjs
node --check docs/product/consumer-ux-redesign-v1/prototype/onboarding-regressions.cjs
node docs/product/consumer-ux-redesign-v1/prototype/check-prototype.cjs
git diff --check
```

**PASS: 1,717 browser assertions = 185 baseline + 605 correction + 548 v0.4 + 194 R10 + 185 onboarding**, Chrome **156.0.8078.81**, at **1440/360/320px**. **Zero external HTTP requests and JavaScript page errors.** [Actual combined results](evidence/v0.6/browser-results.json); [source/evidence SHA-256 manifest](evidence/v0.6/sha256.json).

The existing R01–R07, v0.4 R02/R08/R09 and R10 modules are unchanged. The original runner's initial example→immediate-login sequence is intentionally replaced by a user-entered own-interest draft→sign-in sequence: the approved concept now allows samples before authentication, and forbids blindly making an example a real request. Its exact draft-preservation assertion remains. The atlas count intentionally rises from 22 to 30 compositions. No state/privacy/admission expectation was weakened. All prior verification/evidence files remain historical and unchanged; [v0.5 verification archived byte-identically](verification-v0.5.md).

New acceptance scenarios in [onboarding-regressions.cjs](prototype/onboarding-regressions.cjs):

- Guest can finish all six finite prepared examples without authentication, with optional focus, visible partial/uncertainty/source-placeholder labels and deterministic follow-up. No real citations or external source links. Prepared radio/answer controls work with Space/Enter; one h1 and narrow reflow checks apply.
- Exact sample selection survives browser Back/Forward and remains isolated from other examples. Own-interest composer starts blank and preserves the user's full draft across leaving email/code, trying another sample, sign-in and How PIB works revisit.
- Only explicit Continue on signed-in Home creates capture. Sign-in starts no research or monitoring. Recurring explanation states no active checks and no alerts/email/push promise. Signing out and Back do not reveal a protected request; reload restores neither draft nor session.
- Returning Home opens the exact authorized topic/brief, suppresses revoked briefs and unavailable topics, supplies a same-topic available alternative, and shows a truthful no-brief state. The start-new shortcut focuses the composer without navigation. Empty-account Home shows first-task guidance and sample revisit; no telemetry-based new-user inference.
- Existing bounded state/resource/draft/monitor-history and R10 stale-admission regressions run as compatibility checks, not a new review/discovery campaign.

The suite also validates local Markdown targets, all 46 original journey IDs exactly once, no network/persistent-storage APIs, original reflow/RTL/expanded-text checks and the 30-pair atlas. Static checks are separate from browser assertion counts. All new captures/results are isolated to `evidence/v0.6/`.

## Author visual check and limitations

Author inspected new landing, sample brief and both Home layouts at desktop/mobile sizes. Three entry cards become a single stack; a skip action precedes them. Samples have a bounded reading column and no signed-in navigation. Safe own-draft copy and sample/real boundaries remain visible. The full [visual pack](onboarding-v0.6.md) includes request/interpretation, follow-up, following, ideas, draft, sign-in/code, empty, returning and no-brief Home captures at all three widths. Screenshots blur the active element for visual co-review; keyboard operation is separately tested. Fixed mobile navigation in full-page captures appears at the original viewport boundary. This is not a physical-device or virtual-keyboard test.

No participant study or proof ordinary users understand PIB is claimed. No AT speech/switch input, high contrast, browser zoom, native translation, Safari/Firefox or complete WCAG conformance evidence. Those require actual testing. No live API/IAM/provider/model/paid operation, production data, source rights verification or financial admission. Synthetic fixtures do not prove durable idempotency, actual authorization/revocation/concurrency, retention or real interruption recovery.

Home previews are a proposed client composition of topic-scoped interfaces, not a new global feed. Real pagination/loading/error/latency behavior, draft recovery across reload, #143 existing Platform IAM sessions/security, separate consumer/admin frontend artifacts and runtime integration remain engineering dependencies. No production application, backend, IAM, admin, configuration, migration, dependency, merge or deployment changed. Application Ruff/mypy/pytest/Vitest/TypeScript, PostgreSQL/Dapr, Foundation and fresh-clone suites were not run for this design-only change.

R01–R09 prior closures are preserved. The bounded R10 behavioral PASS and its same-agent reviewer-provenance limitation remain recorded in [Issue #141](https://github.com/suyog19/personalized-information-brief/issues/141#issuecomment-6656112171); no separate-person acceptance is invented here.

Stop at owner hands-on visual/product review. No implementation or new unrestricted prototype review cycle.
