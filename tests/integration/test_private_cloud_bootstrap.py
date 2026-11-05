"""Actual private product/bootstrap + PostgreSQL, stub model/search/Dapr delivery.

No real credentials or provider traffic. Fixture judgments are not live semantic
acceptance. This exercises initial capture before a brief exists, then research.
"""

import asyncio
import json
import os
from pathlib import Path

import httpx
import pytest
from pydantic import SecretStr

from pib.adapters.model.local_acceptance_budget import LocalAcceptanceBudget
from pib.adapters.model.provider_control import DatabaseControlledModel
from pib.adapters.postgres.database import Database
from pib.adapters.postgres.telemetry import PostgresTelemetry
from pib.agents.research.models import ResearchDecision
from pib.bootstrap.developer_auth import LocalLogin
from pib.bootstrap.local_runtime import compose_local_runtime
from pib.bootstrap.private_cloud import PrivateCloudIdentity, private_composition, validate_campaign
from pib.bootstrap.research import install_program, load_research_configuration
from pib.model.models import ModelResponse, ModelUsage
from tests.phase7_support import Fence, complete
from tests.runtime.support import TestModel as CaptureModel
from tests.unit.test_private_cloud import campaign
from tests.unit.test_research_source_tools import public_dns

DSN = os.environ.get("PIB_TEST_POSTGRES_DSN")
pytestmark = pytest.mark.skipif(not DSN, reason="Isolated PIB_TEST_POSTGRES_DSN required")


