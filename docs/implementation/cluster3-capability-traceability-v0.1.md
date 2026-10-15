# Cluster 3 capability traceability

Implementation candidate, not formal completion. Workbook descriptions below were
read from `'Capability Register'!D28:D36`, `D23:D24` and `D14` in the authoritative capability
baseline on `845d6a6`. The workbook is unchanged. All scenario evidence is invented
Development material; no sealed Holdout was accessed.

The [authorized testing follow-up](cluster3-delivery-report-v0.1.md) records one
real-model accumulation success and a subsequent material historical-reconciliation
rejection. Retrieval v0.2 corrects long-query lexical recall with unpaid PostgreSQL
verification. WLD-02/03/05/07 semantic acceptance remains blocked or unverified;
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
