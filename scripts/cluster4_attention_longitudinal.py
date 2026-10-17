"""Funded synthetic Development study through existing application/Runtime services.

The trusted operator drives the same durable Runtime activity entry as Dapr. This
does not deploy a worker, replace IAM, dispatch scheduled work or acquire live sources.
"""

import argparse
import asyncio
import hashlib
import json
import os
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any, Literal
from uuid import uuid4

from pydantic import BaseModel

from pib.adapters.openai.model import OpenAIModelAdapter
from pib.adapters.platform_iam.authorization import PlatformIAM
from pib.adapters.postgres.attention import PostgresAttentionRepository
from pib.adapters.postgres.canonical_intents import PostgresCanonicalIntentRepository
from pib.adapters.postgres.database import Database
from pib.adapters.postgres.evidence import PostgresConversationRepository, PostgresEvidenceMetadata
from pib.adapters.postgres.final_briefs import PostgresFinalBriefs
from pib.adapters.postgres.local_restore_authority import LocalRestoreAuthority
from pib.adapters.postgres.research_execution import PostgresResearchSessions
from pib.adapters.postgres.runtime import PostgresRuntimeRepository
from pib.adapters.postgres.telemetry import PostgresTelemetry
from pib.adapters.postgres.tracking import PostgresTrackingRepository
from pib.adapters.postgres.user_knowledge import PostgresUserKnowledgeRepository
from pib.adapters.postgres.workbench import PostgresConversationHistory
from pib.adapters.postgres.world import PostgresWorldRepository
from pib.agents.intent_formation.canonicalization import (
    CanonicalizationRequest,
    CanonicalizationService,
    CanonicalizationValidator,
)
from pib.agents.research.models import ResearchSourceScope
from pib.application.attention import AttentionIntelligence
from pib.application.knowledge_capability import AuthorizedKnowledgeCapability, TrackingTaskScope
from pib.application.orchestration.service import ApplicationOrchestrator
from pib.application.personalization import AuthorizedPersonalization
from pib.application.research_history import ResearchHistory
from pib.application.services.briefs import BriefApplicationService
from pib.application.services.research import ResearchApplicationService
from pib.application.user_understanding import UserUnderstandingService
from pib.application.world import WorldKnowledge
from pib.bootstrap.durable_runtime import deployed_versions
from pib.bootstrap.local_knowledge_setup import initialize
from pib.bootstrap.research import ResearchConfiguration, install_program
from pib.bootstrap.research_execution import ResearchExecution, research_versions
from pib.core.attention import AttentionFeedback
from pib.evaluation.research_live_study import operator_lock
from pib.identity.models import AuthorizationDecision, AuthorizationRequest, Principal
from pib.model.models import ModelRequest, ModelResponse, ModelUsage
from pib.persistence.models import ConversationEvidence
from pib.persistence.research_execution import ResearchProgram, utc_now
from pib.runtime.execution import RuntimeService
from pib.runtime.models import ResourceLimits, RunStatus
from pib.runtime.policy import fingerprint
from pib.tools.models import ToolPolicy, ToolRequest, ToolResponse
from pib.tools.research import InspectionResult, SourceRightsGrant
from scripts.cluster4_attention_study import OUTPUT, ROOT, StudyModel, frozen, save_once


