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


@pytest.mark.parametrize("public", [False, True])
def test_actual_context_builder_serializes_access_and_binds_independent_review(
    monkeypatch, tmp_path, public
):
    from types import SimpleNamespace
    from unittest.mock import AsyncMock

    from tests.unit.test_research_dialogue_execution import fixture, runtime_record

    async def scenario():
        execution, launch, history, authorization, model, sessions, observations = fixture(
            monkeypatch
        )
        config = configuration()
        path = tmp_path / "configuration.json"
        path.write_text(config.model_dump_json())
        tools = AuthorizedResearchTools(None, None, path, config)
        execution.tools.source_access = tools.source_access
        execution.tools.access_scopes = tools.access_scopes
        execution.tools.replay_scopes = tools.replay_scopes
        execution.tools.catalog = tools.catalog
        execution.capabilities = SimpleNamespace(
            current=AsyncMock(
                return_value=CapabilitySettings(
                    allow_fetch_all_public=public,
                    allow_inspect_all_public=public,
                    allow_store_all_public=public,
                )
            )
        )
        start = launch.start.model_copy(
            update={
                "versions": launch.start.versions.model_copy(
                    update={
                        "capability_versions": {
                            **launch.start.versions.capability_versions,
                            "research-source-access": "v0.1",
                        }
                    }
                )
            }
        )
        launch = launch.model_copy(update={"start": start})
        sessions.value = launch
        record = await runtime_record(execution, launch, observations)
        result = await execution.step(record)
        assert result.result_ref and sessions.finished
        assert len(model.calls) == 3  # Existing decision, synthesis, independent review.
        decision, synthesis, review = [json.loads(r.input_json) for r in model.calls]
        assert decision["source_access"]["public_fetch"] is public
        assert synthesis["source_access"] == decision["source_access"]
        assert bool(decision["source_scopes"]) is not public
        assert review["investigation"]["source_access"] == decision["source_access"]
        assert model.calls[0].prompt_version.endswith("-source-access-v0.1")

    asyncio.run(scenario())


async def _bind_new_access(execution, record, sessions, tmp_path):
    from types import SimpleNamespace
    from unittest.mock import AsyncMock

    config = configuration()
    path = tmp_path / "configuration.json"
    path.write_text(config.model_dump_json())
    tools = AuthorizedResearchTools(None, None, path, config)
    execution.tools.source_access = tools.source_access
    execution.tools.access_scopes = tools.access_scopes
    execution.tools.replay_scopes = tools.replay_scopes
    execution.tools.catalog = tools.catalog
    settings = await execution.capabilities.current()
    execution.capabilities = SimpleNamespace(
        current=AsyncMock(
            return_value=settings.model_copy(
                update={
                    "allow_fetch_all_public": True,
                    "allow_inspect_all_public": True,
                    "allow_store_all_public": True,
                }
            )
        )
    )
    start = sessions.value.start
    versions = start.versions.model_copy(
        update={
            "capability_versions": {
                **start.versions.capability_versions,
                "research-source-access": "v0.1",
            }
        }
    )
    data = dict(start.input)
    if "research_capabilities" in data:
        pinned = data["research_capabilities"]
        data["research_capabilities"] = {
            **pinned,
            "versions": {**pinned["versions"], "research-source-access": "v0.1"},
        }
    sessions.value = sessions.value.model_copy(
        update={"start": start.model_copy(update={"versions": versions, "input": data})}
    )
    return record.model_copy(
        update={"snapshot": record.snapshot.model_copy(update={"versions": versions})}
    )


@pytest.mark.parametrize("pathway", ["correction", "gap"])
def test_serialized_correction_and_gap_resumption_keep_access_without_extra_model_stage(
    monkeypatch, tmp_path, pathway
):
    async def scenario():
        from tests.unit.test_bounded_research_correction import bounded
        from tests.unit.test_evidence_gap_recovery import configured

        counts = []
        for enabled in (False, True):
            if pathway == "correction":
                execution, record, sessions, model = await bounded(monkeypatch)
            else:
                execution, record, sessions, model, _ = await configured(monkeypatch, "finish")
            if enabled:
                record = await _bind_new_access(execution, record, sessions, tmp_path)
            first = await execution.step(record)
            assert first.result_ref is None
            result = first
            for _ in range(6):
                record = record.model_copy(
                    update={"working_state": json.loads(json.dumps(result.working_state))}
                )
                result = await execution.step(record)
                if result.result_ref:
                    break
            assert result.result_ref and sessions.finished
            counts.append(len(model.calls))
            if enabled:
                requests = [call[0] if isinstance(call, tuple) else call for call in model.calls]
                payloads = [json.loads(request.input_json) for request in requests]
                for payload in payloads:
                    access = payload.get("source_access") or payload.get("investigation", {}).get(
                        "source_access"
                    )
                    assert access is not None and access["public_fetch"] is True
                assert any(
                    (
                        p.get("correction_feedback")
                        if pathway == "correction"
                        else p.get("gap_recovery")
                    )
                    for p in payloads
                )
        assert counts[0] == counts[1]

    asyncio.run(scenario())


