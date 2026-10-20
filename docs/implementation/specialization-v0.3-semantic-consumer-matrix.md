# Specialization v0.3 semantic consumer wiring

Development engineering record. No workbook promotion, semantic acceptance or live
provider/model execution is recorded here. The shared consumption contract owns
selection, exact version attribution, fresh scoped eligibility and revocation;
semantic consumers retain their existing schemas, prompts and authority boundaries.

| Actual semantic consumer | Responsibility / task | Consumption | Independent boundary |
|---|---|---|---|
| Intent Formation Agent formation call | `understand-need` / `intent-formation` | Direct through optional run-bound session model | Fidelity independently consumes `intent-evaluation`, `evaluator=True`; formation guidance is never given to Fidelity as critic instructions |
| Intent Fidelity | `understand-need` / `intent-evaluation` | Direct, separate evaluator scope | Existing exact reviewed revision, evidence and canonicalization gates remain binding |
| Fulfilment feasibility/planning | `plan-fulfilment` / `planning` | Direct through optional session | Proposal remains advisory; IAM, accepted cadence, program and deterministic scheduling controls retain authority |
| Attention proposal | `decide-what-matters` / `attention` | Direct through optional session | Independent attention review uses a different scope and existing full-context/obligation checks |
| Attention independent review | `decide-what-matters` / `attention-evaluation` | Direct, `evaluator=True` | No author instructions; material objections and coverage controls remain authoritative |
| Brief composition, rendering and meaning rendering | `decide-what-matters` / `brief-composition` | Direct through optional session in both composition paths | No acquisition or reselection authority; only approved communication may render |
| Brief independent Fidelity | `decide-what-matters` / `brief-evaluation` | Direct, `evaluator=True`, in both paths | Existing material-objection veto and disclosure controls still apply |

This matrix covers the worker's actual agent changes. Research, World, learning
and bootstrap application composition are reconciled by the coordinator's full
platform matrix. Their implementation is not implied merely by this table.

## Authorized application composition

`IntentExecution` accepts an optional async resolver bound to principal and run
identity; its resolved session is passed to the actual Intent Formation Agent.
The application composition root supplies the authorized resolver. The agent's
scoped wrapper sits outside `DurableModelGateway`: selection and semantic requests
therefore remain separate ordinary durable model operations with existing budget,
privacy and operation controls. The same placement applies to research-execution
calls into planning, Attention and BriefComposer. A selection must never be hidden
inside an unaccounted provider transport.

No consumer creates a registry, trusts a model-authored skill, activates content,
or changes permissions. Task scopes are platform role boundaries, not a static list
of domains. New approved domains need no consumer-specific keyword route.

## Optionality and evidence categories

Session absent is normal generic operation with original prompts and call counts.
A configured session whose current consumer scope is empty also runs generically
without a selection call. A useful Research specialization does not require a
Need, planning, Attention or composer specialization for that domain. A model may
select no applicable skill from a nonempty eligible catalog. New operations refresh
eligibility; a prior empty catalog is not a permanent negative classification.

Invalid/foreign selected references, a corrupt configured catalog or a revoked
selection fail closed rather than silently falling back. The shared wrapper owns
those controls. Direct consumer tests check routing and retained veto contracts;
shared-wrapper tests and integrated journeys establish selection/attribution and
durable execution. Scripted tests establish control-path correctness, not semantic
applicability quality or fidelity under a real model.

## Worker verification

- Four focused actual-consumer scope/veto tests passed in 1.56s.
- Existing no-specialization Intent, Attention, Brief/fidelity/rendering/disclosure
  and Fulfilment tests: **150 passed in 2.13s**, with two existing negative-fixture
  Pydantic serializer warnings.
- Ruff check/format of changed worker files passed.
- Actual shared-session consumer tests: **20 passed in 1.50s**. Eight cases compare
  empty and Research-only scoped catalogs against absent-session baselines for all
  four actual consumers: identical material inputs, instructions, results and call
  counts, with no selection calls. Eight additional cases exercise a nonempty
  catalog selecting a useful skill or selecting none; selection precedes material
  work, full selected guidance reaches the first substantive request, and critics
  receive only their independently selected evaluator instructions. Four tests
  separately check scope wiring and the preserved independent veto.
