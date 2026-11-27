# PIB application

This is the frontend for PIB user and Administration workflows. The Academic Demo keeps its existing
request, brief, run-analysis, knowledge and Library screens. Administration is available from the same
navigation when the current account and Product API grant access.

## Run it

Start an Academic Demo with the [teammate launcher](../docs/development/teammate-demo-setup.md).
The managed launcher serves the application at its recorded loopback port (default 5174).
For direct source development with a running API:

```sh
cd pib-app
npm ci
PIB_API_TARGET=http://127.0.0.1:8124 npm run dev
npm run build
npm run build:browser
```

The development server binds to 127.0.0.1 on port 5173. Set `PIB_API_TARGET` to the
API port reported by the launcher. For direct Platform DEV development set
`VITE_PIB_LOCAL_AUTH=0` and use the authorized Product API. The managed launcher selects
email demo, synthetic persona or Platform DEV authentication according to its saved mode.

## Sign-in and access

| Ingress | Sign-in and transport |
| --- | --- |
| Academic Demo | Simulated email and in-memory bearer. The local proxy forwards Host and Origin for the backend same-origin check. |
| Synthetic development | Existing Local Admin and Local User personas with an in-memory bearer. |
| Private Platform DEV operator ingress | Platform email OTP and in-memory bearer. The existing private host binding and authorized tunnel provide operator access. |
| Public Platform DEV ingress | Platform email OTP via the same-origin HTTPS `/browser` bridge. The bridge owns the Secure, HttpOnly, SameSite cookie. This build excludes operator inspection code and uses the existing narrow route allowlist. |

Bearer sessions are cleared on sign-out and revoked on page hide when possible. Public browser sign-out
uses the existing cross-tab invalidation, server-side revocation and retry on uncertain logout.
Server checks apply to every protected operation.

## Administration

Use **Administration** for LLM Providers, Capabilities, and, when trace access is granted,
LLM Execution Explorer, Overall Analysis & Benchmarks and Trace Settings. Provider and capability
changes keep their version checks and conflict behavior. Original request and response artifacts
are loaded explicitly in the Explorer and retain the backend's authorization, capture and retention checks.

[Functional parity and verification](../docs/implementation/pib-frontend-consolidation.md)

## What it does
`Home` (ask, your requests) → `Request` (clarification, then tabs **Brief / Run analysis / Sources / Request & settings**) → `Evaluation evidence` → `Overall analysis` (Admin with trace entitlement only).

