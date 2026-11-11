# DEV LLM execution trace v0.2

Issue #161's [v0.3 Admin discovery amendment](dev-llm-execution-explorer-v0.3.md)
supersedes only the owner-only Admin read restriction below. The authenticated
Admin may diagnose eligible owners in the exact same tenant/environment; payload
lifecycle, capture and ordinary USER ownership rules remain binding.

Owner requirement correction, 4 November 2026. This supersedes v0.1's diagnostic
content withholding. It changes only isolated DEV diagnostics; normal PIB privacy,
validation, authorization, evaluation and publication decisions remain binding.
Production logging policy remains undecided and capture stays DEV-gated.

## Exact originals and boundaries

With capture ON, record every actual provider-bound HTTP model request body and
every received application HTTP response body. OpenAI capture observes the pinned
SDK client's serialized HTTP request; Anthropic capture observes the prepared
HTTP request. Responses are intercepted before SDK/application validation.
Stored bytes, byte counts and SHA-256 describe the exact body at that boundary.
These are model message bodies, not TLS packets, compression/chunk framing,
authentication headers, cookies, URLs containing credentials or client secrets.
Transport authentication never enters the recorder.

Do not suppress or redact model payloads because PIB rejects them. This includes
malformed/non-UTF-8 bodies, HTTP errors, schema failures, privacy admission/review
rejections, evaluator objections, failed publication, and returned `thinking` or
`redacted_thinking` blocks. Sensitive-looking text inside the actual model payload
is still payload; matching a secret/payment pattern is not a diagnostic veto.
No selectively redacted artifact is described as an exact original.

The 0059 serving-role correction supplies a no-argument lifecycle-owned restore
row-lock helper for persistence and artifact reads. This changes no retention or
restore semantics: the application cannot update the gate or certify a restore.
The lock remains in the caller's transaction and post-lock eligibility checks
still apply. [Permission and regression evidence](../implementation/issue-134-trace-persistence-privileges.md).

Raw bytes are separate from parsed results, business dispositions, durable
receipts, evidence, canonical intent and user knowledge. Rejected originals never
become accepted business data merely because a diagnostic copy exists. No agent
reads the diagnostic store and tracing adds no model call.

## Authentication, isolation and lifetime

Use the existing authenticated owner context and server-side ADMIN authorization.
Event IDs never grant cross-owner access. Reads remain audited and private/no-store.
Originals live only in the separate private PostgreSQL diagnostic payload tables;
normal telemetry, exception messages and public product projections contain no raw
trace content. Copy/download is limited to the same authorized owner.

Keep the maximum 30-day trace lifetime, shorter retained source/evidence deadlines,
explicit source-rights withdrawal, owner deletion/clear, actual consent withdrawal
and restore invalidation. These controls are independent of business acceptance.
Ordinary generation/revision changes, edits, supersession, closed/stale/failed
workflows and product capability flags are not diagnostic erasure instructions.

Migrations 0055-0058 introduce explicit erasure state and narrow privileges. The
existing owner delete/clear and consent mutation statements atomically advance
authoritative counters; explicit conversation removal records an erasure marker.
The recorder binds counters before execution and rechecks them before persistence
and reads, preventing buffered copies from reappearing after deletion. Optional
diagnostic cleanup can fail without failing the PIB mutation: durable owner intent
still denies reads, and existing retention sweep retries physical cleanup. Normal
generation changes do not advance erasure state. The application role cannot reset
the diagnostic erasure table or mutate/delete stored originals directly.

The DEV capture switch remains persisted, default ON, versioned and audited.
OFF stops future full-content capture and preserves existing retention controls.
Neither ON nor this policy correction reconstructs missing historical originals.

## Restrictions must be specific

Anthropic documents preserving returned thinking blocks intact, including encrypted
`redacted_thinking` data. The reviewed guidance does not establish a blanket ban
on retaining those returned blocks. Encrypted or provider-hidden reasoning is not
decrypted or reconstructed; material the provider never returns cannot be logged.
[Anthropic thinking guidance](https://platform.claude.com/docs/en/docs/build-with-claude/extended-thinking).

`display_excerpt=false`, a privacy DENY, an evaluator objection or a product
capability setting is not by itself evidence of an unavoidable legal/provider
restriction on isolated owner DEV diagnostics. Existing outward product passage
rules remain unchanged. This owner-approved private diagnostic policy is separate
from publishing, sharing or reusing source passages.

Actual source expiry/rights-withdrawal markers still apply. Per-source contractual
terms must be assessed by their actual basis; this change does not certify every
third-party license or invent a provider-wide legal prohibition. Any verified
additional restriction needs a named, narrow basis and visible reason rather than
an undisclosed blanket content filter.

## Execution reliability and explicit gaps

The centralized service owns enablement, routing, serialization, hashing and
failure handling. Hooks buffer immutable body bytes; outer flush performs payload
work on the standard Python executor after execution deadlines. A late processing
worker has no persistence authority. Public diagnostic boundaries contain errors;
logging cannot alter provider attempts, retries, replay, settlement or PIB results.
Caller cancellation retains its existing behavior and request cleanup still runs.

Capture is best effort when disabled, storage/processing fails, a process stops,
or retention forbids a copy. COMPLETE, DISABLED, CAPTURE_FAILED, NO_RESPONSE_RECEIVED,
PURGED_OR_MISSING and explicit retention/restore denial remain distinct. Gaps never
authorize paid replay or reconstruct originals. Bounded waits still add diagnostic
completion work; thread offload is not a hard realtime CPU/memory sandbox. GIL and
host/process exhaustion remain shared-process limits. Backups and downloaded
copies retain their established independent lifecycle obligations.
