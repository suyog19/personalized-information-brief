# Saved-items lifecycle v0.1

This extends PR #27's local capture slice with owner-scoped list, natural-language
edit, and removal. Start with the [local web runbook](local-web-experience-v0.1.md).
`local-dev.ps1 up` now applies migrations 0001–0005 and verifies the new schema.
The IAM flow and memory-only browser bearer are unchanged. No monitoring exists.

## Product boundary

| Route | Behaviour |
|---|---|
| `POST /api/v1/tracking` | Capture a new expression |
| `GET /api/v1/tracking` | Current caller's non-removed collection, most recently changed first; ID breaks timestamp ties |
| `GET /api/v1/tracking/{id}` | Saved details or current working/clarification/error state; supplies an opaque HTTP `ETag` |
| `POST /api/v1/tracking/{id}/responses` | Answer the current question |
| `POST /api/v1/tracking/{id}/changes` | `{ "message": "…" }`, with the last detail response's `ETag` in `If-Match` |
| `DELETE /api/v1/tracking/{id}` | Remove from the collection; 204 with no body |

The precondition is an opaque product token, not a canonical version. Missing or
malformed `If-Match` is 400. A different command using a consumed/stale token is
409. Identical retries replay the durable command, including after acceptance;
they do not start a new run. Foreign resources and removed resources return the
same 404 as absence. All routes authenticate through shared IAM. Only HTTP parsing,
headers and bounded error translation belong in the handler.

## Revision bridge and history

`TrackingService` reserves an immutable `ChangeCommand` under the product row lock.
`ApplicationOrchestrator` selects Responsibility #1, preserves the product ID and
conversation, and chooses a new execution ID and evidence reference. The command
stores its exact start envelope before dispatch, so GET or an identical retry can
reconcile a lost acknowledgement through existing Runtime idempotency.

Responsibility #1's execution binding accepts a trusted `revision_base_version`.
It loads that exact owner-scoped immutable canonical version, seeds `WorkingIntent`
from its semantic payload, and provides its supporting evidence alongside the new
user expression. Existing Formation, clarification, Fidelity and canonicalization
run normally. The commit precondition remains the selected base version even if a
newer version appears before admission/replay. Existing deterministic canonical
CAS rejects a stale proposal. No application code patches canonical JSON, invents
a proposal, or writes a canonical artifact outside #1.

Acceptance advances the product's current linkage. Previous canonical versions,
conversation evidence, Runtime operations and edit commands remain durable. An edit
does not create an unrelated product item. Previous accepted linkage is retained
while the new execution is working or needs input.

Projection writes check both execution identity and strictly increasing Runtime
revision. Old polls cannot overwrite a newer execution or mark its admission.
Response reservation also checks execution identity. An obsolete clarification
cannot resume a later edit. Canonical conflicts map to the product `CONFLICT`.

## Persistence and removal decision

New migration `0005_tracking_lifecycle.sql` adds `removed_at`, a current-collection
ordering index, opaque tokens for existing rows, and `pii.tracking_changes`.
Applied migrations remain unchanged. The index/ledger stores linkage and commands,
not copies of accepted semantic truth or credentials.

Removal is a durable product tombstone. Every collection/read/admission/projection/
response-reservation path observes it; late work cannot revive the item. Row locking
serializes competing edits and removals. Historical canonical meaning is retained.
Removing an item closes the product resource and cancels its current non-terminal
Responsibility #1 execution through the existing Runtime boundary. Canonical and
audit history remain preserved. Product API only calls `TrackingService.remove`;
the service reserves removal and calls `ApplicationOrchestrator.cancel`, which
inspects Runtime status and uses `AgentRuntimePort.cancel(CancelRequest)`.

The owner-scoped row lock freezes the current execution and commits `removed_at`
before external cancellation. That tombstone is the durable removal command;
`removal_completed` in the existing JSON record acknowledges terminal Runtime
state. No new schema migration or separate ledger is needed. The record retains
the exact admission envelope, canonical linkage and owner. All normal access is
404 as soon as removal is reserved. Edit/resume/projection cannot replace the
frozen run. CREATED, RUNNING and WAITING_FOR_USER are cancelled; COMPLETED, FAILED
and CANCELLED need no new cancellation. If admission acknowledgement was lost,
the exact START is replayed before status/cancellation, fencing a racing late
dispatcher without creating another execution identity.

Cancel uses the observed revision and a deterministic product/run-scoped command
key for that revision. A Runtime concurrency conflict triggers a fresh status read
(at most three attempts per pass); other failures retain the incomplete command.
Runtime still owns terminality, revision CAS, idempotency and the Dapr termination
outbox. A cancellation that commits before its acknowledgement is lost is recovered
by observing CANCELLED, without issuing another semantic operation.

DELETE returns 204 only after terminality and completion acknowledgement. If the
process fails between reservation/cancellation/completion, a retry of incomplete
DELETE can finish it. The existing server reconciler also drains pending removals
in bounded batches, independently of browser retry. Older tombstones without the
completion marker are reconciled too, closing waits left by the initial slice.
Each persisted principal is still authorized by Runtime. Completed duplicate DELETE
returns 404; the browser treats that as already removed after a lost HTTP response.
Removal is not an erasure/retention-policy API.

## Read projection and UX

Saved reads use exact canonical linkage without invoking Runtime or another LLM.
Unfinished commands reconcile through the existing execution boundary. Titles use
accepted subjects/goal. Cadence is the exact accepted text and is omitted when
absent. After edits, deterministic text includes current goal, subjects,
requirements with strength/polarity/conditions, sources, location/time, cadence,
delivery, lifecycle basis and unresolved targets. Superseded original instructions
are retained as evidence but do not appear as current meaning.

Home keeps the composer first, followed by the collection and an empty state.
Details support Edit and an inline Remove confirmation with Keep it. Remove is
also available while working, awaiting clarification or displaying a failure. Edits are
plain-language forms and reuse the conversational clarification screen. Browser
Back/forward, direct URLs after re-login, focus changes and working announcements
are preserved. Phone/tablet/desktop share one interaction model.

## Verification and limits

See [delivery evidence](../status/saved-items-lifecycle-v0.1.md). Deterministic tests
establish boundary/durability behaviour; real browser/model calls establish the
new revision path. Agent prompts and provider-facing semantic schemas are unchanged.
No benchmark tuning, HOLDOUT inspection or semantic-promotion claim is made.
The existing deferred semantic promotion status remains in force; this product
integration does not authorize or substitute for a release-quality broad paid gate.

Refresh requires another OTP login. No pagination is needed for this local slice;
ordering is explicit and can support future cursor pagination. Very large
conversation evidence remains subject to existing Runtime/context limits. Exact
canonical text can be more verbose than a generated friendly synopsis. No #2+,
feeds, notifications, production sessions or deployment are introduced.
