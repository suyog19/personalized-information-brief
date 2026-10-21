# RES Architecture v0.1 — integrated development increment

Owner-approved implementation scope, 20 October 2026. Baseline:
`afea4e45078c5a0c9e9e530c1679ddec0917f7e5`, containing integration
`b6da4dd7cc49680a8b02c192d76d120f49d8cab9`. Owner functional acceptance and
workbook promotion remain separate. This is the existing integrated development
application, with no new agent, service, database or dependency.

**Specialization Architecture v0.2 amendment:** the
[shared PII specialization capability](specialization-v0.2.md) supersedes any
Research-specific registry ownership implied below. `pib.specialization` owns
responsibility-neutral contracts and lifecycle; the Research adapter owns only
its domain instruction content and default consumer scope. Research is the sole
integrated consumer. The amendment adds explicit domain, responsibility/task and
governance metadata without implementing the other five integrations.

The Research Agent chooses investigative actions and optional instruction skills
in the same bounded decision. A trusted programme grants specialization IDs;
the platform registry supplies exact approved versions, applicability and mutual
compatibility. The model can choose none, one or two compatible specializations.
It cannot register, publish or activate content. Generic research skills remain
available. Catalog metadata describes applicability; only selected instruction
content enters subsequent researcher/synthesis and independent-review instructions.

AI/ML and Cricket specializations supply investigative guidance, not static answers,
facts or new authority. See the [specialization contract](../contracts/research-specializations-v0.1.md).
Same-response provider selection retains the six-provider offline portfolio and
PII-owned provider arguments, sequential complementarity and explicitly bounded
parallel sets. Runtime admission, aggregate reservations, operation identities,
ambiguity stops and rights revalidation remain independent of the selected skill.
No additional provider transport is enabled in DEV.

At intake, the application snapshots the eligible catalog and approval provenance
into existing durable Runtime working state. Selected exact version/digest references
accumulate within the bound; each action, operation request and final review retains
attribution. A rollout changes future intake, not existing run pins. Deactivation
or deprecation revokes use at pre/post-call checks; unused revoked entries disappear
from the offered catalog without introducing a new version into a pinned run.
Platform code can roll back to a registered approved nondeprecated version.
Optional atomic reference-only control files persist lifecycle state with one
authorized writer and multiple readers. They load no instructions or executable
plugins. Missing/corrupt configured state fails closed. Every worker must load the
same trusted retained definitions and operator control path. A distributed
administrative interface and multiwriter coordination are outside this increment.

Contradiction handling uses existing observations, exact claim assessments,
competing references, origin groupings, qualifications and World revisions. Guidance
compares date/as-of time, geography, population, metric, definitions and methodology
before declaring conflict. It directs useful permitted original-source investigation,
requires an inspected reason for resolution, and preserves unresolved disagreement.
Historical knowledge remains attributed context, not newly inspected support.
Corrections, knowledge change, source repetition and effective world change remain
distinct. See the [RES-07 behavior mapping](../implementation/cluster7-res07-behaviors-v0.1.md).

Independent review receives the exact skill context and original evidence. Existing
RES-05 requirement coverage, source-origin review, stopping judgments and material
publication vetoes are unchanged. The application persists an immutable per-review
context receipt; PostgreSQL commitment checks its expected investigation digest,
original catalog fingerprint, latest decision and selected grants. A self-consistent
old or rebound review cannot replace that receipt. Programme readiness, source
rights and context are rechecked around model/tool work and final publication.

Research/prompt v0.14 and decision schema v0.7 identify the amended increment;
contradiction is v0.1 and shared specialization is v0.2. Reviewer prompts add the versioned
contradiction supplement while retaining existing review schemas and RES-05 policy.
Old programmes serialize new empty grants as absent. Existing execution version
fences prevent silent continuation under new semantic instructions. Source/evidence
and financial history, canonical intent, Agent #1 and platform IAM are unchanged.

Engineering verification uses scripted semantic choices, controlled transports and
real isolated PostgreSQL/Dapr. These establish integration and veto behavior, not
model reasoning reliability or live provider compatibility. The
[consolidated report](../implementation/cluster7-res-module-engineering-v0.1.md)
records coverage, exact checks, failures, expenditure and deferred acceptance.
