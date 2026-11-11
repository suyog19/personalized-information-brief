Superseded for DEV content/retention decisions by the owner-corrected [v0.2 full-fidelity policy](dev-llm-execution-trace-v0.2.md). Historical verification below applies to its stated revision.

# DEV LLM execution trace v0.1

Owner-approved implementation scope: issue #134, 4 November 2026. This is a
diagnostic extension to the integrated development application. It adds no agent,
workflow engine, external sink, provider call, publication authority or production
policy. Root Runtime version envelopes and ModelRequest fingerprints are unchanged.

## Ownership and interception

`ExecutionTraceService` owns enablement, whole-artifact privacy screening, routing,
buffering and capture-gap handling. `TraceSink` is the replaceable persistence
boundary; the sole initial adapter is private PostgreSQL. Bootstrap binds a service
to an application's Database. An invocation carries that service explicitly;
another application cannot replace its destination through a process-global sink.

Runtime execution, application ingress and presentation establish trusted owner
and lifecycle context. DurableModelGateway supplies logical operation identity,
attempt ordinal, fingerprint, versions, receipt replay and accounting outcomes.
Provider selection supplies nested non-durable call identities. Semantic agents
contain no tracing instrumentation, switches, policy or storage logic.

OpenAI and Anthropic hooks expose final provider arguments and original received
bodies. Hooks do not select a sink, evaluate a switch or persist data. Supported
production dispatch remains behind these adapters; architectural tests guard the
boundary. A future call through the approved infrastructure needs no logging at
its semantic call site. A new provider must expose the same final-payload hooks.

## Exactness

Outbound exactness means the complete explicit arguments handed to the provider
client: instructions, ordered input/messages, final projected schema and explicit
parameters. OpenAI records `submitted-sdk-arguments`; Anthropic records
`submitted-json-object`. Their JSON serialization represents those actual argument
objects. It is not described as original TLS bytes or provider-hidden instructions.

Both adapters record `http-response-body` bytes before SDK/application structured
validation. Error bodies follow the same policy. No response is synthesized after
a timeout or connection failure. No summaries, clipping, selective redaction or
reconstruction are stored as originals. SHA-256 and byte length describe retained
original artifacts. Downloads return the same stored bytes; UI segments do not
truncate storage, copying or downloads. Original response, parsed validity,
independent semantic review and publication are separate outcomes.

Authentication headers, cookies and secret-store values are never passed to the
recorder. The active provider credential is used only for an in-memory exclusion
check and never becomes event metadata.

## Independent artifact decisions

Request and response are screened separately before persistence. An otherwise
allowed request can be retained while its response is withheld, and vice versa.
`WITHHELD_BY_POLICY` removes the entire artifact, including an error envelope.
It never stores a selectively redacted replacement.

Existing technical secret/payment guards apply to complete unvalidated bodies,
nested JSON strings and numeric payment values. Anthropic `thinking` and
`redacted_thinking` blocks, including malformed partial envelopes identifying those
blocks, veto the entire response artifact. Only bounded, known numeric usage fields
may survive as safe metadata; arbitrary provider metadata keys do not.

The existing local privacy-admission adapters explicitly prohibit raw-text disk
caches and inspect input without positive retention admission. The three registered
privacy decision schema versions therefore withhold their raw artifacts; their
attempt identities and safe status/usage remain visible. Adding a privacy admission
contract requires an explicit central retention-policy review, not call-site logging.
No additional semantic privacy calls are introduced for diagnostics.

States are distinct:

| State/event | Meaning |
| --- | --- |
| COMPLETE | The original artifact was retained, with representation, size and digest. |
| WITHHELD_BY_POLICY | Content/rights/consent/restore/retention authority refused the whole artifact. |
| DISABLED | The persisted DEV switch refused new full-content retention. |
| CAPTURE_FAILED | Diagnostic serialization/settings/storage failed; no exact artifact is claimed. |
| NO_RESPONSE_RECEIVED | No provider response was available; financial exposure remains unknown. |
| REPLAYED | An existing successful durable receipt was reused; no new request was sent. |
| BEFORE_DISPATCH_REFUSED | Existing execution controls refused dispatch. |
| PURGED_OR_MISSING | Originally complete bytes are no longer available; no reconstruction is offered. |

## Storage and lifecycle

Additive migrations 0052–0053 create separate settings, setting audit, invocation,
event and byte-payload tables. The switch defaults ON in DEV, including upgrades.
Bootstrap exposes capture and Admin APIs only when
`PIB_DEPLOYMENT_ENVIRONMENT=DEV`; schema presence does not enable production capture.
Destination configuration belongs to bootstrap; the UI accepts no storage paths.

All reads and captures enforce owner scope. ADMIN is checked server-side, then
raw retrieval is restricted to that authenticated owner's records. Knowing another
owner's run or event ID grants no access. Successful artifact lookups append a
content-free access event to the existing audit store.

Captured payloads have a maximum 30-day DEV lifetime and inherit shorter source,
run, conversation, World, Attention, feedback and personal-context dependencies.
The store reuses source-storage/lineage checks and configured private-context
checks; absent authority withholds capture. Retained reads use the existing
historical source path without bypassing expiry or provenance.

