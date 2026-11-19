"""Deterministic runtime plumbing provider, never semantic-quality evidence."""

import asyncio
import json
import os
from pathlib import Path
from typing import Any

from pydantic import BaseModel

from pib.adapters.postgres.database import Database
from pib.adapters.postgres.telemetry import PostgresTelemetry
from pib.application.presentation.models import (
    PresentationCandidate,
    PresentationFidelityReview,
    PresentationKey,
)
from pib.application.presentation.service import fallback
from pib.bootstrap.durable_runtime import compose_durable, deployed_versions
from pib.core.canonicalization import CanonicalIntent
from pib.core.errors import ErrorCategory
from pib.identity.models import AuthorizationDecision
from pib.model.models import ModelResponse, ModelUsage
from pib.runtime.policy import fail


class TestAuthorization:
    async def authorize(self, request):
        return AuthorizationDecision(
            allowed=request.principal.user_id.startswith("runtime-test:")
            and request.principal.tenant_id is None
            and not (
                os.environ.get("PIB_TEST_DENY_CONTEXT") == "1"
                and request.action == "pii.context.read"
            )
            and request.action
            in {
                "pii.runtime.start",
                "pii.runtime.status",
                "pii.runtime.resume",
                "pii.runtime.cancel",
                "pii.runtime.recover",
                "pii.context.read",
                "intent.canonicalize",
                "pii.knowledge.learn",
            },
            policy_version="test-only-v0.1",
            reason_code="TEST_PRINCIPAL_POLICY",
        )


class TestModel:
    def __init__(self, database):
        self.database = database

    async def generate(self, request, output_type: type[BaseModel]):
        value = json.loads(request.input_json)
        run_id = request.operation_ref.split(":turn:")[0]
        async with self.database.transaction() as connection:
            if not getattr(self.database, "test_tables_precreated", False):
                await connection.execute(
                    "CREATE TABLE IF NOT EXISTS pii.test_provider_calls "
                    "(id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, "
                    "operation_ref text NOT NULL)"
                )
            await connection.execute(
                "INSERT INTO pii.test_provider_calls(operation_ref) VALUES (%s)",
                (request.operation_ref,),
            )
            cursor = await connection.execute(
                "SELECT count(*) AS attempts FROM pii.test_provider_calls WHERE operation_ref=%s",
                (request.operation_ref,),
            )
            attempt = (await cursor.fetchone())["attempts"]
        if output_type in (PresentationCandidate, PresentationFidelityReview):
            if output_type is PresentationCandidate:
                artifact = CanonicalIntent.model_validate(value["canonical_intent"])
                key = PresentationKey.model_validate(value["version_attribution"])
                output = fallback(artifact, key).model_dump(
                    mode="json",
                    include={"title", "summary", "details", "unresolved_information"},
                )
            else:
                output = {"status": "PASS", "findings": []}
            return ModelResponse(
                output=output,
                provider="test",
                model="test",
                usage=ModelUsage(input_tokens=10, output_tokens=10, cost_usd=0.0001),
            )
        latest = value["latest_user_input"]
        expression = latest["original_expression"]
        if expression == "running-removal":
            # Give the product cancellation test an observable active model call.
            await asyncio.sleep(5)
        if (
            "temporary-failure" in expression
            and attempt <= 2
            and request.prompt_version.startswith("formation-")
        ):
            raise fail(ErrorCategory.MODEL_UNAVAILABLE, "provider_http_503")
        if "permanent-failure" in expression:
            raise fail(ErrorCategory.MODEL_UNAVAILABLE, "provider_http_503")
        if request.prompt_version.startswith("fidelity-"):
            output = {"status": "PASS", "reviewed_revision": value["working_intent"]["revision"]}
        else:
            revision = value["next_revision"]
            ref = latest["evidence_ref"]
            authority = (
                "CURRENT_STRUCTURED_RESPONSE"
                if latest["kind"] == "STRUCTURED_RESPONSE"
                else "CURRENT_USER"
            )
            working = {
                "revision": revision,
                "goal": {
                    "text": "Understand the supplied subject",
                    "authority": authority,
                    "evidence_refs": [ref],
                },
                "lifecycle": "ONE_SHOT",
                "lifecycle_basis": {
                    "text": "One information task",
                    "authority": authority,
                    "evidence_refs": [ref],
                },
            }
            decision = {"action": "REVIEW_FIDELITY"}
            if (
                os.environ.get("PIB_TEST_INTENT_ATTRIBUTION_DEFECT") == "1"
                and latest["kind"] == "STRUCTURED_RESPONSE"
            ):
                # Synthetic Development defect: unaffected goal still cites the old turn.
                # The model fixture performs reassessment only after application feedback.
                original_ref = value["evidence"][0]["evidence_ref"]
                working["goal"]["evidence_refs"] = [original_ref]
                working["goal"]["authority"] = (
                    "EARLIER_USER" if value.get("validation_feedback") else "CURRENT_USER"
                )
            if "semantic-stop" in expression:
                decision = {
                    "action": "COMPLETE",
                    "outcome": {
                        "reason_code": "insufficient_authority",
                        "unresolved_items": [
                            {
                                "item_ref": "gap:1",
                                "target": "subject",
                                "classification": "BLOCKING",
                                "reason": "no evidence",
                            }
                        ],
                    },
                }
            if "clarify" in expression and latest["kind"] == "NATURAL_LANGUAGE":
                decision = {
                    "action": "REQUEST_USER_INPUT",
                    "request": {
                        "target": "subject",
                        "reason": "Test plumbing needs a response",
                        "question": "Which subject?",
                        "allow_skip": "optional" in expression,
                    },
                }
            output = {"working_intent": working, "decision": decision}
        validated = output_type.model_validate(output)
        return ModelResponse(
            output=validated.model_dump(mode="json"),
            provider="test",
            model="test",
            provider_response_ref="test:" + run_id,
            usage=ModelUsage(input_tokens=10, output_tokens=10, cost_usd=0.0001),
        )


