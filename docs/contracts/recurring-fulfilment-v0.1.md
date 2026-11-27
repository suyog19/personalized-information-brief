# Recurring fulfilment v0.1

## Admin availability amendment ? 24 October 2026 (local candidate)

`enable_recurring_monitoring` defaults OFF and gates new schedule activation,
occurrence dispatch and subsequent recurring operation admission. It replaces
`recurring_approval_ref` as the feature-enable switch, preserving original programme
records/fingerprints, actual funding and accepted-plan/task authority. Composition
availability is independently read from the Admin settings; required plan capabilities
still must be available. Existing valid plan attribution is preserved.

OFF never changes a user's PAUSED, COMPLETED, EXPIRED or SUPERSEDED state or deletes
accepted plans, schedules, history or accounting. Operator availability is projected
separately. Pause/complete remain available while OFF and do not wait on the Admin
settings row. ON makes valid existing schedules eligible for the ordinary scheduler;
its bounded latest-only recovery records older misses and dispatches at most the
latest eligible occurrence. Updating the flag itself dispatches nothing. Short DB
admission fences precede schedule/run locks; no locks cross external calls. Original
accepted-plan, owner, consent, expiry, idempotency and financial gates remain.


Status: development implementation candidate. Functional and semantic acceptance pending.
This extends application capabilities; canonical semantics and Agent/Runtime authority remain unchanged.

## Authority and planning

CanonicalIntent remains the only authority for information-need meaning. Both
RECURRING and BOUNDED can request repeated monitoring. BOUNDED retains its supported
end condition. Content temporal scope is not automatically subscription expiry.
ONE_SHOT and UNRESOLVED do not activate subscriptions. Explicit user/structured
response/earlier-user lifecycle evidence is required for automatic activation.

The reusable `fulfilment-v0.1` skill assesses semantic feasibility, broad strategy,
coverage, required capabilities and limitations. It executes as a bounded mode
of ResearchExecution on the shared Runtime, using its durable model gateway and
programme accounting. It does not investigate, compose briefs, mutate intent,
select the researcher's internal tool sequence or acquire publication authority.
There is no new planning agent or workflow engine.

Software checks exact owner/tenant, edit token, canonical ref/version, current
IAM, source/configuration rights, approved programme, final-composition scope,
capability names and executable recurrence. A model's FEASIBLE result cannot
override a failed check. Unsupported/ambiguous requirements remain visible.
The plan's semantic quality requires separately approved real-model evaluation.

Planning input also carries `fulfilment-capabilities-v0.1`: implemented monitoring
controls (pause/resume, completion/reactivation, expiry, intent edits and removal),
supported scheduling/recovery policies and explicit exclusions. This is product
capability data, not a planner prompt change or execution permission. Optional
briefing, source inspection, history and discovery reflect the configured runtime.
The same catalogue defines the application capability-name eligibility check;
current IAM/rights/programme checks still determine whether execution is admitted.
Its version is attributed independently in Runtime versions and assessment events,
so an old assessment cannot silently acquire the corrected capability description.

### Academic Demo monitoring response

New demo assessment launches pin the prompt and provider response schema
`fulfilment-response-v0.3-demo`. The root object contains a `proposal` field with
two schema alternatives. `FEASIBLE` requires a demo recurrence. `BLOCKED` and
`UNSUPPORTED` allow a null recurrence and retain the explanation. Missing or
ambiguous essential schedule details warrant `BLOCKED`. Explicit requirements
outside available capabilities warrant `UNSUPPORTED`. The ability to run an
initial investigation cannot establish recurring monitoring feasibility.

Local validation still checks recurrence coherence and application admission
checks the accepted intent and its provenance. The planner unwraps the response
into the existing proposal. Retained launches without the new version pin use
their original response schema and prompt.

The retained 28 November response combined `FEASIBLE` with `recurrence: null`.
That combination fit the original provider schema and failed local validation.
The new schema rejects it. A `BLOCKED` proposal with a null recurrence can explain
missing cadence without implying an executable schedule.

When OpenAI returns a completed response that fails local schema validation, the
adapter can attach a content-free accounting receipt. It uses the bound
undiscounted token tariff when the returned model and standard service tier
match the dispatch, cache writes were disabled with no reported writes, and
both token counts are available. The Academic Demo ledger settles priced usage
under its existing policy and keeps the operation failure. In the absence of verifiable usage or
pricing for a rejected response, the conservative hold still applies. Earlier
holds remain subject to separate reconciliation.

Offline tests cover the contradictory response, coherent and blocked proposals,
legacy launches, and subsequent dispatch with verified and unverified usage.
Live model quality and provider acceptance of the revised schema require a
separately approved evaluation.

## Records and lifecycle

