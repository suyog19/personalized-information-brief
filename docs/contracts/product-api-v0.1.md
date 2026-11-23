# Product API Contract v0.1

## Epic #117 installation controls (24 October 2026)

The existing ADMIN-only `GET/PATCH /api/v1/admin/capabilities` now exposes nine
independent strict Booleans plus the existing optimistic version. New fields are
`enable_world_knowledge`, `enable_attention_intelligence`,
`enable_personalized_research` and `enable_feedback_adaptation`, all default OFF.
The same singleton, immutable audit and partial patch apply; stale versions conflict
and current authenticated roles remain authoritative. No per-feature toggle API.
Switching ON starts no paid call. Feedback submission/corrections/history are
separate from adaptation: OFF does not block capture. Only new eligible feedback
captured during a still-valid ON epoch may initiate adaptation; old feedback is
not backfilled. Existing independent evaluation, privacy, consent, source and
financial authority remain mandatory. Historical exact receipts stay readable.
[Implementation and verification](../implementation/epic117-remaining-admin-controls.md).

**Status:** Accepted product/application boundary  
**Recorded:** 7 October 2026  
**Depends on:** [User Experience Contract v0.1](../product/user-experience-v0.1.md)

## 1. Purpose

Define the browser-facing API boundary for the initial web application.

This API belongs to the existing modular application. It is **not** a separate backend service.

Its job is to translate simple user operations into existing domain, Runtime and Agent contracts without leaking those contracts to the browser.

## 2. Architecture boundary

~~~text
Browser
   |
   v
Product API
   |
   v
Application layer
   |
   +--> shared Platform IAM
   +--> AgentRuntimePort
   +--> Responsibility #1
   +--> canonical/domain persistence
~~~

The Product API must remain separate from the Runtime API contract.

The browser must not construct:

- agent_run_id;
- agent_definition;
- Runtime version envelopes;
- resource limits;
- Runtime idempotency semantics;
- Principal;
- canonical revision metadata.

Those are server-side concerns.

## 3. Authentication and identity

