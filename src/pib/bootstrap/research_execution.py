"""Bind adaptive research to the existing Runtime and owner-scoped storage ports."""

from collections.abc import Callable
from typing import Any

from pydantic import BaseModel

from pib.agents.research.agent import ResearchAgent, research_revision
from pib.agents.research.models import (
    AGENT_VERSION,
    PROMPT_VERSION,
    SCHEMA_VERSION,
    FinishAction,
    InspectAction,
    RecallAction,
    RecordAction,
    ResearchDecision,
    SearchAction,
)
from pib.agents.research.passages import source_passage
from pib.application.research import ResearchOperationGate
from pib.core.canonicalization import CanonicalIntent
from pib.core.errors import ErrorCategory
from pib.core.prompt_assets import load_instructions
from pib.core.research import (
    Briefing,
    BriefingFinding,
    CanonicalIntentLink,
    EvidenceAssessment,
    Finding,
    ResearchAssessment,
    ResearchOutcome,
    RetrievalStatus,
    SourceObservation,
    SupportStatus,
    validate_briefing_references,
)
from pib.core.types import Contract
from pib.identity.ports import AuthorizationPort
from pib.model.models import ModelRequest, ModelResponse
from pib.model.ports import ModelPort
from pib.observability.ports import TelemetryPort
from pib.persistence.models import ConversationEvidence
from pib.persistence.research import ResearchPublication, ResearchRepository
from pib.runtime.execution import Intake, StepResult
from pib.runtime.model import DurableModelGateway
from pib.runtime.models import ResumeRequest, StartRequest
from pib.runtime.persistence import RuntimeOperationRepository
from pib.runtime.policy import fail, fingerprint
from pib.runtime.records import AgentRunRecord
from pib.runtime.tool import tool_operation_ref
from pib.tools.models import ToolRequest
from pib.tools.ports import ToolProvider
from pib.tools.public_research import TOOL_VERSION, PublicResearchTools


class ResearchStart(Contract):
    research_run_ref: str
    conversation_id: str
    intent: CanonicalIntentLink
    canonical_intent: CanonicalIntent


class GatedResearchModel:
    """Recheck IAM and lifecycle at every provider dispatch, including Runtime retries."""

    def __init__(self, model: ModelPort, gate: ResearchOperationGate) -> None:
        self.model, self.gate = model, gate

    async def generate(self, request: ModelRequest, output_type: type[BaseModel]) -> ModelResponse:
        await self.gate.check()
        return await self.model.generate(request, output_type)


