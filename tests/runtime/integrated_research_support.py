"""Synthetic semantic fixtures over actual production research/Dapr/Postgres wiring.

Only runtime plumbing evidence. Never semantic-quality or live source evidence.
"""

import asyncio
import hashlib
import json
import os
import sys
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path

from psycopg.types.json import Jsonb

from pib.agents.research.models import DirectoryResearchDecision, WorldResearchSynthesis

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).parent))
from support import TestAuthorization, TestModel  # noqa: E402

from pib.adapters.postgres.canonical_intents import PostgresCanonicalIntentRepository  # noqa: E402
from pib.adapters.postgres.capabilities import PostgresCapabilities  # noqa: E402
from pib.adapters.postgres.database import Database  # noqa: E402
from pib.adapters.postgres.final_briefs import PostgresFinalBriefs  # noqa: E402
from pib.adapters.postgres.research_execution import PostgresResearchSessions  # noqa: E402
from pib.adapters.postgres.runtime import PostgresRuntimeRepository  # noqa: E402
from pib.adapters.postgres.telemetry import PostgresTelemetry  # noqa: E402
from pib.adapters.postgres.tracking import PostgresTrackingRepository  # noqa: E402
from pib.adapters.postgres.workbench import PostgresConversationHistory  # noqa: E402
from pib.adapters.postgres.world import PostgresWorldRepository
from pib.agents.research.models import ResearchDecision, ResearchSourceScope  # noqa: E402
from pib.application.orchestration.service import ApplicationOrchestrator  # noqa: E402
from pib.application.research_history import ResearchHistory
from pib.application.services.briefs import BriefApplicationService  # noqa: E402
from pib.application.services.research import ResearchApplicationService  # noqa: E402
from pib.application.world import WorldKnowledge
from pib.bootstrap.durable_runtime import compose_durable, deployed_versions  # noqa: E402
from pib.bootstrap.execution_trace import execution_trace_service
from pib.bootstrap.research_execution import ResearchExecution, research_versions  # noqa: E402
from pib.core.final_brief import (  # noqa: E402
    FidelityResponse,
    FinalBriefContent,
    QualifiedBriefContent,
    RenderingResponse,
)
from pib.core.fulfilment import (
    DEMO_FULFILMENT_CAPABILITY_VERSION,
    DEMO_FULFILMENT_RESPONSE_VERSION,
    DEMO_FULFILMENT_VERSION,
    DEMO_MIN_INTERVAL_MINUTES,
    DemoFulfilmentProposal,
    DemoFulfilmentResponse,
    FulfilmentProposal,
)
from pib.core.research import SourceObservation  # noqa: E402
from pib.core.research_review import (  # noqa: E402
    ResearchReviewResponse,
    WorldResearchReviewResponse,
    WorldResearchReviewResponseV06,
)
from pib.identity.models import AuthorizationDecision  # noqa: E402
from pib.model.models import ModelResponse, ModelUsage  # noqa: E402
from pib.persistence.research import ResearchPublication  # noqa: E402
from pib.persistence.research_execution import ResearchProgram  # noqa: E402
from pib.runtime.execution import RuntimeService  # noqa: E402
from pib.runtime.models import ResourceLimits  # noqa: E402
from pib.runtime.policy import fingerprint  # noqa: E402
from pib.tools.discovery import DiscoveryCapability
from pib.tools.models import ToolPolicy, ToolResponse  # noqa: E402
from pib.tools.research import InspectionResult, SearchResult  # noqa: E402


class Authorization(TestAuthorization):
    async def authorize(self, request):
        if request.action == "pii.research.execute":
            return AuthorizationDecision(
                allowed=request.principal.user_id.startswith("runtime-test:"),
                policy_version="synthetic-research-v0.1",
                reason_code="SYNTHETIC_RESEARCH",
            )
        return await super().authorize(request)


async def count_call(database, kind, operation_ref, run_ref):
    async with database.transaction() as cx:
        if not getattr(database, "test_tables_precreated", False):
            await cx.execute(
                "CREATE TABLE IF NOT EXISTS pii.test_integrated_research_calls "
                "(kind text, operation_ref text, run_ref text)"
            )
        await cx.execute(
            "INSERT INTO pii.test_integrated_research_calls VALUES(%s,%s,%s)",
            (kind, operation_ref, run_ref),
        )


def synthetic_publication_suffix(operation_ref: str) -> str:
    """Make distinct, repeatable IDs for the scripted model's publications."""
    digest = hashlib.sha256(operation_ref.encode()).hexdigest()
    # Model-authored IDs are screened as text. A letters-only fixture alphabet
    # keeps random digest digits from accidentally representing payment data.
    return digest.translate(str.maketrans("0123456789", "ghijklmnop"))


