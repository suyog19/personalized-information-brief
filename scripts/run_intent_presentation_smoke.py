"""Three-case, explicitly enabled real-model smoke in an isolated test database.

Formation create/edit use the real model and persisted RuntimeService activities.
Historical acceptance is a frozen trusted fixture. No corpus/HOLDOUT access.
The ordinary Dapr scheduling path is verified separately by runtime tests.
"""

import argparse
import asyncio
import json
import os
import sys
from pathlib import Path
from uuid import uuid4

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pib.adapters.openai.model import OpenAIModelAdapter  # noqa: E402
from pib.adapters.postgres.canonical_intents import PostgresCanonicalIntentRepository  # noqa: E402
from pib.adapters.postgres.database import Database  # noqa: E402
from pib.adapters.postgres.evidence import PostgresConversationRepository  # noqa: E402
from pib.application.models import TrackingView  # noqa: E402
from pib.application.orchestration.service import ApplicationOrchestrator  # noqa: E402
from pib.application.presentation.models import PresentationContext  # noqa: E402
from pib.bootstrap.durable_runtime import compose_durable, deployed_versions  # noqa: E402
from pib.bootstrap.runtime_server import product_api  # noqa: E402
from pib.core.canonicalization import AcceptedIntent, CanonicalCommit  # noqa: E402
from pib.core.errors import ErrorCategory  # noqa: E402
from pib.identity.models import Principal  # noqa: E402
from pib.model.schema import structured_schema  # noqa: E402
from pib.persistence.models import ConversationEvidence  # noqa: E402
from pib.runtime.models import ResourceLimits  # noqa: E402
from pib.runtime.policy import fail, fingerprint  # noqa: E402
from tests.runtime.support import TestAuthorization  # noqa: E402

INPUT_PRICE = 0.000002
OUTPUT_PRICE = 0.000010
MAX_CALLS = 24
MAX_COST = 2.0
NEW = "Follow astronomy research. Keep coverage broad; frequency and duration are unspecified."
EDIT = (
    "Also include planetary science. Prefer peer-reviewed sources, but allow preprints. "
    "Exclude astrology. I want a weekly overview, with no geography restriction."
)
PLAN = {
    "model": "gpt-6-sol",
    "cases": [
        {"id": "new", "input": NEW},
        {"id": "edit-version-2", "input": EDIT},
        {"id": "historical", "input": "Persisted theatre/Pune/next-month fixture; no presentation"},
    ],
    "expected_calls": {"formation": 4, "presentation": 6, "total": 10},
    "maximum_calls": {"formation": 12, "presentation": 12, "total": MAX_CALLS},
    "estimated_expected_cost_usd": "0.10-0.30 at repository-configured token prices",
    "hard_maximum_cost_usd": MAX_COST,
    "input_token_price_usd": INPUT_PRICE,
    "output_token_price_usd": OUTPUT_PRICE,
    "grader_calls": 0,
    "automatic_clarification": False,
    "identity": "isolated test-only authenticated Principal; no bearer persistence",
    "runtime": "real persisted RuntimeService activities; Dapr covered by deterministic tests",
}


def save(path, value):
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    temp.replace(path)


class SmokeOrchestrator(ApplicationOrchestrator):
    def create_record(self, principal, message):
        record = super().create_record(principal, message)
        return record.model_copy(
            update={
                "start": record.start.model_copy(
                    update={
                        "input": {**record.start.input, "policy": {"clarification_budget": 0}},
                        "limits": ResourceLimits(
                            max_model_calls=6,
                            max_attempts=1,
                            max_clarifications=0,
                            max_cost_usd=0.65,
                        ),
                    }
                )
            }
        )


class BudgetedModel:
    def __init__(self, adapter, ledger, path):
        self.adapter = adapter
        self.ledger = ledger
        self.path = path

    async def generate(self, request, output_type):
        calls = self.ledger["calls"]
        # UTF-8 bytes conservatively bound tokens, including schema/instructions
        # and a 1024-token envelope allowance. Reserve before every paid attempt.
        input_bound = (
            sum(
                len(value.encode("utf-8"))
                for value in (
                    request.instructions,
                    request.input_json,
                    json.dumps(structured_schema(output_type)),
                )
            )
            + 1024
        )
        reservation = input_bound * INPUT_PRICE + request.max_output_tokens * OUTPUT_PRICE
        total = sum(call["cost_usd"] for call in calls)
        kind = "presentation" if request.operation_ref.startswith("presentation:") else "formation"
        if (
            len(calls) >= MAX_CALLS
            or total + reservation > MAX_COST
            or sum(call["kind"] == kind for call in calls) >= 12
        ):
            raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "SMOKE_BUDGET")
        call = {
            "kind": kind,
            "operation_ref": request.operation_ref,
            "schema": output_type.__name__,
            "cost_usd": reservation,
            "reservation_usd": reservation,
            "status": "RESERVED",
        }
        calls.append(call)
        save(self.path, self.ledger)
        result = await self.adapter.generate(request, output_type)
        usage = result.usage
        assert usage.input_tokens is not None and usage.output_tokens is not None
        cost = usage.input_tokens * INPUT_PRICE + usage.output_tokens * OUTPUT_PRICE
        assert cost <= reservation, "Provider exceeded conservative reservation"
        call.update(
            status="COMPLETED",
            cost_usd=cost,
            usage=usage.model_dump(mode="json"),
            provider_response_ref=result.provider_response_ref,
        )
        save(self.path, self.ledger)
        return result


