# Research: remaining contract guarantees and vendor questions

Public documentation rechecked 2026-10-10 UTC; no Research creation or provider
probe performed. Two mini tasks remain authorized at 110 credits each, subject to
the prerequisites in [consolidated authorization](12-consolidated-execution-authorization-v0.1.md).
Budget approval does not establish missing task ownership, recovery or retention contracts.

The [creation contract](https://docs.tavily.com/documentation/api-reference/endpoint/research)
documents model selection, stream and output-schema inputs, file grounding and
non-stream creation returning `request_id`. Errors include plan-limit and PAYGO-limit
responses. These descriptions do not establish this Free account's Research
entitlement, exact reservation timing or whether every failed/partial mini task is
capped at 110 existing credits. No caller-enforced maximum-credit, dollar or tool
count field was found in the inspected functional contract.

[Status retrieval](https://docs.tavily.com/documentation/api-reference/endpoint/research-get)
uses the task identifier and exposes progress/terminal status and optional usage.
This supports recovery after a known identifier is durably registered; it does not
prove recovery from a POST accepted before that identifier reaches the client.

The [streaming contract](https://docs.tavily.com/documentation/api-reference/endpoint/research-streaming)
exposes tool activity, sources, report chunks or structured objects, errors and a
done event. Its envelope `id` is described as a stream-event identifier; examples
include `evt_002`. It must not be treated as a durable task ID without a documented
mapping. The inspected contract provides no demonstrated creation-idempotency,
pre-disconnect task lookup, resumable stream or safe duplicate-prevention guarantee.

Questions requiring official, account-applicable answers (draft only; not sent):

1. Is Research mini enabled for this Free account/API key? What concurrency and task
   limits apply? Can entitlement/tariffs be verified without creating a charged task?
2. Does 110 credits bound the **entire** exact mini task, including searches,
   fetching, file grounding, structured output, partial failure and retries? When
   are credits reserved/debited? Are status reads charged? What happens with PAYGO
   and Auto upgrade disabled and insufficient existing credits?
3. What provider-enforced wall-time, tool/search/fetch or iteration limit guarantees
   termination? What are the terminal failure states and partial-result semantics?
   Does a client disconnect leave work running? Is cancellation available, and how
   is its completion and billing confirmed? A client timeout is not cancellation.
4. How can an accepted creation be identified after disconnect **before** receiving
   a durable task ID? Is there an idempotency key or lookup by caller operation ID?
   For streaming, which header/event supplies the pollable ID, and when? Can the
   existing task's stream be reattached or resumed without a second creation POST?
5. Is task ownership bound to a key, account or organization? Can another account
   retrieve a known ID? What happens after key rotation/revocation?
6. What TTL, deletion process and regional processing apply to inputs, uploaded
   files, intermediate sources, generated reports, events and usage logs? Do they
   enter training/product improvement? Which guarantees apply to Free Research
   specifically, rather than Search marketing or enterprise ZDR agreements?

Experiment A remains blocked on account-applicable cost/entitlement and bounded
lifecycle/retained-state guarantees. Known-ID polling is prepared, but lost-ID
creation must permanently retain its reservation and fence further jobs.
Experiment B additionally requires proven durable streaming task-ID recovery.
Do not replace it with two creation POSTs, guess an event-ID mapping or infer
idempotency from an SDK wrapper. No successful Research execution is claimed.

The [FAQ](https://docs.tavily.com/faq/faq) and [Help Center](https://help.tavily.com/)
were inspected; neither supplied the missing account-specific guarantees in the
retrieved public material. This records the inspected scope, not proof that the
vendor has no additional contract. Existing pricing/legal/source dossiers remain
the baseline. Written clarification or an applicable official contract is needed
before dispatch; another budget approval alone would not resolve these gates.