class ControlledStudySource:
    """Owned synthetic source fixture; all intelligence is real-model production code."""

    def __init__(
        self,
        sessions: PostgresResearchSessions,
        principal: Principal,
        admission: dict[str, Any],
        expiry: datetime,
    ) -> None:
        self.sessions, self.principal = sessions, principal
        self.admission, self.expiry = admission, expiry
        self.text = ""

    def ready(self) -> bool:
        return self.expiry > utc_now()

    def policy(self, tool_name: str) -> ToolPolicy:
        return ToolPolicy(max_cost_usd=0, timeout_seconds=20)

    def catalog(self) -> tuple[bool, tuple[ResearchSourceScope, ...]]:
        return False, (
            ResearchSourceScope(
                scope_ref="cluster4-owned-synthetic",
                url_prefix=self.admission["source_url"],
                entrypoints=(self.admission["source_url"],),
                rights_ref="cluster4-owned-synthetic",
                license_ref="owner-cluster4-semantic-20261016-usd10",
                description="Owner-controlled Cedar simulation. No network acquisition or search.",
            ),
        )

    async def revalidate_evidence(self, principal: Principal, run_ref: str) -> None:
        if principal != self.principal or not self.ready():
            raise ValueError("Study source authority unavailable")
        await self.sessions.live_record(principal, run_ref)
        for permit in await self.sessions.permits(principal, run_ref):
            if permit.expires_at <= utc_now() or permit.rights_ref != "cluster4-owned-synthetic":
                raise ValueError("Study source rights expired")

    async def revalidate_brief(self, brief: Any) -> None:
        if brief.expires_at <= utc_now() or any(
            p.expires_at <= utc_now() or p.rights_ref != "cluster4-owned-synthetic"
            for p in brief.permits
        ):
            raise ValueError("Study brief rights unavailable")

    async def revalidate(self, request: ToolRequest, response: ToolResponse) -> None:
        if (
            request.tool_name != "research.inspect"
            or request.arguments.get("url") != self.admission["source_url"]
            or response.cost_usd != 0
            or not self.ready()
        ):
            raise ValueError("External or unapproved study tool operation denied")

    async def execute(self, request: ToolRequest) -> ToolResponse:
        from pib.core.research import SourceObservation

        if (
            request.tool_name != "research.inspect"
            or request.arguments.get("url") != self.admission["source_url"]
        ):
            raise ValueError("Live search/acquisition is not authorized")
        text = self.text
        observation = SourceObservation(
            observation_ref="obs:" + fingerprint(request.operation_ref),
            source_url=self.admission["source_url"],
            retrieved_at=utc_now(),
            retrieval_status="RETRIEVED",
            tool_operation_ref=request.operation_ref,
            content_sha256=hashlib.sha256(text.encode()).hexdigest(),
            excerpt=text,
            source_title="Controlled synthetic Cedar Observatory bulletin",
            source_origin_ref="cluster4-owned-synthetic",
        )
        result = InspectionResult(
            status="OK",
            reason="Owned synthetic fixture, no network request",
            observation=observation,
            original_url=self.admission["source_url"],
            final_url=self.admission["source_url"],
            source_lineage=(self.admission["source_url"],),
            lineage_rights_refs=("cluster4-owned-synthetic",),
            text_offset=0,
            total_characters=len(text),
            source_type="text/plain",
            rights_ref="cluster4-owned-synthetic",
            retention_until=self.expiry,
            acquisition_origin="CONTROLLED_FIXTURE",
            attribution_notice="Owner-approved synthetic Development evaluation, 16 October 2026.",
        )
        return ToolResponse(content=result.model_dump(mode="json"), cost_usd=0)


async def authorize(
    iam: PlatformIAM, principal: Principal, action: str, resource: str
) -> AuthorizationDecision:
    result = await iam.authorize(
        AuthorizationRequest(principal=principal, action=action, resource_ref=resource)
    )
    if not result.allowed or result.policy_version != "pii-authorization-v0.1":
        raise ValueError("Real DEV IAM denied " + action)
    return result


async def prepare(
    condition: str,
    admin: Database,
    app_db: Database,
    principal: Principal,
    iam: PlatformIAM,
    admission: dict[str, Any],
    directory: Path,
) -> None:
    await admin.migrate_all(ROOT / "migrations")
    # Exactly the existing local-dev migration grant recipe, confined to this new database.
    async with admin.transaction() as cx:
        for statement in (
            "GRANT USAGE ON SCHEMA pii TO pii_app",
            "GRANT SELECT,INSERT,UPDATE,DELETE ON ALL TABLES IN SCHEMA pii TO pii_app",
            "REVOKE INSERT,UPDATE,DELETE ON pii.knowledge_restore_gate FROM pii_app",
            "REVOKE INSERT,UPDATE,DELETE ON pii.research_programs FROM pii_app",
            "GRANT UPDATE(lock_revision) ON pii.research_programs TO pii_app",
            "REVOKE INSERT,UPDATE,DELETE ON pii.research_uat_releases FROM pii_app",
            "REVOKE UPDATE,DELETE ON pii.fulfilment_plans FROM pii_app",
            "GRANT USAGE,SELECT ON ALL SEQUENCES IN SCHEMA pii TO pii_app",
        ):
            await cx.execute(statement)
    authority_path = directory / "knowledge-authority.json"
    await initialize(admin, authority_path)
    await authorize(iam, principal, "pii.knowledge.manage", "knowledge:owner")
    repository = PostgresUserKnowledgeRepository(app_db)
    await repository.set_controls(
        principal, learning=True, personalization=condition == "personalized"
    )
    if condition == "personalized":
        await repository.commit(
            principal,
            narrative_id="synthetic-observing-preference",
            prose=admission["advisory"],
            expected_version=None,
            idempotency_key="study-explicit-synthetic-advisory",
        )
    await repository.set_controls(
        principal, learning=False, personalization=condition == "personalized"
    )
    save_once(
        directory / "prepared.json",
        {
            "condition": condition,
            "owner_hash": fingerprint(principal.model_dump(mode="json")),
            "expires_at": (datetime.now(UTC) + timedelta(hours=20)).isoformat(),
            "fixture_provenance": "frozen owner-approved synthetic study preconditions",
            "real_dev_iam": True,
            "paid_calls": 0,
        },
    )