async def exercise(path):
    if path.exists():
        raise ValueError("Existing paid ledger: inspect it; never blindly rerun")
    database = Database(os.environ["PIB_TEST_POSTGRES_DSN"])
    await database.migrate_all(Path("migrations"))
    ledger = {"plan": PLAN, "calls": [], "cases": [], "status": "RUNNING"}
    save(path, ledger)
    adapter = OpenAIModelAdapter(
        api_key=os.environ["OPENAI_API_KEY"],
        model="gpt-6-sol",
        timeout_seconds=60,
        standard_pricing=True,
    )
    model = BudgetedModel(adapter, ledger, path)
    owner = Principal(user_id="runtime-test:presentation-smoke:" + uuid4().hex)

    class Authentication:
        async def authenticate(self, token):
            if token != "isolated-smoke":
                return Principal(user_id="runtime-test:foreign")
            return owner

    app = compose_durable(
        database=database,
        model=model,
        authorization=TestAuthorization(),
        versions=deployed_versions("openai", "gpt-6-sol"),
        input_token_price_usd=INPUT_PRICE,
        output_token_price_usd=OUTPUT_PRICE,
    )
    api = product_api(app, Authentication())

    # Advance the same durable activities directly; no sidecar scheduling/paid replay tests.
    api.service.orchestrator = SmokeOrchestrator(app.service, app.repository.deployed_versions)
    canonical = PostgresCanonicalIntentRepository(database)
    headers = {"Authorization": "Bearer isolated-smoke"}

    async def present(client, identity, name, *, historical=False):
        record = await api.service.owned(owner, identity)
        if not historical:
            for _ in range(8):
                await app.service.advance(record.start.agent_run_id)
                snapshot = await api.service.orchestrator.status(record)
                if snapshot.status in {"COMPLETED", "FAILED", "WAITING_FOR_USER"}:
                    break
            assert snapshot.status == "COMPLETED", snapshot.model_dump(mode="json")
        await api.service.current(owner, identity)
        record = await api.service.owned(owner, identity)
        before = await canonical.get_version(
            owner, record.start.input["conversation_id"], record.canonical_version
        )
        assert before is not None
        representation = await api.service.presentation.ensure(
            owner,
            before.conversation_id,
            before.canonical_ref,
            before.version,
        )
        key = api.service.presentation.key(
            before.canonical_ref, before.version, PresentationContext()
        )
        stored = await api.service.presentation.repository.get(owner, key)
        assert stored is not None and not stored.fallback_used and stored.review.status == "PASS"
        calls_before = len(ledger["calls"])
        detail = await client.get("/api/v1/tracking/" + identity, headers=headers)
        assert detail.status_code == 200 and detail.json()["state"] == "saved"
        assert detail.json()["description"] == representation.summary
        for _ in range(3):
            assert (
                await client.get("/api/v1/tracking/" + identity, headers=headers)
            ).json() == detail.json()
            assert (await client.get("/api/v1/tracking", headers=headers)).status_code == 200
        assert len(ledger["calls"]) == calls_before
        after = await canonical.get_version(owner, before.conversation_id, before.version)
        assert after == before
        assert (
            await client.get(
                "/api/v1/tracking/" + identity, headers={"Authorization": "Bearer foreign"}
            )
        ).status_code == 404
        ledger["cases"].append(
            {
                "case": name,
                "canonical": before.model_dump(mode="json"),
                "presentation": representation.model_dump(mode="json"),
                "fidelity": stored.review.model_dump(mode="json"),
                "product_response": detail.json(),
                "additional_calls_on_repeated_get_list": 0,
                "canonical_unchanged": True,
            }
        )
        save(path, ledger)
        return detail.headers["etag"]

    try:
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=api), base_url="http://smoke"
        ) as client:
            response = await client.post("/api/v1/tracking", headers=headers, json={"message": NEW})
            assert response.status_code == 202
            identity = response.json()["id"]
            etag = await present(client, identity, "new")
            response = await client.post(
                "/api/v1/tracking/" + identity + "/changes",
                headers={**headers, "If-Match": etag},
                json={"message": EDIT},
            )
            assert response.status_code == 202
            await present(client, identity, "edit-version-2")
            assert ledger["cases"][-1]["canonical"]["version"] == 2
            # Historical saved row: immutable trusted accepted fixture, no presentation.
            record = api.service.orchestrator.create_record(owner, "Historical private transcript")
            await api.service.repository.create(record)
            ref = "historical:evidence:" + uuid4().hex
            conversation = record.start.input["conversation_id"]
            await PostgresConversationRepository(database).append(
                owner,
                ConversationEvidence(
                    evidence_ref=ref,
                    conversation_id=conversation,
                    role="user",
                    original_expression=(
                        "Find Marathi plays in Pune next month, excluding sponsored events. "
                        "Prefer official venues and deliver the list by email."
                    ),
                ),
            )

            def meaning(text):
                return {"text": text, "authority": "CURRENT_USER", "evidence_refs": [ref]}

            accepted = AcceptedIntent.model_validate(
                {
                    "conversation_id": conversation,
                    "intent_semantics_version": "v0.1",
                    "semantic_payload": {
                        "goal": meaning("Find Marathi theatre performances"),
                        "subjects": [meaning("Marathi theatre")],
                        "geography": meaning("Pune"),
                        "temporal_scope": meaning("Next month"),
                        "lifecycle": "ONE_SHOT",
                        "lifecycle_basis": meaning("One search for performances next month"),
                        "delivery": meaning("Email"),
                        "requirements": [
                            {
                                "meaning": meaning("Sponsored events"),
                                "strength": "REQUIRED",
                                "polarity": "EXCLUDE",
                            }
                        ],
                        "source_requirements": [
                            {
                                "meaning": meaning("Official venues"),
                                "strength": "PREFERRED",
                                "polarity": "INCLUDE",
                            }
                        ],
                    },
                    "provenance_refs": [ref],
                    "committed_by": owner.model_dump(),
                    "formation_attribution": {
                        "agent_definition_version": "historical-fixture",
                        "agent_contract_version": "v0.1",
                        "prompt_version": "historical-fixture",
                        "schema_version": "v0.1",
                        "semantic_policy_version": "v0.1",
                        "proposal_revision": 1,
                        "fidelity_reviewed_revision": 1,
                    },
                    "operation_ref": ref,
                    "authorization_policy_version": "isolated-test",
                }
            )
            receipt = (
                await canonical.commit_next(
                    CanonicalCommit(
                        accepted=accepted,
                        expected_current_version=None,
                        idempotency_key=ref,
                        request_fingerprint=fingerprint(accepted.model_dump(mode="json")),
                    )
                )
            ).receipt
            await api.service.repository.project(
                owner,
                record.id,
                TrackingView(id=record.id, state="saved"),
                receipt.canonical_ref,
                receipt.version,
                1,
                run_id=record.start.agent_run_id,
            )
            calls_before = len(ledger["calls"])
            assert (await client.get("/api/v1/tracking/" + record.id, headers=headers)).json()[
                "state"
            ] == "working"
            assert len(ledger["calls"]) == calls_before
            await present(client, record.id, "historical", historical=True)
        ledger["status"] = "COMPLETE_AWAITING_MANUAL_REVIEW"
    except BaseException as error:
        ledger["status"] = "FAILED"
        ledger["failure_type"] = type(error).__name__
        raise
    finally:
        ledger["provider_calls"] = len(ledger["calls"])
        ledger["cost_usd"] = sum(call["cost_usd"] for call in ledger["calls"])
        save(path, ledger)
        await adapter.aclose()
    print(
        json.dumps(
            {
                "status": ledger["status"],
                "provider_calls": ledger["provider_calls"],
                "cost_usd": ledger["cost_usd"],
                "cases": len(ledger["cases"]),
            }
        )
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--execute", action="store_true")
    parser.add_argument(
        "--ledger", type=Path, default=Path("local-dev-private/presentation-smoke.json")
    )
    args = parser.parse_args()
    if not args.execute:
        print(json.dumps(PLAN, indent=2))
        return
    args.ledger.parent.mkdir(parents=True, exist_ok=True)
    with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:
        runner.run(exercise(args.ledger))


if __name__ == "__main__":
    main()