class CrashTelemetry:
    def __init__(self, database: Database):
        self.target = PostgresTelemetry(database.dsn)
        self.event = os.environ.get("PIB_TEST_CRASH_EVENT")
        self.run_id = os.environ.get("PIB_TEST_CRASH_RUN_ID")
        self.marker = os.environ.get("PIB_TEST_CRASH_MARKER")
        if self.event and not self.run_id:
            raise ValueError("Crash injection requires an explicit target run ID")

    def emit(self, event):
        self.target.emit(event)
        from pib.model.execution_trace import current_invocation

        invocation = current_invocation()
        target_run = invocation.run_id if invocation is not None else event.agent_run_id
        if (
            event.name == self.event
            and self.run_id in {target_run, event.agent_run_id}
            and self.marker
        ):
            try:
                with Path(self.marker).open("x", encoding="utf-8") as marker:
                    json.dump(
                        {
                            "agent_run_id": event.agent_run_id,
                            "event": event.name,
                            "operation_ref": event.attributes.get("operation_ref"),
                            "event_ref": event.attributes.get("event_ref"),
                        },
                        marker,
                    )
            except FileExistsError:
                return
            os._exit(89)


def application(
    dsn: str, *, authorization: Any = None, telemetry: Any = None, versions: Any = None
):
    if os.environ.get("PIB_TEST_USE_TOOL_RUNTIME") == "1":
        from tool_support import application as tool_application

        return tool_application(dsn, telemetry=telemetry)
    database = Database(dsn)
    if os.environ.get("PIB_TEST_PRODUCT_PILOT") == "1":
        from tests.phase7_support import pilot

        return pilot(database, telemetry or PostgresTelemetry(dsn)).application
    if os.environ.get("PIB_TEST_USE_LEARNING") == "1":
        from types import SimpleNamespace

        from pib.bootstrap.user_understanding import compose_learning_runtime, learning_versions

        if os.environ.get("PIB_TEST_MODEL_LEARNING") == "1":
            from pib.bootstrap.user_understanding import compose_model_learning_runtime

            runtime = compose_model_learning_runtime(
                database=database,
                model=TestLearningModel(database),
                provider_name="test",
                model_name="test",
                privacy=TestLearningPrivacy(),
                authorization=authorization or TestAuthorization(),
                telemetry=telemetry or PostgresTelemetry(dsn),
                restore_fence=TestRestoreFence(),
                input_token_price_usd=0.0000004,
                output_token_price_usd=0.0000016,
            )
            return SimpleNamespace(
                runtime=runtime,
                service=runtime.service,
                repository=runtime.service.repository,
                database=database,
            )

        runtime = compose_learning_runtime(
            database=database,
            semantics=TestLearning(database),
            privacy=TestLearningPrivacy(),
            authorization=authorization or TestAuthorization(),
            telemetry=telemetry or PostgresTelemetry(dsn),
            versions=versions or learning_versions(),
            restore_fence=TestRestoreFence(),
        )
        return SimpleNamespace(
            runtime=runtime,
            service=runtime.service,
            repository=runtime.service.repository,
            database=database,
        )
    return compose_durable(
        database=database,
        model=TestModel(database),
        authorization=authorization or TestAuthorization(),
        versions=versions or deployed_versions("test", "test"),
        telemetry=telemetry or PostgresTelemetry(dsn),
    )


