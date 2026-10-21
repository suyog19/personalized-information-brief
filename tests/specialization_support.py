"""Authored, trusted TEST instruction records; never semantic-quality evidence."""

import json

from pib.bootstrap.specialization import SpecializationPolicy
from pib.model.models import ModelResponse, ModelUsage
from pib.specialization.catalog import SkillApproval, SpecializationCatalog, TrustedSpecialization
from pib.specialization.consumption import SkillSelection


def catalog_for(*scopes):
    catalog = SpecializationCatalog()
    for responsibility, task_scope in scopes:
        evaluator = task_scope.endswith("-evaluation")
        definition = TrustedSpecialization(
            skill_id="test-" + task_scope,
            domain_id="synthetic-information",
            version="v0.3",
            responsibility=responsibility,
            task_scope=(task_scope,),
            governance_status="approved",
            instruction_purpose="evaluator" if evaluator else "actor",
            applicability="Controlled fixture expertise for this exact admitted consumer scope.",
            instructions=(
                "EVALUATOR_CRITERIA: Independently assess the actual complete proposal against "
                "admitted evidence, scope and qualifications. Preserve all material vetoes; "
                "do not execute effects or reuse actor instructions as evaluator authority."
                if evaluator
                else "ACTOR_GUIDANCE: Preserve exact scope, evidence and uncertainty "
                "in this admitted "
                "task. Do not infer user attributes, execute effects or claim additional rights."
            ),
            provenance_ref="synthetic-review-only:" + task_scope,
        )
        catalog.register(
            definition,
            SkillApproval(
                reference=definition.reference,
                approved_by="unpaid-test-platform-authority",
                independent_evaluation_refs=("authored-test-review:" + task_scope,),
            ),
        )
        catalog.activate(definition.reference)
    return catalog


def policy_for(catalog, granted_skill_ids):
    return SpecializationPolicy(
        catalog=catalog,
        granted_skill_ids=granted_skill_ids,
        approval_ref="unpaid-test-scoped-instruction-configuration",
    )


class SelectingModel:
    def __init__(self, delegate, during=None):
        self.delegate, self.during = delegate, during
        self.calls = []

    async def generate(self, request, output_type):
        self.calls.append((request, output_type))
        if output_type is SkillSelection:
            refs = [a["reference"] for a in request.specialization["catalog"]["approvals"]]
            return ModelResponse(
                output={
                    "references": refs,
                    "rationale": "Use the admitted scoped instruction record.",
                },
                provider="fixture",
                model="unpaid",
                usage=ModelUsage(cost_usd=0),
            )
        actor_context = request.actor_specialization_context
        if actor_context:
            assert json.loads(request.input_json)["actor_specialization_context"] == list(
                actor_context
            )
            assert "ACTOR_GUIDANCE" not in json.dumps(actor_context)
            assert all(entry["selected"] for entry in actor_context)
            assert all(
                set(entry)
                == {
                    "context_ref",
                    "revision_ref",
                    "responsibility",
                    "task_scope",
                    "selection_operation_ref",
                    "selected",
                }
                for entry in actor_context
            )
        if request.specialization:
            is_evaluator = request.specialization["evaluator"]
            if is_evaluator:
                assert actor_context
                actor_scopes = {
                    r.specialization["task_scope"]
                    for r, _ in self.calls[:-1]
                    if r.specialization
                    and r.specialization["phase"] == "application"
                    and not r.specialization["evaluator"]
                }
                assert {entry["task_scope"] for entry in actor_context} <= actor_scopes
            assert ("EVALUATOR_CRITERIA" in request.instructions) is is_evaluator
            assert ("ACTOR_GUIDANCE" in request.instructions) is not is_evaluator
        response = await self.delegate.generate(request, output_type)
        if self.during:
            await self.during(request, output_type)
        return response