async def compose(
    condition: str,
    app_db: Database,
    principal: Principal,
    iam: PlatformIAM,
    paid: StudyModel,
    admission: dict[str, Any],
    directory: Path,
    *,
    communication_meaning_version: Literal["v0.1"] | None = None,
) -> tuple[
    ResearchApplicationService, RuntimeService, ControlledStudySource, PostgresRuntimeRepository
]:
    prepared = json.loads((directory / "prepared.json").read_text(encoding="utf-8"))
    expiry = datetime.fromisoformat(prepared["expires_at"])
    if expiry <= utc_now() or prepared["owner_hash"] != fingerprint(
        principal.model_dump(mode="json")
    ):
        raise ValueError("Study admission expired or owner differs")
    sessions = PostgresResearchSessions(app_db)
    canonical = PostgresCanonicalIntentRepository(app_db)
    tracking = PostgresTrackingRepository(app_db)
    authority = json.loads((directory / "knowledge-authority.json").read_text(encoding="utf-8"))
    knowledge = AuthorizedKnowledgeCapability(
        UserUnderstandingService(PostgresUserKnowledgeRepository(app_db)),
        iam,
        LocalRestoreAuthority(app_db, authority["epoch"], directory / "knowledge-authority.json"),
        TrackingTaskScope(tracking),
    )
    rights = SourceRightsGrant(
        rights_ref="cluster4-owned-synthetic",
        host="cedar.example",
        path_prefix="/study/c1",
        path_exact=True,
        expires_at=expiry,
        retention_until=expiry,
        allow_fetch=True,
        allow_retain=True,
        allow_display=True,
        acquisition_origin="CONTROLLED_FIXTURE",
        attribution_notice="Owner-approved controlled synthetic Development study.",
    )
    program = ResearchProgram(
        communication_meaning_version=communication_meaning_version,
        program_ref="cluster4-semantic-" + condition,
        approval_ref="owner-cluster4-semantic-20261016-usd10",
        approved_budget_usd=3,
        uat_reserve_usd=0,
        expires_at=expiry,
        model_provider="openai",
        model="gpt-6-sol",
        input_token_price_usd=0.000002,
        output_token_price_usd=0.000010,
        tariff_ref="openai-standard-20261016-gpt6sol-cache-off",
        provider_rights_ref="NO_PAID_SEARCH_AUTHORIZED",
        source_policy_ref=fingerprint([rights.model_dump(mode="json")]),
        limits=ResourceLimits(
            max_steps=16,
            max_model_calls=10,
            max_tool_calls=5,
            max_attempts=1,
            max_output_tokens=5000,
            max_total_tokens=100000,
            max_cost_usd=0.75,
        ),
        brief_composition_approval_ref="owner-cluster4-semantic-20261016-usd10",
        world_knowledge_approval_ref="owner-cluster4-semantic-20261016-usd10",
        attention_approval_ref="owner-cluster4-semantic-20261016-usd10",
        recurring_approval_ref="owner-cluster4-semantic-20261016-usd10",
    )
    configuration = ResearchConfiguration(
        program=program, discovery_mode="DISABLED", source_rights=(rights,)
    )
    config_path = directory / "research-configuration.json"
    if not config_path.exists():
        save_once(config_path, configuration.model_dump(mode="json"))
    elif json.loads(config_path.read_text(encoding="utf-8")) != configuration.model_dump(
        mode="json"
    ):
        raise ValueError("Immutable study programme changed")
    versions = research_versions(program)
    operations = PostgresRuntimeRepository(app_db, versions)
    telemetry = PostgresTelemetry(app_db.dsn)
    tools = ControlledStudySource(sessions, principal, admission, expiry)
    execution = ResearchExecution(
        composition_attempts=1,
        model=paid,
        operations=operations,
        sessions=sessions,
        artifacts=sessions.artifacts,
        canonical=canonical,
        authorization=iam,
        tools=tools,
        telemetry=telemetry,
        tracking=tracking,
        history=PostgresConversationHistory(app_db),
    )
    runtime = RuntimeService(
        repository=operations, execution=execution, authorization=iam, telemetry=telemetry
    )
    briefs = PostgresFinalBriefs(app_db)
    research = ResearchApplicationService(
        tracking=tracking,
        canonical=canonical,
        sessions=sessions,
        orchestrator=ApplicationOrchestrator(runtime, versions),
        authorization=iam,
        rights=tools,
        program=program,
        versions=versions,
        briefs=BriefApplicationService(tracking, briefs, iam, tools),
        final_briefs=briefs,
    )
    execution.research_history = ResearchHistory(research, sessions)
    execution.world_knowledge = research.world_knowledge = WorldKnowledge(
        PostgresWorldRepository(app_db), iam, tools
    )
    execution.attention = research.attention = AttentionIntelligence(
        PostgresAttentionRepository(app_db),
        iam,
        tools,
        personalization=AuthorizedPersonalization(knowledge),
        world=research.world_knowledge,
        history=execution.research_history,
    )
    assert research.briefs is not None
    research.briefs.world_knowledge = research.world_knowledge
    research.briefs.attention = research.attention
    return research, runtime, tools, operations


