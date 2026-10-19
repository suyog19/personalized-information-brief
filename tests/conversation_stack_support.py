"""Unpaid integrated C6 browser fixture on the existing isolated TEST stack.

No production composition can select these semantics or synthetic principals.
"""

import json

from pib.adapters.postgres.conversations import PostgresConversations
from pib.adapters.postgres.runtime import PostgresRuntimeRepository
from pib.application.services.conversations import ConversationApplicationService
from pib.bootstrap.conversation_execution import (
    ConversationExecution,
    ConversationRuntimeDispatcher,
    conversation_versions,
)
from pib.bootstrap.conversation_feedback import ConversationFeedback
from pib.bootstrap.focused_investigations import FocusedInvestigations, focused_versions
from pib.bootstrap.research_execution import ResearchExecution, research_versions
from pib.bootstrap.runtime_server import RuntimeAPI, product_api
from pib.core.conversation import AnswerReview, ConversationProposal
from pib.model.models import ModelResponse, ModelUsage
from pib.runtime.execution import RuntimeService
from tests.phase7_support import Fence
from tests.runtime.integrated_research_support import (
    ResearchModel,
    RightsTools,
    application,
    install,
)


class Finance:
    def __init__(self):
        self.admitted = set()
        self.completed = set()

    async def admit(self, principal, ref, mode):
        self.admitted.add(ref)

    async def check(self, principal, ref):
        assert ref in self.admitted

    async def complete(self, principal, ref):
        self.completed.add(ref)

    async def settled(self, principal, ref):
        return ref in self.completed


class Privacy:
    async def permit_task_output(self, principal, text):
        return True  # Synthetic fixture only; never a real execution policy.


class Model:
    async def generate(self, request, output_type):
        value = json.loads(request.input_json)
        if output_type is ConversationProposal:
            manifest = value["authorized_context"]["manifest"]
            turn = manifest["turn_ref"]
            mode = next(
                text
                for ref, text in value["authorized_context"]["content"].items()
                if ref == turn + ":authorization"
            )
            evidence = next(
                e["entry_ref"]
                for e in manifest["entries"]
                if e["information_class"] == "RESEARCH_EVIDENCE"
            )
            handoffs = []
            outcomes = []
            if mode in {"INVESTIGATE", "FEEDBACK"}:
                handoffs = [
                    {
                        "proposal_ref": turn + ":effect",
                        "capability": "FOCUSED_INVESTIGATION"
                        if mode == "INVESTIGATE"
                        else "FEEDBACK",
                        "original_turn_ref": turn,
                        "objective": "What is the measured result?",
                        "uncertainty": None,
                        "depends_on": [],
                        "question_time_scope": "CURRENT",
                    }
                ]
            else:
                outcomes = [
                    {
                        "outcome_ref": turn + ":answer",
                        "kind": "ANSWER",
                        "origin_refs": [turn],
                        "text": "The inspected source reports a measured result of 42. This "
                        "is synthetic test evidence.",
                        "claims": [
                            {
                                "claim": "Measured result 42.",
                                "evidence_refs": [evidence],
                                "counterevidence_refs": [],
                                "qualifications": [],
                            }
                        ],
                        "handoff_refs": [],
                        "depends_on": [],
                        "limitations": ["Synthetic control-path verification only."],
                        "unresolved": [],
                    }
                ]
            output = {
                "context_fingerprint": value["context_fingerprint"],
                "outcomes": outcomes,
                "handoffs": handoffs,
            }
        elif output_type is AnswerReview:
            output = {
                "input_fingerprint": value["input_fingerprint"],
                "verdict": "ACCEPT",
                "objections": [],
                "required_qualifications": [],
            }
        else:
            raise AssertionError("Unknown C6 fixture schema")
        return ModelResponse(
            output=output,
            provider="test",
            model="test",
            usage=ModelUsage(input_tokens=10, output_tokens=10, cost_usd=0),
        )


async def compose(database, telemetry, authentication):
    app, research, program = application(database.dsn, "brief-supported", dapr_host="sidecar")
    await install(app, program)
    product = product_api(app, authentication)
    product.research = research
    product.workbench.research = research
    service = ConversationApplicationService(
        PostgresConversations(database), research.briefs, Fence()
    )
    product.conversations = service
    finance, privacy = Finance(), Privacy()
    versions = conversation_versions(app.repository.deployed_versions)
    child_versions = focused_versions(research_versions(program))
    children = FocusedInvestigations(
        database, service, research, app.runtime, child_versions, finance
    )
    service.investigations = children
    service.feedback = children.feedback = ConversationFeedback(service, None, finance)
    operations = PostgresRuntimeRepository(database, versions)
    runtime = RuntimeService(
        repository=operations,
        execution=ConversationExecution(
            service,
            Model(),
            telemetry,
            operations,
            privacy,
            finance,
            input_price=0,
            output_price=0,
            handoffs=children,
        ),
        authorization=app.service.authorization,
        telemetry=telemetry,
    )
    app.runtime.register_execution_service(versions.agent_definition, runtime)
    service.dispatcher = ConversationRuntimeDispatcher(
        service, app.runtime, versions, program.limits, finance
    )
    child_operations = PostgresRuntimeRepository(database, child_versions)
    app.runtime.register_execution_service(
        child_versions.agent_definition,
        RuntimeService(
            repository=child_operations,
            execution=ResearchExecution(
                model=ResearchModel(database, "source-only"),
                operations=child_operations,
                sessions=children.sessions,
                artifacts=children.sessions.artifacts,
                canonical=children.canonical,
                authorization=app.service.authorization,
                tools=RightsTools(database, children.sessions, "source-only"),
                telemetry=telemetry,
                privacy=privacy,
                focused_check=children.check,
            ),
            authorization=app.service.authorization,
            telemetry=telemetry,
        ),
    )
    return RuntimeAPI(app, authentication, product=product)
