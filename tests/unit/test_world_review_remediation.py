"""Unpaid regressions for the three independent-review findings."""

import asyncio
import json

import pytest

from pib.application.world import WorldKnowledge
from pib.core.errors import ErrorCategory, PortError
from pib.core.world import WorldQuery
from pib.identity.models import AuthorizationDecision, Principal
from pib.runtime.policy import fail
from tests.capability_support import StaticCapabilities
from tests.unit.test_world import revision, update


def record(index):
    return revision(
        update=update(identity_ref=f"knowledge:{index}"),
        run_ref=f"run:{index}",
        source_run_refs=(f"run:{index}",),
    )


class Candidates:
    def __init__(self, rows):
        self.rows, self.bound, self.limits = rows, [], []

    async def find(self, principal, query, *, candidate_limit=None):
        self.limits.append(candidate_limit)
        return self.rows[: candidate_limit or query.limit]

    async def validate_context(self, principal, context):
        pass

    async def tracking_ref(self, principal, ref):
        return ref

    async def bind(self, principal, ref, context):
        self.bound.append(context)


class Access:
    def __init__(self, denied=(), unavailable=False):
        self.denied, self.unavailable = set(denied), unavailable

    async def authorize(self, request):
        if self.unavailable:
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, "PLATFORM_AUTHORIZATION_UNAVAILABLE")
        return AuthorizationDecision(
            allowed=request.resource_ref not in self.denied,
            policy_version="unpaid-fixture",
            reason_code="EXPLICIT",
        )


class Rights:
    def __init__(self, denied=()):
        self.denied = set(denied)

    async def revalidate_evidence(self, principal, ref):
        if ref in self.denied:
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, "RESEARCH_SOURCE_RIGHTS_REVOKED")


@pytest.mark.parametrize(
    "denied,rights,expected",
    [
        ([], [], [0, 1]),
        ([0, 1], [], [2, 3]),
        ([], [0, 1], [2, 3]),
        ([0], [1, 2], [3, 4]),
        (list(range(5)), [], []),
    ],
)
def test_eligible_limit_follows_authorization_and_rights(denied, rights, expected):
    async def exercise():
        rows = tuple(record(i) for i in range(5))
        repo = Candidates(rows)
        service = WorldKnowledge(
            repo,
            Access([f"run:{i}" for i in denied]),
            Rights([f"run:{i}" for i in rights]),
            capabilities=StaticCapabilities(enable_world_knowledge=True),
        )
        found = await service.retrieve(
            Principal(user_id="fixture"), "consumer", WorldQuery(limit=2)
        )
        assert found == tuple(rows[i] for i in expected)
        assert repo.bound == [found]
        assert (
            await service.retrieve(Principal(user_id="fixture"), "consumer", WorldQuery(limit=2))
            == found
        )

    asyncio.run(exercise())


def test_candidate_exhaustion_is_explicit_and_never_binds_misleading_empty_result():
    async def exercise():
        repo = Candidates(tuple(record(i) for i in range(65)))
        service = WorldKnowledge(
            repo,
            Access([f"run:{i}" for i in range(64)]),
            Rights(),
            capabilities=StaticCapabilities(enable_world_knowledge=True),
        )
        with pytest.raises(PortError, match="WORLD_SELECTION_BOUND"):
            await service.retrieve(Principal(user_id="fixture"), "consumer", WorldQuery(limit=1))
        assert repo.bound == [] and repo.limits == [65]

    asyncio.run(exercise())


def test_unavailable_authorization_is_not_treated_as_a_denied_candidate():
    async def exercise():
        repo = Candidates((record(1),))
        with pytest.raises(PortError, match="PLATFORM_AUTHORIZATION_UNAVAILABLE"):
            await WorldKnowledge(
                repo,
                Access(unavailable=True),
                Rights(),
                capabilities=StaticCapabilities(enable_world_knowledge=True),
            ).retrieve(Principal(user_id="fixture"), "consumer", WorldQuery())
        assert repo.bound == []

    asyncio.run(exercise())


@pytest.mark.parametrize("second", ["different", "empty", "duplicate", "revision"])
def test_cumulative_context_retains_exact_versions(second):
    from pib.core.world import merge_world_context

    a, b = record(1), record(2)
    if second == "revision":
        b = revision(
            update=update(
                identity_ref=a.update.identity_ref,
                expected_version=1,
                evolution="REFINE",
                previous_understanding=a.update.understanding,
            ),
            revision=2,
        )
    incoming = {"empty": (), "duplicate": (a,)}.get(second, (b,))
    result = merge_world_context((a,), incoming)
    assert result == ((a,) if second in {"empty", "duplicate"} else (a, b))