def test_focused_decision_and_independent_review_retain_the_same_access_observation(tmp_path):
    from pib.agents.research.agent import ResearchReviewer
    from tests.unit.test_research_sufficiency import reviewed

    intent, proposal, sources, _, input, reviewer_fixture = reviewed(child=True)

    async def scenario():
        config = configuration()
        path = tmp_path / "configuration.json"
        path.write_text(config.model_dump_json())
        tools = AuthorizedResearchTools(None, None, path, config)
        access = await tools.source_access(
            CapabilitySettings(
                allow_fetch_all_public=True,
                allow_inspect_all_public=True,
                allow_store_all_public=True,
            )
        )
        focused = input.model_copy(update={"source_access": access})
        decision = Model(
            {"action": "finish", "skill": "synthesis", "summary": "Synthetic focused stop"}
        )
        await ResearchAgent(model=decision).decide(focused, operation_ref="synthetic:focused")
        reviewer = Model(reviewer_fixture.output)
        await ResearchReviewer(model=reviewer, sufficiency_review=True).review(
            intent,
            proposal,
            sources,
            operation_ref="synthetic:focused-review",
            assessed_at=proposal.outcome.evaluated_at,
            focused_scope=focused.focused_scope,
            investigation=focused,
        )
        before = json.loads(decision.calls[0][0].input_json)
        after = json.loads(reviewer.calls[0][0].input_json)
        assert before["focused_scope"] == after["focused_scope"]
        assert before["source_access"] == after["investigation"]["source_access"]
        assert len(decision.calls) == len(reviewer.calls) == 1

    asyncio.run(scenario())


def test_interrupted_action_keeps_exact_request_across_policy_and_flag_changes(
    monkeypatch, tmp_path
):
    from types import SimpleNamespace
    from unittest.mock import AsyncMock

    from pib.application.source_policy import SourcePolicyAccess
    from pib.core.errors import PortError
    from pib.runtime.policy import fingerprint
    from pib.tools.source_policy import SourcePolicy
    from tests.source_policy_support import ADMIN, enroll, policy_fixture
    from tests.unit.test_research_dialogue_execution import fixture, runtime_record

    async def scenario():
        execution, launch, _, _, model, sessions, observations = fixture(monkeypatch)
        service, repo, witness, policy = policy_fixture()
        cfg = configuration()
        grants = (policy.rules[0].version.grant,)
        cfg = cfg.model_copy(
            update={
                "source_rights": grants,
                "program": cfg.program.model_copy(
                    update={
                        "source_policy_ref": fingerprint(
                            [g.model_dump(mode="json") for g in grants]
                        )
                    }
                ),
            }
        )
        service.authority = witness.authority = service.authority.model_copy(
            update={
                "programme_ref": cfg.program.program_ref,
                "programme_fingerprint": fingerprint(cfg.program.model_dump(mode="json")),
                "baseline_digest": cfg.program.source_policy_ref,
            }
        )
        await enroll(service, policy)
        path = tmp_path / "configuration.json"
        path.write_text(cfg.model_dump_json())
        tools = AuthorizedResearchTools(
            None, None, path, cfg, source_policy=SourcePolicyAccess(service)
        )
        for name in ("source_access", "access_scopes", "replay_scopes", "catalog", "refresh"):
            setattr(execution.tools, name, getattr(tools, name))
        execution.capabilities = SimpleNamespace(
            current=AsyncMock(return_value=CapabilitySettings(version=7))
        )
        start = launch.start.model_copy(
            update={
                "versions": launch.start.versions.model_copy(
                    update={
                        "capability_versions": {
                            **launch.start.versions.capability_versions,
                            "research-source-access": "v0.1",
                        }
                    }
                )
            }
        )
        launch = launch.model_copy(update={"start": start})
        sessions.value = launch
        record = await runtime_record(execution, launch, observations)
        model.after_call = lambda: (_ for _ in ()).throw(RuntimeError("synthetic interruption"))
        with pytest.raises(PortError, match="MODEL_EXECUTION_INTERRUPTED"):
            await execution.step(record)
        original = model.calls[0]
        original_payload = json.loads(original.input_json)
        assert original_payload["source_scopes"]
        await service.stage(ADMIN, SourcePolicy(policy_id=policy.policy_id, revision=2))
        await service.change(
            ADMIN,
            kind="ACTIVATE",
            expected_epoch=1,
            idempotency_key="after-context",
            approval_ref="synthetic-source-policy-approval",
            reason="Retire between dispatch and recovery",
            policy=SourcePolicy(policy_id=policy.policy_id, revision=2),
        )
        settings = CapabilitySettings(
            version=8,
            allow_fetch_all_public=True,
            allow_inspect_all_public=True,
            allow_store_all_public=True,
        )
        execution.capabilities.current.return_value = settings
        model.after_call = lambda: None
        assert (await execution.step(record)).result_ref
        assert model.calls[1].model_dump_json() == original.model_dump_json()
        assert json.loads(model.calls[1].input_json)["source_access"]["activation_epoch"] == 1
        current = await tools.source_access(settings)
        assert current.activation_epoch == 2 and current.public_fetch
        assert tools.access_scopes() == ()
        started = next(e for e in sessions.events if e.kind == "action.started")
        snapshot = started.data["source_access_snapshot"]
        assert len(snapshot["source_scope_fingerprints"]) == 1
        assert "source_scopes" not in snapshot  # No duplicate URL/passages in the durable event.

    asyncio.run(scenario())