class ResearchModel(TestModel):
    def __init__(self, database, mode):
        super().__init__(database)
        self.isolation_mode = mode.startswith("isolation-")
        self.isolation_kind = mode
        self.quote_correction = mode in {"quote-partial", "quote-correction-partial"}
        self.quote_direct = mode == "quote-partial"
        self.mode = (
            "partial"
            if mode in {"partial-gap-v2", "quote-partial", "quote-correction-partial"}
            or self.isolation_mode
            else mode
        )
        self.brief_mode = mode.removeprefix("brief-") if mode.startswith("brief-") else None
        if self.brief_mode:
            self.mode = (
                self.brief_mode if self.brief_mode in {"partial", "inconclusive"} else "supported"
            )
            if self.brief_mode == "research-veto":
                self.mode = "veto"
            if self.brief_mode == "gap-baseline":
                self.mode = "partial"

    async def generate(self, request, output_type):
        from pib.specialization.consumption import SkillSelection

        if output_type is SkillSelection:
            return ModelResponse(
                output={
                    "references": [],
                    "rationale": "No specialized expertise needed for this synthetic measurement.",
                },
                provider="test",
                model="test",
                usage=ModelUsage(),
            )
        from pib.core.attention import (
            AttentionProposal,
            AttentionProposalV03,
            AttentionReview,
            IncrementalAttentionProposal,
        )

        if issubclass(output_type, (AttentionProposal, AttentionReview)):
            from tests.integration.test_attention import FixtureModel

            value = json.loads(request.input_json)
            context = value.get("full_context", value)
            await count_call(
                self.database,
                "AttentionReview"
                if issubclass(output_type, AttentionReview)
                else "AttentionProposal",
                request.operation_ref,
                context["needs"][0]["brief"]["outcome"]["run_ref"],
            )
            fixture_request = request
            if request.operation_ref.endswith(":correct"):
                fixture_request = request.model_copy(update={"input_json": json.dumps(context)})
            if issubclass(output_type, IncrementalAttentionProposal):
                response = await FixtureModel().generate(fixture_request, AttentionProposalV03)
                response = response.model_copy(
                    update={
                        "output": {
                            **response.output,
                            "needs": [
                                {**need, "incremental": None} for need in response.output["needs"]
                            ],
                        }
                    }
                )
            else:
                response = await FixtureModel().generate(fixture_request, output_type)
            if self.brief_mode in {
                "attention-correction-world",
                "attention-correction-reject",
                "attention-correction-resource",
            }:
                if issubclass(output_type, AttentionReview) and (
                    not request.operation_ref.endswith(":correct-review")
                    or self.brief_mode == "attention-correction-reject"
                ):
                    output = {
                        **response.output,
                        "verdict": "REJECT",
                        "objections": [
                            {
                                "severity": "MATERIAL",
                                "category": "OMISSION",
                                "message": "Synthetic scope objection; not semantic evidence.",
                                "context_refs": [context["expected_review_refs"][0]],
                            }
                        ],
                    }
                    return response.model_copy(update={"output": output})
            return response
        if output_type in (FulfilmentProposal, DemoFulfilmentProposal, DemoFulfilmentResponse):
            value = json.loads(request.input_json)
            catalogue = value["fulfilment_capability_catalogue"]
            demo = output_type is not FulfilmentProposal
            structured_demo = output_type is DemoFulfilmentResponse
            assert demo == (self.brief_mode == "demo-recurring")
            interval = DEMO_MIN_INTERVAL_MINUTES if demo else 60
            if demo:
                assert (
                    request.prompt_version
                    == request.output_schema_version
                    == (
                        DEMO_FULFILMENT_RESPONSE_VERSION
                        if structured_demo
                        else DEMO_FULFILMENT_VERSION
                    )
                )
                assert catalogue["version"] == DEMO_FULFILMENT_CAPABILITY_VERSION
                assert f"at least {interval} minutes" in request.instructions
            assert {"pause", "resume", "complete", "reactivate"} <= set(
                catalogue["monitoring_controls"]
            )
            assert "external_email_delivery" in catalogue["unsupported_capabilities"]
            assert catalogue["available_capabilities"] == value["available_fulfilment_capabilities"]
            assert catalogue["source_discovery_available"] == value["discovery_available"]
            await count_call(
                self.database, "FulfilmentProposal", request.operation_ref, value["run_ref"]
            )
            proposal = {
                "assessment": "FEASIBLE",
                "explanation": f"Synthetic {interval}-minute UTC monitoring.",
                "strategy": "Investigate adaptively with current evidence "
                "and previous limitations.",
                "required_capabilities": ["research", "in_app_brief", "historical_context"],
                "limitations": ["Synthetic control-path evidence only"],
                "basis_refs": value["intent"]["provenance_refs"],
                "recurrence": {
                    "kind": "INTERVAL",
                    "timezone": "UTC",
                    "starts_at": (
                        datetime.fromisoformat(value["observed_at"]) - timedelta(hours=3)
                    ).isoformat()
                    if os.environ.get("PIB_TEST_ADMIN_CAPABILITIES") == "1"
                    else value["observed_at"],
                    "expires_at": (
                        datetime.fromisoformat(value["observed_at"]) + timedelta(hours=3)
                    ).isoformat(),
                    "interval_minutes": interval,
                    "local_hour": None,
                    "local_minute": None,
                    "weekdays": [],
                    "recovery": "LATEST_ONLY",
                    "daylight_policy": "SKIP_GAP_FIRST_FOLD",
                },
            }
            return ModelResponse(
                output={"proposal": proposal} if structured_demo else proposal,
                provider="test",
                model="test",
                usage=ModelUsage(input_tokens=10, output_tokens=10, cost_usd=0.0001),
            )
        if output_type in {
            FinalBriefContent,
            QualifiedBriefContent,
            FidelityResponse,
            RenderingResponse,
        }:
            value = json.loads(request.input_json)
            package = value.get("rendering_package")
            if package is not None:
                value = package
            if "authorized_rendering_context" in value and "approved_research" not in value:
                context = value["authorized_rendering_context"]
                findings = [
                    {
                        **f,
                        "assessment_refs": [
                            f["finding_ref"] + ":citation:" + str(i)
                            for i, _ in enumerate(f["citation_observation_refs"])
                        ],
                    }
                    for f in context["selected_findings"]
                ]
                value = {
                    **context,
                    "approved_research": {
                        "intent": context["intent"],
                        "outcome": {
                            "run_ref": context["run_ref"],
                            "outcome_ref": context["outcome_ref"],
                            "findings": findings,
                        },
                        "assessments": [
                            {
                                "assessment_ref": f["finding_ref"] + ":citation:" + str(i),
                                "observation_ref": ref,
                                "support": "SUPPORTED",
                            }
                            for f in context["selected_findings"]
                            for i, ref in enumerate(f["citation_observation_refs"])
                        ],
                    },
                }
            input = value["approved_research"]
            await count_call(
                self.database,
                output_type.__name__,
                request.operation_ref,
                input["outcome"]["run_ref"],
            )
            if output_type in {FinalBriefContent, QualifiedBriefContent, RenderingResponse}:
                findings = input["outcome"]["findings"]
                assessments = {item["assessment_ref"]: item for item in input["assessments"]}
                output = (
                    {}
                    if self.brief_mode == "failed"
                    else {
                        "title": "Synthetic final brief",
                        "summary": {
                            "text": "Measured result 42."
                            if findings
                            else "No supported conclusion.",
                            "finding_refs": [item["finding_ref"] for item in findings],
                        },
                        "findings": [
                            {
                                "finding_ref": item["finding_ref"],
                                "text": item["claim"],
                                "citation_observation_refs": [
                                    assessments[ref]["observation_ref"]
                                    for ref in item["assessment_refs"]
                                    if assessments[ref]["support"] == "SUPPORTED"
                                ],
                            }
                            for item in findings
                        ],
                        "explanation": [],
                        "uncertainties": value["required_uncertainties"],
                        "limitations": value["required_limitations"],
                        "unresolved_requirements": value["unresolved_requirements"],
                    }
                )
                if self.brief_mode and self.brief_mode.startswith("attention-rights"):
                    if request.operation_ref.endswith(":0") or self.brief_mode.endswith("repeat"):
                        output["title"] = "Measured result 42."
                    else:
                        output["title"] = "A controlled measurement"
                        output["summary"]["text"] = "The reported measurement has a value of 42."
                        for finding in output["findings"]:
                            finding["text"] = "The reported measurement has a value of 42."
            else:
                rejected = self.brief_mode == "reject" or (
                    self.brief_mode == "revision" and request.operation_ref.endswith(":0")
                )
                output = {
                    "verdict": "REJECT" if rejected else "ACCEPT",
                    "summary": "Synthetic fidelity judgment",
                    "objections": [
                        {
                            "severity": "MATERIAL",
                            "category": "PRESENTATION",
                            "message": "Synthetic misleading summary",
                            "context_refs": [input["outcome"]["outcome_ref"]],
                        }
                    ]
                    if rejected
                    else [],
                }
            if output_type is RenderingResponse and self.brief_mode == "attention-unrenderable":
                output = {
                    "result": {
                        "outcome": "UNRENDERABLE",
                        "package_fingerprint": package["package_fingerprint"],
                        "affected_refs": [input["intent"]["canonical_ref"]],
                        "conflict": "Synthetic cited rendering conflict for reassessment plumbing.",
                    }
                }
            elif output_type is RenderingResponse:
                output = {
                    "result": {
                        "outcome": "RENDERED",
                        "package_fingerprint": package["package_fingerprint"],
                        "content": output,
                    }
                }
            if output_type is QualifiedBriefContent:
                output = {"content": output, "qualification_renderings": []}
            return ModelResponse(
                output=output,
                provider="test",
                model="test",
                usage=ModelUsage(input_tokens=80, output_tokens=50, cost_usd=0.00066),
            )
        if output_type not in {
            ResearchDecision,
            DirectoryResearchDecision,
            ResearchPublication,
            WorldResearchSynthesis,
            ResearchReviewResponse,
            WorldResearchReviewResponse,
            WorldResearchReviewResponseV06,
        } and not issubclass(output_type, (ResearchReviewResponse, ResearchDecision)):
            return await super().generate(request, output_type)
        value = json.loads(request.input_json)
        run_ref = value.get("run_ref") or value["proposal"]["outcome"]["run_ref"]
        await count_call(self.database, output_type.__name__, request.operation_ref, run_ref)
        if issubclass(output_type, ResearchDecision) or output_type in {
            ResearchDecision,
            DirectoryResearchDecision,
            ResearchPublication,
            WorldResearchSynthesis,
        }:
            # Production context must carry retained evidence, not only the
            # accepted canonical artifact. All HTTP fixtures begin with a user turn.
            assert value["dialogue_status"] == "PARTIAL"
            assert value["original_dialogue"][0]["role"] == "user"
            assert value["original_dialogue"][0]["text"]
            assert value["original_dialogue"][0]["evidence_ref"]
        if issubclass(output_type, ResearchDecision):
            if self.mode == "source-only":
                assert value["discovery_available"] is False
                assert value["source_scopes"][0]["rights_ref"] == "synthetic-source"
            if not value["history"] and self.mode == "source-only":
                output = {
                    "action": "inspect",
                    "skill": "inspection",
                    "summary": "Read independently admitted original source",
                    "url": "https://source.example/measurement",
                }
            elif self.brief_mode == "world-recurring" and not value["history"]:
                output = {
                    "action": "retrieve_knowledge",
                    "skill": "knowledge",
                    "summary": "Consult prior measurement understanding",
                    "knowledge_query": {"kinds": ["SIGNAL"], "text": "Measured result"},
                }
            elif (
                self.brief_mode == "world-recurring"
                and value.get("world_context")
                and sum(item["action"] == "retrieve_knowledge" for item in value["history"]) == 1
            ):
                output = {
                    "action": "retrieve_knowledge",
                    "skill": "knowledge",
                    "summary": "Check another topic without dropping prior consulted understanding",
                    "knowledge_query": {"text": "unmatchedbathymetry"},
                }
            elif not value["history"]:
                output = {
                    "action": "search",
                    "skill": "discovery",
                    "summary": "Find sources",
                    "query": "synthetic public research",
                }
            elif self.mode == "inspection-denial-guard" and not value["observations"]:
                denials = value["inspection_denials"]
                declined = any(
                    h["action_ref"].endswith(":inspection-guard") for h in value["history"]
                )
                if len(value["history"]) > 1:
                    assert denials == [
                        {"candidate_index": 1, "scope": "PRE_WINDOW", "recheck_available": False}
                    ]
                output = {
                    "action": "inspect",
                    "skill": "inspection",
                    "summary": "Inspect a different page" if denials else "Read an original page",
                    "url": "https://source.example/measurement"
                    if declined
                    else "https://source.example/blocked",
                    "offset": 50 if denials and not declined else 0,
                }
            elif not value["observations"] and self.mode != "inconclusive":
                output = {
                    "action": "inspect",
                    "skill": "inspection",
                    "summary": "Read candidate",
                    "url": "https://source.example/measurement",
                }
            elif self.isolation_mode and len(value["observations"]) == 1:
                output = {
                    "action": "inspect",
                    "skill": "inspection",
                    "summary": "Read a second independently admitted fixture source",
                    "url": "https://other-source.example/measurement",
                }
            else:
                output = {"action": "finish", "skill": "synthesis", "summary": "Stop honestly"}
            if issubclass(output_type, DirectoryResearchDecision):
                output["curated_source_ids"] = ["synthetic-measurement"]
                if output["action"] == "search":
                    output["gaps"] = ["Measured result"]
                    output["directory_gap_target"] = "Measured result"
        elif output_type in {ResearchPublication, WorldResearchSynthesis}:
            proposal_ref = (
                request.operation_ref.removesuffix(":reference-repair:1")
                if self.quote_correction or self.isolation_mode
                else request.operation_ref
            )
            output = self.proposal(value, proposal_ref)
            if self.isolation_mode:
                assert len(value["observations"]) == 2
                if request.operation_ref.endswith(":reference-repair:1"):
                    assert value["reference_correction"]["supporting_excerpt_objections"]
                output["assessments"][0]["supporting_excerpt"] = "Measured result 43."
                if self.isolation_kind == "isolation-disputed":
                    output["assessments"][0]["support"] = "DISPUTED"
                if self.isolation_kind == "isolation-all-invalid":
                    output["assessments"][1]["supporting_excerpt"] = "Another measurement is 8."
            if self.quote_correction:
                source_excerpt = value["observations"][0]["excerpt"]
                assert source_excerpt == "Measured\n \nresult 42."
                if request.operation_ref.endswith(":reference-repair:1"):
                    objection = value["reference_correction"]["supporting_excerpt_objections"][0]
                    assert not self.quote_direct
                    assert "exact_source_span_suggestion" not in objection
                    output["assessments"][0]["supporting_excerpt"] = source_excerpt
                else:
                    output["assessments"][0]["supporting_excerpt"] = (
                        "Measured \n \nresult 42."
                        if self.quote_direct
                        else "Measured\n \nresult 41."
                    )
            if value.get("correction_feedback"):
                assert value["remaining_actions"] == 0
                assert value["correction_feedback"]["issues"][0]["observation_refs"]
                if self.brief_mode == "correction-context":
                    prior = value["correction_context"]
                    assert prior["findings"] and prior["assessments"]
                    assert prior["sufficiency"]["requirements"]
                    assert prior["review_ref"] == value["correction_feedback"]["assessment_ref"]
                note = "Synthetic retained-source qualification preserved during correction."
                output["outcome"]["limitations"] = [*output["outcome"]["limitations"], note]
                output["briefing"]["limitations"] = [*output["briefing"]["limitations"], note]
            if output_type is WorldResearchSynthesis and output.get("world_knowledge"):
                output["world_knowledge"] = {"updates": output["world_knowledge"]["updates"]}
        else:
            assert issubclass(output_type, ResearchReviewResponse)
            assert "historical_context" in value
            if self.isolation_mode:
                assert self.isolation_kind == "isolation-partial"
                isolated = value["evidence_isolation"]
                assert isolated["version"] == "evidence-isolation-v0.1"
                assert len(isolated["excluded_assessment_refs"]) == 1
                assert len(isolated["excluded_finding_refs"]) == 1
                assert len(isolated["original_proposal"]["assessments"]) == 2
                assert len(isolated["original_proposal"]["outcome"]["findings"]) == 2
                assert len(isolated["prior_proposal"]["assessments"]) == 2
                assert isolated["prior_quote_reconciliations"] == []
                assert len(value["observations"]) == 2
                assert len(value["proposal"]["outcome"]["findings"]) == 1
                assert value["proposal"]["outcome"]["findings"][0]["claim"] == (
                    "Another measurement is 9."
                )
            if self.quote_direct:
                reconciled = value["quote_reconciliations"]
                assert len(reconciled) == 1
                assert reconciled[0]["producer_quote"] == "Measured \n \nresult 42."
                assert reconciled[0]["exact_source_span"] == "Measured\n \nresult 42."
                assert (
                    reconciled[0]["observation_ref"]
                    == (value["observations"][0]["observation_ref"])
                )
                assert (
                    value["proposal"]["assessments"][0]["supporting_excerpt"]
                    == (reconciled[0]["exact_source_span"])
                )
            elif self.quote_correction:
                assert "quote_reconciliations" not in value
            if value.get("world_knowledge_available"):
                from pib.core.world import allocated_world_refs

                authority = value["world_authorization"]
                assert authority == value["investigation"]["world_authorization"]
                assert authority["new_world_identity_refs"] == list(
                    allocated_world_refs(value["proposal"]["outcome"]["run_ref"])
                )
                assert authority["world_knowledge_available"] is True
            issues = []
            if self.mode == "veto":
                issues = [
                    {
                        "severity": "MATERIAL",
                        "category": "authorization",
                        "summary": "Synthetic authority veto; correction cannot grant authority.",
                    }
                ]
            correcting_research = self.brief_mode and (
                self.brief_mode.startswith("correction")
                or self.brief_mode == "attention-correction-resource"
            )
            if correcting_research:
                reject = (
                    not value.get("correction_feedback")
                    or self.brief_mode == "correction-persistent"
                )
                if reject:
                    finding = value["proposal"]["outcome"]["findings"][0]
                    issues = [
                        {
                            "severity": "MATERIAL",
                            "category": "support",
                            "summary": "Preserve the synthetic retained-source qualification.",
                            "finding_refs": [finding["finding_ref"]],
                            "observation_refs": [value["observations"][0]["observation_ref"]],
                        }
                    ]
                    if self.brief_mode == "correction-overflow":
                        issues = [{**issues[0], "summary": "x" * 8000} for _ in range(30)]
            output = {
                "verdict": "REJECT"
                if self.mode == "veto"
                else "QUALIFY"
                if self.mode in {"partial", "inconclusive"}
                else "ACCEPT",
                "summary": "Synthetic independent source audit",
                "issues": issues,
                "checkpoints": [
                    {
                        "action_ref": item["action_ref"],
                        "assessment": "SATISFACTORY",
                        "summary": "Observed action",
                    }
                    for item in value["observed_history"]
                ],
                "caveats": ["Synthetic provider is not semantic-quality evidence"],
            }
            if correcting_research and issues:
                output["verdict"] = "REJECT"
            if issubclass(
                output_type, (WorldResearchReviewResponse, WorldResearchReviewResponseV06)
            ):
                batch = value["proposal"].get("world_knowledge") or {}
                output["continuity_checks"] = [
                    {
                        "candidate_ref": c["update"]["identity_ref"],
                        "candidate_version": c["revision"],
                        "judgment": "CONTINUES",
                        "proposed_signal_refs": [c["update"]["identity_ref"]],
                        "rationale": "Synthetic exact-identity corroboration fixture.",
                    }
                    for c in batch.get("context", [])
                    if c["update"]["kind"] == "SIGNAL"
                ]
            if issubclass(output_type, WorldResearchReviewResponseV06):
                output["historical_duplicates"] = []
            if "sufficiency" in output_type.model_fields and (
                output_type.model_fields["sufficiency"].is_required()
            ):
                # Authored one-measurement plumbing oracle only, not a semantic model.
                observed = [o["observation_ref"] for o in value["observations"] if o.get("excerpt")]
                output["sufficiency"] = {
                    "target": "The admitted synthetic measurement question.",
                    "requirements": [
                        {
                            "requirement": "The synthetic measurement with its disclosed limits.",
                            "status": "UNANSWERED"
                            if self.mode in {"partial", "inconclusive"}
                            else "ESTABLISHED",
                            "material": True,
                            "reported_faithfully": True,
                            "observation_refs": observed,
                            "explanation": "Authored fixture outcome; no semantic quality claim.",
                        }
                    ],
                    "claims": [
                        {
                            "finding_ref": f["finding_ref"],
                            "supported": True,
                            "observation_refs": observed,
                            "explanation": "Fixture source explicitly reports measured result 42.",
                        }
                        for f in value["proposal"]["outcome"]["findings"]
                    ],
                    "source_origins": [
                        {
                            "observation_refs": observed,
                            "common_origin": "One controlled synthetic measurement source.",
                        }
                    ]
                    if observed
                    else [],
                    "summary_supported": True,
                    "qualifications_preserved": True,
                    "stopping": "LIMITED"
                    if self.mode in {"partial", "inconclusive"}
                    else "JUSTIFIED",
                    "stopping_reason": "Authored synthetic stop; not semantic-quality evidence.",
                }
        return ModelResponse(
            output=output_type.model_validate(output).model_dump(mode="json"),
            provider="test",
            model="test",
            provider_response_ref="synthetic:" + request.operation_ref,
            usage=ModelUsage(input_tokens=10, output_tokens=10, cost_usd=0.0001),
        )

    def proposal(self, value, operation_ref):
        suffix = synthetic_publication_suffix(operation_ref)
        link = {
            "canonical_ref": value["intent"]["canonical_ref"],
            "canonical_version": value["intent"]["version"],
        }
        incomplete = self.mode in {"partial", "inconclusive"}
        limits = ["Independent corroboration unavailable"] if incomplete else []
        if self.brief_mode == "attention":
            limits.append("The result describes a July 2026 test, not a new October event.")
        observations = value["observations"]
        findings, assessments, brief_findings = [], [], []
        if observations:
            source = (
                next(
                    item
                    for item in observations
                    if item["source_url"] == "https://source.example/measurement"
                )
                if self.isolation_mode
                else observations[0]
            )
            claim = "Measured result 42."
            assessments = [
                {
                    "assessment_ref": "assessment:" + suffix,
                    "observation_ref": source["observation_ref"],
                    "claim": claim,
                    "supporting_excerpt": "Measured \n\nresult 42."
                    if self.brief_mode == "attention-correction-world"
                    else claim,
                    "support": "SUPPORTED",
                }
            ]
            findings = [
                {
                    "finding_ref": "finding:" + suffix,
                    "claim": claim,
                    "assessment_refs": ["assessment:" + suffix],
                }
            ]
            brief_findings = [
                {
                    "finding_ref": "finding:" + suffix,
                    "text": claim,
                    "citation_observation_refs": [source["observation_ref"]],
                }
            ]
            if self.isolation_mode:
                assert len(observations) == 2
                second = next(
                    item
                    for item in observations
                    if item["source_url"] == "https://other-source.example/measurement"
                )
                assessments.append(
                    {
                        "assessment_ref": "second-assessment:" + suffix,
                        "observation_ref": second["observation_ref"],
                        "claim": "Another measurement is 9.",
                        "supporting_excerpt": "Another measurement is 9.",
                        "support": "SUPPORTED",
                    }
                )
                findings.append(
                    {
                        "finding_ref": "second-finding:" + suffix,
                        "claim": "Another measurement is 9.",
                        "assessment_refs": ["second-assessment:" + suffix],
                    }
                )
                brief_findings.append(
                    {
                        "finding_ref": "second-finding:" + suffix,
                        "text": "Another measurement is 9.",
                        "citation_observation_refs": [second["observation_ref"]],
                    }
                )
        assessment = "INCONCLUSIVE" if not findings else "PARTIAL" if incomplete else "SUFFICIENT"
        knowledge = None
        if self.brief_mode in {
            "world",
            "world-recurring",
            "attention-world",
            "correction-attention-world",
            "attention-correction-world",
        }:
            from tests.unit.test_world import update

            context = value["world_context"]
            prior = context[0] if context else None
            revision = update(
                identity_ref=prior["update"]["identity_ref"]
                if prior
                else value["new_world_identity_refs"][0],
                kind="SIGNAL",
                temporal={
                    "source_published_at": "2026-10-01T00:00:00Z",
                    "qualification": (
                        "Publication date only: October 1, 2026. Timestamp is a date-only anchor; "
                        "actual time and timezone are unknown. Effective event time is unknown."
                    ),
                },
                evidence_refs=[observations[0]["observation_ref"]],
                understanding="Measured result 42.",
                uncertainty="Fixture measurement only.",
                applicability="Synthetic measurement fixture only.",
                expected_version=prior["revision"] if prior else 0,
                evolution="CORROBORATE" if prior else "ESTABLISH",
                previous_understanding=prior["update"]["understanding"] if prior else None,
                change_kinds=["REPEATED_INFORMATION", "NO_CHANGE"]
                if prior
                else ["KNOWLEDGE_CHANGE"],
            )
            knowledge = {"updates": [revision.model_dump(mode="json")], "context": context}
        return {
            **({"world_knowledge": knowledge} if knowledge else {}),
            "outcome": {
                "outcome_ref": "outcome:" + suffix,
                "run_ref": value["run_ref"],
                "intent": link,
                "assessment": assessment,
                "stop_reason": ("EVIDENCE_INSUFFICIENT" if incomplete else "EVIDENCE_SUFFICIENT"),
                "findings": findings,
                "unmet_requirements": limits if incomplete else [],
                "limitations": limits,
                "evaluated_at": value["observed_at"],
            },
            "briefing": {
                "briefing_ref": "briefing:" + suffix,
                "outcome_ref": "outcome:" + suffix,
                "run_ref": value["run_ref"],
                "intent": link,
                "title": "Synthetic research",
                "summary": "Evidence qualified" if incomplete else "Measured result 42.",
                "findings": brief_findings,
                "limitations": limits,
                "observed_through": value["observed_at"],
            },
            "assessments": assessments,
        }


