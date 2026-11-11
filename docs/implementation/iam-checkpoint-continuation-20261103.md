# Bounded IAM checkpoint continuation ? 3 November 2026

## Concrete failure and diagnosis

The retained personalized Kubernetes/Ray run stopped at research-action:5:decide
before provider dispatch. Platform IAM returned HTTP 429 after three read-only,
freshly signed attempts for pii.context.read. The adapter reported
PLATFORM_AUTHORIZATION_UNAVAILABLE as AUTHORIZATION_DENIED; Runtime made the
run terminal and its failed operation could not be replayed. No later model
charge was incurred. The historical response body, headers and server request ID
were not retained, so its exact gateway/backend cause is unknown.

A fresh legitimate DEV workload SigV4 query returned 200/USER_ELIGIBLE. The
apigw-requestid header confirms API Gateway traversal. Local platform HTTP API
infrastructure specifies default rate 5 requests/second, burst 10; this is not
proof of the deployed limits or which layer emitted the historical 429. The
existing developer role lacks apigateway:GET for deployed mapping inspection.
No IAM grants, throttles or shared configuration were changed.

## Targeted correction

Only NEW Research admissions pin platform-iam v0.3. Existing failed runs remain
terminal. The adapter retains bounded fixed service-error classification,
Retry-After seconds and validated gateway/request IDs, without response bodies,
credentials or personal content. Known throttling types, read-only transport
failures and transient 5xx may qualify. Explicit denial, quota, unsupported policy
and generic/unclassified 429 do not qualify for automatic continuation. A gateway
request ID alone is not a transient classification.

Reuse the current Dapr RECOVER activity/timer loop. Runtime stores dependency_wait,
a run-wide monotonic authority_waits count (maximum three), and an absolute
five-minute deadline. Retry-After is honored; a minimum wait beyond the remaining
bound is refused. Successful progression clears the current wait, not the total
allowance/deadline. Cancellation and compatibility checks remain binding.

A model guard's exact BEFORE_DISPATCH receipt may become DEFERRED. Its operation
identity, request fingerprint, attempt count and run/programme reservation remain
unchanged. No zero settlement or immutable completion/:usage event is emitted.
The deferred receipt and wait allowance commit atomically so process failure
cannot reset the allowance. Reclaim uses current owner/run/version/source fences,
a due bounded wait and the typed no-dispatch proof; it atomically consumes the
wait and performs the existing fresh guarded authorization checks. It does not
consume another model-call/paid-attempt allowance for an undispatched claim.

Runtime verifies all pending receipts and inclusive held totals before waiting:
only proven DEFERRED claims are eligible; ambiguous STARTED and unresolved work
never acquire a new before-dispatch proof. Unknown/dispatch/after-response paid
outcomes are not replayed. A process failure before proof persistence retains
ambiguity and fails closed. Cancellation racing proof persistence keeps the run
terminal and preserves proof/holds without arming another wait. Exhausted/cancelled
holds are not silently released; existing authorized reconciliation remains required.

UI polling changes from 1.5 to 5 seconds on normal and diagnostic Research views,
reducing repeated live IAM reads without caching permissions. Eligible waits show
'Research paused temporarily' with preserved progress and cancellation guidance.

## Verification

Focused synthetic PostgreSQL tests exercise held accounting, exact inclusive
model/attempt limits, restart, duplicate workers, changed identities/fingerprints,
owner/version/context denial, deadline/exhaustion, cancellation races and crashes
before/after deferral persistence. Actual Dapr timer execution demonstrated one
wait followed by one successful provider dispatch. These fixtures prove execution
control, not live Research or publication quality. Independent boundary review and
browser A/B acceptance results are retained separately. No historical run is
mutated, no permissions or publication authority are weakened, and nothing is
pushed or merged.


## Live acceptance correction: quote provenance v0.2

The new stateless A investigation reached a schema-valid paid proposal, then the
unchanged source-membership validator rejected a supporting excerpt absent from
its cited observation. All paid receipts were successful/settled; no independent
review or publication occurred. This is a producer defect correctly stopped by
provenance enforcement, separate from IAM availability.

New admissions pin research-reference-repair v0.2. Its existing single producer
repair allowance covers invalid identifiers OR supporting-excerpt provenance
objections; the two classes never receive separate retries. The shared passage
membership helper preserves the original CRLF/excess-blank-line rule exactly.
No source, quote, factual claim or semantic qualification is automatically edited.
The objection names the offending assessment and its admitted observation. A
retained affected assessment cannot switch observations to make its quote match.
The producer must supply a complete revised proposal, which undergoes the original
validators and a fresh independent Research review, followed by normal Composer,
Fidelity and publication gates. A second defect still rejects. Legacy v0.1 quote
mismatches remain fail-closed without this correction. Existing finishing-call
headroom covers the same one repair call; no financial ceiling is enlarged.

Independent review found no blocking semantic/privacy/source issue. Focused unpaid
coverage includes exact valid quotes, malformed/spliced/horizontal-space defects,
one successful repair, second-defect rejection, source-binding integrity, shared
ID/quote allowance and fresh independent acceptance/veto. A normal linked rerun
may be admitted only after the genuine version change and exact prior settlement;
the failed historical run is never reopened. Any A/B comparison discloses this
engineering-retest version and the personalized privacy-wrapper recovery limit.


## Final live acceptance result

Two eligible qualified partial briefs published with six supported findings each,
independent Research QUALIFY and final Fidelity ACCEPT. Both passed saved Inbox
readback after refresh and owner reauthentication. The personalized brief covered
Jobs and GPU setup constraints; the stateless linked retest covered Jobs reliability
and narrowly scoped alpha integration. Both disclosed that Ray evidence was not
acquired under robots/source controls, so neither completed the platform comparison.
The original stateless failure and its settled charges were retained.

Personalization assessment is INCONCLUSIVE, with no demonstrated benefit attributable
to knowledge. The single pair is confounded by different inspected windows, the
stateless engineering retest and unequal gap-recovery admission: personalized
follow-up was declined because privacy-wrapper capacity could not be certified;
stateless follow-up was admitted, made zero new tool acquisitions and received
fresh reassessment. No gap was closed and no second follow-up occurred.

No live IAM wait or quote-repair operation was needed in the successful trials;
those recovery mechanics were verified by controlled unpaid fixtures/Dapr execution,
not by fault injection into paid work. Both mechanisms passed independent boundary
review. IAM verification:147 focused unit,43 PostgreSQL,1 actual Dapr recovery and70 UI
checks. Quote verification:86 focused unit (overlapping prior groups) and3 actual
Dapr/PostgreSQL publication/veto checks. Relevant type, formatting and build checks
passed. Additional real exposure including the failed trial was USD1.313820 across
53 completed provider calls; cumulative USD15.136672. Historical USD0.524488 holds
remain separate and unchanged. No new uncertain charge or outstanding reservation
remains for these trials. All work is local; no push, merge or shared deployment.
