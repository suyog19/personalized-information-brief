# Specialization architecture v0.2

Date: 2026-10-20. Owner-approved amendment to RES Architecture v0.1. This
amendment generalizes trusted specialization registration/lifecycle without changing
CanonicalIntent, six conceptual responsibilities, Runtime admission, independent
publication authority or any capability workbook status. The six responsibilities
remain semantic goals, not services or a mandatory workflow.

## Shared responsibility-neutral capability

`pib.specialization.catalog` owns immutable definitions, exact version/digest
references, approvals, bounded catalogs, selection validation, compatibility,
activation/deactivation/deprecation/rollback and optional durable controls. It imports
only neutral PII contracts and standard/Pydantic libraries; it imports no Research or
other agent implementations. `pib.specialization` exports the shared public contract.

`pib.agents.research.specializations` owns Research domain content and its trusted
default factory. A thin compatibility subclass supplies the existing Research
consumer scope, `understand-world` / `investigation`. Old import paths re-export
shared value contracts and functions; there is no second registry implementation.
Other consumers instantiate the shared catalog and must supply explicit scopes.
This increment does not integrate specializations into Need, Attention or other
application flows.

## Domain, responsibility and task are distinct

Each `TrustedSpecialization` includes:

- `domain_id`: bounded stable domain identity, such as `ai-ml` or `cricket`.
- `responsibility`: one of `understand-need`, `plan-fulfilment`, `understand-world`,
  `recognize-meaningful-change`, `decide-what-matters`, `learn-and-adapt`.
- `task_scope`: one to eight distinct bounded task identifiers.
- `governance_status`: `draft`, `approved` or `retired`.
- Existing bounded applicability/instructions, exact skill/version, provenance and
  mutual compatibility; `role` is the neutral closed value `instructions-only`.

A domain may contain several independently versioned skills for different
responsibilities/tasks. Shared identity does not permit a skill to cross its role
boundary. For example, a hypothetical Cricket need-clarification skill and Cricket
attention-selection skill are distinct registered definitions; neither is eligible
for a Research investigation. These contract examples do not create new agents.

Every field participates in the content digest. Trusted registration still requires
exact approval/evaluation references. Draft/retired definitions may be registered as
records but cannot activate or enter an eligible snapshot. Approved registration or
selection does not grant IAM, consent, provider, source, financial or publication
rights. Platform callers retain separate authorization for every lifecycle mutation.

## Scoped catalog and selection

The shared `snapshot(authorized_skill_ids, *, responsibility, task_scope)` requires
explicit admitted consumer context. It intersects authorized identities, active
nondeprecated versions, approved governance and exact responsibility/task eligibility.
The resulting `SkillCatalogSnapshot` carries the requested scope and catalog version
`specialization-catalog-v0.2`. Constructing a snapshot with an incompatible definition
fails validation; selected exact references must belong to that scoped snapshot.
Draft, retired, incompatible, unauthorized, disabled and unknown selections fail
closed at the appropriate schema/selection/live-catalog boundary.

The bounded model catalog exposes domain, responsibility/task applicability and
exact references, not a fixed route or classifier. Selection remains optional,
with generic capabilities available. At most two mutually compatible skills compose
within one admitted consumer scope. Matching a domain alone grants no eligibility.

Run pinning, historical attribution and revocation behavior are retained: active
version rollout does not replace old approved run definitions; disable/deprecate
revokes live use without rewriting old results. Durable controls remain optional,
reference-only and single-writer; readers reload atomically replaced state. Their
schema is now `specialization-controls-v0.2`.

## Version boundary and migration

The Research AI/ML and Cricket definitions are `v0.2`, with explicit domain IDs and
`understand-world` tasks `investigation` and `synthesis`. Their instructions remain
Research guidance. The independent reviewer receives selected Research guidance as
audited context, not authority to change its own responsibility or sufficiency rules.

Legacy v0.1 snapshots/control files do not silently upgrade or acquire new content
digests. Shared snapshots require v0.2 scope metadata and control files require the
v0.2 schema plus current trusted references. Unknown/mismatched legacy state fails
closed. Historical files/results remain retained; any migration or fresh activation
is an explicit platform operation. Prior v0.1 test results remain v0.1 evidence and
are not rewritten as v0.2 acceptance.

## Verification and scope

`tests/unit/test_specialization_catalog.py` exercises hypothetical Need and Attention
consumer scopes, shared domain identity, wrong-role/task rejection, governance status,
digest binding, legacy-state failure and absence of agent implementation imports.
`tests/unit/test_research_specializations.py` retains version, composition, revocation
and durable state controls through the Research compatibility adapter. These are
scripted deterministic contract tests. Real-model applicability quality, additional
consumer integrations and production distributed administration remain deferred.
No provider/model calls, credits or new dependencies are required.