def fixture_discovery_catalog():
    return (
        DiscoveryCapability(
            capability_ref="exa.metadata.v0.1",
            provider_ref="fixture-exa",
            tool_name="research.search",
            argument_contract="metadata-query-v0.1",
            description="Controlled metadata discovery fixture, not live Exa",
            max_results=10,
            max_cost_usd=0.007,
            rights_ref="synthetic-discovery",
            execution_kind="CONTROLLED_SIMULATION",
        ),
    )


class RightsTools:
    def __init__(self, database, sessions, mode):
        self.database, self.sessions, self.mode = database, sessions, mode

    def ready(self):
        return True

    def discovery_catalog(self):
        return fixture_discovery_catalog() if self.catalog()[0] else ()

    def catalog(self):
        scopes = (
            ResearchSourceScope(
                scope_ref="synthetic-original-source-scope",
                url_prefix="https://source.example/measurement",
                entrypoints=("https://source.example/measurement",),
                rights_ref="synthetic-source",
                license_ref="controlled-test-owner-permission",
                description="Controlled synthetic original fixture, not live-source evidence.",
            ),
        )
        if self.mode.startswith("isolation-"):
            scopes += (
                ResearchSourceScope(
                    scope_ref="second-synthetic-source-scope",
                    url_prefix="https://other-source.example/measurement",
                    entrypoints=("https://other-source.example/measurement",),
                    rights_ref="synthetic-source",
                    license_ref="controlled-test-owner-permission",
                    description="Second independent synthetic source fixture.",
                ),
            )
        return self.mode != "source-only", scopes

    def policy(self, tool_name):
        return ToolPolicy(
            max_cost_usd=0.007 if tool_name == "research.search" else 0, timeout_seconds=20
        )

    async def revalidate(self, request, response):
        return None

    async def revalidate_evidence(self, principal, run_ref):
        await self.sessions.retained_record(principal, run_ref)
        for permit in await self.sessions.permits(principal, run_ref):
            assert permit.display_excerpt == ("attention-rights" not in self.mode)
            assert permit.expires_at > datetime.now(UTC)

    async def revalidate_brief(self, brief):
        assert brief.expires_at > datetime.now(UTC)
        assert all(
            p.display_excerpt == ("attention-rights" not in self.mode)
            and p.expires_at > datetime.now(UTC)
            for p in brief.permits
        )

    async def execute(self, request):
        # The call ledger is keyed by logical Runtime operation; no in-memory fixture state.
        await count_call(self.database, request.tool_name, request.operation_ref, "tool")
        if request.tool_name == "research.search":
            result = SearchResult(
                status="OK",
                reason="Synthetic discovery locators are not evidence",
                candidates=()
                if self.mode == "inconclusive"
                else (
                    {
                        "url": "https://source.example/measurement",
                        "title": "" if self.mode == "brief-attention" else "Measurement",
                        "source_rights_eligible": True,
                    },
                )
                + (
                    (
                        {
                            "url": "https://other-source.example/measurement",
                            "title": "Second",
                            "source_rights_eligible": True,
                        },
                    )
                    if self.mode.startswith("isolation-")
                    else ()
                )
                + (
                    (
                        {
                            "url": "https://source.example/blocked",
                            "title": "Blocked source",
                            "source_rights_eligible": True,
                        },
                    )
                    if self.mode == "inspection-denial-guard"
                    else ()
                ),
                rights_ref="synthetic-discovery",
                retention_until=datetime.now(UTC) + timedelta(days=1),
            )
            return ToolResponse(content=result.model_dump(mode="json"), cost_usd=0.007)
        if self.mode == "inspection-denial-guard" and request.arguments["url"] == (
            "https://source.example/blocked"
        ):
            assert request.arguments["denial_scope_version"] == "v0.1"
            assert request.arguments["offset"] == 0
            result = InspectionResult(
                status="DENIED",
                reason="Robots policy unavailable for the fixture",
                failure_category="DENIED",
                denial_scope="PRE_WINDOW",
            )
            return ToolResponse(content=result.model_dump(mode="json"), cost_usd=0)
        excerpt = "Measured result 42."
        source_url = "https://source.example/measurement"
        if self.mode.startswith("isolation-") and request.arguments.get("url") == (
            "https://other-source.example/measurement"
        ):
            excerpt = "Another measurement is 9."
            source_url = "https://other-source.example/measurement"
        if self.mode in {"quote-partial", "quote-correction-partial"}:
            excerpt = "Measured\n \nresult 42."
        if self.mode == "brief-attention-correction-world":
            excerpt = "Measured \n\n\n\nresult 42."
        if self.mode == "brief-attention":
            excerpt += " The result describes a July 2026 test, not a new October event."
        if self.mode in {
            "brief-world",
            "brief-attention-world",
            "brief-correction-attention-world",
            "brief-attention-correction-world",
        }:
            excerpt += " Source publication date: October 1, 2026. No time or timezone is provided."
        observation = SourceObservation(
            observation_ref="source:" + hashlib.sha256(request.operation_ref.encode()).hexdigest(),
            source_url=source_url,
            retrieved_at=datetime.now(UTC),
            retrieval_status="RETRIEVED",
            tool_operation_ref=request.operation_ref,
            content_sha256=hashlib.sha256(excerpt.encode()).hexdigest(),
            excerpt=excerpt,
            source_title="Synthetic original-source fixture",
            source_origin_ref="synthetic-source",
        )
        result = InspectionResult(
            status="OK",
            reason="Synthetic authorized passage",
            observation=observation,
            original_url=observation.source_url,
            final_url=observation.source_url,
            source_lineage=(observation.source_url,),
            lineage_rights_refs=("synthetic-source",),
            text_offset=0,
            total_characters=len(excerpt),
            source_type="text/plain",
            rights_ref="synthetic-source",
            retention_until=datetime.now(UTC) + timedelta(days=1),
            acquisition_origin="CONTROLLED_FIXTURE",
            attribution_notice="Controlled synthetic fixture; explicit test-owner permission.",
            display_excerpt="attention-rights" not in self.mode,
        )
        return ToolResponse(content=result.model_dump(mode="json"), cost_usd=0)