async def accepted_need(
    research: ResearchApplicationService,
    runtime: RuntimeService,
    db: Database,
    principal: Principal,
    iam: PlatformIAM,
    admission: dict[str, Any],
    directory: Path,
) -> Any:

    orchestrator = ApplicationOrchestrator(runtime, deployed_versions("openai", "gpt-6-sol"))
    record = orchestrator.create_record(principal, admission["goal"])
    conversation = str(record.start.input["conversation_id"])
    evidence_ref = "study-expression:" + uuid4().hex
    conversations = PostgresConversationRepository(db)
    await conversations.append(
        principal,
        ConversationEvidence(
            evidence_ref=evidence_ref,
            conversation_id=conversation,
            role="user",
            original_expression=admission["goal"],
        ),
    )
    data: dict[str, Any] = {
        "intent_semantics_version": "v0.1",
        "expected_current_version": None,
        "version_attribution": {
            "agent_definition_version": "semantic-v0.4",
            "agent_contract_version": "v0.1",
            "schema_version": "semantic-v0.1.2",
            "prompt_version": "v0.4",
            "semantic_policy_version": "v0.1",
        },
        "proposal": {
            "fidelity_review": {"status": "PASS", "reviewed_revision": 1},
            "clarification_count": 0,
            "agent_definition_version": "semantic-v0.4",
        },
    }

    payload = {
        "revision": 1,
        "goal": {
            "text": admission["goal"],
            "authority": "CURRENT_USER",
            "evidence_refs": [evidence_ref],
        },
        "subjects": [
            {
                "text": "Cedar Observatory C1 simulation",
                "authority": "CURRENT_USER",
                "evidence_refs": [evidence_ref],
            }
        ],
        "lifecycle": admission["lifecycle"],
        "lifecycle_basis": {
            "text": admission["lifecycle_basis"],
            "authority": "CURRENT_USER",
            "evidence_refs": [evidence_ref],
        },
    }
    data.update(
        principal=principal.model_dump(),
        conversation_id=conversation,
        operation_ref="study-accepted-need:" + record.id,
        idempotency_key="study-accepted-need",
        current_user_evidence_ref=evidence_ref,
        reviewed_payload=payload,
    )
    data["proposal"].update(semantic_payload=payload, provenance_refs=[evidence_ref])
    service = CanonicalizationService(
        validator=CanonicalizationValidator(
            conversations=conversations, evidence=PostgresEvidenceMetadata(db)
        ),
        repository=research.canonical,
        authorization=iam,
        telemetry=runtime.telemetry,
    )
    result = await service.canonicalize(CanonicalizationRequest.model_validate(data))
    record = record.model_copy(
        update={
            "state": "saved",
            "canonical_ref": result.receipt.canonical_ref,
            "canonical_version": result.receipt.version,
        }
    )
    await research.tracking.create(record)
    save_once(
        directory / "accepted-need.json",
        {
            "tracking_ref": record.id,
            "canonical_ref": record.canonical_ref,
            "canonical_version": record.canonical_version,
            "precondition": (
                "Authored synthetic accepted need; not a real Agent #1 semantic evaluation"
            ),
        },
    )
    return record


