"""Complete selected-message handoff; scripted reviews do not prove semantic quality."""

import asyncio
import hashlib
import json

import pytest

from pib.agents.brief_composer import BriefComposer
from pib.core.brief_qualifications import QualificationCoverage, catalog, catalog_fingerprint
from pib.core.final_brief import composer_rendering_context, rendering_package, validate_composition
from tests.unit.test_brief_rendering import ACCEPT, period_case, rendered
from tests.unit.test_final_brief import ScriptedModel

VERSION = "brief-rendering-package-v0.4"


def dated_case():
    input, selection, _, content = period_case()
    qualification = "The selected measurement describes a July 2026 test, not a new October event."
    source = input.observations[0]
    excerpt = source.excerpt + " " + qualification
    source = source.model_copy(
        update={"excerpt": excerpt, "content_sha256": hashlib.sha256(excerpt.encode()).hexdigest()}
    )
    input = input.model_copy(
        update={
            "review_caveats": (*input.review_caveats, qualification),
            "observations": (source, *input.observations[1:]),
        }
    )
    q = next(
        q for q in catalog(input, version="qualification-catalog-v0.3") if q.text == qualification
    )
    selection = selection.model_copy(
        update={
            "qualification_fingerprint": catalog_fingerprint(
                input, version="qualification-catalog-v0.3"
            ),
            "qualification_coverage": (
                *selection.qualification_coverage,
                QualificationCoverage(
                    qualification_ref=q.qualification_ref,
                    scope="FINDINGS",
                    finding_refs=selection.selected_refs,
                ),
            ),
        }
    )
    package = rendering_package(input, selection, version=VERSION)
    content = content.model_copy(update={"limitations": tuple(package["required_limitations"])})
    return input, selection, package, content, qualification


@pytest.mark.parametrize("verdict", ["ACCEPT", "REJECT"])
def test_approved_date_outside_claim_is_part_of_message_but_requires_fidelity(verdict):
    input, selection, package, content, qualification = dated_case()
    assert all("July" not in f.claim for f in input.outcome.findings)
    assert qualification in package["authorized_rendering_context"]["required_limitations"]
    assert (
        package["authorized_rendering_context"]["communication_scope"]
        == "reviewed-selected-findings-with-approved-qualifications-v0.1"
    )
    assert "0.3" not in json.dumps(composer_rendering_context(package))
    review = (
        ACCEPT
        if verdict == "ACCEPT"
        else {
            "verdict": "REJECT",
            "summary": "Independent retained veto.",
            "objections": [
                {
                    "severity": "MATERIAL",
                    "category": "PRESENTATION",
                    "message": "Synthetic independent objection.",
                    "context_refs": [input.outcome.outcome_ref],
                }
            ],
        }
    )
    model = ScriptedModel([rendered(package, content), review])
    result = asyncio.run(
        BriefComposer(
            model, rendering_contract_enabled=True, rendering_package_version=VERSION
        ).compose(
            input,
            selection=selection,
            operation_ref="qualified:fixture",
            now=lambda: input.outcome.evaluated_at,
        )
    )
    assert result.prompt_version == "brief-composition-v0.11"
    assert result.fidelity_version == "brief-fidelity-v0.13"
    assert len(model.requests) == 2 and len(result.attempts) == 1
    assert "dates" in model.requests[0].instructions
    assert "not repeated" in model.requests[0].instructions
    assert "DEFER/SUPPRESS" in model.requests[0].instructions
    assert "upstream" in model.requests[1].instructions
    assert json.loads(model.requests[1].input_json)["rendering_package"] == package
    assert qualification in result.attempts[0].content.limitations
    if verdict == "ACCEPT":
        assert validate_composition(input, result) == content
    else:
        assert result.disposition == "WITHHELD"
        with pytest.raises(ValueError):
            validate_composition(input, result)


def test_missing_approved_qualification_never_reaches_fidelity_or_publication():
    input, selection, package, content, qualification = dated_case()
    content = content.model_copy(
        update={"limitations": tuple(x for x in content.limitations if x != qualification)}
    )
    model = ScriptedModel([rendered(package, content)])
    result = asyncio.run(
        BriefComposer(
            model,
            rendering_contract_enabled=True,
            rendering_package_version=VERSION,
            max_attempts=1,
        ).compose(
            input,
            selection=selection,
            operation_ref="missing:fixture",
            now=lambda: input.outcome.evaluated_at,
        )
    )
    assert len(model.requests) == 1 and result.attempts[0].fidelity is None
    assert result.disposition == "WITHHELD"


def test_legacy_and_current_capability_snapshots_keep_distinct_pinned_behavior():
    from pib.application.research_capabilities import (
        component_versions,
        research_capability_snapshot,
    )
    from tests.unit.test_research_product_service import service_fixture

    _, record, *_ = service_fixture()
    record = record.model_copy(
        update={
            "start": record.start.model_copy(
                update={
                    "versions": record.start.versions.model_copy(
                        update={
                            "capability_versions": {
                                **record.start.versions.capability_versions,
                                "brief-qualified-rendering": "v0.1",
                            }
                        }
                    )
                }
            )
        }
    )
    for current in (False, True):
        start = record.start.model_copy(
            update={
                "input": {
                    "research_capabilities": research_capability_snapshot(
                        qualified_rendering=current
                    ),
                    "admin_capabilities": {"enable_attention_intelligence": True},
                }
            }
        )
        versions = component_versions(start)
        assert versions.get("brief-qualified-rendering") == ("v0.1" if current else None)
        assert versions["brief-rendering"] == "v0.2"
    start = start.model_copy(
        update={
            "input": {
                **start.input,
                "admin_capabilities": {
                    "enable_attention_intelligence": False,
                    "enable_world_knowledge": True,
                },
            }
        }
    )
    assert "brief-qualified-rendering" not in component_versions(start)


@pytest.mark.parametrize("enabled", [True, False])
def test_legacy_snapshot_never_inherits_new_envelope_rendering_flag(enabled):
    from pib.application.research_capabilities import (
        component_versions,
        research_capability_snapshot,
    )
    from tests.unit.test_research_product_service import service_fixture

    _, record, *_ = service_fixture()
    start = record.start.model_copy(
        update={
            "versions": record.start.versions.model_copy(
                update={
                    "capability_versions": {
                        **record.start.versions.capability_versions,
                        "brief-qualified-rendering": "v0.1",
                    }
                }
            ),
            "input": {
                "research_capabilities": research_capability_snapshot(qualified_rendering=False),
                "admin_capabilities": {"enable_attention_intelligence": enabled},
            },
        }
    )
    assert "brief-qualified-rendering" not in component_versions(start)