- The first optionality run returned 10 passed / 2 failed because independently
  built Intent fixtures generated different random run IDs. Fixing the fixture to
  use the same run identity made exact operation-identity comparison valid; there
  was no production optionality failure. This failed local control experiment is
  retained here rather than counted as semantic evidence.
- Mypy: no issues in the five changed production files. Final application bootstrap
  and durable integration checks belong to the coordinator's consolidated report.

External expenditure for these edits and tests: USD 0 estimated and actual.

## Explicit bootstrap policy and application wiring

`SpecializationPolicy` is a code-owned opt-in containing a trusted catalog,
explicit instruction grants and configuration approval reference. It creates
principal/run-bound session resolvers through the owning runtime repository.
Resolvers check owner, live CREATED/RUNNING state, immutable admission/version
identity and existing `pii.runtime.recover` authorization on every revalidation;
they load selection receipts through owner-scoped `repository.operation`.
No new IAM permission, environment switch or provider enablement is introduced.

`policy.versions(base)` binds the explicit configuration approval, granted skill
identifiers and policy v0.3 into runtime configuration and capability identity for
every owning repository and admission client. It deliberately excludes current
active catalog versions, which selection receipts pin independently. Derived
conversation/focused envelopes restore the same markers without duplicating the
identity suffix. Removing the policy or changing its grants cannot resume an
opted-in run generically because normal Runtime version compatibility rejects it.

`compose_durable` carries the optional policy on `DurableApplication` and passes
the resolver to IntentExecution. Product composition binds separate resolvers to
the actual learning and feedback repositories. Research and conversation
composition pass resolvers to ResearchExecution, focused research children and
ConversationExecution. AttentionIntelligence forwards the same admitted session
to its actual holistic proposal/review call. There is no unconditional activation:
the default remains absent and older composition callers without the optional
attribute remain generic.

Research history growth and resource accounting do not change the pinned task
revision. An explicit platform `specialization_revision` or a new Intent user-turn
evidence reference creates a different selection context without editing prior
receipts. Material semantic calls continue receiving current evidence normally.

Bootstrap verification: 12 policy/composition tests passed in 2.66s; a combined
consumer/attention/intake set passed **101 tests in 3.88s**. Existing conversation
budget, personalization budget and research-configuration regressions passed
**38 tests in 4.09s**. The initial budget-regression run found one missing optional
attribute on a legacy application composition object; absent opt-in is now handled
generically and the regression passed. Ruff and mypy of six changed composition/
application files passed. Real PostgreSQL/Dapr execution remains in the coordinator
report; these constructor tests do not claim real-model or platform IAM evidence.

After version-binding hardening, **39 tests passed** across policy composition,
personalization budget and Research configuration. This includes disabled-policy
and changed-grant version mismatch, unchanged version identity across catalog
activation/deactivation, and version-marker preservation through derived consumers.

The resolver also rejects direct use on an owned run lacking the exact opt-in
policy version identity; callers cannot bypass versioned admission by invoking the
factory manually. Research and focused-child composition use that policy's actual
catalog, preserving registry identity for restart and selected-version checks.

## Research publication receipt hardening

Platform-enabled publication now requires exact immutable review-context and
latest-decision linkage even when the legacy research program has no skill grants.
For a selected skill, the context refers to the actual owner/run-scoped successful
selector operation. Its approved scoped snapshot, declared grants and exact
selection must agree. The original legacy snapshot remains immutable; an eligible
subset after unrelated revocation must retain exact definitions and approvals.

The final substantive proposal and independent review must themselves have
successful durable model receipts. Every applied scope, including stacked World/
change guidance, is checked against its selector receipt, exact catalog digest,
context/revision and selected references. Actor and evaluator application roles
must remain separate. A configured empty scope remains generic and needs no
nonexistent selection call. This boundary does not grant provider/source/IAM or
financial authority and does not replace independent semantic judgment.

