# Designer verification — candidate v0.2

5 November 2026. This is the author's deterministic verification, not the independent Senior UX review under #141. The immutable candidate commit is linked in PR #142. Application baseline is `137a302642fbdaa46518010b4f8c26eed14524c0`.

## Reproduce

From repository root, with the existing `web/node_modules` installed and local Chrome available:

```powershell
node --check docs/product/consumer-ux-redesign-v1/prototype/prototype.js
node docs/product/consumer-ux-redesign-v1/prototype/check-prototype.cjs
git diff --check
```

The runner uses existing Playwright through `web/package.json` resolution, a headless local Chrome channel and `file:` pages. No new dependency or production package/configuration was installed or modified. It blocks and counts any attempted external HTTP request and records browser page errors. It regenerates screenshots under `evidence/`; no server, IAM, providers or application runtime are started. The prototype itself has no test-tool dependency and opens as local HTML with adjacent CSS/JS.

## Recorded result

Latest run: **185 assertions PASS**, Chrome **156.0.8078.81**, viewport widths **1440, 360 and 320 CSS pixels**, zero external HTTP requests and zero page errors. JavaScript syntax and diff whitespace checks pass. The 22-screen wireframe atlas renders successfully. These counts describe deterministic control-path checks, not 185 independent journeys or measured usability.

Additional local static inspection passed: the audit contains J01–J46 exactly once in order, all local Markdown link targets in the candidate directory exist, and the prototype JavaScript contains no network or persistent browser-storage API calls. Those are separate from the 185 browser assertions.

Coverage exercised:

- Exact example draft through simulated email/code; invalid code format rejected. Capture is separate from investigation; clarification and saved-understanding flow; edited text and stale-change preservation.
- Investigation start/cancel confirmations; fourteen outcome/status fixtures; no result links for withheld/revoked/empty; service-eligible rerun only; no unrelated topic brief fabricated.
- Published inconclusive caveat; older-request warning; historical follow-up confirmation; pending focused investigation, cancellation, viewing expiry content clearing, close/remove and truthful feedback receipt.
- All nine monitoring statuses, global OFF prevents resume and next-check claims, earlier history pages.
- Independent consent, pending correction and applied/no-change/failure/privacy-refusal variants, cancel-clear versus confirmed clear.
- Validation/offline/slow/403/404/409/429/5xx/capture recovery screens; route Back/Forward, draft text escaping and retention in-tab, sign-out then Back protection, anonymous reload.
- One h1 and no document overflow on seventeen signed-in routes at the three widths, plus RTL/larger-text fixture reflow, keyboard focus and Skip to content. Choices-only hides free text; skip appears when allowed; unavailable conversation execution disables send.
- The atlas contains 22 desktop/mobile composition pairs. Zero network/page errors are counted over both prototype and atlas pages.

The runner uses explicit scenario choices and some synthetic route navigation to inspect screens. It is not a recording of 46 natural end-to-end user tasks. Scenario selection rerenders the page and moves focus; real applications should preserve focused controls during inline updates.

## Visual inspection

Author inspected desktop and mobile captures of Home, brief, monitoring and privacy, plus the wireframe atlas. A topic mismatch in reading fixtures was corrected: only the home-loan topic has published sample briefs; other requests show an honest empty state. The brief captures now display the matching home-loan context. An RTL hidden-skip-link overflow found by the runner was corrected and rerun.

| Screen | Desktop | Mobile |
|---|---|---|
| Home | [1440px](evidence/home-1440.png) | [360px](evidence/home-360.png) |
| Brief, earlier request | [1440px](evidence/brief-1440.png) | [360px](evidence/brief-360.png) |
| Monitoring, global OFF | [1440px](evidence/monitor-1440.png) | [360px](evidence/monitor-360.png) |
| Account/privacy | [1440px](evidence/privacy-1440.png) | [360px](evidence/privacy-360.png) |

[Wireframe atlas capture](evidence/wireframes-1440.png). Full-page mobile captures place fixed bottom navigation at the original 1,000px viewport edge; the remaining page is scrollable. These are screenshots, not physical-device or touch-keyboard evidence. Fixture state intentionally includes learning ON/use OFF and monitoring globally OFF to expose independent controls.

## Not validated / next gates

- No live API/IAM integration, real OTP, ownership/tenant enforcement, financial admission, source license verification, semantic quality, model/provider work, production data or deployment.
- No day 1/29/30, browser restart, cross-tab sign-out, revocation/disable, deployed TTL, same-origin HttpOnly bridge, TLS/CSRF/CORS/cache proof. Those remain #143 security/architecture gates. Fixture reload resets deliberately.
- No real lost-acknowledgement replay, actual delayed writes, resource races, HTTP retries, server pagination or retention expiry. The UI simulates receipts/outcomes and makes no backend guarantee.
- No dedicated screen-reader, switch input, high-contrast, actual 200%/400% browser zoom, touch/virtual keyboard, Safari/Firefox, translated locale or native-speaker test. 320px reflow and expanded text are partial proxies only. Complete contrast/component-state audit remains an independent accessibility task.
- No moderated participants, task-success metrics, user consent recordings or usability findings. The study plan is in the design system.
- No independent UX verdict, owner acceptance, security approval, architecture approval, frontend extraction or fresh-clone readiness proof.
- Ruff, mypy, pytest, Vitest, TypeScript production build, PostgreSQL/Dapr and full application browser suites were **not run**: no application code, package, migration or runtime behavior changed. They are not evidence required to validate static HTML design controls; full Foundation/latest-head status remains separate from this local check and is not claimed passed.

Remaining journeys/dependencies and specified-only variants are explicit in the [46-row audit](api-journey-audit.md). No blocked P0 is silently accepted, and no draft design is marked accepted by these checks.