def test_cumulative_context_overflow_or_changed_snapshot_fails_without_eviction():
    from pib.core.world import merge_world_context

    records = tuple(record(i) for i in range(13))
    with pytest.raises(ValueError, match="bound"):
        merge_world_context(records[:12], records[12:])
    with pytest.raises(ValueError, match="changed"):
        merge_world_context(
            (records[0],), (records[0].model_copy(update={"review_ref": "changed"}),)
        )
    large = tuple(
        revision(
            update=update(
                identity_ref=f"large:{i}",
                understanding="x" * 6000,
                uncertainty="y" * 6000,
                applicability="z" * 6000,
            )
        )
        for i in range(3)
    )
    with pytest.raises(ValueError, match="bound"):
        merge_world_context(large[:2], large[2:])


@pytest.mark.parametrize(
    "lookups,withdrawal",
    [
        ([1], None),
        ([1, 2], None),
        ([1, None], None),
        ([1, 1], None),
        ([1, None], "WORLD_CONTEXT_DENIED"),
        ([1, None], "WORLD_CONTEXT_EXPIRED"),
    ],
)
def test_runtime_retrievals_preserve_complete_reviewer_context(monkeypatch, lookups, withdrawal):
    from pib.agents.research.models import ResearchDecision
    from pib.bootstrap import research_execution as module
    from pib.tools.models import ToolResponse
    from tests.presentation_support import run
    from tests.unit.test_research_dialogue_execution import fixture, runtime_record

    async def exercise():
        execution, launch, _, _, model, sessions, observations = fixture(monkeypatch)
        launch = launch.model_copy(
            update={
                "program": launch.program.model_copy(
                    update={"world_knowledge_approval_ref": "UNPAID"}
                )
            }
        )
        launch = launch.model_copy(
            update={
                "start": launch.start.model_copy(
                    update={
                        "versions": launch.start.versions.model_copy(
                            update={
                                "capability_versions": {
                                    **launch.start.versions.capability_versions,
                                    "world-knowledge": "v0.1",
                                }
                            }
                        )
                    }
                )
            }
        )
        sessions.value = launch

        class Knowledge:
            withdrawn = False

            async def revalidate_run(self, *args):
                pass

            async def revalidate(self, principal, context):
                if self.withdrawn and context:
                    raise fail(ErrorCategory.AUTHORIZATION_DENIED, withdrawal)

            revalidate_for_use = revalidate

        knowledge = execution.world_knowledge = Knowledge()
        values = [() if i is None else (record(i),) for i in lookups]
        index = 0
        original = model.generate
        from pib.model.models import ModelResponse, ModelUsage

        async def generate(request, output_type):
            if output_type is ResearchDecision and index < len(values):
                return ModelResponse(
                    output={
                        "action": "retrieve_knowledge",
                        "knowledge_query": {},
                        "skill": "knowledge",
                        "summary": "Consult prior understanding",
                    },
                    provider="fixture",
                    model="fixture",
                    usage=ModelUsage(),
                )
            return await original(request, output_type)

        model.generate = generate

        class Tool:
            def __init__(self, **kwargs):
                pass

            async def execute(self, request):
                nonlocal index
                value = values[index]
                index += 1
                return ToolResponse(
                    content={"revisions": [r.model_dump(mode="json") for r in value]}, cost_usd=0
                )

        monkeypatch.setattr(module, "RuntimeTool", Tool)
        state = await runtime_record(execution, launch, observations)
        execution.capabilities = StaticCapabilities(enable_world_knowledge=True)
        expected = tuple(record(i) for i in dict.fromkeys(i for i in lookups if i is not None))
        for _ in values:
            result = await execution.step(state)
            state = state.model_copy(update={"working_state": result.working_state})
        assert state.working_state["world_context"] == [r.model_dump(mode="json") for r in expected]
        if withdrawal:
            knowledge.withdrawn = True
            before = len(model.calls)
            with pytest.raises(PortError, match=withdrawal):
                await execution.step(state)
            assert len(model.calls) == before
            assert sessions.finished is None
            return
        await execution.step(state)
        assert sessions.finished.proposal.world_knowledge.context == expected
        review_input = json.loads(model.calls[-1].input_json)
        assert review_input["proposal"]["world_knowledge"]["context"] == [
            r.model_dump(mode="json") for r in expected
        ]

    run(exercise())


def test_selection_authorization_work_is_bounded_even_for_large_source_lineage():
    async def exercise():
        rows = tuple(
            record(i).model_copy(
                update={"source_run_refs": tuple(f"run:{i}:{j}" for j in range(100))}
            )
            for i in range(3)
        )
        repo = Candidates(rows)
        with pytest.raises(PortError, match="WORLD_SELECTION_BOUND"):
            await WorldKnowledge(
                repo,
                Access(),
                Rights(),
                capabilities=StaticCapabilities(enable_world_knowledge=True),
            ).retrieve(Principal(user_id="fixture"), "consumer", WorldQuery())
        assert repo.bound == []

    asyncio.run(exercise())
