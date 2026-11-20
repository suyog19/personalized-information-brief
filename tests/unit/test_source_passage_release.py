"""Retention/display correction; fixtures do not establish semantic quality."""

import asyncio

import pytest

from pib.adapters.research_tools.http import ExaSearchAdapter, ResearchToolProvider, SourceDenied
from pib.memory.source_passages import (
    WITHHELD_PASSAGE,
    contains_source_passage,
    passage_safe_projection,
)
from pib.tools.models import ToolRequest
from pib.tools.research import InspectionResult, InspectRequest
from tests.unit.test_research_source_tools import inspector, page, source_grant

PASSAGE = (
    "The researchers recorded substantially greater coastal erosion during severe winter storms."
)


def test_generated_rights_feedback_ids_require_exact_content_and_rights_binding():
    from pib.core.final_brief import FinalBriefContent
    from pib.memory.research_privacy import contains_research_secret_or_payment_data as denied
    from pib.memory.source_passages import rights_feedback, rights_feedback_privacy_text
    from tests.unit.test_research_privacy import HASH

    ref = "finding:" + HASH
    content = FinalBriefContent(
        title="Synthetic result",
        summary={"text": "Owned evidence.", "finding_refs": (ref,)},
        findings=({"finding_ref": ref, "text": PASSAGE, "citation_observation_refs": ("obs:1",)},),
    )
    reason = rights_feedback(content, (PASSAGE,))
    assert reason is not None and denied(reason)
    assert not denied(rights_feedback_privacy_text(content, (PASSAGE,), reason))
    # No field-name/prefix exception: wrong source authority or changed generated
    # text stays strict, as do arbitrary suffixes on genuine generated feedback.
    assert denied(rights_feedback_privacy_text(content, (), reason))
    assert denied(rights_feedback_privacy_text(content, (PASSAGE,), "Altered " + reason))
    for suffix in (" Card 4111 1111 1111 1111", " password=secret", " api_key=secret", " " + HASH):
        assert denied(rights_feedback_privacy_text(content, (PASSAGE,), reason + suffix))
    assert ref in reason  # Original records and feedback stay byte-for-byte intact.


@pytest.mark.parametrize(
    "copied",
    [
        PASSAGE,
        PASSAGE.upper(),
        PASSAGE.replace(" ", "  \n"),
        PASSAGE.replace(".", "!"),
        {
            "first": "The researchers recorded substantially greater",
            "second": "coastal erosion during severe winter storms",
        },
    ],
)
def test_normalized_passage_overlap_is_withheld(copied):
    assert contains_source_passage(copied, (PASSAGE,))


def test_factual_paraphrase_and_attribution_are_distinct_from_copied_passages():
    factual = {"summary": "Storms worsened shoreline loss, according to the cited study."}
    assert not contains_source_passage(factual, (PASSAGE,))
    assert passage_safe_projection(factual, (PASSAGE,)) == factual
    value = {
        "excerpt": PASSAGE,
        "nested": [PASSAGE],
        "source_title": PASSAGE,
        "source_url": "https://source.example/doc",
    }
    projected = passage_safe_projection(value, (PASSAGE,))
    assert projected["excerpt"] == WITHHELD_PASSAGE
    assert projected["nested"] == [WITHHELD_PASSAGE]
    assert projected["source_title"] == WITHHELD_PASSAGE
    assert value["excerpt"] == PASSAGE  # Retained evidence is unchanged.
    assert passage_safe_projection(value, ()) == value


def test_display_denial_allows_internal_inspection_and_replay_but_never_display():
    async def scenario():
        grant = source_grant().model_copy(update={"allow_display": False})
        current = [grant]
        tool = inspector(page, lambda: tuple(current))
        provider = ResearchToolProvider(ExaSearchAdapter(None, lambda: None), tool)
        request = ToolRequest(
            operation_ref="retained:source",
            tool_name="research.inspect",
            tool_version="v0.1",
            arguments={"url": "https://source.example/doc"},
        )
        response = await provider.execute(request)
        result = InspectionResult.model_validate(response.content)
        assert result.status == "OK" and not result.display_excerpt
        assert result.observation and result.observation.excerpt
        assert result.rights_ref == grant.rights_ref
        await provider.revalidate(request, response)
        await provider.revalidate_observation(result.observation, display=False)
        with pytest.raises(SourceDenied):
            await provider.revalidate_observation(result.observation)
        current[0] = grant.model_copy(update={"allow_retain": False})
        with pytest.raises(SourceDenied):
            await provider.revalidate(request, response)

    asyncio.run(scenario())


