# Local web slice delivery evidence

Verified on 7 October 2026 against the local Docker PostgreSQL/Dapr backend and
DEV Platform IAM. This is a browser-to-canonical-save slice for Responsibility #1.
It does not implement downstream monitoring.

## Acceptance evidence

| Acceptance | Evidence |
|---|---|
| A: startup | Existing `local-dev.ps1 up` builds and migrates 0001–0004; `web-dev.ps1 -Install` starts Vite. See the [runbook](../implementation/local-web-experience-v0.1.md). |
| B–E: landing, OTP, home, submit | Real Chrome journey requested and verified DEV IAM email OTP, reached the authenticated composer and submitted natural language. |
| F: real backend path | Production bootstrap composes Product API → TrackingService → ApplicationOrchestrator → AgentRuntimePort. Live PostgreSQL records confirm completed Dapr runs, real model calls and canonical version 1. |
| G: clarification | The location question was answered in the browser; the persisted response resumes the original run. |
| H: saved | Both real journeys displayed “Saved.” and the original supporting expressions. No monitoring claim. |
| I: security | Tests cover missing/invalid bearer, client identity rejection, cross-user/tenant denial, bounded input/errors, and opaque question/option IDs. Bearer stays in browser memory. |
| J: regression | Full host suite and isolated PostgreSQL/Dapr suite pass; existing Runtime routes remain supported. |
| K: responsiveness | Browser tests at 360, 390, 430, 768 and 1440 px check complete journeys, focus, touch targets and overflow. Real smoke used 390 × 844 and 1440 × 900. |
| L: documentation | Runbook includes exact PowerShell startup, IAM proxy, routes, persistence, test commands and limitations. |

## Real browser smoke

The authenticated browser used the actual configured `gpt-6-sol` ModelPort adapter,
Responsibility #1, Dapr and PostgreSQL. These were not mocked browser/API responses.

| Request | Result |
|---|---|
| “Keep me informed about major developments in deep learning.” | Saved without clarification; 2 real model calls. |
| “Track Marathi plays near me.” | Asked “What city or area should I use for ‘near me’?”; answered “Pune, Maharashtra, India.”; saved after 3 real model calls. |

First product resource: `trk_2e0d130c9f5346e1aef50ff178d6447b`.
Run: `run:2e0d130c9f5346e1aef50ff178d6447b`.
Accepted result:
`intent:4c887b2e98ae2c34ba850f27d0aad8e77dfca1f2bae77d1721ad30a3c4b7cf58@1`.

Clarification resource: `trk_1ecd6edf65624f67b6173a608fc8d603`.
Run before and after answer: `run:1ecd6edf65624f67b6173a608fc8d603`.
Accepted result:
`intent:88f9c78047e603461a86bffb76f0593c686a7480b2fe1ee44d598850ffaa04af@1`.
The response ledger contains one dispatched response linked to that same run.
After refresh and another real OTP login, the opaque item URL restored Saved on
the rebuilt backend at desktop size.

## Verification

- Python host suite: **492 passed, 48 skipped** (infrastructure unavailable in that host invocation).
- Isolated real PostgreSQL/Dapr suite: **138 passed, 2 skipped**. The two process
  kill/restart tests need explicit disposable database/sidecar process handles;
  local script does not provide these. Existing CI provides those handles.
- Ruff check and format: passed; mypy: passed (98 source files).
- Python source/wheel build: passed.
- Frontend component tests: **13 passed**.
- TypeScript/Vite production build: passed.
- Responsive Playwright journeys: **5 passed**.
- npm audit: **0 vulnerabilities** at verification time.

Mocked frontend tests and deterministic runtime ModelPort tests establish plumbing
behavior, not semantic quality. No Agent prompts or semantic schemas changed;
no HOLDOUT scenarios were inspected or used for tuning.

## Review and limitations

Recovery tests address the general failure class of lost admission/resume
acknowledgements and concurrent responses. Exact immutable commands survive in
PostgreSQL and replay through existing Runtime idempotency. Revision-guarded
projection prevents a stale poll from overwriting newer saved linkage. Canonical
meaning remains authoritative and is not copied into the product index.

The UI uses a centered composer, touch-friendly choices, a simple working state,
an accessible clarification form and a saved confirmation. Bearer storage is
memory-only: page refresh requires another login. Production session/CORS/BFF
design and actual phone LAN access remain deferred. Canonical evidence projection
fails closed if required option labels cannot be resolved.

No Responsibility #2+, feed, notifications, list/history CRUD, edit/delete,
WebSockets/SSE or production deployment was introduced.