class TestRestoreFence:
    async def verify(self):
        return True


class TestLearningPrivacy:
    async def permit_narrative(self, principal, prose):
        return True


class TestLearning:
    def __init__(self, database):
        self.database = database

    async def evaluate(self, principal, signal):
        from pib.application.user_knowledge_learning import NarrativeProposal

        async with self.database.transaction() as cx:
            await cx.execute(
                "CREATE TABLE IF NOT EXISTS "
                "pii.test_learning_calls(owner_scope text, event_ref text)"
            )
            from pib.adapters.postgres.database import owner_scope

            await cx.execute(
                "INSERT INTO pii.test_learning_calls VALUES (%s,%s)",
                (owner_scope(principal), signal.event_ref),
            )
            row = await (
                await cx.execute(
                    "SELECT count(*) AS total FROM pii.test_learning_calls WHERE "
                    "owner_scope=%s AND event_ref=%s",
                    (owner_scope(principal), signal.event_ref),
                )
            ).fetchone()
        if os.environ.get("PIB_TEST_LEARNING_FAIL_ONCE") == "1" and row["total"] == 1:
            raise fail(ErrorCategory.MODEL_UNAVAILABLE, "provider_http_503")
        if os.environ.get("PIB_TEST_LEARNING_NO_CHANGE") == "1":
            return ()
        return (
            NarrativeProposal(
                "synthetic-narrative", "Likes astronomy", None, fidelity_accepted=True
            ),
        )


class TestLearningModel:
    """Fixed wire output, through real ModelPort/ledger; never a semantic evaluator."""

    def __init__(self, database):
        self.database = database

    async def generate(self, request, output_type):
        async with self.database.transaction() as cx:
            await cx.execute(
                "CREATE TABLE IF NOT EXISTS pii.test_learning_model_calls (operation_ref text)"
            )
            await cx.execute(
                "INSERT INTO pii.test_learning_model_calls VALUES (%s)", (request.operation_ref,)
            )
        evidence_ref = json.loads(request.input_json)["evidence"][0]["ref"]
        value = {
            "assessment": "USEFUL_CHANGE",
            "changes": [
                {
                    "operation": "CREATE",
                    "affected_refs": [],
                    "proposed_narratives": [
                        {
                            "prose": "Likes astronomy",
                            "basis": "EXPLICIT",
                            "applicability": "",
                            "evidence_refs": [evidence_ref],
                        }
                    ],
                    "supporting_evidence_refs": [evidence_ref],
                    "rationale": "EXPLICIT_CONTEXT",
                }
            ],
            "semantic_review": {
                "outcome": "PASS",
                "evidence_grounded": True,
                "meaning_preserved": True,
                "scope_preserved": True,
                "uncertainty_preserved": True,
                "privacy_permitted": True,
                "findings": ["NO_DEFECT"],
            },
        }
        return ModelResponse(
            output=output_type.model_validate(value).model_dump(mode="json"),
            provider="test",
            model="test",
            usage=ModelUsage(input_tokens=100, output_tokens=50),
        )
