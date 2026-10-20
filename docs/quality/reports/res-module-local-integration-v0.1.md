# RES module local integration witness v0.1

This Development witness uses Python 3.11, real disposable PostgreSQL and Dapr,
the production Research Agent/Runtime/storage/review paths, synthetic authorized
TEST identities, authored semantic responses and HTTP MockTransport. It provides
deterministic orchestration evidence, not real-model reliability or live-provider
observations. No DEV resources, provider credits or external model calls are used.
Actual external expenditure is **USD 0**. Fixture model/tool financial amounts are
synthetic ledger values; they do not represent incurred expenditure.

## New scenario mapping

| Scenario | Test path | Observable behavior |
| --- | --- | --- |
| AI/ML population difference | `tests/runtime/test_res_module_workflow.py[ai]` | Accepted adult/child benchmark need, exact AI skill reference and two complementary providers selected; inspect both originals, preserve population qualification and both citations. |
| Cricket explicit original correction | `tests/runtime/test_res_module_workflow.py[cricket]` | Accepted final T20 margin need, exact Cricket skill reference, inspect preliminary and corrected scorecard accounts; retain original account and justify corrected final margin. |
| Generic original evidence | `tests/runtime/test_res_module_workflow.py[generic]` | A municipal meeting notice requires no specialization; generic capabilities remain usable. |
| Cross-domain unresolved disagreement | `tests/runtime/test_res_module_workflow.py[cross-domain]` | Compose AI/ML and Cricket skills for conflicting cricket prediction replication; inspect both original accounts; publish PARTIAL with unresolved accuracy and both citations. |
| Unsupported AI certainty | `tests/runtime/test_res_module_workflow.py[unsupported-certainty]` | Independent MATERIAL objection with CONFLICTED requirement withholds the unsupported exact accuracy despite authored researcher certainty. |
| Exact review receipt | Each of the five runtime scenarios | Attempt to rebind the actual independent review to a different assessment identity is rejected at PostgreSQL finish; the stored completion remains unchanged. |
| Upgrade, rollback and revocation | `tests/integration/test_res_module_skills.py` | Persist exact original skill and catalog; activate approved v0.2, rollback, deactivate and deprecate; historical persisted evidence stays unchanged, disabled/deprecated selection fails. |

All five Dapr scenarios exercise sequential Tavily plus Parallel discovery using
provider-specific options. Discovery locators remain distinct from inspected
evidence. PostgreSQL timeline entries retain exact selected skill ID/version/digest.
The fixture selects skills through the same model response as the provider choice;
the platform catalog supplies eligible references. Fixture choices are scripted,
not demonstrations that a real model reliably makes those choices.

Existing portfolio journeys additionally cover explicitly bounded parallel search,
settled provider failure fallback, no results and ambiguous unsettled operations
stopping before further dispatch. Existing integrated journeys cover independent
review, owner/version gates, lifecycle/restart and duplicate/replay control.
Existing PostgreSQL research/history/World suites cover financial reservations,
rights/retention, historical-context evidence fences and the RES-05 longitudinal
witness. Historical reuse is not counted as a fresh original inspection.

## Reproduction and retained attempts

Owned final TEST project:
`pii-test-resmodulefinal-6313c086be0f4b5b80ecf98a28b531fb`.
Create/up used `scripts/local_test_stack.py` with owner `resmodulefinal`, port
28572 and a new database/volumes/network. Only its background runner was stopped
before pytest, preventing an unrelated fixture worker from consuming its Dapr
work. A separate disposable Python 3.11 runner shared this owned sidecar's network
namespace and mounted the working repository read-only with
`PYTHONPATH=/workspace/src`, `PIB_TEST_DAPR=1` and the manifest's synthetic TEST DSN.
No DEV Compose configuration or credentials were loaded.

Consolidated pytest selection:

```text
python -m pytest
  tests/runtime/test_res_module_workflow.py
  tests/runtime/test_portfolio_research_workflow.py
  tests/runtime/test_integrated_research_workflow.py
  tests/integration/test_res_module_skills.py
  tests/integration/test_res05_longitudinal.py
  tests/integration/test_research_storage.py
  tests/integration/test_integrated_research_storage.py
  tests/integration/test_research_budget_freeze.py
  tests/integration/test_research_financial_status.py
  tests/integration/test_research_history_context.py
  tests/integration/test_retained_research_reads.py
  tests/integration/test_world_knowledge.py
  tests/integration/test_world_reconciliation_revision.py
  tests/integration/test_world_historical_duplicates.py
  tests/integration/test_world_continuity_context.py
  -q -p no:cacheprovider --basetemp=/tmp/resmodule-final
  --junitxml=/tmp/resmodule-final.xml
```

The owned local TEST evidence directory retains `resmodule-consolidated.log` and
`resmodule-source-receipt.json`. The latter records every consumed Python source
and integration/runtime fixture SHA-256 and their combined digest. Initial recorded
working-source digest: `771cb218ea21045c4fb817f807a72e4a098d70153a0159047c00a2e04671eda4`
at Git HEAD `d0675ddbe4414a5ff99de1e629720a66281de204`, with ongoing implementation
changes present; this is a working-tree witness, not fresh-clone evidence.

Earlier exploratory TEST project
`pii-test-resmodule-3d51e020e32947dfb521742f13e80390` is retained separately. Its
first four attempts failed `VERSION_INCOMPATIBLE` because the image's older
background worker also consumed new-version work. The existing version fence
correctly rejected it. After stopping that owned worker, the first substantive
AI flow completed but its test expected internal `SUPPORTED` where the public API
returns `PUBLISHED`; the assertion was corrected. Subsequent exploratory execution
passed all five scenarios in 122.28 seconds; the PostgreSQL lifecycle witness
passed in 6.78 seconds. These attempts are not erased or represented as final
consolidated results.

## Consolidated v0.1 result

**113 passed, 6 failed in 475.40 seconds (119 collected).** All 104 selected
PostgreSQL tests passed, including the RES-05 longitudinal witness and the new
skill lifecycle witness. Nine Dapr scenarios passed: all five new domain paths,
portfolio no-results and the original partial/inconclusive/material-veto paths.
The six failures were four existing supported portfolio variants, ambiguous
portfolio and the original supported integrated journey.

The new specialization fixture had reused the immutable generic fixture's
`synthetic-integrated-supported` programme identity with different skill grants.
Subsequent generic fixture launches correctly failed admission with HTTP 503;
the persisted programme was not rewritten. The correction changes only the new
fixture's programme identity to `synthetic-res-module-supported`. No programme,
financial ledger or failed result was reset. This new support-file edit was made
after the five new Dapr cases had completed; the recorded production-source
digest remained unchanged throughout this run. Retain the six failures as
fixture isolation evidence, not a passing consolidated run.

The owner then amended the specialization architecture to v0.2. A fresh scoped
v0.2 rerun covers the five new domain journeys, lifecycle witness and six affected
existing journeys; its separate receipt follows after execution. Unaffected
PostgreSQL results are not repeated solely to increase test volume.

Browser verification is unchanged: this increment adds no UI; RES-05's accepted
browser deferral remains in place. Owned TEST containers are stopped after
retaining evidence; volumes, manifests and failed-attempt records remain.
