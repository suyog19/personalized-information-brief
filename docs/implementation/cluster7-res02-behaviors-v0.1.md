# RES-02: Search Provider Abstraction - development behavior baseline v0.1

Status: OWNER-APPROVED v0.1 development behavior baseline (20 October 2026);
final functional acceptance and capability promotion remain pending. Baseline and Gate A: [increment readiness](cluster7-increment2-gate-a-v0.1.md).
Independent acceptance record for RES-02: PENDING owner review.

Each row specifies observable positive, prohibited negative and edge behavior.
D = deterministic obligation; S = semantic judgment tested only with scripts here;
L = real provider/model verification, unrun and separately governed.

| Requirement | Observable behavior | Positive | Negative | Edge | Test group |
| --- | --- | --- | --- | --- | --- |
| RES-02-01 | Discover only currently eligible operations | valid registration visible | missing credential or revoked rights hidden/blocked | catalog changes between decision and dispatch | `catalog_admission` |
| RES-02-02 | Understand meaningful differences and select one operation | registry collection and record-kind preserved | unknown ID or cross-contract extension rejected | same query with different collection remains distinct | `selection_extensions` |
| RES-02-03 | Use several admitted capabilities when justified | settled unsuitable first operation then alternate | no implicit fanout or provider instantiation | empty results are not evidence of absence | `settled_fallback` |
| RES-02-04 | Enforce IAM, rights, limits and finance outside model | admitted zero-cost TEST operation records receipt | denied IAM/reservation prevents adapter call | replay after rights revocation denied | `runtime_controls` |
| RES-02-05 | Handle typed failure and uncertain charge safely | settled UNAVAILABLE can inform next choice | ambiguous operation cannot retry or fallback | same identity changed args conflicts; known overrun retained | `ambiguity_replay` |

D: registration/schema bounds, authority/rights, history lineage, IAM/reservation,
operation identity/replay and error fences. S: relevance, provider suitability,
query choice, freshness needs, whether a repeated operation has value and whether
stopping is justified. Scripts exercise actual agent/tool coordination and expose
state but cannot establish real-model semantic quality. L: live schema acceptance,
credential entitlement, tariffs, rights, provider differences and actual quality.
No live verification is authorized. Every test result must distinguish these.

Scope limits: no universal freshness threshold, provider quality ranking, automatic
fanout, exact-query cache, cross-owner reuse or inherited factual authority.
The report maps implemented tests and explicitly unrun cases; proposed behavior
is not marked accepted from a fixture pass.

## Requirement / scenario / test / evidence mapping

All listed new selectors are in `tests/unit/test_discovery_reuse.py` (U) or
`tests/integration/test_discovery_reuse.py` (P, actual isolated PostgreSQL).
PASS means deterministic/scripted control-path evidence only.

| Requirement | Positive / negative / edge selectors | Evidence and remaining judgment |
| --- | --- | --- |
| RES-02-01 | U `test_catalog_admission_requires_current_credentials_and_every_right`; U `test_removed_registration_cannot_release_retained_success` | Visible/hidden/revoked credentials and rights; removed registration cannot replay. No live eligibility certification. |
| RES-02-02 | U `test_selection_extensions_survive_and_collection_changes_are_distinct`; U `test_selection_extensions_reject_unknown_or_cross_contract_arguments`; U `test_direct_unregistered_or_invalid_requests_never_dispatch` | Required collection/kind survive, wrong fields/values/version/limits denied; different collections return different controlled matches. Suitability is S, not a classifier. |
| RES-02-03 | U `test_efficiency_counts_real_agent_tool_coordination` unsuitable/unavailable variants; U `test_execution_binds_registered_registry_and_records_exact_selection` | Scripted sequential decisions; actual router dispatch and selection history; no fanout. Live complementarity unrun. |
| RES-02-04 | U `test_runtime_controls_prevent_dispatch`; P `test_registry_postgres_admission_prevents_adapter_dispatch`; P `test_registry_postgres_replay_changed_arguments_and_revoked_rights`; U `test_dev_replay_rejects_registered_but_ineligible_simulated_capability` | IAM, operation/cost admission, restart/replay/fingerprint/rights and DEV fences; programme tariff controls additionally covered by existing `test_research_budget_freeze.py`. |
| RES-02-05 | U `test_ambiguity_replay_preserves_started_receipt_without_retry`; P `test_ambiguous_exa_retains_paid_exposure_and_prevents_registry_fallback`; U `test_efficiency_counts_real_agent_tool_coordination` unavailable variant | Same-identity ambiguity remains STARTED; existing RuntimeService fails run before further dispatch. Settled unavailable supports another decision. All prices/unknown exposures here are synthetic. |

Result/run attribution: [engineering report](cluster7-increment2-report-v0.1.md).
No acceptance, model quality or real second-provider execution is inferred.

## Accelerated portfolio implementation supplement

Owner approval covers coordinated offline multi-provider engineering against this
baseline, not live execution or final functional acceptance. The
[portfolio report and scenario/test matrix](cluster7-portfolio-engineering-v0.2.md)
records provider-specific contracts, bounded parallel execution, shared financial
fences, same-run duplicate prevention and evidence-preserving reuse. Earlier
checkpoint mappings above retain their original scope; newer implementation
supersedes their specifically deferred engineering items, without upgrading
semantic or live evidence.
