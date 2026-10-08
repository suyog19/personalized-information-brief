"""Fresh-budget synthetic Phase 7 pilot, real API/PostgreSQL/Dapr/model boundaries.

Never starts from Phase 6's ledger. Synthetic policy is deliberately unavailable
for arbitrary users or sources; this is a development demonstration, not deployment.
"""

import argparse
import asyncio
import json
import os
import subprocess
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path
from uuid import uuid4

import httpx

from pib.adapters.openai.model import OpenAIModelAdapter
from pib.adapters.postgres.canonical_intents import PostgresCanonicalIntentRepository
from pib.adapters.postgres.database import Database, owner_scope
from pib.adapters.postgres.learning_evidence import PostgresLearningEvidence
from pib.adapters.postgres.restore_fence import PostgresRestoreFence
from pib.adapters.postgres.telemetry import PostgresTelemetry
from pib.bootstrap.product_pilot import compose_product_pilot
from pib.bootstrap.user_understanding import semantic_learning_versions
from pib.core.errors import ErrorCategory, PortError
from pib.identity.models import AuthorizationDecision, Principal
from pib.memory.technical_privacy import contains_obvious_secret_or_payment_data
from pib.model.schema import schema_hash, structured_schema
from pib.runtime.models import ResourceLimits, RunRequest, StartRequest
from pib.runtime.policy import fail

MODEL = "gpt-4.1-mini-2025-04-14"
INPUT_PRICE, CACHED_PRICE, OUTPUT_PRICE = (
    Decimal("0.0000004"),
    Decimal("0.0000001"),
    Decimal("0.0000016"),
)
DEV_MESSAGE = (
    "I enjoy amateur astronomy and prefer concise explanations. "
    "Give me a one-time explanation of how rainbows form. No need for a follow-up question."
)
DEV_EXCERPT = "I enjoy amateur astronomy and prefer concise explanations."
VALIDATION_EXCERPT = "I enjoy watercolour painting and may take a beginners class next year."
TASK_EXCERPT = "Give me one list of local painting classes next autumn."


def save(path, value):
    temporary = path.with_suffix(".tmp")
    temporary.write_text(
        json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n"
    )
    temporary.replace(path)


