# Cluster 7 specialization behavior mapping v0.1

Development implementation record for RES-10 and RES-11. No capability workbook
status promotion or functional owner acceptance is recorded here. Expenditure:
USD 0 estimated and USD 0 actual external API/model usage; no provider transports
or model calls enabled. Existing generic skill definitions remain available.

| Capability | Expected behavior | Scenario / deterministic test | Result / evidence |
| --- | --- | --- | --- |
| RES-10 | Substantive versioned AI/ML and Cricket guidance, available by applicability | `test_trusted_domain_guidance_selected_by_exact_reference` (two domains) | Passed; exact selected guidance and digest rendered, no new authority |
| RES-10 | Bounded eligible catalog and generic fallback | `test_bounded_catalog_exposes_applicability_without_injecting_instructions` | Passed; catalog descriptions omit instructions; empty selection renders no additional instructions |
| RES-11 | Trusted exact registration, approval evidence and immutable versions | `test_registration_requires_exact_approved_definition_and_immutable_versions` | Passed; changed digest/definition rejected; nonempty evidence references required |
| RES-11 | Compatible cross-domain composition bounded to two | `test_cross_domain_composition_is_explicit_mutual_and_bounded` | Passed; mutual composition succeeds, duplicates/incompatibility/overbound rejected |
| RES-11 | Unknown or unauthorized skill and wrong digest rejected | `test_unauthorized_unknown_and_wrong_digest_selection_rejected` | Passed; eligible snapshot and registry boundary enforced |
| RES-11 | Version rollout, rollback, durable attribution | `test_rollout_and_rollback_preserve_exact_historical_run_attribution` | Passed; old snapshot JSON unchanged and reconstructable; rolled-out pins retained |
| RES-11 | Disable/deprecate revokes pinned selection without deleting history | `test_deactivation_and_deprecation_revoke_previously_pinned_selection` | Passed; live checks reject revoked content; old snapshot remains intact |
| RES-11 | Refresh revocations without changing pinned versions | `test_eligibility_refresh_filters_revoked_pins_without_adopting_rollout` | Passed; disabled/deprecated unselected pins omitted; rollout versions retained |
| RES-11 | Reject tampered approval/definition and unknown grants | `test_eligibility_rejects_approval_or_definition_tampering_and_unknown_grants` | Passed; live registry agreement and grant identity enforced |
| RES-11 | Closed schema, bounded content, instruction-only role, exact approvals | `test_schema_bounds_role_and_snapshot_approval_integrity` | Passed; arbitrary executables, authority role, invalid version and incomplete approvals rejected |

| RES-11 | Optional persisted controls survive restart and refresh revocations | `test_durable_controls_survive_restart_and_refresh_existing_reader` | Passed; disabled/deprecated selections remain revoked across restart and existing readers refresh |
| RES-11 | Durable rollout and rollback preserve original pins | `test_durable_rollout_and_rollback_retain_pins_across_restart` | Passed; exact old run selection remains attributed; platform rollback is persisted |
| RES-11 | Corrupt/unknown/mismatched or missing state fails closed | `test_durable_controls_fail_closed_on_corrupt_unknown_or_mismatched_state`, `test_configured_missing_controls_fail_closed_without_reinitializing` | Passed; no fallback activation or instruction-file loading |

## Local component verification

Command: `.venv-ci/Scripts/python.exe -m pytest tests/unit/test_research_specializations.py -q`

Result: **19 passed**. Ruff and strict mypy checks cover the component; the final
consolidated engineering record reports integrated revision and commands.

These tests are deterministic control-path checks with scripted references; they
are not independent real-model semantic evaluation. Source selection, skill
applicability judgment, domain investigative quality and correct composition under
real-model conditions remain separately governed semantic questions. No paid or
live-provider observations were performed. Independent integrated architecture and
security review is recorded by the coordinator after reconciliation. Referenced
approval evidence is development-only, not production deployment or owner closure.

## Remaining evidence boundaries

The coordinator's agent-level scenarios demonstrate selected specialized guidance,
provider choice, history reuse and evaluator objections in one investigation.
PostgreSQL/Dapr tests establish durable state and dispatch boundaries, not domain
truth. Live semantic acceptance, browser deferrals and production catalog operator
interfaces remain governed by their existing separate gates. Neither this record
nor catalog activation changes accepted RES-05 criteria or publication authority.


## Durable development controls

Optional trusted local lifecycle configuration uses a validated instruction-free
control file. Explicit initial creation is separate from normal restart; missing,
corrupt, unknown or mismatched state blocks lifecycle and selection boundaries.
Atomic replacement supports concurrent readers. One authorized platform writer
serializes changes; multiwriter/distributed administration and production operator
interfaces remain deferred. Unconfigured catalogs remain process-local. Trusted
skill definitions and approvals are always registered from application code.


## Owner-approved shared specialization v0.2 amendment

The original v0.1 execution record above is retained. After the architecture
amendment, registry/value/lifecycle logic moved to `pib.specialization.catalog`;
Research content and compatibility scope defaults remain in the Research adapter.
Definitions now bind domain, one of six conceptual responsibilities, bounded task
scope and governance status. Catalog/control schemas and domain definitions are
explicitly v0.2; legacy state is rejected, not silently upgraded.

Focused command: `.venv-ci/Scripts/python.exe -m pytest tests/unit/test_research_specializations.py tests/unit/test_specialization_catalog.py -q`.
Result: **23 passed** (19 retained Research lifecycle controls plus four shared
contract tests). Hypothetical Need/Attention examples establish contract eligibility
boundaries only, not new consumer integrations or model semantic reliability.
See [architecture amendment](../architecture/specialization-v0.2.md) for exact scope.