When the backend reports the `library` capability, **My documents** (Ask My Knowledge) is added: see [Ask My Knowledge](#my-documents-ask-my-knowledge).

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

The historical manifest was checked against the cited reports (DEV 28/35 and VAL 25/36 are the *calibrated-evaluator* column of the PR #13 report; judge agreement 9/12→12/12; Round 2 = 3 fully supported + 4 qualified partial + 3 unpublished of 10; one personalization pair, no demonstrated benefit; 18/18 T0-v2 source records; the staged 18-run protocol was executed only in part, as Development evidence: Stage A and B plus one beginner repetition (8 journeys) and a separate 6-journey cross-domain supplement; Stage C and Holdout were not executed). They are never merged into one score or trend.

### Analysis views added for the capstone demonstration

| View | Where | Data | Method (summary) |
|---|---|---|---|
| Intent evaluation (Development vs Validation, repeatability) | Evaluation evidence | Historical (PR #13 calibrated rerun) | Counts copied from the report; Development 35 records, Validation 36 trials = 12 scenarios x 3; repeatability 5/12 is a separate scenario-level result |
| Human-LLM evaluator agreement | Evaluation evidence | Historical (calibration v0.2) | Raw agreement counts out of 12, exact criterion names; no kappa or confusion matrix |
| Publication quality (Round 2) | Evaluation evidence | Historical cohort of 10 | Three exclusive categories on one denominator; 7/10 published is an annotation |
| Personalization evidence | Evaluation evidence / Admin | Historical, three separate groups | Matched pairs vs descriptive journeys shown separately; no pooling, no uplift figure |
| Citation-link integrity | Sources tab | Live, current authorized brief or run view | Exact finding-ref + observation-ref pairs, de-duplicated; zero findings = N/A; unresolved references counted |
| Attempt latency distribution | Admin overall analysis | Live, loaded trace pages | REQUEST to RESPONSE/NO_RESPONSE span per (trace, attempt); events de-duplicated by id; invalid pairs counted and excluded; median and P95 by linear interpolation (h = (n-1)p); fixed buckets [lo, hi) |
| Token workload | Admin overall analysis | Live, loaded trace pages | One RESPONSE provider_usage per attempt; attempts without both figures counted as incomplete (never zero); cached/reasoning tokens not added again; by prompt family with an explicit Unclassified group |

Historical views are never presented as live metrics. A resolved citation link records a structural relationship only, not semantic support. Latency is observed request duration, not model inference time. Token counts are not cost and are separate from the accounting panels. Alignment with the NIST AI RMF or OpenTelemetry GenAI conventions is conceptual only; PIB is not claimed to comply with either.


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
PIB_API_TARGET=http://127.0.0.1:<api-port> npm run dev
# In another (LIVE_EMAIL = an email that owns requests in your demo; it is only ever read from the environment):
DEMO_UI_URL=http://127.0.0.1:5173 LIVE_EMAIL=you@example.test npm run acceptance:live
```
`acceptance/live-auth.mjs` (email-only login, refresh, sign-out, token revoked), `live-requests.mjs` (each retained request: details, brief, run analysis, sources, run selection, switching), `live-admin.mjs` (Overall analysis versus the API's own numbers, with an independent recount) and `live-run-analysis.mjs` (below). All use only GET after sign-in, make no model or provider call, and print booleans and counts rather than research text.

**`live-run-analysis.mjs` fails closed.** It re-derives event order, key-step selection, stage attribution, evaluation, composition, outcome labelling and replay from the raw Workbench response, compares each with what the browser renders, and ends with a pass/fail verdict (`acceptance/lib/verdict.mjs`). It exits **non-zero** if the account has no Workbench access or no retained run exists (it then tested nothing), if any applicable comparison is false, if a stage-attribution mismatch count is nonzero, if a page error occurs, or if a write request is sent. A request without a run, or a field that does not apply (for example no evaluation recorded), is a listed skip. `src/test/acceptance-verdict.test.ts` proves, with synthetic reports and by spawning the module, that a known-false comparison yields a failing verdict and exit code 1.

**The other three scripts still only print results for human review** (they fail on a write request but not on a false comparison, because some fields are legitimately false on some requests). Treat their output as evidence to read, not as a gate. `npm run acceptance:live` runs all four and therefore needs a Workbench-enabled account; `npm run acceptance:live:basic` omits the Run-analysis script for accounts without Workbench access.

## Deliberately not included
| Item | Reason / nearest route |
| --- | --- |
| Global publication funnel, model comparison (OA-06/08) | No authorized complete cross-run outcome denominator or matched study in the API. The UI says so. |
| Saved-run list | The API offers latest run or a known `res_…` id only; the selector takes a pasted id. |
| Presenter mode, WebGL/3D | Optional; omitted for simplicity. |

## My documents (Ask My Knowledge)

Shown only when `GET /api/v1/capabilities` returns `library: true`. The screens use the existing owner-scoped Library endpoints.

| Route | Screen | What it does |
|---|---|---|
| `/documents` | My documents | Ask box (all documents or one collection), a **Needs review** bar when a watched statement was challenged, documents with status, upload (button or drop), collections as filter chips, a short Watching summary and recent questions. Polls while a document is being read. Admins get a folded "Ask My Knowledge limits" section. |
| `/documents/answers/:id` | An answer | Checked sentences with numbered sources beside them, a **Watch** button on each sentence that cites a live document, removed-sentence and cost notes, follow-up and delete. |
| `/documents/:id` | One document | Statements to watch first (Watch / Not relevant / Restore), **Find statements** (one AI call, shown before pressing), **Add your own**, ask about this document, and Manage (rename, replace, collections, delete). |
| `/documents/watching` | Watching | What needs review first, with the document's words beside the brief's; then every watched statement with one status (Review, Holds, No news yet, Paused, Ended), Pause/Resume and a Manage row (compare timing, end date, Check now, Stop watching); settings beside the list (pause all, show only possible changes on briefs, this month's spend). |
| Request → Brief tab | Brief checks | "This brief may change a statement you watch", and passages from linked documents ("Relevant to your documents", searched only when opened). |
| Request → Settings tab | Your documents | Link documents or collections to the request. |

**Watch is one step.** A pop-up shows the statement, search words (proposed by PIB, or typed for your own statement), Daily / Weekly / Monthly, and folded "More options" (compare timing, end date, type, words from the document). Pressing **Start watching**: for a new statement of your own, adds it first at no AI cost (an answer sentence carries its cited quote), then screens the words on the server, and only then watches. Flagged words stop the watch and are shown with their reason; nothing is watched until they change. A watch creates a request from the approved search words.

Truth rules: statuses come only from the recorded watch state and latest comparison; nothing is marked reviewed without a backend record; Check now and Find statements say they use an AI call before running; a 401 from any Library call ends the session; server messages are shown as given.

Tests: `src/test/library.test.tsx` (capability gating, ask → answer, one-step watch from an answer sentence, flagged words block the watch, dismiss without AI, Watching review/pause/preferences, 401). The brief-tab pieces are exercised in the browser only.

## Personalization, knowledge and intent edits

The first-time invitation in **My requests** enables both existing permissions or
records a decline. **My knowledge** shows the saved choices and lets you change
learning from conversations and use of saved knowledge independently. These are owner-scoped settings.

The knowledge list shows each saved statement, its basis and its applicability
when available. Adding or correcting information submits it for review. Wait
for confirmation that the change was saved. Deleting an item or clearing the
list removes active knowledge and can leave source records, execution copies
or backups subject to retention and cleanup.

Open **Request & settings → Edit intent** on a saved request and describe the
change in your own words. PIB may ask for clarification before accepting a new
version. Research still requires an explicit start. Earlier briefs remain
available from the published-brief history and are labelled with their lineage.

## Tests
```sh
npm test               # Vitest: pure analysis modules, React behaviour with a mocked fetch, and the dev proxy against a fake backend
npm run build          # type-check and production build
npm run test:browser   # Playwright demo, admin and optional isolated API journeys
DEMO_UI_SHOTS=1 npm run test:browser   # also refresh docs/screenshots
```
Fixtures in `src/test` and `browser-tests` are synthetic and test-only; they are never imported by application code. The screenshots in `docs/screenshots` are of those synthetic fixtures, not of real research.

The HTTPS browser-session verification in `tests/browser_session_https` runs the actual
cookie bridge with a synthetic IAM server. See the parity report for the commands and evidence.

**What used what:** `npm test` and `npm run test:browser` use mocked or fake backends. `npm run acceptance:live` uses a running demo (read-only). No provider call is made by any of them.