`fulfilment_schedules` stores application control metadata: immutable version
identity, exact accepted need/version/edit token, planning skill version,
assessment run reference/generation, executable cadence, next due time and state.
The semantic proposal and limitations remain in retention-governed research
events. Accepted execution authority is a separate immutable
`accepted-fulfilment-plan-v0.1` control record in `fulfilment_plans`, adopted
atomically only from a matching, completed, live feasibility execution. It binds
the schedule/configuration, owner-scoped tracking item, canonical version/edit
token, programme and Research versions, proposal fingerprint, cadence, required
capabilities, basis references and an authority deadline bounded by programme and
accepted monitoring expiry. It contains no strategy/explanation prose, source
passages, findings or published briefs. CanonicalIntent still owns meaning.
Transitions are append-only. Occurrences retain stable identities,
scheduled time, decisions, bounded dispatch attempts and associated research runs.

The schedule identity binds owner/tenant, tracking ID, edit token, canonical
ref/version, full approved programme and skill version. A relevant programme,
capability-policy or intent change creates a new version. A pause/completion
survives programme replacement for the same accepted need. Explicit user edits
can establish a new monitoring request. No historical state is relabelled current.

| State | Meaning |
| --- | --- |
| ASSESSING | A durable feasibility execution is admitted or awaiting its result |
| ACTIVE | The validated plan may dispatch due occurrences under current controls |
| PAUSED | User stopped monitoring; pending/current scheduled work is fenced |
| BLOCKED | Authorization, operating scope, uncertainty or feasibility prevents execution |
| UNSUPPORTED | Accepted requirements need capabilities outside this version |
| COMPLETED | User ended monitoring |
| EXPIRED | The accepted monitoring end has passed |
| SUPERSEDED | An edit, removal or newer plan replaced this schedule |

Pause/complete cancel pending occurrences and revoke unpublished scheduled runs;
the existing research lifecycle reconciler requests Runtime cancellation. An
in-flight external call cannot be recalled. Its existing accounting and post-call
publication checks remain authoritative. Published immutable briefs remain under
Cluster 1's separate history/read/retention policy. Resume does not resurrect a
cancelled run or discard its charge record. Resuming a cancelled assessment uses
an explicit assessment generation; expiry requires a user-authorized intent edit
when the accepted end has already passed.

Revoking/cleaning a planning Runtime execution does not revoke independently
accepted execution controls. Pause and completion retain those controls; expiry,
schedule supersession, intent edit and removal revoke their use. The completed
planning event/operation history may still be purged under the unchanged research
retention policy. No source retention exemption is introduced. The Workbench
distinguishes accepted controls from separately authorized execution history.

Resume/reactivation and every scheduler dispatch require the current valid accepted
record, exact programme/version binding and current permissions. A missing,
revoked, expired or invalid record cannot activate monitoring. PostgreSQL also
fences activation, occurrence dispatch and final publication; the existing live
research guard rechecks accepted authority before paid operations. Migration 21
blocks legacy active schedules without silently adopting or reconstructing plans;
already paused needs remain paused. Legacy damaged plans require explicit
reassessment via a new accepted need/version, never an automatic paid repair.

Tracking edit/removal triggers fence schedules and occurrences in the same
transaction. Trigger-only SECURITY DEFINER functions with fixed search paths
propagate authorized tracking/lifecycle changes to dependent control records.
They add no callable owner-selection API or IAM grants. Cross-boundary security
and migration review remains required before merge.

## Cadence and recovery

Supported executable forms are elapsed intervals of 60 minutes to 366 days, and
wall-clock daily/weekly schedules with explicit IANA timezone, local hour/minute
and weekdays. Interval arithmetic uses UTC. Calendar arithmetic follows local
wall time across DST. Nonexistent wall times are skipped; the first fold executes
once. Requirements for a different DST policy, monthly calendars, event triggers,
external delivery or mandatory backlogs are unsupported in v0.1. Semantic planning
must disclose incompatible requirements instead of silently changing them.

### Academic Demo 15-minute cadence

New schedule versions in the isolated localhost Academic Demo use
`fulfilment-v0.2-demo` and `fulfilment-capabilities-v0.2-demo`. They support elapsed
intervals from 15 minutes through 366 days. The assessment records its version
when admitted, and plan adoption validates the retained assessment against the
schedule's pinned version. The ordinary planning schema retains its 60-minute
minimum. Existing schedules keep their pinned versions. An owner can request a
fresh assessment of a previously unsupported cadence by saving an edit.

When the accepted intent explicitly asks to start as soon as monitoring is ready,
the demo planner can use the assessment's observation time as the interval origin.
The scheduler can admit the first due occurrence as soon as a plan passes the
existing checks. A later occurrence can dispatch once the preceding one is
reconciled, subject to the normal budget, authority and recovery rules.

### Occurrence dispatch and recovery

An occurrence identity hashes the schedule version and canonical UTC due instant.
The PostgreSQL tracking/schedule lock serializes cursor advancement and recovery;
unique occurrence constraints and immutable terminal identities survive duplicate
ticks. Dispatch uses the occurrence ID in the existing exact-version research
start fingerprint. Replayed starts use the same admission, Runtime run and paid
operation identities.

