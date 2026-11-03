"""Actual escaped model-history growth, not just individual field limits."""

import json
from types import SimpleNamespace
from unittest.mock import AsyncMock

import httpx
import pytest

from pib.agents.research.inspection_feedback import FEEDBACK_BYTES, feedback_bytes, project_history
from pib.agents.research.models import ResearchDecision, ResearchHistoryItem
from pib.bootstrap.research_execution import _AuthorizedResearchModel, inspection_feedback
from pib.core.errors import PortError
from pib.identity.models import Principal
from pib.model.models import ModelRequest
from tests.presentation_support import run
from tests.unit.test_inspection_feedback import request
from tests.unit.test_research_source_tools import inspector


def menu_result(character):
    def page(req):
        if req.url.path == "/robots.txt":
            return httpx.Response(404)
        return httpx.Response(
            200,
            headers={"content-type": "text/html"},
            text="".join(f"<h2>{i:02d}{character * 198}</h2>" for i in range(50)),
        )

    return run(inspector(page).inspect(request(), "menu:1"))


def attempts(result, count, *, distinct=False):
    history, receipts = [], {}
    for i in range(count):
        operation_ref = f"tool:{i}"
        key, attempt = inspection_feedback(
            request(offset=i if distinct else 0), result, tuple(history), operation_ref
        )
        history.append(
            ResearchHistoryItem(
                action_ref=f"action:{i}",
                action="inspect",
                summary="No evidence acquired",
                tool_status="UNAVAILABLE",
                request_fingerprint=key,
                inspection=attempt,
            )
        )
        receipts[operation_ref] = result
    return tuple(history), receipts


@pytest.mark.parametrize("character", ["x", "\U0001f600"])
@pytest.mark.parametrize("count", [1, 3, 12, 40])
def test_cumulative_budget_duplicate_menus_and_durable_restart(character, count):
    result = menu_result(character)
    assert result.metadata_version == "v0.1" and result.observation is None
    history, receipts = attempts(result, count)
    original = json.dumps([h.model_dump(mode="json") for h in history])
    projected = project_history(history, receipts)
    assert feedback_bytes(projected) <= FEEDBACK_BYTES
    assert sum(bool(h.inspection.sections) for h in projected) == 1
    assert projected[-1].inspection.sections
    assert set(projected[-1].inspection.sections) <= set(result.sections)
    assert all(not h.inspection.sections for h in history)
    assert json.dumps([h.model_dump(mode="json") for h in history]) == original
    restarted = tuple(ResearchHistoryItem.model_validate(h) for h in json.loads(original))
    assert project_history(restarted, receipts) == projected
    for before, after in zip(history, projected, strict=True):
        assert before.model_dump(exclude={"inspection", "request_fingerprint"}) == (
            after.model_dump(exclude={"inspection", "request_fingerprint"})
        )
    print(
        character.encode("unicode_escape"),
        count,
        "total_history_bytes",
        len(json.dumps([h.model_dump(mode="json") for h in projected]).encode()),
        "feedback_delta",
        feedback_bytes(projected),
    )


def test_original_three_unicode_menus_exceed_context_but_projection_does_not():
    result = menu_result("\U0001f600")
    history, receipts = attempts(result, 3)
    legacy = tuple(
        h.model_copy(
            update={"inspection": h.inspection.model_copy(update={"sections": result.sections})}
        )
        for h in history
    )
    assert len(json.dumps([h.model_dump(mode="json") for h in legacy]).encode()) > 350_000
    assert (
        len(
            json.dumps(
                [h.model_dump(mode="json") for h in project_history(history, receipts)]
            ).encode()
        )
        < 14_000
    )

    async def exercise():
        provider = SimpleNamespace(generate=AsyncMock(return_value=object()))
        model = _AuthorizedResearchModel(
            provider,
            SimpleNamespace(check=AsyncMock()),
            SimpleNamespace(revalidate_evidence=AsyncMock()),
            Principal(user_id="fixture"),
            "run:fixture",
            AsyncMock(),
        )

        def model_request(items):
            return ModelRequest(
                operation_ref="model:bounded",
                instructions="Controlled",
                input_json=json.dumps([h.model_dump(mode="json") for h in items]),
                prompt_version="fixture",
                output_schema_version="fixture",
                max_output_tokens=100,
            )

        with pytest.raises(PortError, match="RESEARCH_SHORT_CONTEXT_TARIFF_LIMIT"):
            await model.generate(model_request(legacy), ResearchDecision)
        provider.generate.assert_not_called()
        await model.generate(model_request(project_history(history, receipts)), ResearchDecision)
        provider.generate.assert_awaited_once()

    run(exercise())


def test_distinct_menus_keep_whole_alternative_locators_and_no_untrusted_legacy_menu():
    result = menu_result("x")
    history, receipts = attempts(result, 3, distinct=True)
    for i, key in enumerate(receipts):
        receipts[key] = result.model_copy(update={"sections": (f"Other section {i}",)})
    projected = project_history(history, receipts)
    assert [h.inspection.sections for h in projected] == [
        ("Other section 0",),
        ("Other section 1",),
        ("Other section 2",),
    ]
    legacy = tuple(
        h.model_copy(
            update={
                "inspection": h.inspection.model_copy(
                    update={"sections": ("Protected legacy heading",)}
                )
            }
        )
        for h in history
    )
    withheld = project_history(legacy, {})
    assert "Protected legacy heading" not in json.dumps(
        [h.model_dump(mode="json") for h in withheld]
    )
    assert all(h.inspection.feedback_note == "SOURCE_METADATA_UNAVAILABLE" for h in withheld)


def test_long_distinct_unicode_menus_still_bound_total_history_feedback():
    result = menu_result("\U0001f600")
    history, receipts = attempts(result, 40, distinct=True)
    for i, key in enumerate(receipts):
        receipts[key] = result.model_copy(
            update={
                "final_url": f"https://source.example/doc/{i}",
            }
        )
    projected = project_history(history, receipts)
    assert feedback_bytes(projected) <= FEEDBACK_BYTES
    assert any(h.inspection.sections for h in projected)
    assert any(h.inspection.omitted_sections for h in projected)
    print(
        "40 distinct Unicode menus total_history_bytes",
        len(json.dumps([h.model_dump(mode="json") for h in projected]).encode()),
        "feedback_delta",
        feedback_bytes(projected),
    )
