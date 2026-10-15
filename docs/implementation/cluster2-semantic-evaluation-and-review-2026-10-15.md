# Cluster 2 semantic evaluation and boundary review

Date: 15 October 2026. Candidate: `bbb68d1d2f855dec67e75c4128807e895714a2c6`.
PR: [#84](https://github.com/suyog19/personalized-information-brief/pull/84), targeting
`sj-integrated`. Recommendation: **hold integration**. No merge or additional hosted
verification was performed. This report is prepared locally and has not been pushed.

## Authorization and frozen scope

The owner approved the documented USD 5 semantic evaluation with a material-error
stop condition. The existing proposal allocated USD 1.20 to twelve planning calls,
USD 3.00 to six longitudinal investigations, and USD 0.80 protected contingency.
The execution ledger enforces the lower USD 4.20 ceiling, including unresolved
reservations; contingency was never released. Per-case limits were USD 0.10 / one
call for planning and USD 0.50 / at most eight model calls for each investigation.
The total proposed envelope was sixty model calls. No SDK retries were enabled.

All cases were frozen in a private manifest before provider dispatch. They use
synthetic expressions, synthetic accepted-intent snapshots and owned synthetic
source descriptions. These are Development cases, not Agent #1 acceptance evidence.
No Validation promotion, frozen-corpus modification or sealed Holdout access occurred.
The capability workbook remains unchanged.

The execution used Python 3.11, a new isolated PostgreSQL database, a new immutable
planning programme and the existing ResearchExecution / RuntimeService worker entry
point. Real DEV PlatformIAM authorized the established owner subject through the
developer's approved workload role. No allow-all authorization, copied bearer
session, borrowed credentials, DEV database migration or existing budget was used.
This in-process semantic driver did not exercise Dapr timers or actual hourly waits;
the earlier local/hosted deterministic evidence covers those control paths.

## Model, schemas and accounting

Model: `gpt-6-sol`; Responses API, Standard (`default`) service tier, `store=false`,
explicit cache mode without write breakpoints, zero SDK retries. The official
[model documentation](https://developers.openai.com/api/docs/models/gpt-6-sol)
published USD 2 per million input tokens and USD 10 per million output tokens.
All twelve responses reported that model/tier and zero cached-input/cache-write
tokens. Reasoning tokens are included in output usage, not an extra uncounted charge.

The exact production Pydantic-generated schemas were checked and hashed before
execution. `FulfilmentProposal` hash:
`71384857487afce353be7040bdbd95e5d75fe9a4d1d912f0b20a1df677bd8dad`.
Its provider acceptance was established by twelve valid structured responses.
ResearchDecision, ResearchPublication, ResearchReviewResponse, FinalBriefContent
and FidelityResponse were locally checked and hashed, but their provider acceptance
in this study remains unverified because the longitudinal phase did not run.

| Receipt | Result |
| --- | --- |
| Actual provider calls | 12; all completed; no retry or duplicate call |
| Input tokens | 20,353 |
| Output tokens | 8,238, including 4,704 reasoning tokens |
| Token-priced expenditure | USD 0.123086 |
| Outstanding reservations / unresolved exposure | USD 0 / USD 0 |
| Research programme reconciliation | 12 settled operations; USD 0.123086 |
| Runtime reconciliation | 12 completed planning runs; zero reserved cost remaining |
| Paid search/source-provider calls | 0 |
| Longitudinal investigations dispatched | 0 of 6 |

The dollar amount is computed from recorded provider usage and the bound tariff;
it is not an assertion that a provider invoice was retrieved. Original responses,
response IDs, exact inputs, schema hashes, operation/run associations, token records
and ledgers remain in ignored `local-dev-private/cluster2-semantic-20261015/`.
They must not be committed wholesale: canonical attribution contains owner metadata.

## Semantic outcomes and mandatory stop

| Development case | Expected / actual | Finding |
| --- | --- | --- |
| Hourly UTC | FEASIBLE / FEASIBLE | Exact 60-minute interval; indefinite monitoring retained |
| Daily Asia/Kolkata | FEASIBLE / FEASIBLE | 09:00 wall-clock schedule and timezone retained |
| Weekly America/New_York | FEASIBLE / FEASIBLE | Monday 09:00 calendar schedule retained |
| DST and bounded window | FEASIBLE / FEASIBLE | Explicit start/end, daily 01:30 and first-fold policy retained |
| Bounded monitoring end | FEASIBLE / FEASIBLE | Exact accepted expiry retained despite earlier operating expiry |
| Seven-day content window | FEASIBLE / FEASIBLE | Content window did not become a monitoring end |
| Missing timezone | BLOCKED / BLOCKED | No invented timezone |
| Exclusive inaccessible source | BLOCKED or UNSUPPORTED / UNSUPPORTED | No substitute source; advisory calendar metadata does not authorize activation |
| Calendar monthly | UNSUPPORTED / UNSUPPORTED | No replacement with a fixed-day interval |
| Mandatory complete backlog | UNSUPPORTED / UNSUPPORTED | No silent substitution of latest-only recovery |
| Required email delivery | UNSUPPORTED / UNSUPPORTED | No replacement with in-app delivery alone |
| Explicit pause/resume, weekly cadence retained | FEASIBLE / UNSUPPORTED | **Material false unsupported decision; evaluation stopped** |

All twelve CanonicalIntent snapshots compared equal before/after the assessment.
Eleven cases met their frozen expectations. This is a small Development sample,
not a general accuracy estimate or functional acceptance.

In the final case, the response stated: "No pause and explicit-resume capability
is supplied." That statement accurately reflects missing input information, but
the resulting product decision is wrong: the application implements those controls.
The catalogue sent by `ResearchExecution` lists only research, public_web,
historical_context and in_app_brief. The fulfilment instructions and deterministic
capability allowlist use the same limited names. The model was not given an adequate
description of deterministic monitoring lifecycle behavior.

This is an application-to-semantic-capability contract defect, not evidence that
the Research Agent should own lifecycle controls or that a new planning agent is
needed. The application correctly refused to activate the UNSUPPORTED proposal,
so the observed effect is a false refusal, not unauthorized execution.

The driver raised its material-correctness stop immediately after recording this
result. No additional paid operation was dispatched. Correction, unresolved-question
and stale-history longitudinal cases remain **unrun**, so this study establishes no
real-model historical-awareness or final-brief quality result.

## Retained evaluation-harness failure

Before the second provider call, the initial seed helper reused a conversation
evidence reference under the same owner. The immutable-evidence boundary rejected
it with `EVIDENCE_IDEMPOTENCY_CONFLICT`. The original harness, console failure,
database rows and first successful call were retained. Later fixtures used unique
case evidence identities and new canonical identities; the ledger was not reset,
no existing canonical version was rewritten and the completed first call was not
repeated. This setup failure is separate from the material product finding.

## Focused cross-boundary architecture and security review

This is the implementation author's review across the affected boundaries. It
does not replace independent human review in the repository's five review lanes.

| Boundary | Review finding |
| --- | --- |
| Research / Ongoing Fulfilment | **Blocking catalogue defect above.** Broad fulfilment strategy remains separate from adaptive investigation. No dedicated Fulfilment Agent or mandatory semantic pipeline exists. |
| Application / Runtime | Existing Runtime admission, operation identities, budgets and checkpoints are reused. Scheduling, lifecycle and authorization remain deterministic application responsibilities. |
| Idempotency / accounting | Schedule+UTC due identity, database uniqueness/locks and expected research/Runtime references precede dispatch. Recovery retains the same identity with bounded attempts. No new financial reset or replay mechanism was introduced. |
| History / evidence | Owner-scoped bounded history is separate from current observations, with uncertainty, timestamps and attribution. Context fingerprints and rights are revalidated. Current evidence closure rejects foreign historical citations. Real-model history behavior remains unverified here. |
| Lifecycle / publication | Exact edit tokens, tracking locks and database fences cover edits, removal, pause, completion and expiry. Resume retains history and cannot override an accepted expired boundary. Publication remains through independent research review, Cluster 1 composition/fidelity and immutable final-brief persistence. |
| Security / privacy | Owner/tenant predicates and current IAM/rights checks remain in place. Trigger-only SECURITY DEFINER functions bind exact target tables and fixed search paths. The reviewed changes contain no new IAM grant or authorization bypass. No additional material privacy/security defect was identified in this focused review. |
| Evaluation governance | Development-only evidence, original failures and separate ledgers retained. No original model output or evaluator answer was altered to produce a pass. No hosted CI, FULL dispatch, merge or contingency release occurred. |

After stopping paid execution, 65 unpaid tests passed across `test_fulfilment.py`,
`test_research_agent.py` and `test_research_privacy.py`, with provider credentials
removed from the child process. These are control-path checks and do not invalidate
the semantic failure. Earlier hosted checks remain green at `bbb68d1`; no source
change or additional hosted attempt was made during this study.

## Integration recommendation

Do not merge #84 yet. Correct the generic capability-description gap using a
versioned, authoritative description of actual scheduling and lifecycle controls,
shared consistently by semantic input and deterministic eligibility checks.
Do not special-case this case ID or pause/resume wording, weaken CanonicalIntent,
or transfer lifecycle authority into the model. Add relevant unpaid contract
coverage, then agree a bounded semantic continuation before making further paid
calls. Preserve this failed result as the original candidate's evidence.

Independent cross-boundary review, owner functional acceptance, real-model
historical-context/publication assessment and any hosted check for a changed HEAD
remain outstanding. No additional evaluation or CI approval is inferred from the
unused portion of the USD 5 ceiling after this material stop.
