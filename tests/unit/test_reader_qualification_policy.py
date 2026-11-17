"""Optional mapping contracts and independent vetoes; no model-quality claim."""

import asyncio
import hashlib
import json

import pytest

from pib.agents.brief_composer import BriefComposer
from pib.application.research_capabilities import component_versions, research_capability_snapshot
from pib.core.brief_qualifications import catalog
from pib.core.errors import PortError
from pib.core.final_brief import (
    QualificationRendering,
    QualifiedBriefContent,
    validate_composition,
)
from pib.core.research import ResearchAssessment
from tests.unit.test_brief_rendering import ACCEPT
from tests.unit.test_final_brief import ScriptedModel, fixture
from tests.unit.test_reader_composition import guidance
from tests.unit.test_research_product_service import service_fixture


def qualified_case():
    input, content = fixture()
    caveats = (
        "No causal benefit was established.",
        "The observation applies only to the October 2026 measurement.",
        "Only the sampled adults were studied.",
        "The result used an observational method, not random assignment.",
    )
    input = input.model_copy(update={"review_caveats": caveats})
    return input, content.model_copy(update={"limitations": caveats})


def compose(input, content, mappings=(), *, review=ACCEPT, pin="v0.2", **kwargs):
    model = ScriptedModel(
        [
            QualifiedBriefContent(content=content, qualification_renderings=mappings).model_dump(
                mode="json"
            ),
            review,
        ]
    )
    result = asyncio.run(
        BriefComposer(
            model,
            qualification_rendering=True,
            reader_composition=True,
            reader_composition_version=pin,
            max_attempts=1,
        ).compose(
            input, operation_ref="mapping-policy", now=lambda: input.outcome.evaluated_at, **kwargs
        )
    )
    return result, model


@pytest.mark.parametrize("pin", ["v0.2", "v0.3"])
@pytest.mark.parametrize("mode", ["empty", "partial", "all", "identity"])
def test_optional_map_preserves_all_original_qualifications(mode, pin):
    input, content = qualified_case()
    mappings = []
    count = {"empty": 0, "partial": 1, "all": 4, "identity": 4}[mode]
    for original in input.review_caveats[:count]:
        row = next(q for q in catalog(input) if q.text == original)
        rendered = original if mode == "identity" else "Evidence limitation: " + original
        mappings.append(
            QualificationRendering(qualification_ref=row.qualification_ref, text=rendered)
        )
        content = content.model_copy(
            update={
                "limitations": tuple(rendered if t == original else t for t in content.limitations)
            }
        )
    result, model = compose(input, content, tuple(mappings), pin=pin)
    assert validate_composition(input, result) == content
    assert (
        result.prompt_version
        == model.requests[0].prompt_version
        == ("brief-composition-v0.14" if pin == "v0.2" else "brief-composition-v0.15")
    )
    assert result.fidelity_version == model.requests[1].prompt_version == "brief-fidelity-v0.16"
    assert (
        result.schema_version
        == model.requests[0].output_schema_version
        == "final-brief-content-v0.2"
    )
    assert len(model.requests) == 2
    payload = json.loads(model.requests[1].input_json)
    assert payload["qualification_catalog"] == [q.model_dump(mode="json") for q in catalog(input)]
    assert payload["qualification_renderings"] == [m.model_dump(mode="json") for m in mappings]
    instructions = model.requests[1].instructions
    assert "an empty array or a partially populated array is valid" in instructions
    assert "Mapping identities alone do not prove fidelity" in instructions
    assert "misplaced" in instructions and "citation" in instructions


