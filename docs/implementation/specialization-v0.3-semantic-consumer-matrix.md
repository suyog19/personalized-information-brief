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
