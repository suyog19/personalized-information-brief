"""Real runtime claims plus specialization at the exact correction call boundary."""

import pytest

from pib.adapters.postgres.telemetry import PostgresTelemetry
from pib.bootstrap.research_execution import correction_capacity_reason, correction_request_headroom
from pib.core.errors import ErrorCategory, PortError
from pib.model.models import ModelResponse, ModelUsage
from pib.runtime.model import DurableModelGateway
from pib.runtime.models import ResourceLimits, RunStatus
from pib.runtime.policy import fail
from pib.specialization.consumption import SkillSelection, SpecializationSession
from pib.specialization.domains import AI_ML_RESEARCH, domain_skill_catalog
from tests.integration.test_postgres_runtime import DSN, admitted, run, versions
from tests.integration.test_postgres_runtime import database as database
from tests.integration.test_postgres_runtime import principal as principal
from tests.unit.test_specialization_consumption import Output, authorized, request

pytestmark = pytest.mark.skipif(not DSN, reason="isolated PostgreSQL required")


@pytest.mark.parametrize("refuse", [False, True])
def test_selector_is_counted_once_and_refusal_precedes_durable_claim(database, principal, refuse):
    async def exercise():
        repo, start, snapshot = await admitted(
            database,
            principal,
            ResourceLimits(
                max_model_calls=20,
                max_steps=30,
                max_total_tokens=500000,
                max_output_tokens=20000,
                max_cost_usd=2,
            ),
        )
        record = await repo.get(principal, start.agent_run_id)
        await repo.checkpoint(
            record.model_copy(
                update={
                    "snapshot": snapshot.model_copy(
                        update={
                            "status": RunStatus.RUNNING,
                            "revision": 1,
                            "usage": snapshot.usage.model_copy(
                                update={"model_calls": 11, "steps": 30}
                            ),
                        }
                    )
                }
            ),
            0,
        )
        calls = []

        class Provider:
            async def generate(self, req, output_type):
                calls.append(req.operation_ref)
                output = (
                    {"references": [], "rationale": "Synthetic selector."}
                    if output_type is SkillSelection
                    else {"value": "corrected"}
                )
                return ModelResponse(
                    output=output,
                    provider="fixture",
                    model="fixture",
                    usage=ModelUsage(input_tokens=20, output_tokens=10),
                )

        async def load(ref):
            return await repo.operation(principal, start.agent_run_id, ref)

        session = SpecializationSession(
            domain_skill_catalog(),
            (AI_ML_RESEARCH.skill_id,),
            context_ref=start.agent_run_id,
            check=authorized,
            load_record=load,
        )
        scopes = (("understand-world", "investigation", False),)
        assert session.pending_selection_calls(scopes) == 1

        async def check(req, output_type):
            if await load(req.operation_ref):
                return
            if refuse:
                raise fail(
                    ErrorCategory.RESOURCE_LIMIT_REACHED, "CORRECTION_CAPACITY_TOKEN_RESERVATION"
                )
            required = correction_request_headroom(
                finishing=9,
                selectors_before=1,
                selectors_pending=session.pending_selection_calls(scopes),
                synthesis_done=False,
                primary=req.operation_ref == "task:1",
                selector=req.operation_ref.startswith("specialization:"),
            )
            assert required == (9 if output_type is SkillSelection else 8)
            assert (
                correction_capacity_reason(
                    await repo.get(principal, start.agent_run_id), required, additional_steps=0
                )
                is None
            )

        gateway = DurableModelGateway(
            provider=Provider(),
            repository=repo,
            principal=principal,
            agent_run_id=start.agent_run_id,
            conversation_id=record.conversation_id,
            versions=versions(),
            telemetry=PostgresTelemetry(database.dsn),
            admission_check=check,
        )
        model = session.model(gateway, "understand-world", "investigation")
        if refuse:
            with pytest.raises(PortError, match="CORRECTION_CAPACITY_TOKEN_RESERVATION"):
                await model.generate(request(), Output)
            assert not calls
        else:
            first = await model.generate(request(), Output)
            assert await model.generate(request(), Output) == first
            assert len(calls) == 2
            assert session.pending_selection_calls(scopes) == 0
        current = await repo.get(principal, start.agent_run_id)
        assert current.snapshot.usage.model_calls == (11 if refuse else 13)
        assert current.snapshot.usage.steps == 30
        assert current.snapshot.usage.reserved_tokens == 0
        assert current.snapshot.usage.reserved_cost_usd == 0

    run(exercise())
