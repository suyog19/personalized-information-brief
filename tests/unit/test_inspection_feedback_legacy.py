"""Preserve authorized v0.1 model identities; never reuse unattributed source context."""

import hashlib
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from pib.agents.research.agent import ResearchAgent
from pib.agents.research.inspection_feedback import project_history
from pib.agents.research.models import InspectionAttempt, ResearchHistoryItem
from pib.core.errors import PortError
from pib.tools.research import InspectRequest
from tests.presentation_support import run
from tests.unit.test_research_agent import context
from tests.unit.test_research_dialogue_execution import fixture, runtime_record


def legacy_history(*, sections=()):
    return (
        ResearchHistoryItem(
            action_ref="action:1",
            action="inspect",
            summary="No evidence",
            tool_status="UNAVAILABLE",
            request_fingerprint="unchanged",
            inspection=InspectionAttempt(
                request=InspectRequest(url="https://source.example/doc", section="Missing"),
                failure_category="TRANSPORT_UNAVAILABLE",
                sections=sections,
            ),
        ),
    )


@pytest.mark.parametrize(
    "method,expected",
    [
        ("decide", "7364d3cfddfa5bd911bf52d87adcdb1f94b87763631886d22d679244d89ca854"),
        ("propose", "fba47a48be948d39218c06d807c82b78f8835760a46796ce6832955d77f8f724"),
    ],
)
def test_safe_legacy_request_is_byte_exact_to_reviewed_head(method, expected):
    # Golden complete ModelRequest digests captured independently from 05c62fc,
    # not recomputed from current implementation. No provider is invoked.
    class Capture:
        async def generate(self, request, output_type):
            assert hashlib.sha256(request.model_dump_json().encode()).hexdigest() == expected
            raise RuntimeError("captured-before-provider")

    history = legacy_history()
    assert project_history(history, {}) == history
    with pytest.raises(RuntimeError, match="captured-before-provider"):
        run(
            getattr(
                ResearchAgent(
                    model=Capture(),
                    decision_prompt_version="research-prompt-v0.15",
                    synthesis_prompt_version="research-prompt-v0.15",
                ),
                method,
            )(
                context(inspection_feedback_version="v0.1", history=project_history(history, {})),
                operation_ref="step:4:" + method,
            )
        )


@pytest.mark.parametrize("status", ["SUCCEEDED", "STARTED"])
def test_unattributed_legacy_menu_cannot_reinterpret_retained_paid_operation(monkeypatch, status):
    async def exercise():
        execution, launch, _, _, model, sessions, observations = fixture(monkeypatch)
        launch = launch.model_copy(
            update={
                "start": launch.start.model_copy(
                    update={
                        "versions": launch.start.versions.model_copy(
                            update={"capability_versions": {"research-inspection-feedback": "v0.1"}}
                        )
                    }
                )
            }
        )
        sessions.value = launch
        retained = SimpleNamespace(status=status, request_fingerprint="immutable-legacy-identity")
        lookup = AsyncMock(return_value=retained)
        execution.operations = SimpleNamespace(operation=lookup)
        record = await runtime_record(execution, launch, observations)
        record = record.model_copy(
            update={
                "working_state": {
                    **record.working_state,
                    "history": [
                        h.model_dump(mode="json")
                        for h in legacy_history(sections=("Unattributed source heading",))
                    ],
                }
            }
        )
        with pytest.raises(PortError, match="RESEARCH_LEGACY_FEEDBACK_CONTEXT_UNAVAILABLE"):
            await execution.step(record)
        assert not model.calls
        assert (
            retained.status == status
            and retained.request_fingerprint == "immutable-legacy-identity"
        )
        lookup.assert_awaited_once()

    run(exercise())
