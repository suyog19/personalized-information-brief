# Cluster 3 capability traceability

## Final acceptance assessment, 15 October 2026

All eight capabilities have implemented engineering/control-path behavior; none
is promoted to formally accepted. The latest authorized A:2 attempt retrieved
one exact persisted A:1 revision, then synthesis truncated before independent review
or publication. New synthesis output version has unpaid tests only and pending
provider acceptance. All original failed evidence remains. Self-review is not
independent human certification. See the [delivery report](cluster3-delivery-report-v0.1.md).

| Capability | Deterministic evidence | Real-model / real DEV evidence | Recommendation |
| --- | --- | --- | --- |
| WLD-01 persistent reuse | PostgreSQL persistence, immutable history/replay | Historical A:1 committed; new A:2 reused one revision but did not complete; normal DEV unrun | Owner acceptance pending |
| WLD-02 authorized retrieval | Bounded post-eligibility limit, rights/owner/temporal negatives | New real-model-selected retrieval succeeded under real IAM; longitudinal conclusion unreviewed; DEV unrun | Semantic/functional acceptance pending |
| WLD-03 consolidation | Exact context, contradiction/review guards, atomic conflict/recovery | Original material reconciliation rejection remains; new A:2 operational failure before evaluator | Blocked |
| WLD-04 freshness | Expiry/revalidation/withdrawal and temporal filters | No completed new freshness scenario; DEV unrun | Pending |
| WLD-05 Signal identification | Identity allocation, dedup/link constraints | Planned continuity/event cases unrun; no precision evidence | Pending |
| WLD-06 Signal continuity | Exact revisions, lifecycle links, history/replay | Subsequent Event/correction cases unrun; DEV unrun | Pending |
| WLD-07 meaningful change | Independent vetoes, qualified composition and UI controls | Original historical-reconciliation rejection unresolved; no new evaluated no-change/indeterminate outcome | Blocked |
| WLD-08 temporal understanding | Effective/observed/published/corrected distinctions and temporal queries | Historical A:1 qualified; discovery/correction continuation unrun | Pending |

Implementation candidate, not formal completion. Workbook descriptions below were
read from `'Capability Register'!D28:D36`, `D23:D24` and `D14` in the authoritative capability
baseline on `845d6a6`. The workbook is unchanged. All scenario evidence is invented
Development material; no sealed Holdout was accessed.

The [authorized testing follow-up](cluster3-delivery-report-v0.1.md) records one
real-model accumulation success and a subsequent material historical-reconciliation
rejection. Retrieval v0.3 retains the v0.2 lexical recall correction and adds bounded
authorization-aware selection; cumulative context v0.2 preserves consulted revisions.
Unpaid PostgreSQL/Runtime verification is recorded in the delivery report. WLD-02/03/05/07 semantic acceptance remains blocked or unverified;
the other planned longitudinal cases remain unrun. No workbook status is promoted.

| ID | Exact workbook description | Implementation | Unpaid verification / semantic corpus |
| --- | --- | --- | --- |
| WLD-01 | Persist evidence-backed claims independent of individual runs. | `core/world.py`, `adapters/postgres/world.py`, migration 0022; selective narrative records with explicit source-run dependencies | `test_world_knowledge.py`: reuse across distinct needs, immutable history/replay; A–C, I |
| WLD-02 | Retrieve authorized reusable factual knowledge. | `WorldQuery`, `WorldKnowledge`, `WorldResearchTool`, adaptive `retrieve_knowledge` action | Owner/tenant/read-policy/rights tests; text, exact identity, kind, history, relationship and temporal query controls; A–L |
| WLD-03 | Reconcile facts and contradictions across runs. | Exact prior revision, narrative qualifications, evolution and relationship statuses; independent review v0.3; transactional batch | Exact-context/foreign evidence/review binding tests, concurrent correction; B, C, F, G, I |
| WLD-04 | Recheck aged, disputed or superseded facts. | `revalidate_after`, freshness/status filters, source inspection guidance; live rights/context revalidation | Freshness filtering and stale-source withdrawal tests; B, C, H, K |
| WLD-05 | Recognize distinct developments across source publications. | Separate SIGNAL/EVENT kinds, exact PART_OF continuity, selective corroboration; independent semantic deduplication criteria | Endpoint/situation control tests; A, E, F. Deduplication semantic accuracy remains unmeasured |
| WLD-06 | Track corrections, revisions, cancellations and reversals. | Append-only qualified revisions, reversible identity links and lifecycle states; retained evidence/review lineage | Prior/current and source correction tests; A, C, F, I; immutable publication regression |
| WLD-07 | Separate material world change from duplicated coverage. | Nonexclusive world/knowledge/correction/repetition/history/no-change/indeterminate assessments; evaluator hard veto criteria; research API/UI/Workbench | Distinct temporal/change gate tests, no-change versus indeterminate UI; A, C–E, H, I |
| WLD-08 | Distinguish effective, observation and processing times. | Qualified effective/planned/published/corrected times, observation/recording time, temporal retrieval | Cancelled-plan guard, as-of and effective-time retrieval, browser presentation; A, C, D, I |
| WLD-09 | Share permitted public intelligence without private-data leakage. | Reuse across authorized owner contexts; no automatic wider promotion. Cross-user/global and organization membership sharing deferred | Owner/tenant negatives, source rights and derived-copy revocation; J, K. No cross-user sharing claim |
| FUL-06 | Assemble authorized historical, user and world context. | Existing `ResearchHistory` unchanged, separate knowledge retrieval; shared researcher/evaluator bindings | Existing historical-context suite plus repeated and automatic recurring world-aware Runtime fixtures; H |
| RES-07 | Track conflicting sources and preserve uncertainty. | Durable narrative contradiction/refinement and qualified relationships; research and brief review vetoes | Prior-context/evidence/qualifier tests and corpus B, C, G, I |
| RES-08 | Limit repeated searches, source inspection and unnecessary calls. | Free bounded local retrieval, directed revalidation and existing durable replay; no extra required model stage | Durable-tool and replay tests, repeated investigation fixture; matched history-only comparison remains unrun |