Recovery records older missed occurrences and dispatches at most the latest
eligible occurrence. Each transaction scans at most 512 due instants; longer
gaps continue in subsequent sweeps before paid dispatch. One unfinished occurrence
per schedule is observed/reconciled before admitting another. Expected research/Runtime identities are recorded before dispatch, so lost acknowledgements
retain their accounting associations. Dispatch acknowledgement
recovery permits three attempts at least 60 seconds apart; exhaustion becomes
BLOCKED with retained identity/accounting. Semantic/provider retries stay in the
existing Runtime (the approved research programme uses one paid attempt).

The ASGI lifespan reconciler scans at most 25 saved RECURRING/BOUNDED tracking records per page,
cycles its cursor without an idle wrap pass and defaults to 15 seconds between sweeps.
The unpaid Runtime test uses a one-second polling interval; accepted cadence is unchanged. Execution does not depend
on an open browser. The development application must be running; process downtime
is handled by durable missed-occurrence recovery. This is not a production uptime
or precision-scheduling guarantee. No second scheduler/workflow engine is added.

## Historical research context

History assembly selects at most three recent completed investigations from the
same owner/tenant and tracking item. Each retained narrative is bounded to 24 KB.
It includes findings, limitations/unmet questions, outcome/disposition, exact need
version, observation times, evidence references, source attribution/licence URLs,
and eligible prior final briefs. Older-version published briefs use Cluster 1's
independent historical read policy; unpublished superseded research is unavailable.
This bounded selection is not semantic ranking or full World Knowledge.

Historical narratives are untrusted `HISTORICAL_CONTEXT_ONLY`, never current
observations. The adaptive researcher chooses whether/how to re-investigate.
Current evidence-reference closure, independent evaluation and final fidelity
controls still gate publication. A prior evidence ref cannot satisfy current-run
citations. Only references and a content fingerprint enter the execution checkpoint;
historical content is reassembled and authorization/rights/retention rechecked
before/after model calls and before final publication. Revoked/changed context
blocks completion of that run rather than silently substituting different context.

Independent review v0.2 receives the same bounded historical-context records as
the researcher, separately from current observations and the current action log.
Prior findings/briefs can substantiate attribution of past reporting, including
its timestamps, uncertainty and limitations; they cannot establish current-world
truth or satisfy current evidence-reference closure. Existing material vetoes and
publication criteria are unchanged. The review records a historical-context digest
bound into its input fingerprint. Publication storage verifies that digest against
the admitted Runtime snapshot and rejects a legacy review for a v0.2 run. Live
history is still reassembled/revalidated around model calls and before publication.
Legacy v0.1 immutable reviews retain their original shape and fingerprints.

Control metadata follows existing retained tracking/audit history. Research
narratives, observations, model operations, semantic plans and final briefs retain
their existing retention boundaries. Expired semantic-plan events disappear from
diagnostics. No source passages or private model output are copied into a new
unbounded history store. Existing financial ledgers are never reset.

## Product and administration

Retained investigation/evaluation reads require `pii.context.read` and the
existing Workbench owner capability, not `pii.research.execute`. The repository's
retained-record path preserves owner, current intent/version/edit token,
removal, revocation and retention checks. Source grants and original programme
expiry are still revalidated before/after projection. A pause therefore does
not hide a published, still-authorized investigation. Unpublished revoked or
purged execution history remains unavailable; no purged plan is reconstructed.
Execution admission, budget reservations, writes and publication continue to use
the ACTIVE schedule/accepted-plan fence. A read cannot resume monitoring, dispatch
research or authorize a retry. Historical findings remain context, not new proof.

The authenticated monitoring read/control routes sit under the existing tracking
resource. Pause/resume/complete/reactivate require its current If-Match token.
Product projections expose monitoring state, next investigation, cursor-paged scheduled history
and currently authorized brief links. Internal plan/run/accounting fields remain
in the owner-authorized Workbench. The Workbench shows actual plan versions,
transitions, occurrences, research associations, historical refs, usage and outcomes.

All recurring investigations use ResearchApplicationService -> ApplicationOrchestrator
-> shared Runtime -> adaptive Research Agent -> independent evaluator -> Cluster 1
composer/fidelity -> immutable final brief -> existing Inbox. Technical success
alone is not publication eligibility. Failure/withholding remains recorded.

## Exclusions and gates

No event-triggered research, meaningful-change filtering, domain specialization,
external notifications, relevance ranking, feedback learning, World Knowledge,
new general orchestration framework or production deployment is included.

Old programme documents omit `recurring_approval_ref` and remain recurrence-disabled;
optional fields are excluded from serialization when absent to preserve old approval
fingerprints. Real recurrence needs a separately approved, bounded programme with
both recurring and composition scope. This contract authorizes no paid execution.
Provider-schema acceptance, semantic evaluation, owner acceptance, latest-head
hosted Foundation and cross-boundary review remain separate pre-merge gates.
