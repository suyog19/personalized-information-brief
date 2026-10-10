# Research gate resolution and vendor-ready decision request

Reviewed 2026-10-10. No Research task was created. No provider API probe was made;
the read-only dashboard follow-up is recorded below. Original authorization covers two110-credit mini creations; another
budget approval is not needed to advance to ordinary Research after its gates pass.
The exact original cases are preserved in PR64's follow-up capsule without changes.
Its gate assessment and empty ledger floor have zero dispatch authority.

| Requirement | Finding | Evidence class / action |
|---|---|---|
| Mini credit ceiling | Official pricing explicitly publishes a per-request maximum110, minimum4. This is stronger than a merely estimated average. | DOC resolved published model tariff; Free-account applicability, whole-task coverage and status charges remain unconfirmed. |
| Ordinary creation identity | Non-stream POST returns request_id with pending status; GET accepts that task identifier. | DOC/SRC supports polling after durable registration. |
| Progress and result | Status responses distinguish pending/in_progress from completed/failed; report string or structured object and source metadata are documented. | DOC, not EXECUTED; no measured progress cadence or partial-output guarantee. |
| Input rights | A uses a fixed synthetic HTTP ETag question, no personal information or attachment; B's file is owned synthetic text. | Prepared inputs satisfy the nonpersonal/owned-input requirement. |
| Work limits | No inspected creation parameter sets maximum searches, iterations, credits or task duration. Domain selection and short output are not iteration controls. | UNVERIFIED provider-enforced termination bound; required under document12. |
| Disconnect / cancellation | A known ID can be polled. Client timeout cannot confirm cancellation. No inspected cancellation or accepted-creation lookup contract. | Hold110 permanently and fence on ambiguous creation; never create a duplicate. |
| Streaming identity | Event envelope id describes a stream event, with examples such as evt_002. | DOC resolved semantics; pollable task-ID mapping/recovery remains absent. B remains blocked. |
| Ownership / state | Bearer authentication is specified, but task lookup authorization scope, key rotation, state lifetime and deletion procedure are not established. | UNVERIFIED; require account-applicable contract/support answers. |
| Cash boundary | Refreshed Free dashboard still has PAYGO and Auto upgrade off,22/1000 used and978 remaining; no setting changed. | DISCOVERED read-only UI. Full key equality was historical, not repeated here; recheck key/cash controls immediately before activation. |

Sources: [pricing](https://docs.tavily.com/documentation/api-credits),
[creation](https://docs.tavily.com/documentation/api-reference/endpoint/research),
[status](https://docs.tavily.com/documentation/api-reference/endpoint/research-get),
[streaming](https://docs.tavily.com/documentation/api-reference/endpoint/research-streaming).
The machine-functional schema remains pinned and unchanged. Public references and
section-specific observations are registered in `sources/followup-public-contract-review.json`.
Those observations are not an archived HTML/specification snapshot.

The [rate-limit contract](https://docs.tavily.com/documentation/rate-limits) resolves
another boundary: Research creation is20 requests/minute for either key environment;
polling uses the default100/minute Development or1000/minute Production limit.
Production keys require a paid plan or enabled PAYGO; this investigation will not
enable either. These are request-rate limits, not task concurrency, internal tool
counts or duration limits. [Research best practices](https://docs.tavily.com/documentation/best-practices/best-practices-research)
recommend mini for narrow tasks and polling for background work, but provide no
termination deadline. Session tracking groups related calls; it is not documented
as creation idempotency or lost-ID recovery.

Read-only dashboard follow-up at2026-10-10 15:55 UTC: after refresh both PAYGO
controls and Auto upgrade remain unchecked. The default Development key row and
account counter both show22 used. Invoices shows no invoices and no upcoming
payments. Overview/Billing expose no per-request debit record in the inspected
views; this is a scoped observation, not proof that a Logs API or other account
surface cannot expose one. No key was unmasked, no tariff probe was made and no
setting changed. This supplements the earlier offline capsule without altering
its capture-time gate assessment or historical ledger. The account remains at978
displayed credits; future activation still requires fresh exact credential matching.

Rights have a documented answer that should not be disguised as a privacy guarantee:
[Platform Terms](https://www.tavily.com/terms), sections6.5–6.6, allow Tavily and
third-party AI providers to retain/use AI inputs and outputs for model improvement
and constrain output use under third-party rights. Section5 permits limitations
for Free Trial; this does not prove every Free subscription is a trial. Section6.2
addresses AI introductory charging; sections3.2(x) and6.6 remain relevant to
disclosure and use. Synthetic input avoids confidentiality exposure; it does not
establish task-specific deletion/TTL or license third-party source prose. Retain
only source facts/structure/IDs/usage and hashes unless additional rights are clear.
No ZDR promise is applied to Research. Task authorization ownership is a separate
question from intellectual-property ownership.

The minimum vendor decision packet for **A first**, drafted but not sent:

1. For our Free account with PAYGO and Auto upgrade disabled, confirm Research mini
   entitlement and concurrency. Confirm the published110 maximum covers the entire
   attached exact A request, internal searches/fetches/retries and failed/partial
   work; identify status-read charges and whether the complete lifecycle remains
   within that110 hold. Confirm insufficient credits cannot cause cash charges.
2. State a provider-enforced maximum duration or finite search/tool/iteration bound
   for mini and its terminal failure behavior. After client disconnect, how is
   ongoing work bounded? Supply supported cancellation, if any, and billing/state
   confirmation. If there is no cancellation, specify the finite termination bound.
3. Confirm GET task lookup is account/key scoped, behavior on rotation/revocation,
   task retention lifetime and a deletion/support recovery procedure. For accepted
   creation with no received ID, can support identify it by UTC/request metadata
   without another creation POST? No customer credential is included in this packet.
4. For **B only**, identify the header/first event containing the pollable task ID
   and its guaranteed ordering, or provide a caller identity/idempotent lookup
   mechanism. Explain recovery/reattachment after disconnect without another POST.

Public contracts answer model tariff and known-ID polling but do not supply these
remaining account/lifecycle guarantees. This is the precise reason A was withheld;
it is not blocked simply because cancellation is unavailable or because no actual
job has yet been observed. Document12 requires bounded work and retained-state/task
identity gates, which this review cannot waive. A can proceed under existing budget
authorization once applicable answers and fresh account confirmation pass, and a
reviewed async adapter durably registers IDs before polling. Unknown creation must
retain110 and stop the campaign. B stays unexecuted until its additional recovery
guarantee passes. No successful task, terminal state, generated citation quality or
actual Research debit is claimed.

Campaign exposure stays29 existing credits/USD0; Research allocation220 is unused,
not a committed reservation or reusable refund. All seventeen original operations
are preserved. [Core analysis](22-core-anomaly-investigation-v0.1.md) supplies the
separate three-credit diagnostic proposal and required allocation amendment.
The [current final matrix](21-final-capability-matrix-and-closure-v0.2.md) retains
Research DOC/SRC/DISCOVERED preparation and UNVERIFIED execution/lifecycle status.
Provider closure remains incomplete pending these guarantees and actual evidence.

Validation:48 deterministic workbench tests; Ruff/format and strict typing for28
Python files;199 workbench integrity entries with credential-pattern scan;30 dossier
source records and local links; historical nine-Search/eight-Core sealed verifiers;
nine network-entrypoint denials and13 offline MCP interception checks all pass.
These checks do not establish provider Research semantics. GitHub CI outcomes are
reported on the final PR heads; full repository/browser/durable suites follow the
repository's draft-PR skip policy. No production semantic code changed.