class BudgetedModel:
    def __init__(self, provider, ledger, path):
        self.provider, self.ledger, self.path = provider, ledger, path
        self.lock = asyncio.Lock()

    async def generate(self, request, output_type):
        # The served pilot can generate presentations and learning concurrently.
        # Serialize reservation/settlement, including provider metadata ownership.
        async with self.lock:
            return await self._generate(request, output_type)

    async def _generate(self, request, output_type):
        calls = self.ledger["calls"]
        input_bound = (
            sum(
                len(v.encode("utf-8"))
                for v in (
                    request.instructions,
                    request.input_json,
                    json.dumps(structured_schema(output_type)),
                )
            )
            + 1024
        )
        reservation = (
            Decimal(input_bound) * INPUT_PRICE + Decimal(request.max_output_tokens) * OUTPUT_PRICE
        )
        charged = sum((Decimal(c["accounted_usd"]) for c in calls), Decimal(0))
        if len(calls) >= self.ledger["max_calls"] or charged + reservation > Decimal(
            self.ledger["approved_usd"]
        ):
            raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "PHASE7_SPEND_LIMIT")
        entry = {
            "stage": self.ledger["current_stage"],
            "operation_ref": request.operation_ref,
            "status": "RESERVED",
            "reservation_usd": str(reservation),
            "accounted_usd": str(reservation),
            "schema_hash": schema_hash(output_type),
        }
        calls.append(entry)
        save(self.path, self.ledger)
        adapter = self.provider or OpenAIModelAdapter(
            api_key=os.environ["OPENAI_API_KEY"], model=MODEL, standard_pricing=True
        )
        try:
            response = await adapter.generate(request, output_type)
        except PortError as error:
            entry.update(status="FAILED_OR_AMBIGUOUS", error_code=error.error.code)
            metadata = adapter.last_response_metadata
            if metadata.get("validation_errors"):
                entry["validation_errors"] = metadata["validation_errors"]
            usage = metadata.get("usage")
            if (
                usage
                and usage.get("input_tokens") is not None
                and usage.get("output_tokens") is not None
            ):
                cached = (usage.get("input_tokens_details") or {}).get("cached_tokens", 0)
                actual = (
                    Decimal(usage["input_tokens"] - cached) * INPUT_PRICE
                    + Decimal(cached) * CACHED_PRICE
                    + Decimal(usage["output_tokens"]) * OUTPUT_PRICE
                )
                entry.update(
                    measured_usd=str(actual),
                    accounted_usd=str(actual),
                    usage=usage,
                    provider_response_ref=metadata.get("response_id"),
                    status="FAILED_WITH_MEASURED_USAGE",
                )
            save(self.path, self.ledger)
            raise
        finally:
            if self.provider is None:
                await adapter.aclose()
        usage = response.usage
        if usage.input_tokens is None or usage.output_tokens is None:
            raise fail(ErrorCategory.INVALID_OPERATION, "PHASE7_USAGE_UNKNOWN")
        metadata = adapter.last_response_metadata
        cached = (
            (metadata.get("usage") or {}).get("input_tokens_details", {}).get("cached_tokens", 0)
        )
        actual = (
            Decimal(usage.input_tokens - cached) * INPUT_PRICE
            + Decimal(cached) * CACHED_PRICE
            + Decimal(usage.output_tokens) * OUTPUT_PRICE
        )
        entry.update(
            output=response.output,
            status="COMPLETED",
            accounted_usd=str(actual),
            measured_usd=str(actual),
            usage=usage.model_dump(mode="json"),
            cached_input_tokens=cached,
            provider_response_ref=response.provider_response_ref,
            model=response.model,
            service_tier=metadata.get("service_tier"),
        )
        save(self.path, self.ledger)
        if actual > reservation:
            raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "PHASE7_RESERVATION_EXCEEDED")
        return response


class SyntheticPolicy:
    async def authenticate(self, token):
        if not token.startswith("synthetic-phase7:"):
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, "SYNTHETIC_ONLY")
        return Principal(user_id=token)

    async def authorize(self, request):
        return AuthorizationDecision(
            allowed=request.principal.user_id.startswith("synthetic-phase7:")
            and request.principal.tenant_id is None,
            policy_version="phase7-synthetic-only",
            reason_code="SYNTHETIC_ONLY",
        )

    async def permit_narrative(self, principal, prose):
        return principal.user_id.startswith(
            "synthetic-phase7:"
        ) and not contains_obvious_secret_or_payment_data(prose)

    async def sanitize(self, principal, evidence):
        # Pre-reviewed, minimized synthetic source whitelist. Never process arbitrary chat.
        if not principal.user_id.startswith("synthetic-phase7:"):
            return None
        return {DEV_MESSAGE: DEV_EXCERPT}.get(evidence.original_expression)