def fixture_source_directory(mode):
    """Only unpaid directory modes opt in; existing browser fixtures remain unchanged."""
    from pydantic import HttpUrl

    from pib.source_directory import DirectorySnapshot, SourceDirectory

    if mode == "directory-unavailable":
        return SourceDirectory(Path("/unpaid-fixture/nonexistent-directory.json"))
    if mode == "directory-disabled":
        return SourceDirectory(Path("/unpaid-fixture/nonexistent-directory.json"), enabled=False)
    if mode != "directory-guided":
        return None

    class SyntheticDirectory(SourceDirectory):
        def snapshot(self):
            # Reuse the metadata schema, explicitly identify this as synthetic data.
            root = Path(__file__).resolve().parents[2]
            snapshot = DirectorySnapshot.model_validate_json(
                (root / "config/source-directory/curated-sources-v0.1.json").read_bytes()
            )
            source = snapshot.sources[0].model_copy(
                update={
                    "source_id": "synthetic-measurement",
                    "name": "Synthetic measurement source",
                    "url": HttpUrl("https://source.example/measurement"),
                    "use_for": "Unpaid measurement control-path fixture",
                    "caution": "Synthetic metadata; no live relevance claim",
                    "provenance_ref": "UNPAID_FIXTURE_ONLY",
                }
            )
            return DirectorySnapshot(sources=(source,), provenance_ref="UNPAID_FIXTURE_ONLY")

    return SyntheticDirectory()


