# Specialization v0.3 material critic context review

Date: 2026-10-20. Internal engineering review addendum to the
[Research/domain review](specialization-v0.3-research-domain-independent-review.md).
Reviewer: the independent worker responsible for earlier consumer/bootstrap edits,
reviewing the catalog worker's shared-wrapper patch and coordinator's model/Runtime
contract delta. This is not external human approval, owner closure or real-model
semantic evaluation. Earlier review source identities remain unchanged historical
evidence. No paid calls were made.

## Finding and reviewed correction

Material critics outside Research previously received no exact actor-selected
skill attribution, even though their separate selector had seen actor metadata.
A stateless material call could therefore not assess that selection's applicability.
The shared wrapper now projects `actor_specialization_context` into each material
critic request after live grant/version revalidation. Each entry contains exact
context/revision, responsibility/task, selection operation reference and selected
reference/domain/applicability. It excludes full instruction bodies and unselected
skills. The wrapper overwrites the reserved context field from trusted bindings;
caller-provided data does not acquire admission authority.

The context remains data about the actor's instruction choice, not factual
evidence, evaluation criteria, IAM permission, source access, financial authority
or publication approval. Evaluator instructions still come only from separately
eligible evaluator skills and the existing independent rubric. A generic critic
whose evaluator catalog is empty receives actor metadata without another selector
call or any actor instructions. An absent actor selection, including an explicit
no-skill choice, leaves the original generic request unchanged. Revoked actor
guidance blocks subsequent use instead of becoming a silent generic fallback.

The coordinator added an optional, bounded ten-entry
`ModelRequest.actor_specialization_context` field, omitted when None. Runtime copies
it to a separate durable attribution field. The existing `specialization` field
continues to mean applied scoped guidance; context-only critics do not falsely
claim an applied skill. Input, optional metadata and the material-only
`-actor-context-v0.3` prompt suffix participate in the durable request fingerprint.
The selector's version is unchanged. No additional model operation, budget grant
or schema/evidence authority is introduced.

Changed actor context cannot replay or rewrite a prior material result: an existing
operation fingerprint conflict requires controlled re-admission. Exact old records
and any unresolved charges remain retained. The projection bounds context size and
uses only current selected immutable bindings; no cross-account/global cache was
introduced.

## Independent verification

Command: `.venv-ci/Scripts/python.exe -m pytest
tests/unit/test_specialization_critic_attribution.py
tests/unit/test_specialization_evaluator_context.py -q`.

Result: **11 passed in 1.58s**. Actual Intent and Brief callers verify generic and
specialized critics see exact actor attribution without actor instructions or
unselected domain metadata, maintain their original semantic result contracts,
and retain the separate evaluator criteria. Empty scopes and revoked actor
references are covered. The independent added test uses the actual
`DurableModelGateway` with an unpaid in-memory operation repository: exact context
is retained separately, identical replay makes no provider call, a changed revision
conflicts before dispatch, and the original operation remains unchanged. A None
field is absent from original request serialization.

Ruff passed for the independent test. These are scripted control-path and
attribution checks, not measurements of applicability judgment or semantic critic
quality. Final Python/PostgreSQL/Dapr verification is recorded by the coordinator.

Disposition: **the reported material-critic attribution gap is resolved in this
bounded source delta**, conditional on consolidated verification. No unresolved
high/medium source defect was identified. This review does not self-certify the
reviewer's separate Research technical-privacy fix or prior bootstrap/SQL edits;
their independent review remains with the other worker.

## Exact source identities

Reviewed working-tree bytes at branch HEAD
`dff0f25478e9079f806c465bea0961724b6d97f7`:

| File | SHA256 |
|---|---|
| `src/pib/specialization/consumption.py` | `d97bff8c5b67bdaa9128dedb91e32142683d77fa31895ffb9baba8c506f7ee92` |
| `src/pib/model/models.py` | `6e71394b7f5d24b284b44651751daea8e11560b5784be684e338a2a41bc01cef` |
| `src/pib/runtime/model.py` | `2bf8e9ed5220fb78be1c4f283f3804afbb48830e95306751c79aa3dcad69d0a4` |

This document's own content is excluded from its identity table. Later production
changes require affected-scope review; this is not approval for arbitrary future
content or production enablement.