Receipt and bootstrap component checks: **25 passed in 2.40s**, including valid
skill/no-skill selections and rejection of foreign, unresolved, wrong-kind,
missing-result, ungranted, wrong-role and altered-reference/snapshot receipts.
Real PostgreSQL/Dapr success and corruption witnesses are recorded separately;
component checks alone do not establish integrated publication behavior.

Independent review tightened the no-selector exception: only absent coverage or
an exact originally admitted empty catalog is valid without a selector. A phantom
catalog fingerprint, a nonempty claimed catalog or nonempty selected references
requires its real receipt. The subsequent focused receipt/bootstrap run passed
**31 tests in 3.45s**, including all six absent/empty/phantom/nonempty/selected/
changed-context cases. Independent review of the worker's SQL/bootstrap changes
is separate from this implementation record.

The final no-selector hardening also rejects missing hashes for admitted catalogs.
When every still-unselected skill is revoked after a nonempty admission, the
application can retain an immutable **empty eligibility receipt** with only empty
snapshot metadata. Its exact scope/version and hash must agree with the original
admission; this allows normal generic continuation without a model call. Prior
selected references cannot disappear into this exception: retained working
selection must remain in final attribution, and revocation of selected guidance
still fails closed. Receipt/bootstrap tests after this change: **37 passed in
3.44s**; mypy of the publication adapter passed.

## Retained technical-privacy failure and generic correction

The consolidated isolated integration run retained **172 passed / 1 failed**.
The disabled-legacy-skill scenario stopped at `RESEARCH_COMPLETION_PRIVACY_DENIED`
before publication, with its failed run and operation history retained. Inspection
identified the structural leaf `result.output.checkpoints[0].action_ref`: a generated
research-action reference contained a hexadecimal segment with a card-like digit
sequence. The implementation does not special-case that run or its identifier.

The Research technical-privacy projector now treats typed `action_ref` like its
existing opaque operation/reference fields. The software-computed reviewer
`investigation_fingerprint` and `personalization_context_fingerprint` are opaque
only when the entire value is a lowercase 64-character SHA256 digest. Literal
cards, credential assignments, malformed hash prose, URLs and narrative fields
remain scanned. Projection abbreviates previews only; original records and source
digests remain intact. No independent sufficiency criterion or IAM/privacy consent
authority changed.

Focused privacy/Attention/RES-05 foundation checks passed **66 tests in 1.49s**;
Ruff and mypy passed. The separate reviewer inspected the code and ran a broader
privacy subset successfully. The coordinator's final follow-up integration record
contains the rerun outcome; the earlier failed experiment is not erased or counted
as an original pass.

## Full platform inventory and exact implementation references

Every direct row is optional: no applicable authorized definition means ordinary
**generic** execution in that row, independently of all upstream selections. An
invalid/revoked selection is a separate **invalid** state requiring rejection or
controlled re-admission, never an implicit generic downgrade.