Test paths: `tests/unit/test_world.py`, `tests/integration/test_world_knowledge.py`,
`tests/runtime/test_final_brief_workflow.py`,
`tests/runtime/test_recurring_fulfilment_workflow.py`,
`web/src/Developments.test.tsx`, `web/browser-tests/world.spec.ts` and existing
research/history/briefing/lifecycle suites. Corpus: 12 cases, 35 occurrences,
`evals/world/development/longitudinal-v0.1.json`, admitted by the separate manifest
digest and `pib.evaluation.world inspect`. Corpus admission is not a semantic pass.

Review all five lanes before merge; shared evidence/security/migration contracts
require cross-boundary review. No Cluster 1/2 review exception carries forward.

## Consolidated functional-acceptance preparation, 15 October 2026

Functionality is frozen at implementation `e163cf8`; consolidated verification uses
`1edf49e`'s identical production source. The following closure labels follow the
owner's current assignment. The exact workbook descriptions above remain authoritative
and unchanged: in particular WLD-06 also covers corrections, cancellations and reversals;
Signal continuity spans WLD-05/06. No workbook status has been promoted.

| Capability / closure label | Implemented engineering behavior | Deterministic evidence | Actual real-model semantic evidence | Actual real DEV application evidence | Remaining limit / recommendation |
| --- | --- | --- | --- | --- | --- |
| WLD-01 Persistent reusable World Knowledge | Owner-scoped immutable narrative revisions, source dependencies, atomic commits | PostgreSQL accumulation, cross-investigation reuse, replay and retention tests | One earlier A disclosure independently QUALIFY, fidelity ACCEPT, World COMMITTED | None for Cluster 3; current normal DEV image lacks World capability | Engineering verified; qualified initial semantic evidence only; owner acceptance pending |
| WLD-02 Authorized retrieval | Ranked lexical/exact/type/time query; eligible-result limit after bounded IAM/rights selection | Denied higher ranks do not crowd out permitted lower ranks within horizon; owner/tenant, rights, freshness/time and stable ordering negatives | Earlier mirror failed historical reconciliation; no paid corrected-candidate reuse result | Workload STS, health and unauthenticated login/refresh verified; no funded World retrieval | Engineering verified; explicit bound failure is not absence; post-fix semantic/owner acceptance pending |
| WLD-03 Knowledge consolidation | Exact consumed versions, cumulative context, independent review, atomic guarded mutation | Empty/different/duplicate retrievals, context bounds, forged omission/fingerprint denial, concurrent conflict and replay | Earlier A mirror MATERIAL REJECT remains a blocker | No normal DEV consolidation demonstrated | Engineering verified; replay the failed behavior under new authorized identities before semantic acceptance |
| WLD-04 Freshness/revalidation | Freshness/status/as-of filters, earliest retention, current rights checks before model/replay/publication | Expiry/withdrawal/derived-copy purge; earlier context revoked after later empty lookup blocks model dispatch | Funded aged/disputed longitudinal behavior unverified | Grants valid at preflight; no World-aware live revalidation journey | Engineering verified; upstream notification and backup erasure remain operational limits; acceptance pending |
| WLD-05 Signal identification/deduplication | Distinct Signal/Event kinds, exact PART_OF, independently judged continuity and repeated-origin semantics | Kind/link/schema negatives, repeated-information Runtime and browser fixtures | Model recognized repetition, but its incomplete historical account was rejected; no accepted continuity result | None | Engineering verified; identity/deduplication quality requires A2/A4 outcomes; acceptance pending |
| WLD-06 Signal continuity and revision | Stable exact identities with append-only correction, refinement, cancellation, supersession and contradiction | Concurrent revision/reconciliation, historical source correction and cancellation, durable repeated retrieval/publication | C and I controlled paid cases remain unrun | None | Engineering verified; no forced Signal or fabricated relationship; semantic/owner acceptance pending |
| WLD-07 Meaningful-change analysis | Separate world/knowledge/source-correction/repetition/discovery/no-change/indeterminate assessments; publication veto | UI no-change versus indeterminate, conflict withholding, faithful history and independent veto regressions | A disclosure qualified; A mirror materially rejected; no corrected end-to-end pass | None | Engineering verified; incomplete coverage cannot count as no-change; original material blocker remains |
| WLD-08 Temporal world understanding | Distinct effective/planned/published/corrected/observed/recorded times, historical query constraints | Effective/as-of/freshness and cancelled-plan guards; source-qualified browser projection | First disclosure preserved historical/source versus October retrieval, unknown effective/current patch status; remaining cases unrun | None | Engineering verified; D2 and longitudinal temporal evidence plus owner demonstration needed; acceptance pending |

The [delivery report](cluster3-delivery-report-v0.1.md) records focused review and
current verification counts; the [single bounded continuation proposal](cluster3-paid-evaluation-proposal-v0.1.md)
covers A/C/I/D/H and two normal DEV investigations. Fixture control paths and the
model-based research reviewer are not independent human certification. Existing
five-lane/cross-boundary review obligations remain; no new review process is added.