@pytest.mark.parametrize("setting,value", [("PIB_CLOUD_LIVE", "1"), ("PIB_DEV_PROVIDERS", "live")])
def test_real_execution_never_infers_legacy_from_a_missing_configuration_field(
    monkeypatch, setting, value
):
    from pib.bootstrap.research import source_policy_control
    from pib.tools.source_policy import PolicyUnavailable

    config = configuration()
    assert config.source_policy is None
    monkeypatch.delenv("PIB_SOURCE_POLICY_WITNESS", raising=False)
    monkeypatch.setenv(setting, value)
    with pytest.raises(PolicyUnavailable, match="Independent source-policy disposition"):
        source_policy_control(config)


def test_admission_snapshot_keeps_fifty_large_scope_identities_inside_existing_event_bound(
    tmp_path,
):
    from datetime import UTC, datetime

    from pib.agents.research.models import SourceAccessSnapshot
    from pib.persistence.research_execution import ResearchEvent
    from pib.runtime.policy import fingerprint

    config = configuration()
    grants = tuple(
        config.source_rights[0].model_copy(
            update={"rights_ref": f"synthetic:{i}:" + "x" * 600, "path_prefix": "/" + "path" * 100}
        )
        for i in range(50)
    )
    config = config.model_copy(
        update={
            "source_rights": grants,
            "program": config.program.model_copy(
                update={
                    "source_policy_ref": fingerprint([g.model_dump(mode="json") for g in grants])
                }
            ),
        }
    )
    path = tmp_path / "configuration.json"
    path.write_text(config.model_dump_json())
    tools = AuthorizedResearchTools(None, None, path, config)
    scopes = tools.access_scopes()
    assert len(scopes) == 50
    access = asyncio.run(tools.source_access(CapabilitySettings()))
    snapshot = SourceAccessSnapshot(
        source_access=access,
        source_scope_fingerprints=tuple(fingerprint(s.scope_ref) for s in scopes),
        source_scopes_fingerprint=fingerprint([s.model_dump(mode="json") for s in scopes]),
    )
    event = ResearchEvent(
        event_ref="synthetic:started",
        actor="runtime",
        kind="action.started",
        summary="Synthetic admission",
        occurred_at=datetime.now(UTC),
        data={"iteration": 0, "source_access_snapshot": snapshot.model_dump(mode="json")},
    )
    assert len(event.model_dump_json().encode()) < 16384
    assert tools.replay_scopes(snapshot.source_scope_fingerprints, access.observed_at) == scopes


def test_source_snapshot_hashes_do_not_waive_literal_payment_or_secret_scanning():
    from pib.memory.research_privacy import contains_research_secret_or_payment_data

    digest = "a" * 24 + "4111111111111111" + "b" * 24
    assert not contains_research_secret_or_payment_data(
        {
            "source_scope_fingerprints": [digest],
            "source_scopes_fingerprint": digest,
            "policy_digest": digest,
        }
    )
    assert contains_research_secret_or_payment_data({"policy_id": "4111111111111111"})
    assert contains_research_secret_or_payment_data(
        {"source_scope_fingerprints": ["4111111111111111"]}
    )
    assert contains_research_secret_or_payment_data(
        {"source_scopes_fingerprint": "api_key=sk-" + "x" * 32}
    )