def test_display_authorized_inspection_keeps_original_serialization():
    result = asyncio.run(
        inspector(page).inspect(InspectRequest(url="https://source.example/doc"), "original")
    )
    assert result.display_excerpt is True
    assert "display_excerpt" not in result.model_dump(mode="json")


def test_projection_catches_passage_split_across_single_word_leaves_and_fake_metadata():
    value = {"words": PASSAGE.split(), "data": {"source_title": PASSAGE}}
    projected = passage_safe_projection(value, (PASSAGE,))
    assert set(projected["words"]) == {WITHHELD_PASSAGE}
    assert projected["data"]["source_title"] == WITHHELD_PASSAGE
    assert not contains_source_passage(projected, (PASSAGE,))


def test_research_diagnostics_redact_passages_and_clear_composition_on_revocation():
    from types import SimpleNamespace
    from unittest.mock import AsyncMock

    from pib.core.errors import ErrorCategory
    from pib.persistence.research_execution import SourcePermit
    from pib.runtime.policy import fail
    from tests.unit.test_research_product_service import OWNER, service_fixture
    from tests.unit.test_research_review import proposal_fixture, review_fixture

    async def scenario():
        service, record, _, _, sessions, _, _, rights = service_fixture()
        await service.start(OWNER, record.id, record.edit_token)
        intent, proposal, sources = proposal_fixture()
        sessions.sources = sources
        sessions.source_permits = tuple(
            SourcePermit(
                observation_ref=o.observation_ref,
                rights_ref=o.source_origin_ref or "fixture",
                expires_at=sessions.value.program.expires_at,
                display_excerpt=False,
                offset=0,
                source_type="text",
                truncated=False,
            )
            for o in sources
        )
        sessions.result = SimpleNamespace(
            proposal=proposal,
            review=review_fixture(intent, proposal, sources),
            disposition="SUPPORTED",
        )
        passage = sources[0].excerpt
        sessions.events = AsyncMock(return_value=({"data": {"source_title": passage}},))
        service.final_briefs = SimpleNamespace(
            composition=AsyncMock(
                return_value={"disposition": "WITHHELD", "attempts": [{"content": passage}]}
            )
        )
        view = await service.read(
            OWNER, record.id, sessions.value.admission.run_ref, diagnostics=True
        )
        assert view["observations"][0]["excerpt"] == WITHHELD_PASSAGE
        assert view["events"][0]["data"]["source_title"] == WITHHELD_PASSAGE
        assert view["composition"]["attempts"][0]["content"] == WITHHELD_PASSAGE
        rights.revalidate_evidence = AsyncMock(
            side_effect=[None, fail(ErrorCategory.AUTHORIZATION_DENIED, "revoked")]
        )
        view = await service.read(
            OWNER, record.id, sessions.value.admission.run_ref, diagnostics=True
        )
        assert view["status"] == "REVOKED" and view["composition"] is None

    asyncio.run(scenario())


def test_brief_diagnostics_withhold_raw_attempts_without_display_permission():
    from tests.unit.test_brief_product import OWNER, product_fixture

    async def scenario():
        _, service, record, _, repository, _, _ = product_fixture()
        brief = repository.value
        repository.value = brief.model_copy(
            update={
                "permits": tuple(
                    p.model_copy(update={"display_excerpt": False}) for p in brief.permits
                )
            }
        )
        history = await service.diagnostic_history(OWNER, record.id)
        assert history[0]["composition"] is None
        view = await service.read(OWNER, record.id, brief.brief_ref, sources_only=True)
        assert view["sources"][0]["attribution_notice"] == "Attribution preserved"

    asyncio.run(scenario())