| Component | Responsibility / exact task | Direct / indirect / no integration and reason | Code reference |
| --- | --- | --- | --- |
| Intent and clarification | understand-need / intent-formation | Direct; terminology/identity/ambiguity guidance before first substantive interpretation; no inferred requirement becomes canonical truth | `src/pib/agents/intent_formation/agent.py`, `IntentFormationAgent`; `src/pib/bootstrap/intent_execution.py`, `IntentExecution.step` |
| Fulfilment planning | plan-fulfilment / planning | Direct; admitted coverage, temporal and method judgment, without changing cadence/budgets/capabilities | `src/pib/agents/research/fulfilment.py`, `assess_fulfilment`; `src/pib/bootstrap/research_execution.py` fulfilment branch |
| Research/provider/query planning | understand-world / investigation | Direct; scoped selection precedes adaptive provider/query/inspection choices | `src/pib/agents/research/agent.py`, `ResearchAgent.decide`, `_scoped_model` |
| Search result triage/relevance | understand-world / investigation | Direct within the same existing adaptive decision; no separate triage model/service. Candidates remain locators, contrary candidates preserved | `ResearchAgent.decide`; `src/pib/bootstrap/research_execution.py` search/inspection branches |
| Evidence interpretation/extraction | understand-world / investigation | Direct in existing synthesis and investigation decisions; findings still require original observations and independent support | `ResearchAgent.propose`; `src/pib/agents/research/contradictions.py` |
| World query/entity/reconciliation | understand-world / world-interpretation | Direct composition into existing Research decision/synthesis when World capability is admitted; application rights and persistence are deterministic | `ResearchAgent._scoped_model`; `src/pib/application/world.py` (indirect supported proposal, no new model call) |
| Meaningful change | recognize-meaningful-change / change-interpretation | Direct into existing World-enabled synthesis; corrections, definitions, effective times and historical lineage judged there. Deterministic World storage consumes independently reviewed result | `ResearchAgent._scoped_model(synthesis=True)`, `ResearchAgent.propose`; `src/pib/application/world.py` |
| Attention/relevance/urgency | decide-what-matters / attention | Direct holistic interpretation; explicit user obligations and protected findings remain binding | `src/pib/agents/research/attention.py`, `assess_attention`; `src/pib/application/attention.py`, `AttentionIntelligence.evaluate` |
| Final brief | decide-what-matters / brief-composition | Direct terminology/explanation over independently approved findings/communication only | `src/pib/agents/brief_composer.py`, `BriefComposer` |
| Conversational follow-up | understand-need / conversation | Direct over authorized existing evidence; no automatic research or canonical revision | `src/pib/bootstrap/conversation_execution.py`, `ConversationExecution`; `src/pib/agents/conversation/semantic.py` |
| Feedback interpretation | learn-and-adapt / feedback | Direct with separately governed critic; no inferred preference becomes factual evidence | `src/pib/bootstrap/feedback_execution.py`; `src/pib/agents/knowledge_learning/feedback.py`, `understand_feedback` |
| Knowledge Learning | learn-and-adapt / knowledge-learning | Direct existing ordinary/reflective/correction and feedback-derived semantic paths; consent and commit authority unchanged | `src/pib/bootstrap/knowledge_execution.py`, `_learner`; `src/pib/agents/knowledge_learning/independent.py` |
| Independent evaluation | role-specific / intent-evaluation, research-evaluation, attention-evaluation, brief-evaluation, conversation-evaluation, feedback-evaluation, learning-evaluation | Direct separate scoped criteria where an actual independent critic exists. Research critic covers World/change. Ordinary learning's combined self-review is not represented as independent | Corresponding consumer modules above; `ResearchReviewer.review`; shared `domains.py` evaluator definitions |
| Generic deterministic support | no semantic task | No direct specialization: Runtime, IAM, source rights, privacy enforcement, financial ledger, scheduling, SQL persistence and publication vetoes apply existing contracts; upstream supported results may benefit indirectly | `src/pib/runtime/`, `src/pib/application/`, `src/pib/adapters/postgres/` |

Registration/content/lifecycle: `src/pib/specialization/catalog.py`, `domains.py`.
Application grants and authorized sessions: `src/pib/bootstrap/specialization.py`.
Consumption/selection/revalidation: `src/pib/specialization/consumption.py`.
Attribution: `src/pib/model/models.py`, `src/pib/runtime/model.py`.
There is no second registry or implied second application integration where a semantic
consumer does not exist. Tests and actual results are in the consolidated report.

### Boundaries of direct coverage

World/change guidance is applied inside the actual existing Research semantic
queries/synthesis, not deterministic World persistence. There is no second World
agent or extra mandatory pipeline stage. Ordinary learning's production ModelPort
path receives learning guidance; the legacy injected opaque `SemanticLearningPort`
adapter has no instruction-selection interface and remains generic. Feedback-derived
learning retains its existing separate critic. Presentation-only product projections,
raw transport adapters, IAM, privacy enforcement and ledgers remain generic deterministic
components; their upstream authorized semantic results may benefit indirectly.

A newly active catalog entry between an already generic final decision and synthesis
can require controlled re-admission rather than changing the historical decision.
An explicitly admitted empty legacy Research snapshot is retained until a new run or
context revision; this is run attribution, not a permanent negative topic cache.
All normal unpinned empty catalogs refresh without added selector calls or waiting.
