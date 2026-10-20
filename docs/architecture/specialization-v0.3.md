# Platform specialization architecture v0.3

Date: 2026-10-20. Owner-approved continuation of
[Specialization v0.2](specialization-v0.2.md), retaining its authority, immutable
history and responsibility boundaries. This amendment supplies actual role-specific
AI/ML and Cricket instruction content for platform consumers. It does not create
new agents, services, a mandatory workflow or a new publication authority.

## Shared ownership and content

`pib.specialization.catalog` remains the sole registry/lifecycle/selection mechanism.
`pib.specialization.domains` owns trusted platform domain definitions and default
registration configuration, importing no Research implementation. The Research
adapter now re-exports current Research constants and calls shared registration;
its existing callers retain `understand-world` / `investigation` compatibility.
The platform consumer inventory and actual model/context integration are recorded
in the consolidated engineering evidence; the registry itself does not dispatch
models or infer which task a consumer is authorized to perform.

Two domains have independently authored task-appropriate instructions. The AI/ML
need guidance clarifies research targets and constraints; Cricket need guidance
clarifies fixture identity and desired result/update state. Planning guidance
handles fulfilment scope and timing without granting execution. Attention and
composition guidance preserve admitted findings, relevance and uncertainty.
Conversation guidance preserves accepted intent and context. Feedback and learning
guidance preserve attributable expression, consent and the distinction between
transient requests, factual corrections and durable preference. World/change
interpretation guidance preserves exact scope, prior lineage and fresh evidence.
These roles do not receive copied Research investigation instructions.

| Responsibility | Actor task scopes | Independently authored evaluator scopes |
| --- | --- | --- |
| understand-need | intent-formation, conversation | intent-evaluation, conversation-evaluation |
| plan-fulfilment | planning | Existing consumer review boundaries remain authoritative; no unused evaluator skill is invented |
| understand-world | investigation (also synthesis), world-interpretation | research-evaluation, including applicable World/continuity review checks |
| recognize-meaningful-change | change-interpretation | Existing Research/World review boundaries remain authoritative |
| decide-what-matters | attention, brief-composition | attention-evaluation, brief-evaluation |
| learn-and-adapt | feedback, knowledge-learning | feedback-evaluation, learning-evaluation |

There are 34 current definitions: two domains for ten actor tasks and seven
review tasks. Each pair can compose for its admitted cross-domain task; there
is no compatibility grant across responsibilities or actor/evaluator boundaries.
The six responsibilities remain the owner's conceptual identifiers, distinct
from task labels, model role names and implementation module names.

## Evaluator separation and governance

Version v0.3 definitions explicitly include `instruction_purpose` (`actor` or
`evaluator`) in their exact content digest. Actor definitions cannot declare an
`*-evaluation` task; evaluator definitions can declare evaluation tasks only.
The catalog still checks exact responsibility/task, status, approvals, compatibility,
identity and current revocation. An actor-selected reference is not eligible in
an evaluator snapshot. Evaluator instruction bodies are separately authored
checking criteria and objections, not aliases or copies of actor content.
They apply existing fidelity, consent, sufficiency, evidence and publication
criteria rather than changing a rubric. Evaluation is independent judgment;
these instructions cannot authorize the researcher to publish or activate skills.

Trusted registration requires exact approval/evidence references for each
individual definition/version. The implementation's development control-test and
architecture references are not a claim of independent live semantic acceptance.
The coordinator adds an actual independent v0.3 content/security review reference
only after that review occurs. No review response or reviewer identity is fabricated.

## Optionality and dynamic discovery

An empty eligible catalog, no applicable domain or no selected specialization is
normal generic operation. It must not cause additional model calls, waiting,
failure or mandatory classification. A deployment with Research-only domain
coverage continues all other responsibilities with their established generic
behavior. Domain catalog absence does not alter canonical meaning or execution
capabilities. Corrupt trusted configuration, invalid references or selected-skill
revocation remain errors; silently falling back after those failures would hide
an authorization or provenance problem.

`catalog.registered_skill_ids(responsibility=..., task_scope=..., purpose=...)`
returns current trusted registration metadata without granting authorization.
Platform policy intersects it with current operator-approved grants, then obtains
an eligible snapshot. No permanent negative cache hides a newly registered or
activated skill. Registering a future approved domain and updating platform grants
requires no consumer-specific domain route or hardcoded domain classifier.
`domain_skill_ids()` is a convenience for the shipped trusted configuration and
tests, not an exhaustive universal routing table. The model chooses useful skills
from the current admitted bounded catalog, including choosing none.

Registry capacity is bounded to 64 skill identities across all responsibilities;
an eligible model snapshot remains bounded to eight, compatibility declarations
to seven and composition to two. Increasing registry coverage does not increase
model context to all registered domain instructions. Metadata discovery grants
neither activation nor permission; inactive, disabled and nonapproved definitions
cannot enter an eligible snapshot.

## Versions, persistence and history

Current definitions are v0.3. The two approved v0.2 Research definitions and their
exact original approval records remain registered for historical pin validation and
explicit platform rollback. Optional new purpose metadata is omitted for those
legacy definitions, preserving their canonical JSON content digests exactly.
Their Research instruction bodies remain unchanged in the v0.3 investigation pair.
New snapshots use `specialization-catalog-v0.3`; v0.2 snapshots remain readable and
retain their original version during revocation refresh. Rollout does not rewrite
run pins or historical model/evidence/financial records.

The optional single-writer reference-only control file remains
`specialization-controls-v0.2` because its shape/meaning is unchanged. It can retain
exact old approved active references or carry current definitions. Missing, malformed
or unknown/digest-mismatched configured state still fails closed. Definitions and
instructions are never loaded from that file. Production distributed administration
remains deferred; no cloud service, credentials or source transport is enabled.

## Evidence limits

`tests/unit/test_specialization_domains.py` verifies all scoped pairs, distinct
review instructions, role rejection, partial/empty coverage, dynamic registration
and activation, historical version pinning, unknown selections, revocation, legacy
digest/approval preservation and durable larger registry state. Existing Research
and shared contract tests remain applicable. These are deterministic scripted
controls, not a measurement of model applicability choice or domain correctness.
Actual model-consumer wiring, PostgreSQL/Dapr and independent integrated review
are reported separately by the coordinator. No paid model/provider calls or use
of provider credits occurs in this amendment.