def test_hidden_references_and_generic_diagnostic_keys_cannot_hide_source_passages():
    from pib.memory.source_passages import brief_narrative
    from tests.unit.test_final_brief import fixture

    _, content = fixture()
    words = PASSAGE.split()
    content = content.model_copy(
        update={
            "summary": content.summary.model_copy(update={"text": " ".join(words[:5])}),
            "findings": (content.findings[0].model_copy(update={"text": " ".join(words[5:])}),),
        }
    )
    assert contains_source_passage(brief_narrative(content), (PASSAGE,))
    released = passage_safe_projection(
        content.model_dump(mode="json"), (PASSAGE,), narrative=brief_narrative(content)
    )
    assert released["summary"]["text"] == WITHHELD_PASSAGE
    assert released["findings"][0]["text"] == WITHHELD_PASSAGE
    assert PASSAGE not in passage_safe_projection({PASSAGE: "event"}, (PASSAGE,))


def test_brief_history_screens_split_findings_with_hidden_assessment_references():
    from pib.application.research_history import brief_context
    from tests.unit.test_brief_product import product_fixture

    _, _, _, _, repository, _, _ = product_fixture()
    brief = repository.value
    source = brief.observations[0]
    # Independent synthetic split findings are retained, but not laundered into
    # the next research context as passage-display authority.
    words = source.excerpt.split()
    original = brief.outcome.findings[0]
    findings = (
        original.model_copy(update={"claim": " ".join(words[:3])}),
        original.model_copy(update={"finding_ref": "finding:second", "claim": " ".join(words[3:])}),
    )
    brief = brief.model_copy(
        update={
            "outcome": brief.outcome.model_copy(update={"findings": findings}),
            "permits": tuple(
                p.model_copy(update={"display_excerpt": False}) for p in brief.permits
            ),
        }
    )
    historical = brief_context(brief)
    assert all(f.claim == WITHHELD_PASSAGE for f in historical.findings)


@pytest.mark.parametrize("published", [True, False])
def test_history_restores_bound_citation_metadata_before_validation(published):
    import asyncio
    from types import SimpleNamespace
    from unittest.mock import AsyncMock

    from pib.application.research_history import ResearchHistory, brief_context
    from tests.unit.test_brief_product import product_fixture

    _, _, _, _, repository, _, _ = product_fixture()
    brief = repository.value
    source = brief.observations[0]
    # A restricted excerpt can overlap an otherwise authorized citation URL.
    url = "https://source.example/restricted/source/passage"
    source = source.model_copy(update={"source_url": url, "excerpt": url})
    original = brief.outcome.findings[0]
    outcome = brief.outcome.model_copy(
        update={"findings": (original.model_copy(update={"claim": url}),)}
    )
    brief = brief.model_copy(
        update={
            "outcome": outcome,
            "observations": (source,),
            "permits": tuple(
                p.model_copy(update={"display_excerpt": False}) for p in brief.permits
            ),
        }
    )
    if published:
        result = brief_context(brief)
    else:
        completion = SimpleNamespace(
            proposal=SimpleNamespace(outcome=outcome, world_knowledge=None), disposition="WITHHELD"
        )
        sessions = SimpleNamespace(
            launch=AsyncMock(
                return_value=SimpleNamespace(
                    admission=SimpleNamespace(tracking_ref="tracking:test", intent=brief.intent),
                    focused_scope=None,
                )
            ),
            retained_record=AsyncMock(),
            completion=AsyncMock(return_value=completion),
            observations=AsyncMock(return_value=brief.observations),
            permits=AsyncMock(return_value=brief.permits),
        )
        research = SimpleNamespace(
            _owned=AsyncMock(),
            _allowed=AsyncMock(return_value=True),
            briefs=None,
            sessions=sessions,
            rights=SimpleNamespace(revalidate_evidence=AsyncMock()),
        )
        history = ResearchHistory(research, None)
        result = asyncio.run(history.assemble(None, "tracking:test", (brief.run_ref,)))[0]
        sessions.retained_record.assert_awaited_once()
        research.rights.revalidate_evidence.assert_awaited_once()
    assert str(result.source_attribution[0].source_url) == url
    assert result.findings[0].claim == WITHHELD_PASSAGE
    assert result.authority == "HISTORICAL_CONTEXT_ONLY"