@pytest.mark.parametrize("field", ["limitations", "uncertainties", "unresolved_requirements"])
@pytest.mark.parametrize("mode", ["missing", "wrong_array"])
def test_omitted_or_misplaced_exact_qualification_never_acquires_review(field, mode):
    input, content = qualified_case()
    input = input.model_copy(
        update={
            "outcome": input.outcome.model_copy(
                update={
                    "assessment": ResearchAssessment.PARTIAL,
                    "findings": (
                        input.outcome.findings[0].model_copy(update={"uncertainty": "Uncertain."}),
                    ),
                    "unmet_requirements": ("Longitudinal evidence unavailable.",),
                }
            ),
            "eligibility": "QUALIFIED",
        }
    )
    content = content.model_copy(
        update={
            "uncertainties": ("Uncertain.",),
            "unresolved_requirements": ("Longitudinal evidence unavailable.",),
        }
    )
    values = getattr(content, field)
    content = content.model_copy(update={field: ()})
    if mode == "wrong_array":
        other = "uncertainties" if field != "uncertainties" else "limitations"
        content = content.model_copy(update={other: (*getattr(content, other), *values)})
    result, model = compose(input, content)
    assert result.disposition == "WITHHELD"
    assert len(model.requests) == 1


@pytest.mark.parametrize(
    "defect", ["negation", "time", "population", "method", "claim", "citation"]
)
@pytest.mark.parametrize("verdict", ["REJECT", "ACCEPT"])
def test_material_independent_objection_cannot_be_overridden_by_valid_mappings(defect, verdict):
    input, content = qualified_case()
    rows = catalog(input)
    row = next(q for q in rows if q.text == input.review_caveats[0])
    weakening = {
        "negation": "A causal benefit was established.",
        "time": "The result is current for all future measurements.",
        "population": "The finding applies to everyone.",
        "method": "The result was established by random assignment.",
    }
    mappings = ()
    if defect in weakening:
        original = input.review_caveats[list(weakening).index(defect)]
        row = next(q for q in rows if q.text == original)
        text = weakening[defect]
        mappings = (QualificationRendering(qualification_ref=row.qualification_ref, text=text),)
        content = content.model_copy(
            update={"limitations": tuple(text if t == original else t for t in content.limitations)}
        )
    else:
        content = content.model_copy(
            update={
                "summary": content.summary.model_copy(
                    update={
                        "text": "The result proves universal benefit."
                        if defect == "claim"
                        else "A different source verified this claim."
                    }
                )
            }
        )
    review = {
        "verdict": verdict,
        "summary": "Scripted independent material defect.",
        "objections": [
            {
                "severity": "MATERIAL",
                "category": "CITATION" if defect == "citation" else "CERTAINTY",
                "message": "Synthetic material " + defect + " defect.",
                "context_refs": [
                    row.qualification_ref if mappings else input.outcome.findings[0].finding_ref
                ],
            }
        ],
    }
    result, model = compose(input, content, mappings, review=review)
    assert len(model.requests) == 2  # Semantic faults reach the independent judge.
    assert result.attempts[0].fidelity.verdict == verdict
    assert result.disposition == "WITHHELD"
    with pytest.raises(ValueError, match="withheld"):
        validate_composition(input, result)


@pytest.mark.parametrize("mode", ["foreign", "duplicate", "absent_text", "foreign_citation"])
def test_structural_mapping_and_citation_defects_are_still_rejected(mode):
    input, content = qualified_case()
    row = catalog(input)[0]
    mapping = QualificationRendering(qualification_ref=row.qualification_ref, text=row.text)
    mappings = (mapping,)
    if mode == "foreign":
        mappings = (mapping.model_copy(update={"qualification_ref": "foreign"}),)
    elif mode == "duplicate":
        mappings = (mapping, mapping)
    elif mode == "absent_text":
        mappings = (mapping.model_copy(update={"text": "Not visibly present."}),)
    else:
        content = content.model_copy(
            update={
                "findings": (
                    content.findings[0].model_copy(
                        update={"citation_observation_refs": ("foreign",)}
                    ),
                )
            }
        )
    result, model = compose(input, content, mappings)
    assert result.disposition == "WITHHELD" and len(model.requests) == 1


