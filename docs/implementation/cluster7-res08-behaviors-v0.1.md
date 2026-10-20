# RES-08: Research Efficiency and Reuse - development behavior baseline v0.1

Status: OWNER-APPROVED v0.1 development behavior baseline (20 October 2026);
final functional acceptance and capability promotion remain pending. Baseline and Gate A: [increment readiness](cluster7-increment2-gate-a-v0.1.md).
Independent acceptance record for RES-08: PENDING owner review.

Each row specifies observable positive, prohibited negative and edge behavior.
D = deterministic obligation; S = semantic judgment tested only with scripts here;
L = real provider/model verification, unrun and separately governed.

| Requirement | Observable behavior | Positive | Negative | Edge | Test group |
| --- | --- | --- | --- | --- | --- |
| RES-08-01 | Retrieve relevant authorized retained context | same-tracking history becomes dated leads | revoked or foreign history yields no leads | empty or oversized bounded history remains explicit | `history_leads` |
| RES-08-02 | Reuse investigation knowledge while preserving authority | repeat inspects known URL without discovery | historical findings never become new observations | same URL in multiple runs preserves each lineage | `repeat_reuse` |
| RES-08-03 | Judge freshness and source authority against current need | stale lead prompts fresh inspection | old summary alone cannot support current claim | historical-only question preserves as-of scope | `stale_revalidation` |
| RES-08-04 | Avoid unnecessary work and revalidate strategically | repeat search count lower with history | no claim of monetary savings from fixture counts | changed collection/section remains legitimate investigation | `efficiency_counts` |
| RES-08-05 | Learn from failures and justify stopping | prior gaps/status retained; stop partial if bounded | failure/empty search never means factual absence | insufficient useful sources permits honest inconclusive | `failure_stopping` |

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

U denotes `tests/unit/test_discovery_reuse.py`. Existing authorized history
integration: `tests/integration/test_research_history_context.py`. Independent
review regression: `tests/unit/test_research_historical_review.py` and
`tests/unit/test_research_sufficiency.py`. Source-rights/current-passage regression:
`tests/unit/test_research_source_tools.py`.

| Requirement | Positive / negative / edge selectors | Evidence and remaining judgment |
| --- | --- | --- |
| RES-08-01 | U `test_execution_binds_registered_registry_and_records_exact_selection`; U `test_history_leads_keep_time_lineage_and_failures_without_current_authority`; existing history integration | Authorized port assembly feeds leads; changed/revoked history halts before another model call; empty/deduplicated contexts handled. Existing three-run same-item selection, not cross-item relevance search. |
| RES-08-02 | U `test_efficiency_counts_real_agent_tool_coordination` repeat; U `test_history_leads_keep_time_lineage_and_failures_without_current_authority`; historical review regression | Repeat bypasses discovery but creates current source observation. Duplicate URL across runs keeps distinct lineage. Prior findings stay outside observations/permits. Semantic relevance is unverified. |
| RES-08-03 | U `test_efficiency_counts_real_agent_tool_coordination` stale; source-tools and historical-review regression | Year-old lead is re-inspected; admitted passage has current retrieval time and new observation ID. No freshness TTL; historical-as-of judgment and real authority evaluation remain unrun semantic cases. |
| RES-08-04 | U `test_efficiency_counts_real_agent_tool_coordination` new/repeat/stale; U `test_selection_extensions_survive_and_collection_changes_are_distinct`; existing section/offset source tests | Measured 1 discovery prevented in paired repeat/stale script, retaining 1 inspection. Different collection remains distinct; exact-query suppression under a new action is deferred. No real-model efficiency or dollar benefit established. |
| RES-08-05 | U `test_history_leads_keep_time_lineage_and_failures_without_current_authority`; U `test_efficiency_counts_real_agent_tool_coordination`; existing sufficiency/historical review regressions | Past INCONCLUSIVE/PARTIAL status and unresolved questions preserved; finish contains explicit gap. Existing partial/inconclusive/veto checks remain. Real judgment that stopping is justified, learning from an acquisition failure and avoiding false absence require semantic evaluation. |

World Knowledge retains its existing `retrieve_knowledge` action, authorized query,
revision revalidation and independent proposal review. Existing `test_world.py`
and related unit regressions cover those controls; this increment does not claim
new semantic retrieval quality. Same-run successful-operation replay is already
durable. No general cache, semantic deduplicator or deterministic new-action
suppression is claimed. Result/run attribution: [engineering report](cluster7-increment2-report-v0.1.md).

## Accelerated portfolio implementation supplement

Owner approval covers coordinated offline multi-provider engineering against this
baseline, not live execution or final functional acceptance. The
[portfolio report and scenario/test matrix](cluster7-portfolio-engineering-v0.2.md)
records provider-specific contracts, bounded parallel execution, shared financial
fences, same-run duplicate prevention and evidence-preserving reuse. Earlier
checkpoint mappings above retain their original scope; newer implementation
supersedes their specifically deferred engineering items, without upgrading
semantic or live evidence.
