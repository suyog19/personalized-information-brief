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

## Shared consumption and first-action effectiveness

`pib.specialization.consumption.SpecializationSession` wraps the caller's authorized
**durable** ModelPort, not a raw transport. Each responsibility/task receives only
a bounded applicability catalog initially. A selection-only structured decision
precedes the first substantive call whenever that scope has eligible definitions.
The selected exact ID/version/digest is validated before its full instructions are
loaded. The substantive decision therefore has the expertise available, including
Intent's first interpretation and Research's first provider/query choice. No keyword
router, mandatory specialization, extra classifier service or executable skill is used.

This has a deliberate bootstrap limit: the selector judges applicability from the
already authorized task and bounded descriptions before seeing full domain guidance.
It must not interpret/finalize the substantive answer. An eligible scope adds one
reserved, metered selection operation per admitted revision, even if it selects none.
Empty scopes add none. Distinct tasks need independent applicability decisions, not
an automatic cross-responsibility instruction copy. Prior selected domain/reference
metadata supplies continuity within the session; full upstream instructions do not.
Composed scopes share one substantive call after their scoped selections. This cost
has deterministic control-path evidence; reduced semantic error is not established.

Selection receipts persist the complete admitted catalog and exact references in
existing Runtime operation attribution. Application calls retain scope, revision,
selection-operation identity and selected ID/version/digest; composed scopes retain
all contributions. Restart loads the original successful receipt before consulting
new active versions. An incomplete/ambiguous selection never retries implicitly.
A legacy Research admission also pins its catalog before its first selection.
A new user turn or explicit application context revision admits a new selection;
ordinary evidence accumulation retains the investigation pin. Current evidence is
still supplied to every material decision. Registering/upgrading content does not
rewrite historical calls, observations, judgments or accepted outcomes.

## Optionality is a platform invariant

Ordinary PII operation does not depend on AI/ML, Cricket or any specialization.
Partial coverage is independently evaluated at each exact responsibility/task.
No applicable or eligible skill is normal generic operation when no skill is
explicitly required. Generic capabilities, evidence requirements, consent, IAM,
privacy, source rights, financial controls and independent review remain binding.
An upstream specialization is useful context, never a downstream requirement or grant.

There is no per-topic negative cache. An empty catalog is checked again on a future
operation. Newly registered, approved, activated **and granted** definitions can be
used without consumer redesign. A valid explicit no-skill semantic choice is retained
only for its admitted task revision. An explicitly pinned legacy Research admission,
including an empty snapshot, belongs to that investigation rather than a topic cache;
a new investigation or controlled context revision refreshes it. Ordinary unpinned
empty discovery is never cached. Future operations/revisions discover current
eligibility. In-flight selections preserve admitted versions; revocation, changed
content, invalid references and corrupted configured control state cannot be hidden
by generic fallback. Controlled re-admission is required after invalidation.

The application opts in using `SpecializationPolicy`, bound to owner/run checks and
existing Runtime authorization. Policy identity and instruction grants form part of
its deployment configuration, preventing a retained specialized run from silently
resuming with the feature removed. This grants no model spend, tools or live provider
transport. Default composition stays generic; no DEV/production enablement is implied.

## Independent review remains independent

Research review sees actor attribution and catalog applicability metadata; it does
not receive actor instruction bodies in its instructions or task data. Planning also
receives Research catalog metadata rather than another responsibility's full guidance.
Separately scoped evaluator definitions are independently versioned criteria and cannot
change sufficiency or publication authority. Intent Fidelity, Attention review, Brief
Fidelity, conversation review and feedback review retain their existing objections and
vetoes. Ordinary learning has an existing combined interpretation/self-review call;
this increment does not invent a separate critic or claim independent evaluation there.
The feedback-derived learning path retains its existing separate critic.

See the [consumer inventory](../implementation/specialization-v0.3-semantic-consumer-matrix.md)
and [consolidated engineering evidence](../implementation/cluster7-specialization-v0.3-report.md).

## Recorded cross-boundary review

The [independent domain/Research review](../implementation/specialization-v0.3-research-domain-independent-review.md)
inspects domain content and coordinator Research/consumption changes, explicitly
excluding its author's own application/bootstrap/database changes. The complementary
cross-boundary review and actual verification are linked in the engineering report.
These are internal independent engineering reviews, not real-model semantic acceptance
or owner closure. Original same-version approvals remain immutable; these review
records are additional evidence rather than rewritten historical approval records.

### Material evaluator context correction

Expertise selection and material review are separate stateless model calls. The
material evaluator also receives `actor_specialization_context` as data: exact
selected references, domain/applicability, declared responsibility/task, admitted
context revision and selection-operation reference. It never receives actor full
instructions or selector rationale through that field. This applies even when its
own evaluator catalog is empty; generic review remains fully available without
another call. Empty/no-selected actor bindings leave the original request unchanged.

`ModelRequest.actor_specialization_context` is optional opaque operational metadata
(maximum ten actor scopes, two selected definitions per scope), excluded when absent.
Runtime retains it separately from applied `specialization` instruction attribution,
including for a generic evaluator. The input and explicit `-actor-context-v0.3`
prompt suffix bind the material request fingerprint; changed context cannot silently
reuse an older material result. Domain digests, selector receipt schemas and generic
request serialization remain unchanged. This is applicability context, not factual
evidence, adopted user requirements or inherited evaluator authority.

The [material-critic delta review](../implementation/specialization-v0.3-critic-context-independent-review.md)
independently verifies this correction and actual gateway attribution/replay controls.
The [privacy delta review](../implementation/cluster7-specialization-v0.3-privacy-delta-review.md)
separately verifies the narrow generated-action/hash projection correction, preserving
literal card, credential and narrative screening. Earlier review hashes/results remain
historical; none are relabeled as evidence of later source changes.
