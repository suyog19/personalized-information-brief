# RES-07 contradiction behavior v0.1

Date: 2026-10-20. Development implementation under owner-approved RES Architecture
v0.1; this specification does not promote workbook status or amend RES-05 acceptance.

The existing adaptive Research Agent investigates contradictory accounts using its
admitted capabilities. The independent Research Reviewer judges its claims and
sufficiency separately; deterministic publication controls enforce that judgment.
There is no Contradiction Agent, contradiction store, new sufficiency rule, or fixed
investigation sequence. Semantic instructions live in
`src/pib/agents/research/contradictions.py`, version
`research-contradiction-v0.1`, applied to research decisions, synthesis and review.

## Behavior and traceability

| Behavior | Expected observable outcome | Scenario / tests | Evidence category |
|---|---|---|---|
| RES07-B01 Compare propositions | Distinguish event/publication dates and as-of times, geography, populations, metrics/denominators, definitions, methods and conditions. Different scopes may make both accounts true; absent metadata remains uncertainty. | `test_res07_synthesis_retains_both_accounts_and_independent_review[apparent]`; module acceptance scope scenario | Semantic judgment; scripted control |
| RES07-B02 Investigate adaptively | Choose a permitted useful discovery or original-source inspection to discriminate competing claims, within rights, financial and action limits; no forced fan-out or source count. | `test_res07_adaptive_choice_receives_comparison_guidance`; existing discovery portfolio and runtime safeguard tests | Deterministic admission; semantic action choice |
| RES07-B03 Justified resolution | An inspected correction or stronger applicable evidence can justify preference; preserve original account and contrary provenance. Recency, prestige and votes alone cannot. | `test_res07_synthesis_retains_both_accounts_and_independent_review[corrected]`; World Development longitudinal case C | Semantic judgment; scripted control |
| RES07-B04 Unresolved disagreement | Attribute competing accounts; an actual-fact target retains a precise gap and PARTIAL/INCONCLUSIVE. A report-content target can be answered by truthful disagreement. | `test_res07_synthesis_retains_both_accounts_and_independent_review[unresolved]`; RES-05 qualified-unknown tests and retained Validation V04 | Semantic judgment; deterministic veto/qualification |
| RES07-B05 Materiality and publication | An independently judged material unresolved conflict or concealed uncertainty vetoes unsupported certainty even with an ACCEPT label. Faithful qualified publication remains possible. | `test_res07_unsupported_certainty_cannot_override_independent_material_conflict`; RES-05 CONFLICTED coverage tests | Deterministic invariant given independent judgment |
| RES07-B06 Common origin | Group syndicated/copy/version claims by evidence origin rather than URL. Do not count repetitions as corroboration; inspect actual version changes. | `test_tc_res05_018_syndicated_windows_retain_a_single_origin`; retained RES-05 Validation V04 | Semantic origin judgment; deterministic representation |
| RES07-B07 Historical reconciliation | Historical context supplies leads, not fresh support. Compare scope/time; use existing justified contradiction/correction/supersession/refinement revisions without overwriting historical accounts. | `tests/unit/test_research_historical_review.py`; `tests/unit/test_world.py`; retained RES-05 B04 evidence | Deterministic lineage/freshness; semantic reconciliation |
| RES07-B08 Exact provenance | Both supporting accounts of a comparison retain exact inspected passages, assessment and observation references; material opposing changes require fresh review. | New synthesis tests; `test_uncited_competing_observation_change_requires_fresh_review`; combined-support citation regression | Deterministic invariant |

The new examples are Development fixtures. They are authored scripts and expected
adjudications, not measurements of model reasoning quality. Scope comparison,
evidence-strength preference, meaningful change, common-origin recognition and
materiality remain independent semantic judgments, not string heuristics.

## Existing representations and boundaries

Use `SourceObservation` for immutable inspected passages and source metadata;
`EvidenceAssessment.support`, `limitations` and `competing_observation_refs` for
claim support and alternatives; exact `Finding` claims and their supporting
assessments for displayed attribution. A combined disagreement claim requires
support from both accounts. A competing reference alone is not a supporting citation.

Use existing sufficiency `requirements` states including `CONFLICTED`, independent
`claims`, `source_origins`, `reported_faithfully`, material issues, and publication
disposition. Keep target distinction explicit: accurately describing disagreement
does not establish the disputed actual measurement. Do not change accepted
RES-05 criteria or erase its historical `qualified-contradiction-1` mismatch.

World revisions remain admitted proposals with exact prior identity, temporal
scope, citations and independent review. Their existence does not grant a research
run authority to mutate canonical truth, bypass rights or admit historical evidence.

## Acceptance limits

See [Development evidence](../quality/reports/cluster7-res07-development-evidence-v0.1.md).
Real-model evaluation of comparison, resolution and unresolved qualification is
deferred under the no-paid-calls direction. Live provider behavior is unobserved;
no provider transports are enabled. Production reliability and general domain
coverage are not asserted. Owner functional acceptance and workbook promotion
remain separate from engineering checks.
