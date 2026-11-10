"""Exact model requests, context attribution and legacy prompt compatibility."""

import asyncio
import itertools
import json

import pytest

from pib.agents.research.agent import ResearchAgent, research_investigation_binding
from pib.agents.research.skills import DECISION_INSTRUCTIONS, PROMPT_VERSION
from pib.application.capabilities import CapabilitySettings
from pib.bootstrap.research import AuthorizedResearchTools
from tests.unit.test_research_agent import Model, context
from tests.unit.test_research_configuration import configuration


@pytest.mark.parametrize("flags", tuple(itertools.product((False, True), repeat=3)))
@pytest.mark.parametrize("discovery", [False, True])
def test_exact_decision_context_matches_flags_without_extra_calls(tmp_path, flags, discovery):
    async def scenario():
        config = configuration()
        path = tmp_path / "configuration.json"
        path.write_text(config.model_dump_json())
        tools = AuthorizedResearchTools(None, None, path, config)
        tools.discovery_catalog = lambda: ()
        settings = CapabilitySettings(
            version=7,
            **dict(
                zip(
                    (
                        "allow_fetch_all_public",
                        "allow_inspect_all_public",
                        "allow_store_all_public",
                    ),
                    flags,
                    strict=True,
                )
            ),
        )
        access = await tools.source_access(settings)
        scopes = tools.access_scopes() if access.catalogue != "NOT_ENUMERATED" else ()
        input = context(source_access=access, source_scopes=scopes, discovery_available=discovery)
        model = Model(
            {
                "action": "finish",
                "skill": "synthesis",
                "summary": "Synthetic no-evidence conclusion",
            }
        )
        await ResearchAgent(model=model).decide(input, operation_ref="synthetic:decision")
        assert len(model.calls) == 1
        request, _ = model.calls[0]
        payload = json.loads(request.input_json)
        assert payload["source_access"]["public_fetch"] == flags[0]
        assert payload["source_access"]["public_inspect"] == flags[1]
        assert payload["source_access"]["public_store"] == flags[2]
        assert payload["source_access"]["settings_version"] == 7
        assert payload["discovery_available"] == discovery
        if all(flags):
            assert payload["source_scopes"] == []
        else:
            assert len(payload["source_scopes"]) == 1
            assert payload["source_scopes"][0]["allowed_operations"] == [
                "fetch",
                "inspect",
                "store",
                "display",
            ]
        assert "not an exhaustive allowlist" in request.instructions
        assert "Runtime admission is authoritative" in request.instructions
        assert "within admitted scopes" not in request.instructions
        assert "describe actual admitted capabilities" not in request.instructions
        assert request.prompt_version.endswith("-source-access-v0.1")
        body, digest = research_investigation_binding(input)
        assert body["source_access"] == access.model_dump(mode="json")
        changed = input.model_copy(
            update={"source_access": access.model_copy(update={"settings_version": 8})}
        )
        assert research_investigation_binding(changed)[1] != digest

    asyncio.run(scenario())


def test_legacy_decision_request_is_byte_compatible():
    async def scenario():
        model = Model(
            {"action": "finish", "skill": "synthesis", "summary": "Synthetic legacy decision"}
        )
        await ResearchAgent(model=model).decide(context(), operation_ref="synthetic:legacy")
        request, _ = model.calls[0]
        assert "source_access" not in json.loads(request.input_json)
        assert request.prompt_version == PROMPT_VERSION
        assert request.instructions.startswith(DECISION_INSTRUCTIONS)
        assert "within admitted scopes" in request.instructions

    asyncio.run(scenario())


def test_partial_grant_hints_describe_only_the_allowed_operations(tmp_path):
    config = configuration()
    partial = config.source_rights[0].model_copy(
        update={"allow_retain": False, "allow_display": False}
    )
    from pib.runtime.policy import fingerprint

    config = config.model_copy(
        update={
            "source_rights": (partial,),
            "program": config.program.model_copy(
                update={"source_policy_ref": fingerprint([partial.model_dump(mode="json")])}
            ),
        }
    )
    path = tmp_path / "configuration.json"
    path.write_text(config.model_dump_json())
    tools = AuthorizedResearchTools(None, None, path, config)
    scopes = tools.access_scopes()
    assert len(scopes) == 1
    assert scopes[0].allowed_operations == ("fetch", "inspect")
    assert tools.catalog()[1] == ()  # Legacy context remains unchanged.