class SequenceResearchModel(ResearchModel):
    """Explicit known synthetic usage for the sequence-finance regression."""

    async def generate(self, request, output_type):
        response = await super().generate(request, output_type)
        return response.model_copy(
            update={"usage": ModelUsage(input_tokens=100, output_tokens=100)}
        )


def application(
    dsn,
    mode="supported",
    *,
    dapr_host=None,
    model_factory=None,
    tools_factory=None,
    provider_name="test",
    model_name="test",
    input_token_price_usd=0,
    output_token_price_usd=0,
    precreated_tables=False,
    tool_allocation=None,
):
    database = Database(dsn)
    database.test_tables_precreated = precreated_tables
    authorization = Authorization()
    model = (
        model_factory
        or (SequenceResearchModel if mode == "brief-correction-sequence" else ResearchModel)
    )(database, mode)
    app = compose_durable(
        database=database,
        dapr_host=dapr_host or os.environ.get("PIB_TEST_DAPR_HOST", "127.0.0.1"),
        model=model,
        authorization=authorization,
        versions=deployed_versions(provider_name, model_name),
        telemetry=PostgresTelemetry(dsn),
        input_token_price_usd=input_token_price_usd,
        output_token_price_usd=output_token_price_usd,
    )
    program = ResearchProgram(
        program_ref="synthetic-integrated-" + mode,
        approval_ref="TEST_ONLY_NOT_PAID_APPROVAL",
        approved_budget_usd=30,
        uat_reserve_usd=6,
        expires_at=datetime(2030, 1, 1, tzinfo=UTC),
        model_provider=provider_name,
        model=model_name,
        input_token_price_usd=0.000002,
        output_token_price_usd=0.00001,
        tariff_ref="synthetic-tariff",
        provider_rights_ref="synthetic-discovery",
        source_policy_ref="synthetic-source",
        brief_composition_approval_ref="UNPAID_FIXTURE_ONLY" if mode.startswith("brief-") else None,
        attention_approval_ref="UNPAID_ATTENTION_FIXTURE"
        if mode
        in {
            "brief-attention",
            "brief-attention-world",
            "brief-correction-attention-world",
            "brief-attention-correction-world",
            "brief-attention-correction-reject",
            "brief-attention-correction-resource",
            "brief-attention-unrenderable",
            "brief-attention-rights",
            "brief-attention-rights-repeat",
        }
        else None,
        recurring_approval_ref="UNPAID_RECURRING_FIXTURE"
        if mode in {"brief-recurring", "brief-world-recurring", "brief-demo-recurring"}
        else None,
        world_knowledge_approval_ref="UNPAID_WORLD_FIXTURE"
        if mode
        in {
            "brief-world",
            "brief-world-recurring",
            "brief-attention-world",
            "brief-correction-attention-world",
            "brief-attention-correction-world",
        }
        else None,
        limits=ResourceLimits.model_validate_json(
            Path("config/research-e2e-diagnostic-v0.1.limits.json").read_text(encoding="utf-8")
        )
        if os.environ.get("PIB_TEST_RESEARCH_DIAGNOSTIC_PROFILE") == "1"
        else ResourceLimits(
            max_steps=16,
            max_model_calls=16,
            max_tool_calls=12,
            max_attempts=1,
            max_total_tokens=200000,
            max_output_tokens=7000,
            max_cost_usd=2,
        ),
    )
    if mode == "brief-attention-correction-resource":
        program = program.model_copy(
            update={"limits": program.limits.model_copy(update={"max_model_calls": 12})}
        )
    if mode == "brief-correction-sequence":
        from pib.model.capacity import OutputCapacityPolicy

        program = program.model_copy(
            update={
                "limits": program.limits.model_copy(
                    update={
                        "max_total_tokens": 500000,
                        "max_model_calls": 24,
                        "max_steps": 4,
                        "output_capacity_policy": OutputCapacityPolicy(),
                    }
                )
            }
        )
    if mode == "brief-correction-last-step":
        program = program.model_copy(
            update={"limits": program.limits.model_copy(update={"max_steps": 4})}
        )
    if mode == "brief-gap-baseline":
        from pib.agents.research.specializations import default_specialization_catalog
        from pib.bootstrap import research_execution as gap_module

        original_input_bytes = gap_module.input_bytes

        def controlled_gap_capacity(request, output_type):
            value = json.loads(request.input_json)
            if value.get("gap_recovery") is not None and request.operation_ref.endswith(":decide"):
                return 240001  # Synthetic unpaid admission refusal, never a provider failure.
            return original_input_bytes(request, output_type)

        gap_module.input_bytes = controlled_gap_capacity
        catalog = default_specialization_catalog()
        grants = catalog.registered_skill_ids(
            responsibility="understand-world", task_scope="investigation"
        )
        program = program.model_copy(
            update={
                "specialization_skill_ids": tuple(grants),
                "limits": program.limits.model_copy(
                    update={"max_model_calls": 32, "max_steps": 24}
                ),
            }
        )
    if tool_allocation is not None:
        program = program.model_copy(
            update={
                "tool_allocation": tool_allocation,
                "limits": program.limits.model_copy(
                    update={
                        "max_tool_calls": tool_allocation.initial_tool_calls
                        + tool_allocation.recovery_tool_calls
                    }
                ),
            }
        )
    versions = research_versions(program)
    if mode == "brief-attention-correction-resource":
        # Retain the legacy 12-call resource witness. Current audit/reference
        # repair envelopes reserve more finishing calls before investigation.
        versions = versions.model_copy(
            update={
                "capability_versions": {
                    key: value
                    for key, value in versions.capability_versions.items()
                    if key not in {"research-review-audit-repair", "research-reference-repair"}
                }
            }
        )
    sessions = PostgresResearchSessions(database)
    # Test and worker processes share current persisted Admin state, default OFF.
    capabilities = PostgresCapabilities(database)
    operations = PostgresRuntimeRepository(database, versions)
    tools = (tools_factory or RightsTools)(database, sessions, mode)
    service = RuntimeService(
        trace_service=execution_trace_service(database),
        repository=operations,
        execution=(
            execution := ResearchExecution(
                source_directory=fixture_source_directory(mode),
                model=model,
                operations=operations,
                sessions=sessions,
                artifacts=sessions.artifacts,
                canonical=PostgresCanonicalIntentRepository(database),
                authorization=authorization,
                tools=tools,
                telemetry=app.telemetry,
                demo_cadence=mode == "brief-demo-recurring",
                tracking=PostgresTrackingRepository(database),
                history=PostgresConversationHistory(database),
                capabilities=capabilities,
            )
        ),
        authorization=authorization,
        telemetry=app.telemetry,
    )
    app.runtime.register_execution_service(versions.agent_definition, service)
    research = ResearchApplicationService(
        tracking=PostgresTrackingRepository(database),
        canonical=PostgresCanonicalIntentRepository(database),
        sessions=sessions,
        orchestrator=ApplicationOrchestrator(app.runtime, versions),
        authorization=authorization,
        rights=tools,
        program=program,
        versions=versions,
        capabilities=capabilities,
        demo_source_root=Path("synthetic-demo-source") if mode == "brief-demo-recurring" else None,
        briefs=BriefApplicationService(
            PostgresTrackingRepository(database),
            PostgresFinalBriefs(database),
            authorization,
            tools,
        )
        if mode.startswith("brief-")
        else None,
        final_briefs=PostgresFinalBriefs(database) if mode.startswith("brief-") else None,
    )
    execution.research_history = ResearchHistory(research, sessions)
    if mode == "inspection-denial-guard":
        from pib.application.research_capabilities import research_capability_snapshot

        research.research_capabilities = research_capability_snapshot(inspection_denial_guard=True)
    if mode.startswith("isolation-") or mode in {
        "partial-gap-v2",
        "brief-reader",
        "brief-correction-context",
        "brief-correction-sequence",
        "quote-partial",
        "quote-correction-partial",
    }:
        from pib.application.research_capabilities import research_capability_snapshot

        # Existing synthetic source adapter is intentionally the legacy format
        # cohort; this case isolates the new recovery pin over the same Runtime.
        research.research_capabilities = research_capability_snapshot(
            inspection_feedback=False,
            html_selection=False,
            pdf_inspection=False,
        )
        if mode == "brief-correction-sequence":
            research.research_capabilities["versions"]["research-sequence-feasibility"] = "v0.1"

    if "attention-rights" in mode:
        from pib.application.research_capabilities import research_capability_snapshot

        research.research_capabilities = research_capability_snapshot()
    if mode in {
        "brief-attention",
        "brief-attention-world",
        "brief-correction-attention-world",
        "brief-attention-correction-world",
        "brief-attention-correction-reject",
        "brief-attention-correction-resource",
        "brief-attention-unrenderable",
        "brief-attention-rights",
        "brief-attention-rights-repeat",
    }:
        from pib.adapters.postgres.attention import PostgresAttentionRepository
        from pib.application.attention import AttentionIntelligence

        execution.attention = research.attention = AttentionIntelligence(
            PostgresAttentionRepository(database), authorization, tools, capabilities=capabilities
        )
        research.briefs.attention = research.attention
    if mode in {
        "brief-world",
        "brief-world-recurring",
        "brief-attention-world",
        "brief-correction-attention-world",
        "brief-attention-correction-world",
    }:
        execution.world_knowledge = research.world_knowledge = WorldKnowledge(
            PostgresWorldRepository(database), authorization, tools, capabilities=capabilities
        )
        research.briefs.world_knowledge = research.world_knowledge
        if research.attention:
            research.attention.world = research.world_knowledge
    return app, research, program


async def install(app, program):
    body = program.model_dump(mode="json")
    async with app.database.transaction() as cx:
        await cx.execute(
            "INSERT INTO pii.research_programs(program_ref,fingerprint,body) VALUES(%s,%s,%s) "
            "ON CONFLICT DO NOTHING",
            (program.program_ref, fingerprint(body), Jsonb(body)),
        )


def main(application_factory=application):
    app, _, _ = application_factory(
        os.environ["PIB_TEST_POSTGRES_DSN"], os.environ.get("PIB_TEST_RESEARCH_CASE", "supported")
    )
    app.runtime.start_worker()
    Path(os.environ["PIB_TEST_WORKER_READY"]).write_text("ready", encoding="utf-8")
    while True:
        with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:
            runner.run(app.runtime.reconcile())
        time.sleep(0.2)


if __name__ == "__main__":
    main()
