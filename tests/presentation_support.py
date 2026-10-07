"""Deterministic presentation boundary evidence, not semantic quality claims."""

import asyncio
import json

from pib.adapters.in_memory.presentations import InMemoryIntentPresentationRepository
from pib.adapters.model.presentation import (
    ModelIntentPresentationFidelity,
    ModelIntentPresentationRenderer,
)
from pib.application.presentation.models import (
    PresentationCandidate,
    PresentationKey,
)
from pib.application.presentation.service import IntentPresentationService, fallback
from pib.core.canonicalization import CanonicalIntent
from pib.core.errors import ErrorCategory
from pib.identity.models import Principal
from pib.model.models import ModelResponse, ModelUsage
from pib.runtime.policy import fail

OWNER = Principal(user_id="presentation:owner")


def run(coroutine):
    with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:
        return runner.run(coroutine)


def meaning(text):
    return {"text": text, "authority": "CURRENT_USER", "evidence_refs": ["evidence:private"]}


def canonical(version=1, **payload):
    return CanonicalIntent.model_validate(
        {
            "conversation_id": "conversation:one",
            "canonical_ref": "canonical:one",
            "version": version,
            "intent_semantics_version": "v0.1",
            "semantic_payload": {
                "goal": meaning("Follow astronomy"),
                "subjects": [meaning("Astronomy")],
                **payload,
            },
            "provenance_refs": ["transcript:NEVER_DISPLAY_THIS"],
            "formation_attribution": {
                "agent_definition_version": "v0.1",
                "agent_contract_version": "v0.1",
                "prompt_version": "v0.1",
                "schema_version": "v0.1",
                "semantic_policy_version": "v0.1",
                "proposal_revision": 1,
                "fidelity_reviewed_revision": 1,
            },
            "committed_by": OWNER.model_dump(),
            "operation_ref": "accepted:one",
            "authorization_policy_version": "test",
        }
    )


class CanonicalReader:
    def __init__(self, *values):
        self.values = {value.version: value for value in values}
        self.lookups = []

    async def get_version(self, principal, conversation, version):
        self.lookups.append((principal, conversation, version))
        value = self.values.get(version)
        if principal != OWNER or value is None or value.conversation_id != conversation:
            return None
        return value


class Telemetry:
    def __init__(self):
        self.events = []

    def emit(self, event):
        self.events.append(event)


class ScriptedModel:
    def __init__(self, statuses=("PASS",), *, failure=False):
        self.statuses = list(statuses)
        self.failure = failure
        self.calls = []

    async def generate(self, request, output_type):
        self.calls.append((request, output_type))
        value = json.loads(request.input_json)
        if self.failure:
            raise fail(ErrorCategory.MODEL_UNAVAILABLE, "provider_http_503")
        if output_type is PresentationCandidate:
            artifact = CanonicalIntent.model_validate(value["canonical_intent"])
            key = PresentationKey.model_validate(value["version_attribution"])
            output = fallback(artifact, key).model_dump(
                include={
                    "title",
                    "summary",
                    "details",
                    "unresolved_information",
                },
                mode="json",
            )
        else:
            status = self.statuses.pop(0) if self.statuses else "PASS"
            output = {
                "status": status,
                "findings": []
                if status == "PASS"
                else [
                    {"code": "MATERIAL_OMISSION", "target": "details"},
                ],
            }
        output = output_type.model_validate(output).model_dump(mode="json")
        return ModelResponse(
            output=output,
            provider="test",
            model="test",
            usage=ModelUsage(input_tokens=10, output_tokens=20, cost_usd=0.001),
        )


def service(reader=None, model=None, repository=None):
    reader = reader or CanonicalReader(canonical())
    model = model or ScriptedModel()
    repository = repository or InMemoryIntentPresentationRepository()
    telemetry = Telemetry()
    return (
        IntentPresentationService(
            reader,
            repository,
            ModelIntentPresentationRenderer(model, configuration_version="test"),
            ModelIntentPresentationFidelity(model, configuration_version="test"),
            telemetry,
        ),
        model,
        repository,
        telemetry,
    )