@pytest.mark.parametrize(
    "field,value",
    [
        ("prompt_version", "brief-composition-v0.13"),
        ("fidelity_version", "brief-fidelity-v0.15"),
        ("schema_version", "final-brief-content-v0.1"),
    ],
)
def test_cross_version_tuple_is_not_publication_authority(field, value):
    input, content = qualified_case()
    result, _ = compose(input, content)
    with pytest.raises(ValueError):
        validate_composition(input, result.model_copy(update={field: value}))
    last = result.attempts[0]
    changed = result.model_copy(
        update={
            "attempts": (
                last.model_copy(
                    update={
                        "fidelity": last.fidelity.model_copy(
                            update={"version": "brief-fidelity-v0.15"}
                        )
                    }
                ),
            )
        }
    )
    with pytest.raises(ValueError):
        validate_composition(input, changed)


@pytest.mark.parametrize("pin", ["v0.1", "v0.2", "v0.3"])
def test_exact_admission_pin_and_new_default(pin):
    _, launch, *_ = service_fixture()
    start = launch.start.model_copy(
        update={
            "versions": launch.start.versions.model_copy(
                update={
                    "capability_versions": {
                        **launch.start.versions.capability_versions,
                        "brief-qualification-rendering": "v0.1",
                    }
                }
            ),
            "input": {
                **launch.start.input,
                "admin_capabilities": {"enable_brief_composition": True},
                "research_capabilities": research_capability_snapshot(
                    reader_composition_version=pin
                ),
            },
        }
    )
    assert research_capability_snapshot()["versions"]["brief-reader-composition"] == "v0.3"
    assert component_versions(start)["brief-reader-composition"] == pin
    for bad in ("v9", None, ["v0.2"]):
        snapshot = research_capability_snapshot()
        snapshot["versions"]["brief-reader-composition"] = bad
        with pytest.raises(PortError):
            component_versions(
                start.model_copy(
                    update={"input": {**start.input, "research_capabilities": snapshot}}
                )
            )
    if pin in {"v0.2", "v0.3"}:
        with pytest.raises(PortError):
            component_versions(start.model_copy(update={"versions": launch.start.versions}))


@pytest.mark.parametrize("pin", ["v0.1", "v0.2", "v0.3"])
def test_personal_guidance_binding_remains_exact(pin):
    input, content = qualified_case()
    result, model = compose(input, content, pin=pin, presentation_guidance=guidance())
    assert result.presentation_binding_fingerprint
    assert validate_composition(input, result) == content
    assert (
        json.loads(model.requests[0].input_json)["presentation_guidance"]
        == json.loads(model.requests[1].input_json)["presentation_guidance"]
    )
    with pytest.raises(ValueError, match="stale"):
        validate_composition(
            input, result.model_copy(update={"presentation_binding_fingerprint": "f" * 64})
        )


@pytest.mark.parametrize("subsequent", [False, True])
def test_world_and_prior_understanding_qualifications_survive_both_publications(subsequent):
    from pib.core.final_brief import required_qualifications
    from tests.unit.test_world import update

    input, content = qualified_case()
    change = update(
        understanding=input.outcome.findings[0].claim,
        **(
            {
                "expected_version": 1,
                "evolution": "CORRECT",
                "previous_understanding": "A previous estimate was unconfirmed.",
                "change_kinds": ["KNOWLEDGE_CHANGE"],
            }
            if subsequent
            else {}
        ),
    )
    input = input.model_copy(update={"change_context": (change,)})
    uncertainty, limitations, _ = required_qualifications(input)
    content = content.model_copy(
        update={
            "uncertainties": tuple(sorted(uncertainty)),
            "limitations": tuple(sorted(limitations)),
        }
    )
    result, model = compose(input, content)
    assert validate_composition(input, result) == content
    for request in model.requests:
        assert "previous versus current understanding" in request.instructions
        payload = json.loads(request.input_json)["approved_research"]
        assert (
            payload["change_context"][0]["previous_understanding"] == change.previous_understanding
        )
    for field in ("uncertainties", "limitations"):
        broken = content.model_copy(update={field: ()})
        withheld, requests = compose(input, broken)
        assert withheld.disposition == "WITHHELD" and len(requests.requests) == 1


