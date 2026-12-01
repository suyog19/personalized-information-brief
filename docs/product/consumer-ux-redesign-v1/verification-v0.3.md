# Designer verification — correction candidate v0.3

**DESIGN CANDIDATE — PENDING INDEPENDENT RE-REVIEW AND OWNER APPROVAL.**

5 November 2026. Author remediation/QA following the independent REVISE for `fee8b622ca7846fea6bbc822caedd155212d8e4a`; this is not independent re-review or owner acceptance. Exact new candidate is linked immutably in PR #142 and Issues #140/#141. Application audit baseline remains `137a302642fbdaa46518010b4f8c26eed14524c0` and no application files changed.

## Reproduce

From repository root, using the existing `web/node_modules` Playwright installation and local Chrome:

```powershell
node --check docs/product/consumer-ux-redesign-v1/prototype/prototype.js
node --check docs/product/consumer-ux-redesign-v1/prototype/check-prototype.cjs
node --check docs/product/consumer-ux-redesign-v1/prototype/correction-regressions.cjs
node --check docs/product/consumer-ux-redesign-v1/prototype/reproduce-original.cjs
node docs/product/consumer-ux-redesign-v1/prototype/reproduce-original.cjs --record
node docs/product/consumer-ux-redesign-v1/prototype/check-prototype.cjs
git diff --check
```

No install, new dependency, real service or server is required. Reproduction extracts the original three prototype assets by exact Git SHA into a checked temporary directory, runs local synthetic interactions and removes that temporary directory. `--record` saves the before report under `evidence/v0.3/`. The combined suite regenerates only new v0.3 screenshots and its result JSON. Prototype assets themselves require no test library and open locally as HTML/CSS/JS. No paid, model/provider, live API or IAM operation occurs.

## Results

- Original reviewed bytes: **all seven defects reproduced** at 360px; additional before variants cover cross-brief/version, access/removal and empty-choice/selection failures. [Before JSON](evidence/v0.3/original-reproduction.json).
- Complete prototype suite: **790 browser assertions PASS** = **185 retained existing + 605 correction assertions**, Chrome **156.0.8078.81**. New regressions run seven finding groups independently at each of **1440/360/320 CSS pixels** (21 groups), with zero external HTTP requests and zero JavaScript page errors. [After JSON](evidence/v0.3/browser-results.json).
- Syntax and diff whitespace checks pass. Static checks validate local Markdown targets, J01–J46 exactly once and no network/persistent-storage API calls in prototype JavaScript. These static checks are recorded separately from the 790 browser assertions.
- All 22 desktop/mobile wireframe compositions render. Existing reflow/one-h1 checks and RTL/expanded-text fixture checks are retained. The new groups also check reflow after each adverse sequence.

The assertions establish deterministic fixture behavior, not semantic quality, real authority or 790 independent user tasks. Some routes are entered synthetically to challenge direct/history access; these are not naturalistic participant walkthroughs.

## What changed in the original suite

No original assertion was removed; its count stays 185. Three navigation steps changed to reflect corrected behavior: use an explicit Supply a question event instead of inventing Needs input by routing; select exact `read:earlier` instead of changing a global historical flag; use Following to switch topics instead of a cross-topic empty-state fallback. Test route helpers preserve the full identity suffix. New assertions additionally check the failure class missed by the old Skip test: unchanged task/resource/history as well as focus.

The [correction record](correction-cycle-v0.3.md) maps every finding to root cause, before/after trace, correction, named regression group, result and remaining limit. The independent [original review](https://github.com/suyog19/personalized-information-brief/issues/141#issuecomment-6654286279) is retained unchanged. [Original designer verification](verification-v0.2.md) and the old `evidence/*.png` remain historical records, not current proof or a superseded independent verdict.

## Screenshot inspection

Author inspected current desktop/mobile Home, historical brief, monitoring/global OFF, privacy, wireframe atlas and choice-error captures, checking labels, readable wrapping, visible caveats and error feedback. New image paths are separate from v0.2 evidence.

| View | Desktop | Mobile |
|---|---|---|
| Home | [1440](evidence/v0.3/home-1440.png) | [360](evidence/v0.3/home-360.png) |
| Exact historical brief | [1440](evidence/v0.3/brief-1440.png) | [360](evidence/v0.3/brief-360.png) |
| Topic monitoring, global OFF | [1440](evidence/v0.3/monitor-1440.png) | [360](evidence/v0.3/monitor-360.png) |
| Privacy | [1440](evidence/v0.3/privacy-1440.png) | [360](evidence/v0.3/privacy-360.png) |
| Choice error | [1440](evidence/v0.3/choice-error-1440.png) | [360](evidence/v0.3/choice-error-360.png), [320](evidence/v0.3/choice-error-320.png) |

[Atlas capture](evidence/v0.3/wireframes-1440.png). Full-page mobile captures place fixed navigation at the original 1,000px viewport edge; the rest is scrollable. These captures do not prove physical-device/virtual-keyboard usability. The evidence [SHA-256 manifest](evidence/v0.3/sha256.json) records new file digests; original tracked evidence is preserved.

## Remaining limits and gates

- This is author QA only. Independent targeted re-review of R01–R07 against the new SHA and separate owner approval remain pending; no self-issued ACCEPT/REVISE/BLOCK verdict.
- #143: existing Platform IAM bridge, deployed TTL, absolute expiry, same-origin cookie/CSRF/TLS, restart/day 1/29/30, multi-tab logout/revocation/cache and real identity/ownership tests. No new issuer/session database/refresh service, credential handling or implementation.
- Owner/API decision on aggregate Updates (default remains topic-only), safe anonymous reload-draft policy, uncertain-create reconciliation, independent user/admin builds and version skew. No new capability or API was added.
- No actual HTTP latency/drop/retry/race, durable acknowledgement/idempotency, cursor paging, financial admission, retention expiry or server-side access enforcement. Grant/outcome events are explicit simulations. An attempt's revocation and a brief's grant are different fixtures; no production leak is inferred.
- No real OTP, backend/model/provider/semantic evaluation, source fetch or license verification, deployment or production data changes.
- No actual screen-reader speech/switch input/high-contrast/200% or 400% browser zoom/touch keyboard/Safari/Firefox/translation/native-speaker or participant usability study. Focus/error semantics, 320px reflow and enlarged/RTL fixtures are partial checks only. Full accessibility and usability acceptance remain open.
- Application Ruff/format/mypy/pytest/Vitest/TypeScript build, PostgreSQL/Dapr/full application browser suites and fresh-clone/Foundation were not run or claimed. Only design docs/static prototype/test tooling changed. Latest-head Foundation remains a separate repository gate.

Ready to request independent re-review, not ready to begin production implementation. Keep PR #142 draft and unmerged.