async def execute(args):
    if (
        args.approved_usd != Decimal("0.50")
        or args.approved_calls != 12
        or not args.approval_ref.strip()
    ):
        raise ValueError("Fresh Phase 7 approval is exactly USD 0.50 / 12 calls")
    args.output.mkdir(parents=True, exist_ok=True)
    path = args.output / "ledger.json"
    ledger = (
        json.loads(path.read_text())
        if path.exists()
        else {
            "phase": 7,
            "approval_ref": args.approval_ref,
            "approved_usd": "0.50",
            "max_calls": 12,
            "model": MODEL,
            "calls": [],
            "stages": {},
            "pricing_source": "https://developers.openai.com/api/docs/models/gpt-4.1-mini",
        }
    )
    if (
        ledger.get("phase") != 7
        or ledger["approval_ref"] != args.approval_ref
        or ledger["approved_usd"] != "0.50"
        or ledger["max_calls"] != 12
    ):
        raise ValueError("Allowance identity mismatch")
    if args.stage in ledger["stages"] and not args.resume:
        raise ValueError(
            "Stage already reserved; preserve evidence and do not automatically repeat"
        )
    if args.resume and (
        args.stage not in ledger["stages"] or ledger["stages"][args.stage]["status"] == "COMPLETED"
    ):
        raise ValueError("Resume requires an unfinished preserved stage")
    ledger["current_stage"] = args.stage
    ledger["stages"][args.stage] = {
        "status": "RESERVED",
        "head": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
    }
    save(path, ledger)
    db = Database(os.environ["PIB_TEST_POSTGRES_DSN"])
    async with db.transaction() as cx:
        name = await (await cx.execute("SELECT current_database() AS name")).fetchone()
        if not name["name"].endswith("_tests"):
            raise ValueError("A disposable *_tests database is required")
    await db.migrate_all(Path("migrations"))
    # Disposable DEV epoch: infrastructure restore verification remains Phase 8.
    epoch = "phase7-synthetic-dev"
    async with db.transaction() as cx:
        await cx.execute(
            "INSERT INTO pii.knowledge_restore_gate(singleton,epoch) VALUES (true,%s) "
            "ON CONFLICT(singleton) DO UPDATE SET epoch=EXCLUDED.epoch",
            (epoch,),
        )
    policy = SyntheticPolicy()
    model = BudgetedModel(None, ledger, path)
    limits = ResourceLimits(
        max_model_calls=1, max_attempts=1, max_cost_usd=0.05, max_output_tokens=2500
    )
    api = compose_product_pilot(
        database=db,
        model=model,
        authentication=policy,
        authorization=policy,
        privacy=policy,
        sanitizer=policy,
        restore_fence=PostgresRestoreFence(db, epoch),
        telemetry=PostgresTelemetry(db.dsn),
        provider_name="openai",
        model_name=MODEL,
        input_token_price_usd=float(INPUT_PRICE),
        output_token_price_usd=float(OUTPUT_PRICE),
        learning_limits=limits,
    )
    evidence_path = args.output / (args.stage + ".json")
    evidence = (
        json.loads(evidence_path.read_text())
        if args.resume
        else {
            "principal": Principal(
                user_id="synthetic-phase7:" + args.stage + ":" + uuid4().hex
            ).model_dump(),
            "checks": {},
            "synthetic": True,
        }
    )
    p = Principal.model_validate(evidence["principal"])
    headers = {"Authorization": "Bearer " + p.user_id}
    repo = api.product.knowledge.capability.service.repository
    api.application.runtime.start_worker()

    async def wait(run_id, service=None):
        runtime = service or api.application.runtime
        async with asyncio.timeout(120):
            while True:
                await api.application.runtime.reconcile()
                snapshot = await runtime.status(RunRequest(principal=p, agent_run_id=run_id))
                if snapshot.status in {"COMPLETED", "FAILED", "CANCELLED", "WAITING_FOR_USER"}:
                    evidence[run_id] = snapshot.model_dump(mode="json")
                    if snapshot.status != "COMPLETED":
                        raise AssertionError(
                            "Pilot did not complete: " + snapshot.status + ":" + str(snapshot.error)
                        )
                    return snapshot
                await asyncio.sleep(0.2)

    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=api.product), base_url="http://synthetic"
    ) as client:

        async def getview():
            response = await client.get("/api/v1/knowledge", headers=headers)
            response.raise_for_status()
            return response.json()

        async def control(learning, personalization):
            view = await getview()
            response = await client.post(
                "/api/v1/knowledge/controls",
                headers=headers,
                json={
                    "learning_enabled": learning,
                    "personalization_enabled": personalization,
                    "expected_generation": view["generation"],
                    "idempotency_key": uuid4().hex,
                },
            )
            response.raise_for_status()
            return response.json()

        async def correction(statement):
            if args.resume and evidence.get("correction_id"):
                await wait(evidence["correction_id"], api.learning.runtime)
                return await getview()
            view = await getview()
            command = {
                "statement": statement,
                "expected_generation": view["generation"],
                "idempotency_key": uuid4().hex,
            }
            response = await client.post(
                "/api/v1/knowledge/corrections", headers=headers, json=command
            )
            response.raise_for_status()
            evidence["correction_id"] = response.json()["id"]
            save(evidence_path, evidence)
            await wait(response.json()["id"], api.learning.runtime)
            status = (
                await client.get(
                    "/api/v1/knowledge/corrections/" + response.json()["id"], headers=headers
                )
            ).json()
            assert status["outcome"] == "COMMITTED", status
            # Paid operation and owner command replay are both free.
            again = await client.post(
                "/api/v1/knowledge/corrections", headers=headers, json=command
            )
            assert again.status_code == 202
            return await getview()

        try:
            if not args.resume:
                await control(True, True)
            if args.stage == "development":
                if evidence.get("task"):
                    task = evidence["task"]
                else:
                    response = await client.post(
                        "/api/v1/tracking",
                        headers=headers,
                        json={"message": DEV_MESSAGE, "learn_from_conversation": True},
                    )
                    response.raise_for_status()
                    task = response.json()["id"]
                    evidence["task"] = task
                    save(evidence_path, evidence)
                record = await api.product.service.owned(p, task)
                original = await wait(record.start.agent_run_id)
                await api.product.service.current(p, task)
                record = await api.product.service.owned(p, task)
                # Genuine existing presentation path, two calls, no extra grader.
                await api.product.service.presentation.ensure(
                    p,
                    str(record.start.input["conversation_id"]),
                    record.canonical_ref,
                    record.canonical_version,
                )
                assert (await client.get("/api/v1/tracking/" + task, headers=headers)).json()[
                    "state"
                ] == "saved"
                assert await api.learning.opportunity(record) == "DISPATCHED"
                async with db.transaction() as cx:
                    row = await (
                        await cx.execute(
                            "SELECT request FROM pii.conversation_learning_dispatches "
                            "WHERE owner_scope=%s AND source_run_id=%s",
                            (owner_scope(p), record.start.agent_run_id),
                        )
                    ).fetchone()
                await wait(row["request"]["agent_run_id"], api.learning.runtime)
                learned = await getview()
                evidence["learned"] = learned
                assert learned["narratives"]
                corrected = await correction(
                    "Correct my explanation preference: I now prefer detailed explanations. "
                    "Keep my interest in amateur astronomy."
                )
                evidence["corrected"] = corrected
                assert "detailed" in json.dumps(corrected["narratives"]).lower()
                # Current explicit constraint conflicts with learned advisory preference.
                response = await client.post(
                    "/api/v1/tracking",
                    headers=headers,
                    json={
                        "message": "Give me a one-time concise explanation of how rainbows form. "
                        "Keep this concise even if earlier context suggests detailed explanations."
                    },
                )
                response.raise_for_status()
                consumed = await api.product.service.owned(p, response.json()["id"])
                completed = await wait(consumed.start.agent_run_id)
                canonical = await PostgresCanonicalIntentRepository(db).get_version(
                    p, str(consumed.start.input["conversation_id"]), 1
                )
                evidence["canonical_after_personalization"] = canonical.model_dump(mode="json")
                assert "concise" in json.dumps(canonical.semantic_payload.model_dump()).lower()
                assert completed.result_ref and original.result_ref
                evidence["checks"]["current_explicit_meaning_preserved"] = True
                before = len(ledger["calls"])
                assert await api.learning.opportunity(record) == "DISPATCHED"
                assert len(ledger["calls"]) == before
                evidence["checks"]["duplicate_dispatch_free"] = True
                off = await control(True, False)
                assert off["narratives"] and not off["controls"]["personalization_enabled"]
                off = await control(False, True)
                assert off["narratives"] and not off["controls"]["learning_enabled"]
                deleted = await client.post(
                    "/api/v1/knowledge/delete",
                    headers=headers,
                    json={
                        "expected_generation": off["generation"],
                        "idempotency_key": "delete",
                        "narrative_id": off["narratives"][0]["id"],
                    },
                )
                deleted.raise_for_status()
                assert deleted.json()["deletion"]["backup_purge"] == "UNVERIFIED"
                clear = await client.post(
                    "/api/v1/knowledge/clear",
                    headers=headers,
                    json={
                        "expected_generation": (await getview())["generation"],
                        "idempotency_key": "clear",
                    },
                )
                clear.raise_for_status()
                assert not (await getview())["narratives"]
                evidence["checks"]["independent_opt_out_delete_clear"] = True
            else:
                for name, excerpt in (
                    ("personal-context", VALIDATION_EXCERPT),
                    ("task-only", TASK_EXCERPT),
                ):
                    gen = await repo.generation(p)
                    ref = "synthetic:" + name
                    await PostgresLearningEvidence(db).append(
                        p,
                        ref=ref,
                        sanitized_excerpt=excerpt,
                        source_ref=ref,
                        expected_generation=gen,
                        source_occurred_at=datetime.now(UTC),
                    )
                    event = "validation:" + name + ":" + uuid4().hex
                    request = StartRequest(
                        agent_run_id=event,
                        principal=p,
                        agent_definition="knowledge-learning-v0.1",
                        idempotency_key="validation",
                        versions=semantic_learning_versions("openai", MODEL),
                        limits=limits,
                        input={
                            "mode": "IMMEDIATE",
                            "event_ref": event,
                            "expected_generation": gen,
                            "evidence_refs": [ref],
                        },
                    )
                    await api.learning.runtime.start(request)
                    await wait(event, api.learning.runtime)
                    record = await api.learning.runtime.repository.get(p, event)
                    evidence[name] = record.working_state
                    if name == "task-only":
                        assert record.working_state["outcome"] == "NO_CHANGE"
                    else:
                        assert record.working_state["outcome"] == "COMMITTED"
                        evidence["learned"] = await getview()
                        evidence["corrected"] = await correction(
                            "I have decided not to take the class. "
                            "Keep my interest in watercolour painting."
                        )
                evidence["checks"]["task_only_not_durable_interest"] = True
            outsider = await client.get(
                "/api/v1/knowledge", headers={"Authorization": "Bearer synthetic-phase7:outsider"}
            )
            assert outsider.status_code == 200 and not outsider.json()["narratives"]
            evidence["checks"]["owner_isolation"] = True
            ledger["stages"][args.stage]["status"] = "COMPLETED"
        except Exception as error:
            ledger["stages"][args.stage]["status"] = "FAILED"
            evidence["error"] = {"type": type(error).__name__, "detail": str(error)}
            raise
        finally:
            save(evidence_path, evidence)
            save(path, ledger)
            api.application.runtime.stop_worker()
            calls = ledger["calls"]
            print(
                json.dumps(
                    {
                        "stage": args.stage,
                        "status": ledger["stages"][args.stage]["status"],
                        "calls": len(calls),
                        "accounted_usd": str(
                            sum((Decimal(c["accounted_usd"]) for c in calls), Decimal(0))
                        ),
                        "checks": evidence["checks"],
                    }
                )
            )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--approved-usd", type=Decimal, required=True)
    parser.add_argument("--approved-calls", type=int, required=True)
    parser.add_argument("--approval-ref", required=True)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--stage", choices=("development", "validation"), required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:
        runner.run(execute(args))


if __name__ == "__main__":
    main()
