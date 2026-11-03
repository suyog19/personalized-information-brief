"""Bounded independent audit repair; synthetic judgments are not quality evidence."""

import copy
import json

import pytest

from pib.agents.research.agent import ResearchReviewer
from pib.agents.research.audit_repair import repair_audit
from pib.agents.research.models import ResearchInput
from pib.bootstrap.research_execution import finishing_model_calls
from pib.core.errors import ErrorCategory, PortError
from pib.core.research_review import SufficiencyResearchReviewResponse
from pib.model.models import ModelRequest, ModelResponse, ModelUsage
from pib.runtime.policy import fail
from tests.presentation_support import run
from tests.unit.test_research_review import proposal_fixture
from tests.unit.test_research_sufficiency import audit_fixture


class Model:
    def __init__(self, *responses):
        self.responses = list(responses)
        self.requests = []

    async def generate(self, request, output_type):
        self.requests.append(request)
        value = self.responses.pop(0)
        if isinstance(value, BaseException):
            raise value
        return ModelResponse(output=value, provider="fixture", model="fixture", usage=ModelUsage())


def case():
    intent, proposal, sources = proposal_fixture()
    bad = {
        "verdict": "QUALIFY",
        "summary": "Bounded evidence only",
        "issues": [],
        "checkpoints": [],
        "caveats": ["No complete comparison was established."],
        "sufficiency": audit_fixture(proposal, sources),
    }
    bad["sufficiency"]["requirements"][0]["observation_refs"] = []
    bad["sufficiency"]["stopping"] = "LIMITED"
    good = copy.deepcopy(bad)
    good["sufficiency"]["requirements"][0]["status"] = "UNAVAILABLE"
    return intent, proposal, sources, bad, good


def invoke(bad, response):
    _, proposal, sources, _, _ = case()
    model = Model(response)
    result = run(
        repair_audit(
            model=model,
            request=ModelRequest(
                operation_ref="review:original",
                instructions="Original criteria",
                input_json='{"complete_context":"retained"}',
                prompt_version="review-v1",
                output_schema_version="review-v1",
                max_output_tokens=5000,
            ),
            response_type=SufficiencyResearchReviewResponse,
            output=SufficiencyResearchReviewResponse.model_validate(bad),
            proposal=proposal,
            observations=sources,
        )
    )
    return result, model


def test_full_reviewer_continues_with_same_context_and_new_operation_identity():
    intent, proposal, sources, bad, good = case()
    context = ResearchInput(
        intent=intent,
        run_ref=proposal.outcome.run_ref,
        observations=sources,
        remaining_actions=0,
        observed_at=proposal.outcome.evaluated_at,
    )
    model = Model(bad, good)
    result = run(
        ResearchReviewer(model=model, sufficiency_review=True, audit_repair=True).review(
            intent,
            proposal,
            sources,
            operation_ref="review:original",
            assessed_at=proposal.outcome.evaluated_at,
            investigation=context,
        )
    )
    assert result.verdict == "QUALIFY" and result.publication_disposition == "WITHHELD"
    assert [r.operation_ref for r in model.requests] == [
        "review:original",
        "review:original:audit-repair:1",
    ]
    before, after = (json.loads(r.input_json) for r in model.requests)
    assert after.pop("invalid_audit_response") == bad
    assert before == after
    assert model.requests[1].prompt_version.endswith("-audit-repair-v0.1")
    assert result.caveats == tuple(bad["caveats"])


@pytest.mark.parametrize(
    "change",
    [
        "verdict",
        "caveat",
        "material",
        "stopping",
        "claim",
        "summary",
        "qualification",
        "faithfulness",
        "origins",
    ],
)
def test_repair_cannot_weaken_judgments(change):
    _, _, _, bad, good = case()
    if change == "verdict":
        good["verdict"] = "ACCEPT"
    elif change == "caveat":
        good["caveats"] = []
    elif change == "material":
        good["sufficiency"]["requirements"][0]["material"] = False
    elif change == "stopping":
        good["sufficiency"]["stopping"] = "JUSTIFIED"
    elif change == "claim":
        bad["sufficiency"]["claims"][0]["supported"] = False
    elif change == "summary":
        bad["sufficiency"]["summary_supported"] = False
    elif change == "qualification":
        bad["sufficiency"]["qualifications_preserved"] = False
    elif change == "faithfulness":
        bad["sufficiency"]["requirements"][0]["reported_faithfully"] = False
    else:
        good["sufficiency"]["source_origins"][0]["common_origin"] = "Changed grouping judgment"
    with pytest.raises(ValueError, match="weakened retained judgments"):
        invoke(bad, good)


@pytest.mark.parametrize("veto", ["REJECT", "MATERIAL", "CRITICAL"])
def test_veto_receives_no_correction_call(veto):
    _, _, _, bad, good = case()
    if veto == "REJECT":
        bad["verdict"] = veto
    else:
        bad["issues"] = [{"severity": veto, "category": "support", "summary": "Binding objection"}]
    _, proposal, sources, _, _ = case()
    model = Model(good)
    with pytest.raises(ValueError, match="established coverage"):
        run(
            repair_audit(
                model=model,
                request=ModelRequest(
                    operation_ref="r",
                    instructions="i",
                    input_json="{}",
                    prompt_version="v1",
                    output_schema_version="v1",
                    max_output_tokens=5000,
                ),
                response_type=SufficiencyResearchReviewResponse,
                output=SufficiencyResearchReviewResponse.model_validate(bad),
                proposal=proposal,
                observations=sources,
            )
        )
    assert model.requests == []


def test_invalid_second_response_stops_without_third_call():
    _, _, _, bad, _ = case()
    with pytest.raises(ValueError, match="established coverage"):
        invoke(bad, bad)


def test_admission_failure_is_not_retried_or_translated_into_acceptance():
    _, _, _, bad, _ = case()
    with pytest.raises(PortError, match="MODEL_CALL_LIMIT"):
        invoke(bad, fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "MODEL_CALL_LIMIT"))


def test_finishing_capacity_accounts_for_one_repair_per_review():
    assert finishing_model_calls(composition=True, attention=False, audit_repair=True) == 7
    assert (
        finishing_model_calls(composition=True, attention=False, correction=True, audit_repair=True)
        == 10
    )