def test_private_capture_saved_relogin_then_funded_research(tmp_path, monkeypatch):
    from pib.adapters.dapr import runtime as dapr
    from pib.bootstrap import research

    ledger_path, research_path = campaign(tmp_path, monkeypatch)
    # Explicit fixture transports below; no inherited proxy/credentials may dispatch.
    monkeypatch.delenv("HTTPS_PROXY", raising=False)
    monkeypatch.delenv("HTTP_PROXY", raising=False)
    monkeypatch.setenv("OPENAI_API_KEY", "fixture-never-sent")
    monkeypatch.setenv("EXA_API_KEY", "fixture-never-sent")
    monkeypatch.setenv("PIB_SECRET_BACKEND", "environment")

    class Worker:
        def __init__(self, **kwargs):
            pass

        def register_activity(self, *args, **kwargs):
            pass

        def register_workflow(self, *args, **kwargs):
            pass

    async def defer_delivery(self):
        pass

    monkeypatch.setattr(dapr, "DaprWorkflowClient", lambda **kwargs: object())
    monkeypatch.setattr(dapr, "WorkflowRuntime", Worker)
    monkeypatch.setattr(dapr.DaprAgentRuntimeAdapter, "_try_reconcile", defer_delivery)
    search_calls = []
    original_factory = research.create_research_tool_provider

    def tools(**kwargs):
        kwargs.update(proxy_url=None, ca_bundle=None)
        provider = original_factory(**kwargs)

        def transport(request):
            assert request.url.host == "api.exa.ai"
            search_calls.append(json.loads(request.content))
            return httpx.Response(200, json={"results": [], "costDollars": {"total": 0.007}})

        provider.search.transport = httpx.MockTransport(transport)
        provider.inspection.resolver = public_dns
        return provider

    monkeypatch.setattr(research, "create_research_tool_provider", tools)

    async def run():
        database = Database(DSN)
        await database.migrate_all(Path("migrations"))
        async with database.transaction() as cx:
            await cx.execute(
                "UPDATE pii.provider_administration SET enabled=true,model_id='gpt-6-sol' "
                "WHERE provider='openai'"
            )
            await cx.execute(
                "UPDATE pii.provider_administration SET enabled=true WHERE provider='exa'"
            )
        configuration = load_research_configuration(research_path)
        await install_program(database, configuration)
        identity = PrivateCloudIdentity("a" * 32)

        class Secret:
            async def get(self, provider):
                return SecretStr("fixture-never-sent")

        class Stub(CaptureModel):
            last_response_metadata = {}
            api_key = ""

            async def generate(self, request, output_type):
                if issubclass(output_type, ResearchDecision):
                    result = ModelResponse(
                        output={
                            "action": "search",
                            "skill": "discovery",
                            "summary": "Controlled discovery fixture",
                            "query": "synthetic public news",
                        },
                        provider="openai",
                        model="gpt-6-sol",
                        usage=ModelUsage(input_tokens=10, output_tokens=10, cost_usd=0.00023),
                    )
                else:
                    result = await super().generate(request, output_type)
                    result = result.model_copy(
                        update={
                            "provider": "openai",
                            "model": "gpt-6-sol",
                            "usage": ModelUsage(
                                input_tokens=10, output_tokens=10, cost_usd=0.00023
                            ),
                        }
                    )
                return result

        from pib.adapters.postgres.operator_controls import PostgresOperatorProviderControls

        raw = DatabaseControlledModel(
            PostgresOperatorProviderControls(database),
            expected_provider="openai",
            expected_model="gpt-6-sol",
            standard_pricing=True,
            disable_cache_writes=True,
            secret_store=Secret(),
        )
        raw.adapter = lambda *args: Stub(database)
        model = LocalAcceptanceBudget(
            raw, ledger_path, 0.000006, 0.000017, pre_dispatch_check=validate_campaign
        )
        # Actual product factories and exact same funded wrapper, no C6 binding.
        with private_composition(model, identity):
            api = compose_local_runtime(
                database=database,
                model=model,
                authentication=identity,
                authorization=identity,
                telemetry=PostgresTelemetry(database.dsn),
                provider_name="openai",
                model_name="gpt-6-sol",
                input_token_price_usd=0.000006,
                output_token_price_usd=0.000017,
                restore_fence=Fence(),
            )
        assert api.product.research is not None
        assert not api.product.research.external_activity_only
        app = LocalLogin(api, identity)
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://localhost"
        ) as client:
            login = await client.post("/auth/local/login", json={"persona": "user"})
            headers = {"Authorization": "Bearer " + login.json()["accessToken"]}
            principal = await identity.authenticate(login.json()["accessToken"])
            created = await client.post(
                "/api/v1/tracking",
                headers=headers,
                json={"message": "direct", "learn_from_conversation": False},
            )
            assert created.status_code == 202, created.text
            tracking_id = created.json()["id"]
            record = await api.product.service.owned(principal, tracking_id)
            state = await complete(api, record.start.agent_run_id)
            assert state == "COMPLETED", state
            await api.product.service.current(principal, tracking_id)
            latest = await api.product.service.owned(principal, tracking_id)
            await api.product.service.presentation.ensure(
                principal,
                str(latest.start.input["conversation_id"]),
                latest.canonical_ref,
                latest.canonical_version,
            )
            saved = await client.get("/api/v1/tracking/" + tracking_id, headers=headers)
            assert saved.json()["state"] == "saved", saved.text
            await client.post("/auth/logout", headers=headers)
            login = await client.post("/auth/local/login", json={"persona": "user"})
            headers = {"Authorization": "Bearer " + login.json()["accessToken"]}
            saved = await client.get("/api/v1/tracking/" + tracking_id, headers=headers)
            assert saved.json()["state"] == "saved"
            started = await client.post(
                "/api/v1/tracking/" + tracking_id + "/research",
                headers={**headers, "If-Match": saved.headers["etag"]},
                json={},
            )
            assert started.status_code == 202, started.text
            launch = await api.product.research.sessions.latest(
                principal, tracking_id, on_demand_only=True
            )
            for _ in range(6):
                await api.application.runtime.advance(launch.start.agent_run_id)
                if search_calls:
                    break
            assert search_calls and search_calls[0]["type"] == "auto"
            financial = await api.product.research.sessions.financial_status(
                principal, launch.admission.run_ref
            )
            assert financial.actual_cost_usd + financial.unresolved_cost_usd <= (
                configuration.program.approved_budget_usd
            )
            ledger = json.loads(ledger_path.read_text())
            assert ledger["calls"] and not any(k.startswith("conversation_") for k in ledger)
            assert sum(c["charged_usd"] for c in ledger["calls"]) <= ledger["max_usd"]
            assert (await client.get("/api/v1/admin/providers", headers=headers)).status_code == 404
        await database.close()

    asyncio.run(run())
