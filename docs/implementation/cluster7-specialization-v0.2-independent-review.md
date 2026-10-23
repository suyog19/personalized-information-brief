# Specialization v0.2 independent engineering review

Date: 2026-10-20. Review reference:
`cluster7-specialization-v0.2-independent-review`.

Reviewer: the separate RES-07 implementation worker, reviewing the shared catalog
worker's amendment and coordinator's Research integration. This is an internal
engineering architecture/security review, not external human approval, real-model
semantic evaluation, owner functional acceptance or production sign-off. No paid
calls, provider credits, deployment or IAM changes were involved.

## Amended boundary inspected

The owner-approved Specialization Architecture v0.2 moves the catalog into
`pib.specialization`. The core imports neutral `pib.core.types`, Pydantic and
standard libraries; it imports no Research agent, Runtime implementation or vendor
SDK types. Its public exports are shared contracts and lifecycle/selection logic.
The Research module contains domain instruction definitions, a trusted factory and
a thin compatibility subclass supplying its scope. There is one registry
implementation. An import inventory confirms Research is the only actual
application consumer; hypothetical Need/Attention examples are contract tests.
The six responsibility names are eligibility metadata, not six services, new
agents or a required workflow.

Domain identity, responsibility, distinct bounded task scopes, governance status
and instruction-only role participate in immutable definition digests. Explicit
admitted responsibility/task is required by the neutral snapshot API. Snapshots
validate every definition's matching scope and approved status, independently of
the catalog filter. Exact references must belong to that bounded snapshot and
composition must be mutually compatible. ResearchInput separately rejects any
consumer scope except `understand-world` / `investigation`; the PostgreSQL
publication boundary repeats that guard. Revalidation reconstructs snapshots from
their data, preventing a malformed nested snapshot from bypassing schema checks.
No domain match alone grants cross-responsibility eligibility or operational rights.

Draft and retired records can be registered but cannot activate or enter an
eligible snapshot. Governance is content-versioned; retirement of an already
approved immutable version uses existing disable/deprecate controls rather than
mutating historical definitions. Active-version rollout retains previously pinned
approved versions until explicit revocation. Exact selected references, history,
review context and immutable application receipts preserve attribution.

Control files retain only lifecycle references, require the v0.2 schema and exact
trusted digests, reload across readers and restart, and use atomic replacement.
Legacy v0.1 files/pins do not silently translate into v0.2 content. Missing,
malformed, unknown, wrong-digest or obsolete control state fails closed. Operators
must explicitly initialize/migrate configuration and load all trusted retained
versions. This remains optional single-writer configuration, not distributed
multiwriter administration. The in-memory default does not promise durable
revocation across process restart.

Research alone selects eligible skills through its ordinary model decision and
uses them alongside provider capabilities. Agent/prompt v0.14 and specialization
capability v0.2 identify the changed context; decision schema remains v0.7. The
independent reviewer receives Research guidance as audited context, without gaining
Research responsibility or changing evaluation authority. Existing IAM, privacy,
rights, financial reservations, dispatch ambiguity and independent sufficiency
vetoes are retained. The previous review's program-revocation and exact-publication
binding fixes remain in place.

## Findings and evidence

No high or medium architecture/security defect was identified in this amendment.
One evidence-provenance correction was requested and resolved: v0.2 built-in
approvals now reference this actual amended-scope review rather than relying
exclusively on the historical v0.1 review. This record exists after the inspection occurred; linking it
does not claim semantic evaluation or owner closure. The v0.1 review remains
unchanged historical evidence for its original source identities.

Independent reviewer command:

`.venv-ci/Scripts/python.exe -m pytest tests/unit/test_specialization_catalog.py
tests/unit/test_research_specializations.py tests/unit/test_research_skill_integration.py
tests/unit/test_research_contradictions.py -q`

Result: **44 passed in 2.62s**. These exercise hypothetical consumer scope
separation, wrong task/responsibility/governance rejection, digest changes,
legacy controls, research selection/composition, persisted lifecycle and restart,
revocation, fresh historical-source inspection, independent binding and
contradiction controls. They are deterministic/scripted control evidence.
Applicability quality and domain investigation reliability remain semantic
judgments without new live evidence.

Disposition: **acceptable for the bounded development amendment, conditional on
the coordinator's final integrated verification**. New v0.2 PostgreSQL/Dapr
execution is delegated to that consolidated record. This review does not amend
canonical semantics, authorize other consumer integrations, promote workbook
status or remove earlier browser/live-validation deferrals.

## Exact reviewed source identities

Final inspection was based on branch HEAD
`fb16badc34cbd643f21b2240344eea455de446c7`, with coordinator integration changes in
the working tree. The following SHA256 digests capture the exact reviewed bytes
after the provenance reference was added. Paths are repository-relative. This
document's own bytes are excluded to avoid self-reference.

| File | SHA256 |
|---|---|
| `src/pib/specialization/catalog.py` | `8cba46f5b8e9290db1944da347784cc49dfd05c2f11a787ec5f74819d886b6f2` |
| `src/pib/specialization/__init__.py` | `7db35bde9900291b812c05c3ca65bb53e66ec2d9ac6f61348740a178186154bb` |
| `src/pib/agents/research/specializations.py` | `13636fb284743a20432a5e9e4b844b8f5a1a73fe85485ce5dbf6e50a9390562a` |
| `src/pib/agents/research/models.py` | `4489a4d340f07aaf8a939fe0fdb7d24cf4f367df3887d2661bbdbf5367688874` |
| `src/pib/agents/research/agent.py` | `9681476e458115b7f7f1574362765dd53e7bafb0cee80e650631bd506d964f01` |
| `src/pib/agents/research/skills.py` | `e87401a6d50ce912f995d1caa3f99513679346d098816e0b50bca39b78b8bba1` |
| `src/pib/bootstrap/research_execution.py` | `97e9ae38a68d4ef4eff8eea8302e6ee1b8c7c5f57f21a20f9a9cf91456c3044e` |
| `src/pib/adapters/postgres/research_execution.py` | `652589f6200a54454735e81435193a3175f96880981127f6860c3a07ba9f5f36` |
| `docs/architecture/specialization-v0.2.md` | `ae19f9e75984f459a2cbdc1e4269f5e00593670b685e0796b54e5d3f38e3fb16` |

Later production changes require affected-scope review; no future content is
implicitly approved. The coordinator's final report links reviewed bytes to the
final committed increment and consolidated verification outcomes.
