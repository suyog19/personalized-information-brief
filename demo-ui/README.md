# PIB Academic Demo UI (standalone)

An additional, independent front end for the local Academic Demo. It does **not** replace, wrap or modify the existing `web/` (normal and Admin) or `consumer/` apps, and it makes no backend change. It has its own `package.json`, lockfile, Vite process, styles, tests, build output and loopback port.

## Run it

```sh
cd demo-ui
npm ci
npm run dev          # http://127.0.0.1:15231  (strict port; fails rather than taking another)
npm run build        # demo-ui/dist only
npm run preview      # http://127.0.0.1:15232
```

| Variable (this app only) | Purpose | Default |
| --- | --- | --- |
| `DEMO_UI_API_TARGET` | Loopback API origin for the dev proxy. Non-loopback targets are refused at startup. | `http://127.0.0.1:8124`, only the launcher's *default*. **Discover your installation's real API port** (for example with the managed launcher's status) and set this explicitly. |
| `VITE_DEMO_UI_LEGACY_URL` | Optional URL of the classic app, shown as an external link only. | unset (no link) |

Port 15231 was free when this was built. If it is taken, choose another with `npm run dev -- --port <free>`; the app never touches `5173`/`5174`/`8123`/`8124`.

### Login and the dev proxy (same-origin, no header rewriting)
Sign-in is the existing Academic Demo mechanism and nothing else: the user types an email, the UI calls `POST /auth/local/login` with `{ "emailId": ... }` and then `GET /me`. There is no password, OTP or verification step, no frontend-only login and no hard-coded token. Sign-out calls `POST /auth/logout` and clears the in-memory session; so does closing or refreshing the page (`pagehide`), so a discarded bearer is revoked server-side instead of lingering for its lifetime.

The backend's local login accepts a request only when the hostname is loopback **and** `Origin` is absent or equal to `http(s)://<Host>`. The first version of this UI broke that relationship (it set `changeOrigin` and deleted the `Origin` header), which hid the check instead of satisfying it. The proxy now matches the classic UI's local-auth proxy: `Host` and `Origin` are forwarded **unchanged** and nothing is rewritten, so the browser at `127.0.0.1:<port>` naturally presents matching values and the backend's own check stays authoritative.

| Request through the proxy | Result |
| --- | --- |
| Same-origin login (`Origin` = this UI) | accepted (200) |
| Foreign `Origin` (another site, another port, the classic UI's origin) | rejected by the backend (401) |
| Non-loopback `Host` | refused by Vite itself (403), never reaches the backend |

Covered by `src/test/proxy.test.ts` (fake backend mirroring the rule) and, against the real demo, by `acceptance/` (same-origin 200, foreign origins 401). The dev server binds `127.0.0.1` only. Never expose it publicly or through a tunnel.

## What it does
`Home` (ask, your requests) → `Request` (clarification, then tabs **Brief / Run analysis / Sources / Request & settings**) → `Evaluation evidence` → `Overall analysis` (Admin with trace entitlement only).

Every value comes from an existing authorized endpoint or from the dated historical manifest. Nothing is invented. Unknown is shown as "Unknown", never zero.

### Endpoint mapping (all pre-existing)
| Need | Endpoint | Notes |
| --- | --- | --- |
| Sign in | `POST /auth/local/login`, `GET /me`, `POST /auth/logout` | Demo email login; bearer held in React memory only |
| Capabilities | `GET /api/v1/capabilities` | Gates Admin and saved-run selection; also surfaces `execution_issue` |
| Requests | `GET/POST /api/v1/tracking`, `GET/DELETE /api/v1/tracking/:id`, `POST …/responses` | ETag from `GET :id` is sent as `If-Match` on writes |
| Research | `GET/POST …/research`, `POST …/research/:run/cancel` | Start/again/cancel offered only per `available`, `rerun_eligible`, `scheduled`, `source_selection` |
| Saved run | `GET …/workbench?run_id=` | Requires the capability; response `run_id` and `tracking_id` must match or nothing is shown |
| Briefs | `GET …/briefs`, `GET …/briefs/:id`, `POST …/briefs/:id/feedback` | Feedback uses a stable idempotency key per payload |
| Monitoring | `GET …/monitoring` | Read-only here |
| Admin traces | `GET /api/v1/admin/llm-traces[?after=]` | Only when `provider_administration` and `llm_execution_trace` are both true |

## Truth rules implemented (and tested)
- Stage status is read from witnessed fields only; a completed run does not turn later stages green. `WITHHELD` stays visible even when the reviewer accepted. Attention is "not observed / not enabled" unless an event shows it.
- Events are attributed to a stage only when the record names one: by the exact prompt family on model/tool receipts (`research-…`, `independent-research-review-…`, `brief-composition-…`, `brief-fidelity-…`), otherwise by a stage actor (`researcher`, `tool`, `evaluator`, `composer`, `fidelity`, `publication`, `attention`). Runtime and application events are shown as "not attributed to a stage"; nothing is guessed.
- A withheld proposal is never shown as a published answer; an older brief is labelled as earlier and does not hide a newer withheld run.
- Evidence graph edges exist only where a `citation_observation_ref` equals an `observation_ref`. Missing sources are stubs with no URL or excerpt. `pib-snapshot.invalid` is never linked. Above 20 nodes, or on small screens, the list is the default.
- The timeline opens on **Key steps** and says how many routine events are hidden; **All recorded events** is one click away. Only an explicit allow-list of routine events is hidden: runtime `action.started` and `execution.allowance`, a runtime directory lookup whose status does not name a failure, and a model/tool receipt whose status is exactly `SUCCEEDED`. Everything else stays visible, including a failed directory lookup, a limited gap search, a blocked curated source, any non-successful call and any runtime event kind not seen before. Order is always the recorded `sequence`. Replay only walks events already recorded, labelled "Replaying saved history … Not live", the detail pane follows the newest revealed event, and with reduced motion there is no autoplay: you step manually.
- A run that was not published never presents its findings as "supported": they are labelled "Findings proposed by the research agent" with a "Not published" notice and the reviewer's recorded verdict. The Research stage reports the researcher's *own* assessment, separate from the independent review. A withheld publication is reported as "Publication withheld" with the recorded reason; the UI does not say who or what withheld it.
- Admin: server totals are labelled **full filter**; charts are labelled **loaded pages only** with a partial warning when `next` exists. Events dedupe by id, attempts by `(trace_id, attempt)`. Latency uses only positive request→response spans in one attempt, shown with `n` and missing pairs. Runtime ACCOUNTED, local ledger, tariff estimates and reservations are separate panels and never summed. No original prompt/response body is requested.
- Protected data is cleared on any load failure, scope change, 401 or sign-out; every session remounts protected views.
- No `localStorage`, `sessionStorage`, service worker, analytics or content in URLs. The only query parameters are `tab` and a saved run id.
- Starting research asks for explicit cost confirmation and is never triggered automatically. Animations never start a run.

## Charts and scope
| View | Source | Scope label |
| --- | --- | --- |
| Usage tiles | `research.usage` | One run |
| Stage strip, timeline, replay | run fields and `events` | One run, loaded events |
| Findings / unanswered / review / fidelity | `outcome`, `evaluation`, `composition`, `publication` | One run; counts are not coverage percentages |
| Claim→source graph | brief or run `briefing` + `observations` | One brief or run |
| Overall cards | `totals`, `financial.summary` | Server full filter |
| Stage and provider/model bars, latency, capture | loaded `items` | Loaded pages only |
| Historical evidence | `src/analysis/historical-study-metadata.ts` | Dated study, own population |

The historical manifest was checked against the cited reports (DEV 28/35 and VAL 25/36 are the *calibrated-evaluator* column of the PR #13 report; judge agreement 9/12→12/12; Round 2 = 3 fully supported + 4 qualified partial + 3 unpublished of 10; one personalization pair, no demonstrated benefit; 18/18 T0-v2 source records; the 18-run study is planned, not executed). They are never merged into one score or trend.

## Access levels: what Run analysis can truthfully show
The owner-facing `GET …/research` view is deliberately reduced. The backend fills **events, the independent evaluation, the composition receipt and source excerpts only for Research Workbench reads**. Research Workbench access is **off by default** and is opted in per user on a local Academic Demo with the existing `PIB_RESEARCH_WORKBENCH_DEV_OWNERS` setting (see `docs/development/teammate-demo-setup.md`; added in #232). This UI never changes that setting and never asks for more than the account is permitted.

The UI therefore has two explicit modes and never confuses them:

| Mode | When | Shown |
| --- | --- | --- |
| Full record | the `research_workbench` capability is true and the Workbench read succeeds (the latest run is read without inventing a `run_id`) | Event timeline and replay, independent review, composition and fidelity |
| Reduced owner view | otherwise | Outcome (when published), publication decision, final-brief status, sources, usage. Review, fidelity, Attention and the timeline are labelled **"Detail not available to this account"**, never "not recorded", because their absence says nothing about whether they happened. For an unpublished run the outcome itself is withheld by the backend and is labelled the same way. |

Selecting a specific saved run needs the Workbench; without it the UI says so and shows no other run. `briefs_available` is only a capability flag (it can be true with an empty list), so the Brief tab decides from the actual brief list.

## Live acceptance (read-only)
```sh
# Discover YOUR api port first; do not assume it. Then, in one terminal:
DEMO_UI_API_TARGET=http://127.0.0.1:<api-port> npm run dev
# In another (LIVE_EMAIL = an email that owns requests in your demo; it is only ever read from the environment):
DEMO_UI_URL=http://127.0.0.1:15231 LIVE_EMAIL=you@example.test npm run acceptance:live
```
`acceptance/live-auth.mjs` (email-only login, refresh, sign-out, token revoked), `live-requests.mjs` (each retained request: details, brief, run analysis, sources, run selection, switching), `live-admin.mjs` (Overall analysis versus the API's own numbers, with an independent recount) and `live-run-analysis.mjs` (below). All use only GET after sign-in, make no model or provider call, and print booleans and counts rather than research text.

**`live-run-analysis.mjs` fails closed.** It re-derives event order, key-step selection, stage attribution, evaluation, composition, outcome labelling and replay from the raw Workbench response, compares each with what the browser renders, and ends with a pass/fail verdict (`acceptance/lib/verdict.mjs`). It exits **non-zero** if the account has no Workbench access or no retained run exists (it then tested nothing), if any applicable comparison is false, if a stage-attribution mismatch count is nonzero, if a page error occurs, or if a write request is sent. A request without a run, or a field that does not apply (for example no evaluation recorded), is a listed skip. `src/test/acceptance-verdict.test.ts` proves, with synthetic reports and by spawning the module, that a known-false comparison yields a failing verdict and exit code 1.

**The other three scripts still only print results for human review** (they fail on a write request but not on a false comparison, because some fields are legitimately false on some requests). Treat their output as evidence to read, not as a gate. `npm run acceptance:live` runs all four and therefore needs a Workbench-enabled account; `npm run acceptance:live:basic` omits the Run-analysis script for accounts without Workbench access.

## Deliberately not included
| Item | Reason / nearest route |
| --- | --- |
| LLM attempt waterfall (RA-07) | Needs a verified join between `ResearchView.run_id` and `TraceEvent.runtime_run_ref`; not established. Use the classic Execution Explorer. |
| Global publication funnel, model comparison (OA-06/08) | No authorized complete cross-run outcome denominator or matched study in the API. The UI says so. |
| Edit request, monitoring controls, personalization consent, knowledge, brief conversation, provider admin | Left in the classic app. This UI never changes them, so consent stays as the owner set it. |
| Saved-run list | The API offers latest run or a known `res_…` id only; the selector takes a pasted id. |
| Presenter mode, WebGL/3D | Optional; omitted for simplicity. |

## Tests
```sh
npm test               # Vitest: pure analysis modules, React behaviour with a mocked fetch, and the dev proxy against a fake backend
npm run build          # type-check and production build
npm run test:browser   # Playwright, fully mocked API, own port 15233
DEMO_UI_SHOTS=1 npm run test:browser   # also refresh docs/screenshots
```
Fixtures in `src/test` and `browser-tests` are synthetic and test-only; they are never imported by application code. The screenshots in `docs/screenshots` are of those synthetic fixtures, not of real research.

**What used what:** `npm test` and `npm run test:browser` use mocked or fake backends. `npm run acceptance:live` uses a running demo (read-only). No provider call is made by any of them.