@pytest.mark.parametrize(
    "personalized,expected",
    [
        (
            False,
            (
                "8de472b70721d73a2266effa6027c6fd1b81714ff71e4ea3c9633b0fee076184",
                "c69dd78f2bbb1bee49e5e4c316cffad274b08f8b345cb2462052cfa526d4cc97",
                "10ba29d20888f570535cf9f25fa95a1093c92d8a219ab51911543174acd77c67",
            ),
        ),
        (
            True,
            (
                "1986142a80fc6219ee2e6db067c666a13e58ac9570a075ba9fa848843c6feb8a",
                "8538b0b42f642722f8a77b80c3e403ad78b8f52a1f4d7f41e580452c0285b3d5",
                "2c6c9168fdbbf3ab2bdc7fb288c55f5a1f38cc26a2b51d5abe5f4e5ee453ee5b",
            ),
        ),
    ],
)
def test_retained_reader_v01_requests_and_composition_match_main_bytes(personalized, expected):
    # Canonical serialized bytes captured from d57b8c2 using only the existing
    # deterministic fixture. No private campaign payload or expected verdict stored.
    input, content = fixture()
    model = ScriptedModel(
        [
            QualifiedBriefContent(content=content, qualification_renderings=()).model_dump(
                mode="json"
            ),
            ACCEPT,
        ]
    )
    result = asyncio.run(
        BriefComposer(
            model,
            qualification_rendering=True,
            reader_composition=True,
        ).compose(
            input,
            operation_ref="reader-compatibility",
            now=lambda: input.outcome.evaluated_at,
            presentation_guidance=guidance() if personalized else None,
        )
    )
    values = [*(r.model_dump(mode="json") for r in model.requests), result.model_dump(mode="json")]
    assert (
        tuple(
            hashlib.sha256(json.dumps(v, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
            for v in values
        )
        == expected
    )


def test_unknown_reader_policy_is_rejected_before_model_work():
    model = ScriptedModel([])
    with pytest.raises(ValueError, match="unknown reader"):
        BriefComposer(model, reader_composition=True, reader_composition_version="v9")
    assert not model.requests


def test_faithful_exact_unmapped_qualification_still_obeys_source_rights_veto():
    input, content = qualified_case()
    result, model = compose(input, content, restricted_source_passages=(content.limitations[0],))
    assert len(model.requests) == 2 and result.attempts[0].fidelity.verdict == "ACCEPT"
    assert result.disposition == "WITHHELD"
    assert result.application_veto == "source-passage-release-v0.1"


@pytest.mark.parametrize("pin,other", [("v0.1", "v0.2"), ("v0.2", "v0.1")])
def test_durable_fidelity_receipt_replays_only_its_exact_reader_policy(pin, other):
    from types import SimpleNamespace

    from pib.bootstrap.durable_runtime import deployed_versions
    from pib.core.final_brief import FidelityResponse
    from pib.runtime.model import DurableModelGateway
    from tests.presentation_support import OWNER
    from tests.unit.test_discovery_reuse import Ledger

    input, content = qualified_case()
    _, original = compose(input, content, pin=pin)
    _, changed = compose(input, content, pin=other)
    request, different_policy = original.requests[1], changed.requests[1]
    assert request.operation_ref == different_policy.operation_ref

    async def exercise():
        ledger, provider = Ledger(), ScriptedModel([ACCEPT])
        gateway = DurableModelGateway(
            provider=provider,
            repository=ledger,
            principal=OWNER,
            agent_run_id="reader-policy-replay",
            conversation_id="reader-policy-replay",
            versions=deployed_versions("fixture", "fixture"),
            telemetry=SimpleNamespace(emit=lambda event: None),
        )
        first = await gateway.generate(request, FidelityResponse)
        retained = ledger.operations[request.operation_ref].model_dump_json()
        assert await gateway.generate(request, FidelityResponse) == first
        with pytest.raises(PortError, match="OPERATION_CONFLICT"):
            await gateway.generate(different_policy, FidelityResponse)
        assert len(provider.requests) == 1
        assert ledger.operations[request.operation_ref].model_dump_json() == retained
        assert ledger.operations[request.operation_ref].attribution["prompt_version"] == (
            request.prompt_version
        )

    asyncio.run(exercise())
