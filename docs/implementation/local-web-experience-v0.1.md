# Local web experience v0.1

The initial slice below is now extended by the [saved-items lifecycle](saved-items-lifecycle-v0.1.md):
Home list, natural-language edits, and durable removal. Use that report for the
complete route set, migration 0005, concurrency rules and current acceptance evidence.

This slice captures and saves an information need through the existing Responsibility
#1, Dapr Runtime and canonicalization. It does not start monitoring or implement #2+.

## Start locally (PowerShell)

Prerequisites: Docker Desktop with Linux containers, Node.js 24, the existing AWS CLI
`platform-dev-sso` / `pii-dev-workload` profiles, a configured host process
`OPENAI_API_KEY`, and an ACTIVE USER account in DEV Platform IAM. See
[local Docker setup](../architecture/local-docker-dev-environment-v0.1.md) for
workload identity and secure key provisioning. Never put credentials in `.env`.

From the repository root:

```powershell
aws sso login --profile platform-dev-sso
.\scripts\local-dev.ps1 up
.\scripts\web-dev.ps1 -Install
```

`up` builds the backend, applies migrations 0001–0005, starts PostgreSQL/Dapr, and
waits for health checks. `web-dev.ps1` installs locked packages and stays running.
Later starts can omit `-Install`. Open <http://127.0.0.1:5173/>; backend HTTP uses
loopback port 8123.

1. Select **Sign in**, enter a registered DEV email and select **Send code**.
2. Enter the emailed six-digit code and verify it.
3. At **What would you like to follow?**, enter a natural-language request.
4. **Working on it…** polls every 1.5 seconds.
5. If a question appears, choose an option or type an answer when allowed.
6. **Saved.** confirms canonical acceptance. Original supporting user expressions
   describe what was captured; the heading comes from the canonical subjects,
   with the accepted goal as a fallback.

Try “Keep me informed about major developments in deep learning.” For a likely
clarification, try “Track Marathi plays near me.” The Agent decides whether to ask.

In another terminal:

```powershell
.\scripts\local-dev.ps1 status
.\scripts\local-dev.ps1 logs -Service pii-runtime
.\scripts\local-dev.ps1 restart-app  # refresh expiring workload credentials
```

After backend edits, rerun `local-dev.ps1 up` to rebuild. Stop Vite with Ctrl+C;
`local-dev.ps1 down` stops the backend and preserves local data.

## Architecture

`web/` uses React, TypeScript and Vite without a UI framework. Mobile-first CSS,
semantic controls, keyboard focus, status announcements and reduced-motion support
serve the same journey at phone, tablet and desktop widths.

The monolith dispatches `/api/` to `pib.api.product_api`. The thin facade validates
closed bounded requests, authenticates bearer sessions via `PlatformIAM.authenticate`,
and invokes transport-independent `TrackingService`. `ApplicationOrchestrator`
selects Responsibility #1 and constructs trusted requests to `AgentRuntimePort`.
It never invokes the semantic Agent directly. Existing Runtime and canonicalization
retain execution, retries, wait/resume, authorization and commit ownership.

Migration 0004 adds `pii.tracking` and `pii.tracking_responses`. The index stores
opaque resource ID, owner, timestamps, canonical reference/version and projected
product state. Its immutable start command retains original evidence and exact
server-selected IDs/versions/limits for lost-acknowledgement recovery. Response
commands retain the exact resume envelope. Neither table stores credentials or
copies canonical semantic meaning. Database transactions serialize competing answers.
GET reconciles pending commands through existing Runtime idempotency; no second
execution engine, application retry policy or workflow framework is introduced.

`FormationProjection` reads the exact accepted canonical version in the Runtime
result. Completion without canonical acceptance maps to `error`, never `saved`.
Choice labels are exact owner-scoped evidence text. Missing evidence fails closed
instead of dropping/inventing options. No semantic payload is mutated here.

## Protected routes

| Route | Purpose |
|---|---|
| `POST /api/v1/tracking` | Create from `{ "message": "…" }`; return opaque ID and `working` |
| `GET /api/v1/tracking/{id}` | Project `working`, `needs_input`, `saved`, or `error` |
| `POST /api/v1/tracking/{id}/responses` | Answer and resume the same run |

Questions include an opaque product `id`. Send it as `question_id` with exactly one
of `message`, `option_id`, `option_ids` (multi-select), or `skip: true`. This bounded
extension distinguishes stale answers from later questions without exposing Runtime
interaction refs/revisions/schemas. Option IDs are opaque and scoped to the question.
`allow_text`, `allow_skip` and `multiple` preserve existing question controls.

Identical repeated answers replay the recorded command. Different second answers
conflict. Unknown options, forbidden text/skip, multiple single-choice selections
and stale questions are rejected. Ownership includes user and tenant. Cross-owner
resources return the same 404 as absent resources. The browser supplies no trusted
identity fields. Text is limited to 8000 characters and bodies to 32 KiB. Responses
are private/no-store; bounded errors expose no infrastructure details.

## Local authentication limitations

Vite proxies `/auth/*` and `/me` to the fixed DEV IAM HTTPS origin, and `/api/*` to
the backend. This handles local IAM CORS without changing DEV CORS.
`web/.env.example` documents the non-secret `PIB_API_TARGET` override.

The bearer exists only in React memory: never localStorage, sessionStorage, URLs,
logs or durable records. `/me` validates the user after verification; the backend
independently authenticates every protected request. Sign out revokes `/auth/logout`.
Refresh requires sign-in again; the opaque `/following/{id}` URL then restores the
existing resource. Back/forward reproject it. A 401 returns to sign-in.

Production CORS, session/BFF/cookie transport, CSRF and deployment are deferred.
Vite binds to loopback. Mobile-sized browser verification needs no LAN exposure;
actual phone network access is not configured by this slice.

## Verify

```powershell
.venv\Scripts\python.exe -m ruff check src tests
.venv\Scripts\python.exe -m mypy src
.venv\Scripts\python.exe -m pytest tests/unit tests/runtime/test_policy.py -q
.\scripts\test-local-dev.ps1
.\scripts\test-local-dev.ps1 -FullRuntime  # all integration/runtime tests
Push-Location web
npm ci
npm test
npm run build
npm run test:browser
Pop-Location
```

Integration uses isolated PostgreSQL/Dapr with a deterministic ModelPort for
boundary/concurrency/recovery tests. Frontend tests mock IAM/product responses.
These do not establish semantic quality. The separate real browser smoke uses DEV
IAM, the real configured model and local Dapr/PostgreSQL/canonical acceptance.
Evidence is recorded in the delivery report. Agent prompts, schemas and semantic
behavior are unchanged; no HOLDOUT content is inspected or used for tuning.

## Dependencies and scope

React/TypeScript/Vite provide the explicitly requested browser capability missing
from the Python backend. They add one loopback dev process and a replaceable static
client behind the Product API. Vitest, Testing Library, jsdom and Playwright are
development-only verification tools; no production service/datastore is added.
Versions are locked in `web/package-lock.json` and audited during verification.

No list/history CRUD, change/remove, downstream fulfilment, feeds, notifications,
WebSockets/SSE, model selection, developer panels or production deployment is added.
Product state stays distinct from Runtime state and canonical meaning.