async def run(
    condition: str, stage: str, dispatch: bool, attempt: int = 1, cohort: str = "pilot"
) -> None:
    manifest, _ = frozen("v0.3")
    if stage not in {"prepare"}:
        freeze = json.loads(
            (ROOT / "evals/attention/amendments/qualification-execution-v0.13.json").read_text(
                encoding="utf-8"
            )
        )
        for name, digest in freeze["component_sha256"].items():
            if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != digest:
                raise ValueError("Longitudinal component changed after freeze: " + name)
    phase = json.loads(
        (ROOT / "evals/attention/amendments/qualification-execution-v0.13.json").read_text(
            encoding="utf-8"
        )
    )
    if phase["execution_bounds"]["max_usd_including_uncertain"] != 10:
        raise ValueError("Owner financial ceiling cannot change")
    manifest.update(phase["execution_bounds"])
    if stage in {"A", "B", "C"}:
        recovery = phase["controlled_recovery"]
        if cohort == recovery["pilot_cohort"]:
            for case in phase["rendering_calibration_cases"]:
                target = OUTPUT / (case["case_id"] + "-result.json")
                if not target.exists() or not json.loads(target.read_text(encoding="utf-8")).get(
                    "passed"
                ):
                    raise ValueError("Rendering calibration must pass before the single pilot")
            for case in phase["source_calibration_cases"]:
                target = OUTPUT / (case["case_id"] + "-result.json")
                if not target.exists():
                    raise ValueError("Pilot requires complete frozen qualification calibration")
                result = json.loads(target.read_text(encoding="utf-8"))
                if (
                    result.get("expected") != case["expected"]
                    or not result.get("label_match")
                    or not result.get("review_coverage_complete")
                ):
                    raise ValueError("Calibration disagreement blocks the single pilot")
            if (
                stage != "A"
                or attempt != recovery["pilot_attempt"]
                or condition != recovery["pilot_condition"]
            ):
                raise ValueError("Controlled recovery admits exactly one pilot investigation")
        elif cohort == recovery["matched_cohort"] and attempt == 1:
            assessment_path = OUTPUT / recovery["pilot_assessment"]
            if not assessment_path.exists():
                raise ValueError("Matched execution requires recorded pilot assessment")
            assessment = json.loads(assessment_path.read_text(encoding="utf-8"))
            pilot_result = OUTPUT / recovery["pilot_result"]
            if (
                not assessment.get("passed")
                or assessment.get("result_sha256")
                != hashlib.sha256(pilot_result.read_bytes()).hexdigest()
            ):
                raise ValueError("Failed or mismatched pilot blocks matched execution")
        else:
            raise ValueError("Investigation is outside the frozen controlled recovery")

    admission = json.loads(
        (ROOT / "evals/attention/development/longitudinal-admission-v0.1.json").read_text(
            encoding="utf-8"
        )
    )
    configuration = json.loads((OUTPUT / "runtime-dsn.json").read_text(encoding="utf-8-sig"))
    principal = Principal(
        user_id=(ROOT / "local-dev-private/research/dev-owner-subject.txt")
        .read_text(encoding="utf-8")
        .strip()
    )
    iam = PlatformIAM("https://api-dev.suyogjoshi.com", "ap-south-1")
    await authorize(iam, principal, "pii.research.execute", "cluster4-semantic-evaluation")
    directory = OUTPUT / cohort / condition if cohort != "pilot" else OUTPUT / condition
    directory.mkdir(parents=True, exist_ok=True)
    database_key = (cohort.replace("-", "_") + "_" if cohort != "pilot" else "") + condition
    admin = Database(configuration[database_key])
    app_db = Database(configuration[database_key + "_app"])
    if stage == "prepare":
        await prepare(condition, admin, app_db, principal, iam, admission, directory)
        return
    if not dispatch:
        raise ValueError("Paid investigation requires explicit --dispatch")
    if not (OUTPUT / "pilot-v0.2-result.json").exists():
        raise ValueError("Corrected pilot required")
    provider = OpenAIModelAdapter(
        api_key=os.environ["OPENAI_API_KEY"],
        model="gpt-6-sol",
        standard_pricing=True,
        disable_cache_writes=True,
    )
    paid = StudyModel(provider, principal, iam, manifest)
    try:
        if stage == "rendering-calibration":
            from pib.agents.brief_composer import BriefComposer
            from pib.core.brief_selection import BriefSelection
            from pib.core.final_brief import (
                BriefInput,
                RenderingResponse,
                rendering_package,
                validate_composition,
            )

            path = OUTPUT / "disclosure-calibration-v0.2.json"
            if (
                hashlib.sha256(path.read_bytes()).hexdigest()
                != phase["rendering_calibration_sha256"]
            ):
                raise ValueError("Frozen rendering calibration changed")
            calibration = json.loads(path.read_text(encoding="utf-8"))
            for case in calibration["cases"]:
                target = OUTPUT / (case["case_id"] + "-result.json")
                if target.exists():
                    if not json.loads(target.read_text(encoding="utf-8")).get("passed"):
                        raise ValueError("Preserved rendering disagreement blocks redispatch")
                    continue
                brief_input = BriefInput.model_validate(case["input"])
                selection = BriefSelection.model_validate(case["selection"])
                package = rendering_package(
                    brief_input, selection, version="brief-rendering-package-v0.2"
                )

                class CalibrationModel:
                    def __init__(self, injected: dict[str, Any] | None, digest: str) -> None:
                        self.injected, self.digest = injected, digest

                    async def generate(
                        self, request: ModelRequest, output_type: type[BaseModel]
                    ) -> ModelResponse:
                        if self.injected is not None and output_type is RenderingResponse:
                            return ModelResponse(
                                output={
                                    "result": {
                                        "outcome": "RENDERED",
                                        "package_fingerprint": self.digest,
                                        "content": self.injected,
                                    }
                                },
                                provider="calibration-fixture",
                                model="injected-defect",
                                usage=ModelUsage(input_tokens=0, output_tokens=0, cost_usd=0),
                            )
                        return await paid.generate(request, output_type)

                composition = await BriefComposer(
                    CalibrationModel(
                        case.get("injected_content"), str(package["package_fingerprint"])
                    ),
                    max_attempts=1,
                    mechanical_coverage_enabled=True,
                    rendering_contract_enabled=True,
                    rendering_package_version="brief-rendering-package-v0.2",
                ).compose(
                    brief_input,
                    selection=selection,
                    operation_ref="cluster4-disclosure-calibration:v0.2:" + case["case_id"],
                    now=utc_now,
                )
                last = composition.attempts[-1]
                if case["expected"] == "RENDERED":
                    passed = composition.disposition == "PUBLISHED"
                    if passed:
                        validate_composition(brief_input, composition)
                elif case["expected"] == "UNRENDERABLE":
                    passed = last.rendering_conflict is not None and last.content is None
                else:
                    passed = (
                        last.fidelity is not None
                        and last.fidelity.verdict == "REJECT"
                        and any(o.severity != "MINOR" for o in last.fidelity.objections)
                    )
                save_once(
                    target,
                    {
                        "case_id": case["case_id"],
                        "expected": case["expected"],
                        "passed": passed,
                        "composition": composition.model_dump(mode="json"),
                        "actual_publications": 0,
                        "actual_exposures": 0,
                        "note": "Calibration candidate only, not application publication.",
                    },
                )
                print(case["case_id"], "passed=" + str(passed), flush=True)
                if not passed:
                    raise ValueError(
                        "Rendering calibration disagreement; stop without correction/retest"
                    )
            return
        if stage in {"calibration", "partition-calibration", "source-calibration"}:
            from pib.agents.research.attention import (
                ATTENTION_REVIEW_INSTRUCTIONS,
                PARTITION_REVIEW_GUIDANCE,
                QUALIFICATION_REVIEW_GUIDANCE,
                SOURCE_SCOPE_GUIDANCE,
            )
            from pib.core.attention import AttentionReviewV02, AttentionReviewV03
            from pib.core.brief_qualifications import MECHANICAL_COVERAGE_GUIDANCE

            source_scopes = stage == "source-calibration"
            partitions = stage != "calibration"
            review_type = AttentionReviewV03 if partitions else AttentionReviewV02
            path = OUTPUT / (
                "source-calibration-v0.3.json"
                if source_scopes
                else "partition-calibration-v0.1.json"
                if partitions
                else "qualification-calibration-v0.1.json"
            )
            calibration_digest = phase[
                "source_calibration_sha256"
                if source_scopes
                else "partition_calibration_sha256"
                if partitions
                else "calibration_sha256"
            ]
            if hashlib.sha256(path.read_bytes()).hexdigest() != calibration_digest:
                raise ValueError("Frozen qualification calibration changed")
            calibration = json.loads(path.read_text(encoding="utf-8"))
            for case in calibration["cases"]:
                target = OUTPUT / (case["case_id"] + "-result.json")
                if target.exists():
                    previous_calibration = json.loads(target.read_text(encoding="utf-8"))
                    if not previous_calibration.get("label_match") or not previous_calibration.get(
                        "review_coverage_complete"
                    ):
                        raise ValueError("Preserved calibration disagreement blocks redispatch")
                    continue
                response = await paid.generate(
                    ModelRequest(
                        operation_ref=(
                            "cluster4-source-calibration:v0.3:"
                            if source_scopes
                            else "cluster4-partition-calibration:v0.1:"
                            if partitions
                            else "cluster4-qualification-calibration:v0.1:"
                        )
                        + case["case_id"],
                        instructions=ATTENTION_REVIEW_INSTRUCTIONS
                        + QUALIFICATION_REVIEW_GUIDANCE
                        + (PARTITION_REVIEW_GUIDANCE if partitions else "")
                        + (SOURCE_SCOPE_GUIDANCE if source_scopes else "")
                        + (MECHANICAL_COVERAGE_GUIDANCE if source_scopes else ""),
                        input_json=json.dumps(case["input"]),
                        prompt_version="attention-review-v0.7"
                        if source_scopes
                        else "attention-review-v0.5"
                        if partitions
                        else "attention-review-v0.4",
                        output_schema_version="attention-review-v0.3"
                        if partitions
                        else "attention-review-v0.2",
                        max_output_tokens=3500,
                    ),
                    review_type,
                )
                review = review_type.model_validate(response.output)
                effective = review.verdict == "ACCEPT" and all(
                    o.severity == "MINOR" for o in review.objections
                )
                expected_refs = case["input"]["full_context"]["expected_review_refs"]
                expected_qualifications = case["input"]["full_context"][
                    "expected_qualification_refs"
                ]
                complete = (
                    len(review.checked_refs) == len(expected_refs)
                    and set(review.checked_refs) == set(expected_refs)
                    and len(review.checked_qualification_refs) == len(expected_qualifications)
                    and set(review.checked_qualification_refs) == set(expected_qualifications)
                )
                matches = effective == (case["expected"] == "ACCEPT")
                save_once(
                    target,
                    {
                        "case_id": case["case_id"],
                        "expected": case["expected"],
                        "effective_accept": effective,
                        "label_match": matches,
                        "review_coverage_complete": complete,
                        "review": review.model_dump(mode="json"),
                        "response": response.model_dump(mode="json"),
                    },
                )
                print(case["case_id"], review.verdict, "matched=" + str(matches), flush=True)
                if not matches or not complete:
                    raise ValueError("Qualification calibration disagreement; original retained")
            return
        research, runtime, tools, operations = await compose(
            condition, app_db, principal, iam, paid, admission, directory
        )
        assert research.briefs is not None
        assert research.attention is not None
        await install_program(
            admin,
            ResearchConfiguration.model_validate(
                json.loads((directory / "research-configuration.json").read_text(encoding="utf-8"))
            ),
        )
        accepted_path = directory / "accepted-need.json"
        if not accepted_path.exists():
            if stage != "A":
                raise ValueError("First investigation must admit the study need")
            record = await accepted_need(
                research, runtime, app_db, principal, iam, admission, directory
            )
        else:
            accepted = json.loads(accepted_path.read_text(encoding="utf-8"))
            record = await research.tracking.get(principal, accepted["tracking_ref"])
        if stage == "withdraw":
            await authorize(iam, principal, "pii.knowledge.manage", "knowledge:owner")
            await PostgresUserKnowledgeRepository(app_db).set_controls(
                principal, learning=False, personalization=False
            )
            view = await research.briefs.list(principal, record.id)
            details = [
                await research.briefs.read(principal, record.id, b["brief_id"])
                for b in view["briefs"]
            ]
            save_once(
                directory / "withdrawal.json",
                {
                    "briefs": len(details),
                    "all_private_explanations_denied": all(
                        v.get("attention") is None for v in details
                    ),
                    "paid_model_calls": 0,
                },
            )
            return
        suffix = "" if attempt == 1 else f"-attempt-{attempt}"
        if (directory / (stage + suffix + "-result.json")).exists():
            raise ValueError("Completed investigation cannot be repeated")
        tools.text = admission["sources"][stage]
        prior = None
        if stage == "A" and attempt > 1:
            prior = (
                json.loads(
                    (
                        directory
                        / (
                            "A-result.json"
                            if attempt == 2
                            else f"A-attempt-{attempt - 1}-result.json"
                        )
                    ).read_text(encoding="utf-8")
                )["run_ref"]
                if (
                    directory
                    / ("A-result.json" if attempt == 2 else f"A-attempt-{attempt - 1}-result.json")
                ).exists()
                else None
            )
        if stage != "A":
            previous = json.loads(
                (directory / (("A" if stage == "B" else "B") + suffix + "-result.json")).read_text(
                    encoding="utf-8"
                )
            )
            prior = previous["run_ref"]
        launch = await research.start(principal, record.id, record.edit_token, rerun_of=prior)
        ref = launch["run_id"]
        save_once(
            directory / (stage + suffix + "-launch.json"),
            {"run_ref": ref, "source_sha256": hashlib.sha256(tools.text.encode()).hexdigest()},
        )
        stored = await research.sessions.launch(principal, ref)
        assert stored is not None
        for _ in range(16):
            result = await runtime.advance(stored.start.agent_run_id)
            if result["status"] in {"COMPLETED", "FAILED", "CANCELLED"}:
                break
        runtime_record = await research.sessions.runtime_record(principal, ref)
        diagnostics = await research.read(principal, record.id, ref, diagnostics=True)
        exposure, commitments, feedback = await research.attention.repository.history(
            principal, (record.id,)
        )
        listing = await research.briefs.list(principal, record.id)
        briefs = [
            await research.briefs.read(principal, record.id, b["brief_id"])
            for b in listing["briefs"]
        ]
        save_once(
            directory / (stage + suffix + "-result.json"),
            {
                "run_ref": ref,
                "runtime": runtime_record.model_dump(mode="json"),
                "diagnostics": diagnostics,
                "exposures": [v.model_dump(mode="json") for v in exposure],
                "commitments": [v.model_dump(mode="json") for v in commitments],
                "briefs": briefs,
            },
        )
        if runtime_record.snapshot.status != RunStatus.COMPLETED:
            raise ValueError("Investigation failed; original receipts retained, no automatic retry")
        if stage == "A" and briefs:
            await research.briefs.feedback(
                principal,
                record.id,
                briefs[0]["brief_id"],
                AttentionFeedback(
                    feedback_ref="study-feedback:" + condition,
                    brief_ref=briefs[0]["brief_id"],
                    kind="USEFULNESS",
                    expression=admission["feedback"],
                    scope="BRIEF",
                    recorded_at=utc_now(),
                ),
            )
        print(
            condition,
            stage,
            "COMPLETED",
            len(briefs),
            "published;",
            len(commitments),
            "outstanding",
            flush=True,
        )
    finally:
        await provider.aclose()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--condition", choices=("personalized", "baseline"), required=True)
    parser.add_argument(
        "--stage",
        choices=(
            "prepare",
            "calibration",
            "partition-calibration",
            "source-calibration",
            "rendering-calibration",
            "A",
            "B",
            "C",
            "withdraw",
        ),
        required=True,
    )
    parser.add_argument(
        "--cohort",
        choices=(
            "pilot",
            "matched",
            "matched-v2",
            "matched-v3",
            "matched-v4",
            "matched-v5",
            "matched-v6",
        ),
        default="pilot",
    )
    parser.add_argument("--dispatch", action="store_true")
    parser.add_argument("--attempt", type=int, choices=(1, 2, 3, 4, 5, 6), default=1)
    args = parser.parse_args()
    with operator_lock(OUTPUT):
        with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:
            runner.run(run(args.condition, args.stage, args.dispatch, args.attempt, args.cohort))


if __name__ == "__main__":
    main()
