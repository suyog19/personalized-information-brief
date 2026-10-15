# Cluster 2: recurring fulfilment with historical awareness

Status: implementation candidate; local verification in progress; no functional acceptance or paid execution authorized.
Base: sj-integrated, d28b3ef9a0e48f419a72c153ade2a42f7b1f2aec.

## Initial architectural assessment

1. CanonicalIntent.semantic_payload represents lifecycle with the Lifecycle enum
   and an attributed lifecycle_basis. Cadence, delivery and temporal_scope are
   Meaning values (prose, authority, evidence references), not executable schedules.
   Canonicalization and Agent #1 remain unchanged.
2. ResearchApplicationService, ApplicationOrchestrator, ResearchExecution,
   PostgresResearchSessions and ResearchBudgetOperations already provide exact
   owner/version admission, durable Runtime starts, budget reservations, independent
   review, composition and immutable publication. Recurrence must reuse these.
3. The monolith already reconciles PostgreSQL outboxes in ASGI lifespan tasks;
   Dapr owns durable agent execution. A bounded due-record reconciler can use this
   stack without introducing another workflow engine or scheduler dependency.
4. Research sessions provide owner-scoped completion, observation and permit reads;
   rights are revalidated before model operations. Final briefs have their own
   owner-scoped, retention-aware read service. Historical context must use these
   boundaries, retain run/evidence/time attribution, and never join current evidence.
5. Semantic feasibility and broad strategy belong to a reusable research skill.
   The application validates actual capabilities, rights, schedule and operating
   bounds, then records the accepted executable projection separately from intent.
6. ResearchExecution can invoke the skill through its existing durable model gateway
   and financial controls, and supply bounded historical context to adaptive research.
7. A distinct planning agent is unnecessary. A bounded assessment execution mode is
   useful because assessment precedes activation and must not start an investigation.
   It uses the same ResearchExecution binding, Runtime and accounting, with a separate
   result type. It does not prescribe the researcher's internal investigation steps.

## Decisions and limits

Python's standard-library zoneinfo performs timezone calculations. The small
Windows-only tzdata data dependency is pinned to the locally verified 2026.5
distribution; Linux retains the pinned image's existing system zone data. This
does not add a scheduling framework or another execution engine.

The explicit recurring or bounded monitoring lifecycle is the user's recurrence request. Execution also
requires a separately approved recurring programme reference, current IAM, source
rights and existing aggregate/per-run budget controls. Old approvals default to
disabled. No paid calls are authorized by this implementation.

Schedule/plan versions bind the exact intent version, edit token, programme and
planning skill. Occurrence identity binds schedule version and UTC due instant.
Dispatch retries reuse one immutable research start. Unknown charges never acquire
new identities. Recovery records older missed occurrences and launches only the
latest eligible occurrence. Unsupported cadence or required backlog semantics stay
blocked without weakening CanonicalIntent.

Historical context is a bounded same-owner, same-tracking selection, separately
labelled as historical and revalidated at use. Evidence remains run-local. This
does not implement World Knowledge, relevance or meaningful-change filtering.

Review lanes: Ongoing Fulfilment, Research Intelligence, Evidence & Independent
Evaluation, and Product & Platform. Shared contracts/migrations require cross-boundary
review before merge. No push, hosted CI or real-model evaluation is authorized yet.