class ResearchExecution:
    def __init__(
        self,
        *,
        model: ModelPort,
        tools: Callable[[AgentRunRecord], ToolProvider],
        repository: ResearchRepository,
        operations: RuntimeOperationRepository,
        authorization: AuthorizationPort,
        telemetry: TelemetryPort,
        input_token_price_usd: float,
        output_token_price_usd: float,
        review_model: ModelPort | None = None,
        review_input_price: float | None = None,
        review_output_price: float | None = None,
        prompt_version: str = PROMPT_VERSION,
    ) -> None:
        self.revision = research_revision(prompt_version)
        self.prompt_version = prompt_version
        self.model, self.tools, self.repository, self.operations = (
            model,
            tools,
            repository,
            operations,
        )
        self.authorization, self.telemetry = authorization, telemetry
        self.input_price, self.output_price = input_token_price_usd, output_token_price_usd
        self.review_model = review_model or model
        self.review_input_price = (
            review_input_price if review_input_price is not None else self.input_price
        )
        self.review_output_price = (
            review_output_price if review_output_price is not None else self.output_price
        )

    async def prepare_start(self, request: StartRequest) -> Intake:
        value = ResearchStart.model_validate(request.input)
        if (
            request.agent_definition != AGENT_VERSION
            or request.versions.agent_definition != AGENT_VERSION
            or request.versions.prompt != self.prompt_version
            or request.versions.schema_version != SCHEMA_VERSION
        ):
            raise fail(ErrorCategory.VERSION_INCOMPATIBLE, "RESEARCH_VERSION_MISMATCH")
        if (
            value.intent.canonical_ref != value.canonical_intent.canonical_ref
            or value.intent.canonical_version != value.canonical_intent.version
            or value.conversation_id != value.canonical_intent.conversation_id
        ):
            raise fail(ErrorCategory.INVALID_OPERATION, "RESEARCH_LINEAGE_MISMATCH")
        return Intake(
            conversation_id=value.conversation_id,
            evidence=ConversationEvidence(
                evidence_ref=request.agent_run_id + ":command",
                conversation_id=value.conversation_id,
                original_expression="Explicit on-demand investigation of accepted Intent",
                role="user",
                derived_from_refs=(value.intent.canonical_ref,),
            ),
            working_state={
                **value.model_dump(mode="json"),
                "turn": 0,
                "pending_action": None,
                "decision_payload": None,
                "review_payload": None,
                "review_attempts": 0,
                "findings": [],
                "assessments": [],
                "history": [],
            },
        )

    async def prepare_resume(self, record: AgentRunRecord, request: ResumeRequest) -> Intake:
        raise fail(ErrorCategory.INVALID_OPERATION, "RESEARCH_RESUME_UNSUPPORTED")

    def step_identity(self, record: AgentRunRecord) -> str:
        state = record.working_state
        phase = (
            "review"
            if state.get("review_payload") is not None
            else "act"
            if state["pending_action"] is not None
            else "reason"
            if state.get("decision_payload") is not None
            else "choose"
        )
        return f"{record.snapshot.agent_run_id}:research:{state['turn']}:{phase}"

    def agent(self, record: AgentRunRecord, *, review: bool = False) -> ResearchAgent:
        ref = record.working_state["research_run_ref"]
        if not isinstance(ref, str):
            raise fail(ErrorCategory.INVALID_OPERATION, "RESEARCH_COMMAND_REQUIRED")
        gate = ResearchOperationGate(
            self.repository,
            self.authorization,
            record.principal,
            ref,
            record.snapshot.agent_run_id,
        )
        return ResearchAgent(
            DurableModelGateway(
                provider=GatedResearchModel(self.review_model if review else self.model, gate),
                repository=self.operations,
                principal=record.principal,
                agent_run_id=record.snapshot.agent_run_id,
                conversation_id=record.conversation_id,
                versions=record.snapshot.versions,
                telemetry=self.telemetry,
                timeout_seconds=record.limits.operation_timeout_seconds,
                input_token_price_usd=self.review_input_price if review else self.input_price,
                output_token_price_usd=self.review_output_price if review else self.output_price,
            ),
            prompt_version=record.snapshot.versions.prompt,
        )

    async def step(self, record: AgentRunRecord) -> StepResult:
        if record.snapshot.versions.prompt != self.prompt_version:
            raise fail(ErrorCategory.VERSION_INCOMPATIBLE, "RESEARCH_VERSION_MISMATCH")
        state: dict[str, Any] = dict(record.working_state)
        ref = state["research_run_ref"]
        # Publication-before-checkpoint recovery never repeats review/provider calls.
        prior = await self.repository.get(record.principal, ref)
        if prior is not None:
            return StepResult(working_state=state, result_ref=prior.briefing.briefing_ref)
        observations = await self.repository.observations(record.principal, ref)
        observations = tuple(sorted(observations, key=lambda item: item.observation_ref))
        step = self.step_identity(record)
        if state.get("review_payload") is not None:
            payload = state["review_payload"]
            publication = ResearchPublication.model_validate(payload["untrusted_publication"])
            review = await self.agent(record, review=True).review(
                step + ":review", payload, min(2000, record.limits.max_output_tokens)
            )
            if (
                review.approved
                and not review.critical_violations
                and (review.reviewed_publication_sha256 == payload["publication_sha256"])
            ):
                validate_briefing_references(
                    publication.briefing, publication.outcome, publication.assessments, observations
                )
                await self.repository.publish(record.principal, ref, publication)
                return StepResult(working_state=state, result_ref=publication.briefing.briefing_ref)
            state["history"] = (state["history"] + [{"review": review.model_dump(mode="json")}])[
                -30:
            ]
            state["review_payload"] = None
            state["review_attempts"] = state.get("review_attempts", 0) + 1
            if state["review_attempts"] >= 2:
                raise fail(ErrorCategory.INVALID_STRUCTURED_OUTPUT, "RESEARCH_FIDELITY_REJECTED")
            state["pending_action"] = None
            state["turn"] += 1
            return StepResult(working_state=state)
        if state["pending_action"] is None:
            catalog = list(PublicResearchTools.catalog()) + [
                {
                    "name": "retrieve_evidence",
                    "description": load_instructions(
                        "pib.agents.research.prompts", "retrieve_evidence", self.revision
                    ),
                },
                {
                    "name": "record_finding",
                    "description": load_instructions(
                        "pib.agents.research.prompts", "record_finding", self.revision
                    ),
                },
                {
                    "name": "finish",
                    "description": load_instructions(
                        "pib.agents.research.prompts", "finish", self.revision
                    ),
                },
            ]
            if state.get("decision_payload") is None:
                state["decision_payload"] = {
                    "trusted_canonical_intent": state["canonical_intent"],
                    "trusted_limits": record.limits.model_dump(mode="json"),
                    "usage": record.snapshot.usage.model_dump(mode="json"),
                    "tools": catalog,
                    "untrusted_observations": [
                        item.model_dump(mode="json") for item in observations
                    ],
                    "recorded_findings": state["findings"],
                    "untrusted_history": state["history"],
                    "operating_date": record.updated_at.isoformat(),
                }
                if self.revision != "v0.5":
                    state["decision_payload"]["recorded_assessments"] = state["assessments"]
                return StepResult(working_state=state)
            decision = await self.agent(record).decide(
                step + ":decision",
                state["decision_payload"],
                record.limits.max_output_tokens,
            )
            # Durable action checkpoint precedes tool dispatch. Model replay uses
            # identical payload after a lost step commit; action IDs are never model IDs.
            state["pending_action"] = decision.model_dump(mode="json")
            state["decision_payload"] = None
            return StepResult(working_state=state)
        decision = ResearchDecision.model_validate(state["pending_action"])
        action = decision.action
        feedback: dict[str, Any] = {"status": decision.status, "action": action.kind}
        if isinstance(action, (SearchAction, InspectAction)):
            operation_ref = tool_operation_ref(step, "selected-action")
            response = await self.tools(record).execute(
                ToolRequest(
                    operation_ref=operation_ref,
                    tool_name=action.kind,
                    tool_version=TOOL_VERSION,
                    arguments=action.arguments.model_dump(mode="json"),
                )
            )
            feedback["result"] = response.model_dump(mode="json")
            if isinstance(action, InspectAction) and response.error is None:
                content = response.content
                observation = SourceObservation.model_validate(
                    {
                        "observation_ref": "observation:" + fingerprint(operation_ref),
                        "source_url": content["source_url"],
                        "retrieved_at": content["retrieved_at"],
                        "retrieval_status": RetrievalStatus.PARTIAL
                        if content["truncated"]
                        else RetrievalStatus.RETRIEVED,
                        "tool_operation_ref": operation_ref,
                        "content_sha256": content["content_sha256"],
                        "excerpt": content["text"],
                    }
                )
                await self.repository.store_observation(record.principal, ref, observation)
                # Persist source body once; future steps retrieve it through the port.
                feedback["result"] = {
                    "observation_ref": observation.observation_ref,
                    "retrieval_status": observation.retrieval_status,
                }
        elif isinstance(action, RecallAction):
            feedback["observation_refs"] = [item.observation_ref for item in observations]
        elif isinstance(action, RecordAction):
            source = {item.observation_ref: item for item in observations}.get(
                action.observation_ref
            )
            passage = (
                source_passage(source.excerpt, action.supporting_excerpt)
                if source and source.excerpt
                else None
            )
            if (
                source is None
                or source.excerpt is None
                or passage is None
                or any(
                    competing not in {item.observation_ref for item in observations}
                    or competing == action.observation_ref
                    for competing in action.competing_observation_refs
                )
                or len(state["findings"]) >= 30
                or (
                    action.replaces_finding_ref is not None
                    and action.replaces_finding_ref
                    not in {item["finding_ref"] for item in state["findings"]}
                )
            ):
                feedback["error"] = "FINDING_REFERENCE_OR_PASSAGE_INVALID"
                feedback["rejected_observation_ref"] = action.observation_ref
                feedback["rejected_passage"] = action.supporting_excerpt
                feedback["hint"] = (
                    "Use a contiguous passage with exact words and punctuation "
                    "from this persisted observation; only whitespace may differ. "
                    "Verify competing and replacement references."
                )
            else:
                assessment = EvidenceAssessment(
                    assessment_ref="assessment:" + fingerprint(step),
                    observation_ref=action.observation_ref,
                    claim=action.claim,
                    supporting_excerpt=passage,
                    support=SupportStatus.SUPPORTED,
                    limitations=action.limitations,
                    competing_observation_refs=action.competing_observation_refs,
                )
                finding = Finding(
                    finding_ref="finding:" + fingerprint(step),
                    claim=action.claim,
                    assessment_refs=(assessment.assessment_ref,),
                    uncertainty=action.uncertainty,
                )
                superseded = [
                    item
                    for item in state["findings"]
                    if item["finding_ref"] == action.replaces_finding_ref
                ]
                if superseded:
                    feedback["superseded_scratch_finding"] = superseded[0]
                removed_assessments = {a for item in superseded for a in item["assessment_refs"]}
                state["assessments"] = [
                    item
                    for item in state["assessments"]
                    if item["assessment_ref"] not in removed_assessments
                ] + [assessment.model_dump(mode="json")]
                state["findings"] = [
                    item
                    for item in state["findings"]
                    if item["finding_ref"] != action.replaces_finding_ref
                ] + [finding.model_dump(mode="json")]
                feedback["finding_ref"] = finding.finding_ref
        elif isinstance(action, FinishAction):
            try:
                publication = self.publication(record, action)
                validate_briefing_references(
                    publication.briefing, publication.outcome, publication.assessments, observations
                )
            except ValueError:
                feedback["error"] = "PUBLICATION_INTEGRITY_INVALID"
            else:
                digest = fingerprint(publication.model_dump(mode="json"))
                state["review_payload"] = {
                    "trusted_canonical_intent": state["canonical_intent"],
                    "publication_sha256": digest,
                    "untrusted_publication": publication.model_dump(mode="json"),
                    "untrusted_observations": [
                        item.model_dump(mode="json") for item in observations
                    ],
                    "untrusted_history": [
                        item for item in state["history"] if "review" not in item
                    ],
                }
                return StepResult(working_state=state)
        state["history"] = (state["history"] + [feedback])[-30:]
        state["turn"] += 1
        state["pending_action"] = None
        return StepResult(working_state=state)

    @staticmethod
    def publication(record: AgentRunRecord, action: FinishAction) -> ResearchPublication:
        state: dict[str, Any] = dict(record.working_state)
        ref = state["research_run_ref"]
        findings = tuple(Finding.model_validate(item) for item in state["findings"])
        assessments = tuple(
            EvidenceAssessment.model_validate(item) for item in state["assessments"]
        )
        if action.assessment == ResearchAssessment.INCONCLUSIVE and findings:
            raise ValueError("Cannot silently omit recorded findings")
        if action.assessment == ResearchAssessment.PARTIAL and not findings:
            raise ValueError("Partial requires supported findings; otherwise use inconclusive")
        # Exact recorded prose prevents a second synthesis from strengthening claims.
        limitations = tuple(
            dict.fromkeys(
                [
                    *action.limitations,
                    *action.unmet_requirements,
                    *(item for assessment in assessments for item in assessment.limitations),
                ]
            )
        )
        outcome = ResearchOutcome.model_validate(
            {
                "outcome_ref": "outcome:" + fingerprint(ref),
                "run_ref": ref,
                "intent": state["intent"],
                "assessment": action.assessment,
                "stop_reason": action.stop_reason,
                "findings": findings,
                "unmet_requirements": action.unmet_requirements,
                "limitations": limitations,
                "evaluated_at": record.updated_at,
            }
        )
        by_ref = {item.assessment_ref: item for item in assessments}
        briefing = Briefing(
            briefing_ref="briefing:" + fingerprint(ref),
            outcome_ref=outcome.outcome_ref,
            run_ref=ref,
            intent=outcome.intent,
            title=action.title,
            summary=action.summary,
            findings=tuple(
                BriefingFinding(
                    finding_ref=item.finding_ref,
                    text=item.claim
                    + ("\nUncertainty: " + item.uncertainty if item.uncertainty else ""),
                    citation_observation_refs=tuple(
                        by_ref[a].observation_ref for a in item.assessment_refs
                    ),
                )
                for item in findings
            ),
            limitations=limitations,
            observed_through=record.updated_at,
        )
        return ResearchPublication(outcome=outcome, briefing=briefing, assessments=assessments)