All protected operations require authentication through the existing shared platform IAM,
except the explicit owner-approved localhost Academic Demo Mode (#184). Its dedicated
developer entrypoint reuses LocalIdentity: `POST /auth/local/login` accepts only
`{"emailId":"user@example.test"}` and returns the existing random, expiring in-memory
bearer. `/me` returns the installation-scoped Principal projection with USER and ADMIN;
logout revokes that bearer. No OTP/account verification or Platform/AWS call occurs.
The browser still cannot supply a trusted Principal or owner. All ordinary ownership,
tenant, consent, evidence and publication checks below remain unchanged. This mode
permits impersonation and global Admin access; it is excluded from public DEV and
production. Existing persona/Platform contracts are unchanged. See the
[approved design and defaults](../architecture/academic-demo-mode-v0.1.md).

The browser must never supply trusted identity fields such as:

~~~json
{
  "user_id": "...",
  "tenant_id": "...",
  "principal": "..."
}
~~~

The backend resolves identity from the authenticated session/token and constructs the trusted Principal.

Use the platform's established authentication flow. Do not invent a second credential store or persist bearer credentials in insecure browser storage merely for convenience.

Authorization and ownership checks remain deterministic backend responsibilities.

## 4. Resource model

The Product API exposes a user-facing resource representing:

> **something the user wants to follow**

Recommended API noun:

~~~text
tracking
~~~

This is an API convenience term only. It must not imply that downstream fulfilment is already active.

For v0.1, the resource may represent a captured and canonicalized information need even though monitoring/fulfilment has not yet been implemented.

## 5. Routes

Recommended namespace:

~~~text
/api/v1
~~~

### 5.1 List

~~~http
GET /api/v1/tracking
~~~

Example:

~~~json
{
  "items": [
    {
      "id": "trk_123",
      "title": "Deep learning developments",
      "summary": "Important developments in deep learning",
      "frequency_label": "Weekly"
    }
  ]
}
~~~

Return only data needed by the product UI.

Saved list entries also carry `details` and `unresolved_information` as described
below. `summary` comes from the approved derived presentation, not conversation text.

### 5.2 Create

~~~http
POST /api/v1/tracking
Content-Type: application/json
~~~

~~~json
{
  "message": "Keep me updated about important developments in deep learning."
}
~~~

Accepted response:

~~~json
{
  "id": "trk_123",
  "state": "working"
}
~~~

The server owns:

- internal resource/run identity;
- Runtime start request construction;
- Agent selection;
- versions;
- limits;
- idempotency;
- authenticated Principal.

### 5.3 Get one

~~~http
GET /api/v1/tracking/{id}
~~~

Saved response:

~~~json
{
  "id": "trk_123",
  "state": "saved",
  "title": "Deep learning developments",
  "description": "Keep me updated every week about important developments in deep learning.",
  "frequency_label": "Weekly"
}
~~~

Saved responses additionally include:

~~~json
{
  "details": [{"key": "cadence", "label": "How often", "value": "Weekly"}],
  "unresolved_information": []
}
~~~

`title`, `description` (list: `summary`), details, and surfaced uncertainties come
from UserFacingIntentRepresentation for the exact owned persisted canonical version
linked by the product record. `frequency_label` remains a compatibility alias for
the `cadence` detail. Internal attribution and canonical payloads are not exposed.
The frontend renders these fields without interpreting semantic structure.

GET/list never call a presentation model. The monolith reconciler generates and
persists presentation after canonical acceptance and backfills historical saved
items on demand. A cache-miss read durably enqueues work without a model call;
historical items are not eagerly generated at startup. While this work is pending,
the existing `working` view keeps polling; once
complete, approved copy or a deterministic canonical-only fallback is shown.
Presentation failure does not undo canonical acceptance. During presentation-store
outages, direct canonical text may be used as an availability fallback.

Needs-input response:

~~~json
{
  "id": "trk_123",
  "state": "needs_input",
  "question": {
    "text": "How often would you like updates?",
    "options": [
      {"id": "daily", "label": "Daily"},
      {"id": "weekly", "label": "Weekly"},
      {"id": "important_only", "label": "Only when something important happens"}
    ],
    "allow_text": true
  }
}
~~~

Working response:

~~~json
{
  "id": "trk_123",
  "state": "working"
}
~~~

Error response:

~~~json
{
  "id": "trk_123",
  "state": "error",
  "message": "We couldn't complete this right now."
}
~~~

### 5.4 Respond to clarification

~~~http
POST /api/v1/tracking/{id}/responses
~~~

Selected option:

~~~json
{
  "option_id": "weekly"
}
~~~

Free text:

~~~json
{
  "message": "Weekly is fine."
}
~~~

Response:

~~~json
{
  "state": "working"
}
~~~

The same product resource continues. The browser does not create a new resource for each clarification turn.

### 5.5 Change

~~~http
POST /api/v1/tracking/{id}/changes
~~~

~~~json
{
  "message": "Focus on research breakthroughs and important new tools."
}
~~~

The same product states apply:

- working;
- needs_input;
- saved;
- error.

This endpoint intentionally accepts a natural-language change rather than exposing canonical fields for direct mutation.

### 5.6 Remove

~~~http
DELETE /api/v1/tracking/{id}
~~~

Success:

~~~text
204 No Content
~~~

Product semantics:

> The item is removed from the user's active/listable collection.

This API does not define physical deletion of canonical history, provenance, audit or Runtime records. Those remain governed by backend domain/security/privacy policy.

## 6. Product state model

Browser-facing states:

~~~text
working
needs_input
saved
error
~~~

They are intentionally not 1:1 Runtime states.

Illustrative internal mapping:

~~~text
Runtime RUNNING          -> working
Runtime WAITING_FOR_USER -> needs_input
Runtime COMPLETED        -> saved
Runtime FAILED           -> error
~~~

The API may evolve its internal mapping without changing the browser contract.

saved means the information need was captured successfully. It does **not** mean downstream monitoring is active.

## 7. Asynchronous behaviour

For v0.1, polling is sufficient.

After create/change/clarification response, the browser may poll:

~~~http
GET /api/v1/tracking/{id}
~~~

while:

~~~text
state == working
~~~

A modest interval such as 1–2 seconds is acceptable initially.

WebSockets and Server-Sent Events are not required until there is a demonstrated UX need.

## 8. Ownership and authorization

Every resource belongs to an authenticated user.

All list/get/change/respond/remove operations must resolve ownership from trusted identity.

Knowing another resource ID must never be sufficient to read or mutate it.

Cross-user access should be indistinguishable from absence where appropriate to avoid information disclosure.

## 9. Error boundary

Browser-facing error categories should remain small and product-oriented.

Example:

~~~json
{
  "error": {
    "code": "UNAVAILABLE",
    "message": "Something went wrong. Please try again."
  }
}
~~~

Suggested product codes:

- NOT_AUTHENTICATED
- NOT_FOUND
- CONFLICT
- INVALID_REQUEST
- UNAVAILABLE

Do not expose provider/framework/internal codes such as:

- Dapr errors;
- PostgreSQL errors;
- model/provider names;
- Runtime categories;
- canonicalization internals;
- stack traces.

Detailed diagnostics belong in logs/telemetry.

## 10. Concurrency and idempotency

The Product API must preserve the guarantees of lower-level Runtime/domain contracts.

The browser should not be required to understand Runtime idempotency keys or canonical revisions.

The server should:

- generate/manage idempotency keys where needed;
- reject or safely reconcile conflicting updates;
- deduplicate repeated clarification submissions;
- prevent stale responses from reviving obsolete state;
- preserve canonical version/concurrency rules.

Product responses may use CONFLICT when user action is required.

## 11. Clarification fidelity

The Product API may translate Responsibility #1 clarification payloads into UI-friendly question/options structures.

It must not:

- invent semantic answers;
- drop material options;
- silently change question meaning;
- weaken required clarification;
- turn optional context into explicit user input.

The user's response becomes explicit evidence through the existing Responsibility #1 contract.

## 12. Edit semantics

Changing an item is a semantic revision request, not a direct field patch.

The application layer decides how to:

- load the current canonical information need;
- provide prior context/evidence;
- start/resume the appropriate Responsibility #1 flow;
- create a new canonical version when accepted.

The Product API hides those mechanics.

## 13. Delete/remove semantics

The UI's **Remove** action means removal from the user's current collection.

Because canonical state is versioned and history/provenance may need retention, physical deletion must not be assumed by the browser contract.

Any future privacy-driven hard-delete capability should be specified separately with explicit retention and audit semantics.

## 14. Browser state

Keep client state small:

- authenticated session representation;
- list;
- selected item;
- current create/edit interaction;
- loading/error state.

The backend remains authoritative.

Do not mirror full Runtime workflow state into the browser.

## 15. URLs

Recommended SPA URLs:

~~~text
/
~~~

Landing when anonymous; Home when authenticated.

~~~text
/following/{id}
~~~

Open an item.

URLs should support refresh, browser back and direct navigation after authentication.

## 16. Security baseline

The Product API must:

- require authentication on protected routes;
- derive identity server-side;
- enforce ownership server-side;
- validate and bound request bodies;
- avoid trusting client-supplied internal identifiers beyond opaque product resource IDs;
- return no-store or equivalent for sensitive responses where appropriate;
- avoid leaking internal errors;
- follow the platform IAM's established session/token handling;
- configure browser origin/CORS/CSRF controls according to the chosen deployment/session mechanism.

Exact cookie/token transport is a deployment decision and should not be invented independently of the shared IAM contract.

## 17. Relationship to existing Runtime API

Existing Runtime lifecycle routes such as:

~~~text
/v0.1/runs
/v0.1/resume
/v0.1/cancel
~~~

remain internal/application-facing infrastructure contracts.

The web frontend should use only the Product API.

Conceptually:

~~~text
POST /api/v1/tracking
        |
        v
Application service
        |
        v
AgentRuntimePort.start(...)

POST /api/v1/tracking/{id}/responses
        |
        v
Application service
        |
        v
AgentRuntimePort.resume(...)
~~~

## 18. Future evolution

When downstream responsibilities are implemented, the same product resource may gain user-facing capabilities such as:

- actual monitoring state;
- results/updates;
- delivery preferences;
- pause/resume;
- notifications.

Those additions must not require exposing internal Responsibility numbers or architecture terminology.

## 19. Governing rule

The browser contract exposes:

> **what the user wants and what the user can do**

The application/backend owns:

> **how that meaning is interpreted, versioned, executed, authorized, persisted and recovered**
## Increment A browser consumer (5 November 2026)

The independent consumer uses the existing create/list/read/respond routes and
Platform IAM without changing this contract. Its clarification projection includes
the existing `question.id`, `multiple`, `allow_text` and `allow_skip` fields; answers
carry `question_id` plus exactly the selected option(s), explicit text or permitted
skip. Create has no browser-supplied idempotency key. An uncertain acknowledgement
must not cause an automatic repeated POST; check owned saved resources and resume
the exact acknowledged resource instead. [Implementation/topology limits](../implementation/consumer-increment-a.md).

## Independent consumer Research/Brief adapter (5 November 2026)

The consumer now uses the existing per-tracking Research and published-Brief
routes. Saved-resource ETag is carried unchanged in research start/rerun If-Match;
reruns bind the backend-approved predecessor. Cancel addresses the current run.
Brief history uses the existing `before` cursor, and exact publication reads remain
the sole source of displayed final content. No API or authority contract changes.
[Route mapping and live acceptance status](../implementation/consumer-research-brief.md).

## Academic Demo source selection

For Academic Demo source selection, `GET …/research` also returns
`on_demand_run_id`, the latest manual Research launch for the current saved
intent version, or `null` before the first manual launch. Send this value as
`previous_run` for a source-selected Research start. The `run` field can show a
scheduled investigation. Only manual launches advance the manual predecessor.
The start validates the predecessor and its terminal status under the tracking lock.

## Owner Research progress (21 November 2026, proposed)

Ordinary owner reads of `GET …/research` and `GET …/research/{run_id}` add a
`progress` array: an allow-listed projection of the run's retained events for
following Research and brief writing while a run is active. Each item has `kind`
and optionally `actor`, `summary`, `occurred_at`. Allowed kinds are Research
decisions, search, inspection, independent evaluation start/completion,
gap-recovery and correction admission, publication decision, and brief
composition start/completion/publication. Finishing-phase model completions appear
as `kind: "operation.completed"` with only `operation` (`propose`, `review`,
`brief:compose:N`, `brief:fidelity:N`), `occurred_at` and non-negative integer
`latency_ms`. Event `data`, queries, operation/event identities, prompts, usage and
cost are never projected, and unknown kinds are omitted. The array is built before
the existing source-passage projection, so restricted source wording in a summary
is replaced exactly as elsewhere in the view. The ordinary `events` field remains
`[]`; Workbench (`diagnostics`) reads are unchanged and do not include `progress`.

# Consumer browser transport

The optional same-origin `/browser` adapter maps the consumer tracking routes to
this API, injecting the existing Platform IAM bearer from a Secure/HttpOnly host
cookie server-side. Existing explicit-bearer API routes remain unchanged and do
not authenticate cookies. `/browser/me` and OTP verification return only user
and absolute session expiry, never bearer credentials. Every browser POST
requires the configured trusted HTTPS Origin and JSON. See the
[Issue #143 contract and acceptance gates](../implementation/issue-143-persistent-browser-session.md).
## DEV Admin execution discovery amendment (8 November 2026)

`GET /api/v1/admin/llm-traces` requires the existing authenticated ADMIN role in
the DEV-enabled composition. Optional `user` is the exact Platform userId resolved
using the authenticated tenant and existing owner fingerprint. Blank means all
eligible owners in that exact tenant. Optional `q` searches retained diagnostic
titles and tracking references server-side as literal, case-insensitive substrings.
`tracking` and `run` retain exact-record selection; `tracking=unbound` selects
unbound executions. Inputs other than `after` are bounded to 240 characters.

`view=needs` or `view=journeys` returns bounded `cards` with `ref`, `user_id`,
`owner_scope`, retained `title`, `attempted_at`, `time_basis` and journey count.
Cards use descending recorded attempt-start time, then owner/reference ascending;
missing starts fall back to first REQUEST then first recorded lifecycle event.
`after` is an opaque view/filter-bound keyset cursor. At most 100 cards are returned.
Default `view=events` retains chronological `items`, at most 100 events per page.
All views retain full-filter totals, capture gaps and separate financial receipts;
discovery does not imply complete payload capture. Unknown users/searches return
empty results; invalid identifiers/cursors return INVALID_REQUEST without fallback.

For tracking selection without a user, `ambiguous_owner` reports whether the full
selected set spans multiple owners, even if the current event page contains only
one. The Explorer refuses an ambiguous ownerless deep link rather than infer a
title/journey/original. Its `record_user` URL field is a selected record's Platform
userId, separate from global filters; it is translated to the existing API `user`
field and is not an additional server query parameter or authorization principal.

`GET /api/v1/admin/llm-traces/artifacts/{event_id}` authorizes the same exact tenant,
then checks and locks the record owner's existing retention/erasure/consent/rights/
restore state. The actual Admin is audited; selecting a user never impersonates
that user. All reads remain private/no-store. USER endpoints are unchanged.
The [v0.3 read authority contract](dev-llm-execution-explorer-v0.3.md) governs this
narrow diagnostic amendment. No new role, IAM grant, migration or directory exists.

## Demo review report

In the isolated localhost Academic Demo with Research available, `GET/PATCH /api/v1/admin/capabilities` includes the Boolean `continue_after_review_rejection`, initially `false`. Newly admitted runs capture the selected value. Terminal owner Research reads for opted-in runs can add a `review_report` with ordered checkpoint verdicts and structured issue severities or categories. Detailed reviewer prose remains under the existing Workbench authorization. Existing independent review, correction admission and publication rules apply to both modes.

An opted-in, completed run with a recorded withheld publication and a final Fidelity verdict of
`REJECT` can also return `withheld_draft` on the owner Research read. This optional field carries
the last candidate's title, summary, findings, explanation, uncertainties, limitations and
unresolved requirements as prose. Existing owner, lifecycle, privacy and source-display checks
apply. A source-passage veto or unsafe candidate leaves the field absent. The standalone Brief
tab labels the preview **Withheld draft**. Published brief reads and history continue to use
the independent publication decision.