Generation and consent revision are bound and locked during capture/read. Expected
generations in existing request metadata must match. The configured restore
verifier also applies to private records. Generation/consent changes and tracking
or research revocation physically delete owner payload copies through narrow
privileged triggers. Restore epoch changes delete trace payloads. Existing lifecycle
expiry calls the narrow trace purge function; original immutable evidence and
financial purge behavior remain unchanged. Content-free diagnostic identity/status
may survive byte deletion. The application role cannot UPDATE/DELETE payloads or
rewrite invocation/events; bootstrap reapplies those restrictions after broad grants.

The trace switch does not delete existing captures. OFF stops new full-content
writes; baseline security audit, Runtime receipts, telemetry and finance continue.
ON applies to future capture and never reconstructs history. Saved Admin changes
notify the bound service so active DEV work observes them; the persistence
transaction rechecks OFF under a shared lock. Restart reads the persisted value.

Backups and already downloaded copies are separate retained copies. This feature
does not claim to erase external exports or certify backup deletion.

## Failure, chronology and financial meaning

Provider hooks only prepare bounded-lifetime in-memory artifact buffers. The outer
Runtime/application/presentation scope owns the buffer; nested gateways share it.
Persistence happens after the applicable capability/provider deadlines. A slow or
failed diagnostic sink cannot trigger a provider timeout or a paid retry. Buffer
loss at process interruption is a capture gap, not permission to replay a charge.

Each sink operation is bounded; a failed write may attempt one content-free gap
write. An unavailable fallback stops the remaining flush. No queue, retry daemon,
new recovery loop or LLM call is introduced. Caller cancellation propagates;
diagnostic cancellation cannot undo a committed provider receipt or settlement.

Events retain actual occurrence timestamps separately from insertion time. Pagination
orders by occurrence time plus a stable event identity, including concurrent calls
whose buffers flush in a different order. Owner/run/information-need correlation
comes from existing application relationships. Pre-Research Formation/presentation
remain separate lifecycle calls, searchable through the information need.

The index reconciles against authoritative model operation metadata to expose
missing traces and incomplete flushes. A failed index read means completeness is
unknown. Historical absent payloads are unavailable, never retrospectively rebuilt.

Provider-reported token counts, cache counts and reasoning counts remain distinct
from normalized/estimated usage. ACCOUNTED events describe already committed Runtime
accounting; tracing never books, settles, releases or edits money. Receipt replay
adds no paid attempt or duplicate settlement. Actual provider billing is unknown
unless explicitly supplied by a provider; neither current adapter supplies invoice
amounts. Tariff estimates, admitted reservations, settled accounting and ambiguous
exposure must never be summed as though they were independent actual charges.

## Verification boundary

Deterministic spies, PostgreSQL, Runtime, API, UI/browser, restart, concurrency and
failure tests establish engineering behavior only. Paid calls, real-IAM acceptance,
deployment and merge are outside this authorization. See the implementation report
for exact commands, measurements, review findings and remaining evidence gaps.

## Additional protected-content and lifecycle details

Existing shared post-response policy vetoes discard the entire buffered response; the independently permitted request remains eligible. Mandatory output-review failure also withholds an unreviewed response. No additional privacy model is called.

Historical research dependencies and conversation/context/learning evidence references are saved before byte persistence, so later checkpoint changes or removal of source rows cannot make old content appear independent. Generic run/source retention also bounds the copy. Private IAM and restore preflight run without diagnostic lifecycle locks; a short locked transaction rechecks local authority and dependency identity before persistence or read.

ADMIN does not waive existing source-passage display rules. The raw read/copy/download endpoint returns whole-artifact withholding for restricted wording, even when intact internal storage is authorized.

If a diagnostic deletion trigger fails, it emits a fixed content-free warning and lets authoritative revocation commit. Liveness immediately denies the bytes; the existing owner expiry operation retries physical cleanup. Database/operator failure can therefore delay physical deletion and requires operational follow-up. Cancellation still propagates.

The current financial projection reads logical Runtime operations and the matching research funding ledger, including unresolved reservations. It is separate from historical token/event totals. Non-durable local-ledger signals copy existing reservation/outcome receipts; they do not create a second ledger or settle charges. Missing or mismatched funding remains unknown.

## PR136 follow-up corrections

Migration 0054 adds explicit APPLICATION diagnostic scope and scalar exact-run
tracking correlation. Shared conversation identity is never tracking ownership.
Research admission, start-run, conversation execution, feedback and Attention
references resolve at most one distinct tracking identity; genuine ambiguity is
unassociated. Authenticated application calls need no fabricated Runtime row.
All other liveness/privacy fences remain binding. Presentation binds its owned
tracking record explicitly. Diagnostic application identities do not create money
receipts or enter Runtime financial projections.

Full-payload screening, serialization, hashing, raw usage extraction and extra
request-generation parsing occur at outer flush on the standard Python executor.
Hooks retain borrowed final argument objects and immutable response bytes only;
providers must not mutate captured argument objects. Pending privacy veto drops
the whole artifact before processing. A processing worker has no persistence
capability; late completion after timeout cannot write raw data. All public trace
boundaries contain diagnostic exceptions so PIB results, accounting and replay
remain authoritative. Caller cancellation continues to propagate. Host resource
exhaustion and GIL contention are not hard realtime isolated by threads.

See [targeted findings and deterministic control evidence](../implementation/issue-136-targeted-followup.md).
