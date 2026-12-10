"""Owner-authorized product commands and truthful research read projections."""

import re
from collections.abc import Awaitable, Callable
from pathlib import Path
from typing import Any, Protocol

from pydantic import JsonValue, ValidationError

from pib.application.attention import AttentionIntelligence
from pib.application.capabilities import CapabilityReader, DisabledCapabilities
from pib.application.models import ProductError, TrackingRecord
from pib.application.orchestration.service import ApplicationOrchestrator
from pib.application.ports import TrackingRepository
from pib.application.research_capabilities import component_versions
from pib.application.services.briefs import BriefApplicationService
from pib.application.world import WorldKnowledge
from pib.core.errors import ErrorCategory, PortError
from pib.core.final_brief import FinalBriefContent
from pib.core.fulfilment import DEMO_FULFILMENT_RESPONSE_VERSION, DEMO_FULFILMENT_VERSION
from pib.core.research import CanonicalIntentLink
from pib.core.snapshots import ResearchSourceBinding
from pib.core.types import VersionEnvelope
from pib.identity.models import AuthorizationRequest, Principal
from pib.identity.ports import AuthorizationPort
from pib.memory.research_privacy import contains_research_secret_or_payment_data
from pib.memory.source_passages import (
    brief_narrative,
    contains_source_passage,
    passage_safe_projection,
    research_narrative,
    restricted_passages,
)
from pib.persistence.ports import CanonicalIntentRepository
from pib.persistence.research import ResearchAdmission
from pib.persistence.research_execution import (
    ResearchFinancialStatus,
    ResearchLaunch,
    ResearchProgram,
    ResearchTokenCapacity,
    utc_now,
)
from pib.runtime.models import StartRequest
from pib.runtime.policy import fingerprint

# Owner-only diagnostic release of retained source excerpts for offline evaluation.
# Display rights stay unchanged elsewhere: docs/development/workbench-evaluation-excerpts.md
EVALUATION_EXCERPTS_VERSION = "workbench-evaluation-excerpts-v0.1"


def research_start_fingerprint(
    principal: Principal,
    identity: str,
    canonical_ref: str,
    canonical_version: int,
    token: str,
    versions: VersionEnvelope,
    *,
    execution_key: str | None = None,
    purpose: str = "research",
    rerun_of: str | None = None,
) -> str:
    return fingerprint(
        [
            principal.model_dump(mode="json"),
            identity,
            canonical_ref,
            canonical_version,
            token,
            *(["recurring", execution_key, purpose] if execution_key else []),
            *(["explicit-rerun", rerun_of, versions.model_dump(mode="json")] if rerun_of else []),
        ]
    )


PROGRESS_KINDS = frozenset(
    {
        "research.checkpoint_resumed",
        "research.decision",
        "research.search",
        "research.inspect",
        "evaluation.started",
        "evaluation.completed",
        "research.gap-recovery.admission",
        "research.correction.admission",
        "publication.decision",
        "brief.composition.started",
        "brief.composition.completed",
        "brief.publication.completed",
    }
)
PROGRESS_OPERATION = re.compile(r"propose|review|brief:(?:compose|fidelity):\d+")


def review_report_projection(
    view: dict[str, Any],
    events: tuple[dict[str, Any], ...],
    composition: dict[str, Any] | None,
    *,
    attention_enabled: bool,
    composition_enabled: bool,
    attention_findings: list[str] | None = None,
) -> list[dict[str, Any]]:
    """Project only verdicts and structured findings, never private review prose."""
    research: list[dict[str, Any]] = []
    attention: list[dict[str, Any]] = []
    fidelity: list[dict[str, Any]] = []
    publication: list[dict[str, Any]] = []
    for event in events:
        kind, data = event.get("kind"), event.get("data", {})
        if kind == "evaluation.completed" and data.get("verdict") in {
            "ACCEPT",
            "QUALIFY",
            "REJECT",
        }:
            research.append(
                {
                    "checkpoint": "Research Review",
                    "verdict": data["verdict"],
                    "withheld": data.get("disposition") == "WITHHELD",
                    "findings": [
                        issue["severity"]
                        for issue in data.get("issues", ())
                        if issue.get("severity") in {"MINOR", "MATERIAL", "CRITICAL"}
                    ],
                }
            )
        elif kind == "research.correction.admission" and research:
            research[-1]["correction"] = (
                "ADMITTED" if data.get("reason") == "ADMITTED" else "UNAVAILABLE"
            )
        elif kind == "research.remedy.acquisition-admission" and research:
            research[-1]["correction"] = "ADMITTED"
        elif kind == "research.remedy.closed" and research:
            research[-1]["correction"] = "CLOSED"
        elif kind in {
            "attention.correction.requested",
            "attention.correction.declined",
            "attention.correction.failed",
        }:
            # A declined correction can follow the same original objection.
            if kind != "attention.correction.declined" or not attention:
                attention.append(
                    {
                        "checkpoint": "Attention Review",
                        "verdict": "WITHHELD",
                        "findings": data["categories"],
                    }
                )
            if kind == "attention.correction.requested":
                attention[-1]["correction"] = "REQUESTED"
            elif kind == "attention.correction.declined":
                attention[-1]["correction"] = "UNAVAILABLE"
        elif kind == "brief.publication.completed":
            publication = [{"checkpoint": "Final publication", "verdict": data["disposition"]}]
        elif kind == "attention.failed" and not attention:
            attention.append({"checkpoint": "Attention Review", "verdict": "FAILED"})
        elif kind == "brief.composition.failed":
            fidelity.append({"checkpoint": "Final Brief Fidelity", "verdict": "NOT_OBSERVED"})
    if attention_findings is not None:
        attention.append(
            {"checkpoint": "Attention Review", "verdict": "ACCEPT", "findings": attention_findings}
        )
    for attempt in (composition or {}).get("attempts", ()):
        review = attempt.get("fidelity")
        if review:
            fidelity.append(
                {
                    "checkpoint": "Final Brief Fidelity",
                    "verdict": review["verdict"],
                    "withheld": any(item["severity"] != "MINOR" for item in review["objections"]),
                    "findings": [item["category"] for item in review["objections"]],
                }
            )
    if (
        not publication
        and composition_enabled
        and (view["publication"]["disposition"] == "WITHHELD" or view.get("publication_stopped_at"))
    ):
        publication = [{"checkpoint": "Final publication", "verdict": "WITHHELD"}]
    return [
        *(research or [{"checkpoint": "Research Review", "verdict": "NOT_REACHED"}]),
        *(
            attention
            or [
                {
                    "checkpoint": "Attention Review",
                    "verdict": "NOT_REACHED" if attention_enabled else "NOT_ENABLED",
                }
            ]
        ),
        *(
            fidelity
            or [
                {
                    "checkpoint": "Final Brief Fidelity",
                    "verdict": "NOT_REACHED" if composition_enabled else "NOT_ENABLED",
                }
            ]
        ),
        *(
            publication
            or [
                {
                    "checkpoint": "Final publication",
                    "verdict": "NOT_REACHED" if composition_enabled else "NOT_ENABLED",
                }
            ]
        ),
    ]


def withheld_draft_projection(
    composition: dict[str, Any], passages: tuple[str, ...]
) -> dict[str, JsonValue] | None:
    """Release only the screened prose of the final rejected candidate."""
    attempts = composition.get("attempts")
    if composition.get("disposition") != "WITHHELD" or composition.get("application_veto"):
        return None
    if not attempts:
        return None
    final = attempts[-1]
    if (final.get("fidelity") or {}).get("verdict") != "REJECT":
        return None
    try:
        content = FinalBriefContent.model_validate(final.get("content"))
    except ValidationError:
        return None
    narrative = brief_narrative(content)
    if contains_source_passage(narrative, passages) or contains_research_secret_or_payment_data(
        " ".join(narrative)
    ):
        return None
    return {
        "title": content.title,
        "summary": content.summary.text,
        "findings": [finding.text for finding in content.findings],
        "explanation": [block.text for block in content.explanation],
        "uncertainties": list(content.uncertainties),
        "limitations": list(content.limitations),
        "unresolved_requirements": list(content.unresolved_requirements),
    }


def progress_projection(events: Any) -> list[dict[str, JsonValue]]:
    """Owner-visible step timeline: allow-listed kinds and display fields only.

    Event ``data`` payloads, operation identities, prompts, usage and costs are never
    projected. Finishing-phase model completions are reduced to a short operation
    label (``propose``, ``review``, ``brief:compose:N``, ``brief:fidelity:N``) plus
    latency so owners can follow synthesis, review and brief writing.
    """
    steps: list[dict[str, JsonValue]] = []
    for event in events or ():
        if not isinstance(event, dict):
            continue
        kind = event.get("kind")
        step: dict[str, JsonValue]
        if kind in PROGRESS_KINDS:
            step = {"kind": kind}
            for key in ("actor", "summary", "occurred_at"):
                if isinstance(event.get(key), str):
                    step[key] = event[key]
        elif kind == "operation.completed" and event.get("actor") == "model":
            raw_data = event.get("data")
            data: dict[str, Any] = raw_data if isinstance(raw_data, dict) else {}
            ref = data.get("operation_ref")
            marker = ":research-action:"
            if not isinstance(ref, str) or marker not in ref:
                continue
            operation = ref.split(marker, 1)[1].partition(":")[2]
            if not PROGRESS_OPERATION.fullmatch(operation):
                continue
            step = {"kind": kind, "operation": operation}
            if isinstance(event.get("occurred_at"), str):
                step["occurred_at"] = event["occurred_at"]
            raw_usage = data.get("usage")
            usage: dict[str, Any] = raw_usage if isinstance(raw_usage, dict) else {}
            latency = usage.get("latency_ms")
            if isinstance(latency, int) and not isinstance(latency, bool) and latency >= 0:
                step["latency_ms"] = latency
        else:
            continue
        steps.append(step)
    return steps


class ResearchProductRepository(Protocol):
    async def world_commit_status(self, principal: Principal, run_ref: str) -> str | None: ...

    async def program_ready(self, program: ResearchProgram) -> bool: ...
    async def admit(self, principal: Principal, launch: ResearchLaunch) -> ResearchLaunch: ...
    async def launch(self, principal: Principal, run_ref: str) -> ResearchLaunch | None: ...
    async def latest(
        self, principal: Principal, tracking_id: str, *, on_demand_only: bool = False
    ) -> ResearchLaunch | None: ...
    async def live_record(self, principal: Principal, run_ref: str) -> Any: ...
    async def retained_record(self, principal: Principal, run_ref: str) -> Any: ...
    async def completion(self, principal: Principal, run_ref: str) -> Any: ...
    async def observations(self, principal: Principal, run_ref: str) -> Any: ...
    async def permits(self, principal: Principal, run_ref: str) -> Any: ...
    async def events(self, principal: Principal, run_ref: str) -> Any: ...
    async def runtime_record(self, principal: Principal, run_ref: str) -> Any: ...
    async def financial_status(
        self, principal: Principal, run_ref: str
    ) -> ResearchFinancialStatus: ...


class ResearchReadRights(Protocol):
    def ready(self) -> bool: ...
    async def revalidate_evidence(self, principal: Principal, run_ref: str) -> None: ...


class BriefDiagnostics(Protocol):
    async def composition(self, principal: Principal, run_ref: str) -> dict[str, Any] | None: ...


class ResearchApplicationService:
    external_activity_only: bool = False
    world_knowledge: WorldKnowledge | None = None
    attention: AttentionIntelligence | None = None

    def __init__(
        self,
        *,
        tracking: TrackingRepository,
        canonical: CanonicalIntentRepository,
        sessions: ResearchProductRepository,
        orchestrator: ApplicationOrchestrator,
        authorization: AuthorizationPort,
        rights: ResearchReadRights,
        program: ResearchProgram,
        versions: VersionEnvelope,
        briefs: BriefApplicationService | None = None,
        final_briefs: BriefDiagnostics | None = None,
        capabilities: CapabilityReader | None = None,
        research_capabilities: dict[str, JsonValue] | None = None,
        token_capacity: ResearchTokenCapacity | None = None,
        admission_check: Callable[[Principal], bool] | None = None,
        demo_source_root: Path | None = None,
        required_snapshot_release: str | None = None,
        version_resolver: Callable[[], Awaitable[VersionEnvelope]] | None = None,
    ) -> None:
        if token_capacity is not None:
            token_capacity.limits_for(program)
        self.token_capacity = token_capacity
        self.admission_check = admission_check
        self.demo_source_root = demo_source_root
        self.required_snapshot_release = required_snapshot_release
        self.research_capabilities = research_capabilities
        self.capabilities = capabilities or DisabledCapabilities()
        self.tracking, self.canonical, self.sessions = tracking, canonical, sessions
        self.orchestrator, self.authorization, self.rights = orchestrator, authorization, rights
        self.program, self.versions = program, versions
        self.version_resolver = version_resolver
        self.briefs, self.final_briefs = briefs, final_briefs

    async def current_versions(self) -> VersionEnvelope:
        return await self.version_resolver() if self.version_resolver else self.versions

    def _recovery_versions(self, start: StartRequest) -> dict[str, str]:
        if self.research_capabilities is None:
            return {}
        prospective = start.model_copy(
            update={
                "input": {
                    **start.input,
                    "research_capabilities": self.research_capabilities,
                }
            }
        )
        versions = component_versions(prospective)
        return {
            key: versions[key]
            for key in ("research-quote-source-span", "research-evidence-isolation")
            if versions.get(key) == "v0.1"
        }

    def _rerun_eligible(
        self, launch: ResearchLaunch, runtime: Any, financial: ResearchFinancialStatus
    ) -> bool:
        if (
            runtime is None
            or runtime.snapshot.usage.reserved_cost_usd > 0
            or not financial.all_operations_succeeded
            or not financial.exact_settlement_complete
        ):
            return False
        if runtime.snapshot.status == "COMPLETED":
            return True
        if runtime.snapshot.status != "FAILED":
            return False
        error = runtime.snapshot.error
        if error is None or error.code not in {
            "RESEARCH_OUTPUT_INVALID",
            "PLATFORM_AUTHORIZATION_UNAVAILABLE",
        }:
            return False
        before, after = launch.start.versions, self.versions
        if error.code == "PLATFORM_AUTHORIZATION_UNAVAILABLE":
            return bool(after.capability_versions.get("platform-iam")) and (
                before.capability_versions.get("platform-iam")
                != after.capability_versions.get("platform-iam")
            )
        try:
            previous_components = component_versions(launch.start)
            recovery_versions = self._recovery_versions(launch.start)
        except PortError:
            return False
        if any(
            previous_components.get(key) not in (None, version)
            for key, version in recovery_versions.items()
        ):
            return False
        if any(previous_components.get(key) is None for key in recovery_versions):
            return True
        if any(
            after.capability_versions.get(key)
            and before.capability_versions.get(key) != after.capability_versions.get(key)
            for key in (
                "discovery-metadata",
                "supporting-quote-whitespace",
                "research-review-audit-repair",
                "research-reference-repair",
            )
        ):
            # An explicit owner rerun may test a corrected validation/review boundary.
            # Financial settlement and allowed failure class were checked above;
            # the normal start path still checks current owner/version/rights.
            return True
        if (
            self.program.attention_approval_ref
            and before.capability_versions.get("attention")
            and after.capability_versions.get("attention")
            and any(
                after.capability_versions.get(key)
                and before.capability_versions.get(key) != after.capability_versions.get(key)
                for key in (
                    "attention-correction",
                    "attention-proposal-prompt",
                    "attention-review-prompt",
                    "attention-qualifications",
                    "attention-qualification-prompt",
                    "attention-qualification-review-prompt",
                    "world-attention-boundary",
                    "attention-research-boundary",
                )
            )
        ):
            return True
        return (before.prompt, before.schema_version, before.semantic_policy) != (
            after.prompt,
            after.schema_version,
            after.semantic_policy,
        )

    async def _allowed(self, principal: Principal, action: str, resource: str) -> bool:
        return (
            await self.authorization.authorize(
                AuthorizationRequest(principal=principal, action=action, resource_ref=resource)
            )
        ).allowed

    async def _owned(self, principal: Principal, identity: str) -> TrackingRecord:
        record = await self.tracking.get(principal, identity)
        if record is None:
            raise ProductError("NOT_FOUND")
        return record

    async def available(self, principal: Principal, identity: str) -> bool:
        return (
            self.program.execution_supported
            and (self.admission_check is None or self.admission_check(principal))
            and (self.token_capacity is None or self.token_capacity.expires_at > utc_now())
            and self.rights.ready()
            and await self.sessions.program_ready(self.program)
            and await self._allowed(principal, "pii.research.execute", identity)
        )

    async def current(
        self,
        principal: Principal,
        identity: str,
        *,
        diagnostics: bool = False,
        evaluation_excerpts: bool = False,
    ) -> dict[str, Any]:
        await self._owned(principal, identity)
        if not await self._allowed(principal, "pii.context.read", identity):
            raise ProductError("NOT_FOUND")
        launch = await self.sessions.latest(principal, identity)
        available = await self.available(principal, identity)
        view = (
            await self.read(
                principal,
                identity,
                launch.admission.run_ref,
                diagnostics=diagnostics,
                evaluation_excerpts=evaluation_excerpts,
            )
            if launch
            else None
        )
        source_selection: dict[str, Any] = {}
        if self.demo_source_root is not None:
            on_demand = await self.sessions.latest(principal, identity, on_demand_only=True)
            source_selection = {
                "source_selection": True,
                "on_demand_run_id": on_demand.admission.run_ref if on_demand else None,
            }
        return {
            "available": available,
            "run": view,
            **source_selection,
            **({"briefs_available": True} if self.briefs is not None else {}),
            **(
                {"brief_history": await self.briefs.diagnostic_history(principal, identity)}
                if diagnostics and self.briefs is not None
                else {}
            ),
        }

    async def start(
        self,
        principal: Principal,
        identity: str,
        token: str,
        rerun_of: str | None = None,
        *,
        resume_from: str | None = None,
        execution_key: str | None = None,
        purpose: str = "research",
        source_mode: str | None = None,
        previous_run: str | None = None,
        fulfilment_version: str | None = None,
        expected_versions_fingerprint: str | None = None,
    ) -> dict[str, Any]:
        if self.external_activity_only:
            raise ProductError("UNAVAILABLE")
        assessment_only = bool(
            self.required_snapshot_release
            and purpose == "fulfilment"
            and source_mode is None
            and execution_key is not None
            and fulfilment_version == DEMO_FULFILMENT_VERSION
        )
        if self.required_snapshot_release and source_mode != "SNAPSHOT" and not assessment_only:
            raise ProductError("SNAPSHOT_UNAVAILABLE")
        if resume_from is not None and (rerun_of is not None or execution_key is not None):
            raise ProductError("INVALID_REQUEST")
        if fulfilment_version is not None and (
            fulfilment_version != DEMO_FULFILMENT_VERSION
            or purpose != "fulfilment"
            or execution_key is None
            or self.demo_source_root is None
        ):
            raise ProductError("INVALID_REQUEST")
        if (
            execution_key is not None
            and not assessment_only
            and not (await self.capabilities.current()).enable_recurring_monitoring
        ):
            raise ProductError("RECURRING_MONITORING_DISABLED")
        record = await self._owned(principal, identity)
        if record.edit_token != token or record.state != "saved":
            raise ProductError("CONFLICT")
        if not await self._allowed(principal, "pii.context.read", identity):
            raise ProductError("NOT_FOUND")
        if not await self.available(principal, identity):
            raise ProductError("UNAVAILABLE")
        source_binding = (
            ResearchSourceBinding(mode="SNAPSHOT", release_sha256=self.required_snapshot_release)
            if assessment_only
            else None
        )
        demo_stable = None
        if source_mode is not None:
            if (
                self.demo_source_root is None
                or source_mode not in {"LIVE", "SNAPSHOT"}
                or execution_key is not None
                or rerun_of is not None
            ):
                raise ProductError("INVALID_REQUEST")
            demo_stable = fingerprint(
                [
                    principal.model_dump(mode="json"),
                    identity,
                    record.canonical_ref,
                    record.canonical_version,
                    token,
                    "academic-source-command-v0.1",
                    source_mode,
                    previous_run,
                    *(["resume:" + resume_from] if resume_from else []),
                ]
            )
            recovered = await self.sessions.launch(principal, "res_" + demo_stable[:32])
            if recovered is not None:
                if self.required_snapshot_release and (
                    recovered.admission.source_binding is None
                    or recovered.admission.source_binding.release_sha256
                    != self.required_snapshot_release
                ):
                    raise ProductError("SNAPSHOT_UNAVAILABLE")
                if (
                    await self.sessions.runtime_record(principal, recovered.admission.run_ref)
                    is None
                ):
                    await self.orchestrator.start_research(recovered.start)
                return await self.read(principal, identity, recovered.admission.run_ref)
            latest = await self.sessions.latest(principal, identity, on_demand_only=True)
            if previous_run != (latest.admission.run_ref if latest else None):
                raise ProductError("CONFLICT")
            if latest:
                runtime = await self.sessions.runtime_record(principal, latest.admission.run_ref)
                if runtime is None or runtime.snapshot.status not in {
                    "COMPLETED",
                    "FAILED",
                    "CANCELLED",
                }:
                    raise ProductError("CONFLICT")
                financial = await self.sessions.financial_status(
                    principal, latest.admission.run_ref
                )
                if financial.unsettled_operation_count > 0:
                    raise ProductError("CONFLICT")
            release = None
            if source_mode == "SNAPSHOT":
                from pib.snapshots import SnapshotLibrary

                try:
                    library = SnapshotLibrary.active(self.demo_source_root)
                    library.validate()
                    release = library.digest
                except (OSError, ValueError):
                    raise ProductError("SNAPSHOT_UNAVAILABLE") from None
                if self.required_snapshot_release and release != self.required_snapshot_release:
                    raise ProductError("SNAPSHOT_UNAVAILABLE")
            source_binding = ResearchSourceBinding(mode=source_mode, release_sha256=release)
        prior = (
            await self.sessions.latest(principal, identity, on_demand_only=True)
            if rerun_of is None
            and resume_from is None
            and execution_key is None
            and source_mode is None
            else None
        )
        resume_checkpoint: dict[str, Any] | None = None
        resume_sources: list[tuple[Any, Any]] = []
        if resume_from is not None:
            from datetime import UTC, datetime

            predecessor = await self.sessions.launch(principal, resume_from)
            if predecessor is None or predecessor.admission.tracking_ref != identity:
                raise ProductError("NOT_FOUND")
            if (
                predecessor.admission.expected_edit_token != token
                or predecessor.admission.intent.canonical_ref != record.canonical_ref
                or predecessor.admission.intent.canonical_version != record.canonical_version
            ):
                raise ProductError("CONFLICT")
            await self.sessions.live_record(principal, resume_from)
            await self.rights.revalidate_evidence(principal, resume_from)
            prior_runtime = await self.sessions.runtime_record(principal, resume_from)
            financial = await self.sessions.financial_status(principal, resume_from)
            if (
                prior_runtime is None
                or prior_runtime.snapshot.status != "FAILED"
                or financial.unsettled_operation_count > 0
                or int(prior_runtime.working_state.get("iteration", 0)) <= 0
            ):
                raise ProductError("CONFLICT")
            if self.demo_source_root is None and not self._rerun_eligible(
                predecessor, prior_runtime, financial
            ):
                raise ProductError("CONFLICT")
            now = datetime.now(UTC)
            prior_obs = await self.sessions.observations(principal, resume_from)
            prior_permits = {
                p.observation_ref: p for p in await self.sessions.permits(principal, resume_from)
            }
            valid_obs_refs: set[str] = set()
            for obs in prior_obs:
                permit = prior_permits.get(obs.observation_ref)
                if permit is not None and permit.expires_at > now:
                    resume_sources.append((obs, permit))
                    valid_obs_refs.add(obs.observation_ref)
            ws = prior_runtime.working_state
            resume_checkpoint = {
                "iteration": int(ws.get("iteration", 0)),
                "review_attempts": 0,
                "candidates": list(ws.get("candidates", ())),
                "history": list(ws.get("history", ())),
                "observation_refs": [
                    ref for ref in ws.get("observation_refs", ()) if ref in valid_obs_refs
                ],
                "inspection_windows": list(ws.get("inspection_windows", ())),
                "objections": list(ws.get("objections", ())),
            }
            if "selected_specializations" in ws:
                resume_checkpoint["selected_specializations"] = list(
                    ws.get("selected_specializations", ())
                )
        if rerun_of is not None:
            predecessor = await self.sessions.launch(principal, rerun_of)
            if predecessor is None or predecessor.admission.tracking_ref != identity:
                raise ProductError("NOT_FOUND")
            if (
                predecessor.admission.expected_edit_token != token
                or predecessor.admission.intent.canonical_ref != record.canonical_ref
                or predecessor.admission.intent.canonical_version != record.canonical_version
            ):
                raise ProductError("CONFLICT")
            await self.sessions.live_record(principal, rerun_of)
            await self.rights.revalidate_evidence(principal, rerun_of)
            prior_runtime = await self.sessions.runtime_record(principal, rerun_of)
            financial = await self.sessions.financial_status(principal, rerun_of)
            if not self._rerun_eligible(predecessor, prior_runtime, financial):
                raise ProductError("CONFLICT")
        if prior:
            await self.sessions.live_record(principal, prior.admission.run_ref)
            await self.rights.revalidate_evidence(principal, prior.admission.run_ref)
            # Recover an immutable lost START acknowledgement; no fresh identity.
            existing = await self.sessions.runtime_record(principal, prior.admission.run_ref)
            if existing is None:
                await self.orchestrator.start_research(prior.start)
            return await self.read(principal, identity, prior.admission.run_ref)
        if record.canonical_ref is None or record.canonical_version is None:
            raise ProductError("CONFLICT")
        conversation = str(record.start.input["conversation_id"])
        intent = await self.canonical.get_version(principal, conversation, record.canonical_version)
        if intent is None or intent.canonical_ref != record.canonical_ref:
            raise ProductError("NOT_FOUND")
        stable = demo_stable or research_start_fingerprint(
            principal,
            identity,
            record.canonical_ref,
            record.canonical_version,
            token,
            self.versions,
            execution_key=execution_key,
            purpose=purpose,
            rerun_of=rerun_of or (f"resume:{resume_from}" if resume_from else None),
        )
        run_ref, runtime_ref = "res_" + stable[:32], "research-runtime:" + stable
        admission = ResearchAdmission(
            source_binding=source_binding,
            previous_run=previous_run,
            run_ref=run_ref,
            tracking_ref=identity,
            intent=CanonicalIntentLink(
                canonical_ref=record.canonical_ref, canonical_version=record.canonical_version
            ),
            expected_edit_token=token,
            runtime_run_ref=runtime_ref,
            idempotency_key="research:" + stable,
        )
        recovered = await self.sessions.launch(principal, run_ref)
        if recovered is not None:
            if (
                rerun_of is not None
                and recovered.start.input.get("research_capabilities") != self.research_capabilities
            ):
                raise ProductError("CONFLICT")
            if await self.sessions.runtime_record(principal, run_ref) is None:
                await self.orchestrator.start_research(recovered.start)
            return await self.read(principal, identity, run_ref)
        versions = await self.current_versions()
        if expected_versions_fingerprint is not None and expected_versions_fingerprint != (
            fingerprint(versions.model_dump(mode="json"))
        ):
            raise ProductError("CONFLICT")
        capability_settings = await self.capabilities.current()
        admitted_settings = capability_settings.model_dump(mode="json")
        if self.demo_source_root is None:
            admitted_settings.pop("continue_after_review_rejection", None)
        start = StartRequest(
            agent_run_id=runtime_ref,
            principal=principal,
            agent_definition=versions.agent_definition,
            idempotency_key=admission.idempotency_key,
            input={
                **(
                    {
                        "source_binding": source_binding.model_dump(mode="json"),
                        "previous_run": previous_run,
                    }
                    if source_binding
                    else {}
                ),
                "run_ref": run_ref,
                "admin_capabilities": admitted_settings,
                **(
                    {"research_capabilities": self.research_capabilities}
                    if self.research_capabilities is not None
                    else {}
                ),
                "tracking_ref": identity,
                "conversation_id": conversation,
                "canonical_ref": record.canonical_ref,
                "canonical_version": record.canonical_version,
                **(
                    {
                        "research_token_capacity": self.token_capacity.model_dump(mode="json"),
                        "research_token_capacity_fingerprint": fingerprint(
                            self.token_capacity.model_dump(mode="json")
                        ),
                    }
                    if self.token_capacity is not None
                    else {}
                ),
                **({"execution_key": execution_key, "purpose": purpose} if execution_key else {}),
                **(
                    {
                        "fulfilment_version": fulfilment_version,
                        "fulfilment_response_version": DEMO_FULFILMENT_RESPONSE_VERSION,
                    }
                    if fulfilment_version
                    else {}
                ),
                **({"rerun_of": rerun_of} if rerun_of is not None else {}),
                **(
                    {"resume_from": resume_from, "resume_checkpoint": resume_checkpoint}
                    if resume_from is not None and resume_checkpoint is not None
                    else {}
                ),
            },
            versions=versions,
            limits=self.token_capacity.limits_for(self.program)
            if self.token_capacity is not None
            else self.program.limits,
        )
        launch = await self.sessions.admit(
            principal,
            ResearchLaunch(
                admission=admission,
                start=start,
                program=self.program,
            ),
        )
        store_source = getattr(self.sessions, "store_source", None)
        if store_source is not None:
            for obs, permit in resume_sources:
                await store_source(principal, run_ref, obs, permit)
        if rerun_of is not None and launch.start.input.get("research_capabilities") != (
            self.research_capabilities
        ):
            raise ProductError("CONFLICT")
        existing = await self.sessions.runtime_record(principal, run_ref)
        if existing is None:
            await self.orchestrator.start_research(launch.start)
        return await self.read(principal, identity, run_ref)

    async def read(
        self,
        principal: Principal,
        identity: str,
        run_ref: str,
        *,
        diagnostics: bool = False,
        evaluation_excerpts: bool = False,
    ) -> dict[str, Any]:
        """Owner read. `evaluation_excerpts` needs `diagnostics` and restores only the
        retained observation excerpts after the passage-safe projection; every other
        field, and every non-diagnostic read, keeps the source-passage release policy."""
        if evaluation_excerpts and not diagnostics:
            raise ProductError("NOT_FOUND")
        record = await self._owned(principal, identity)
        if not await self._allowed(principal, "pii.context.read", identity):
            raise ProductError("NOT_FOUND")
        launch = await self.sessions.launch(principal, run_ref)
        if (
            launch is None
            or launch.admission.tracking_ref != identity
            or launch.focused_scope is not None
        ):
            raise ProductError("NOT_FOUND")
        runtime = await self.sessions.runtime_record(principal, run_ref)
        usage = (
            runtime.snapshot.usage.model_dump(mode="json")
            if runtime
            else {
                "cost_usd": 0,
                "reserved_cost_usd": 0,
                "model_calls": 0,
                "tool_calls": 0,
                "input_tokens": 0,
                "output_tokens": 0,
            }
        )
        view: dict[str, Any] = {
            **(
                {"source_binding": launch.admission.source_binding.model_dump(mode="json")}
                if launch.admission.source_binding
                else {}
            ),
            "run_id": run_ref,
            "rerun_of": launch.start.input.get("rerun_of"),
            "scheduled": bool(launch.start.input.get("execution_key"))
            and launch.start.input.get("purpose") != "fulfilment",
            "versions": launch.start.versions.model_dump(mode="json"),
            "retention_until": launch.program.expires_at.isoformat(),
            "canonical_ref": launch.admission.intent.canonical_ref,
            "canonical_version": launch.admission.intent.canonical_version,
            "usage": usage,
            "rerun_eligible": False,
            "status": "QUEUED"
            if runtime is None or runtime.snapshot.status == "CREATED"
            else runtime.snapshot.status,
            "observations": [],
            "events": [],
            "outcome": None,
            "briefing": None,
            "evaluation": None,
            "publication": {
                "eligible": False,
                "disposition": "NOT_EVALUATED",
                "reason": "Independent evaluation has not completed.",
            },
            "started_at": runtime.created_at.isoformat() if runtime else None,
            "completed_at": runtime.updated_at.isoformat()
            if runtime and runtime.snapshot.status in {"COMPLETED", "FAILED", "CANCELLED"}
            else None,
        }
        if diagnostics and runtime:
            view["historical_context_refs"] = runtime.working_state.get("historical_refs", [])
            view["execution_key"] = launch.start.input.get("execution_key")
            view["purpose"] = launch.start.input.get("purpose", "research")
            view["runtime_error"] = (
                runtime.snapshot.error.model_dump(mode="json") if runtime.snapshot.error else None
            )
        if runtime and runtime.snapshot.dependency_wait:
            view["waiting_for_authority"] = True
            view["retry_at"] = runtime.snapshot.dependency_wait.not_before.isoformat()
        if (
            record.canonical_ref != launch.admission.intent.canonical_ref
            or record.canonical_version != launch.admission.intent.canonical_version
            or record.edit_token != launch.admission.expected_edit_token
            or record.state != "saved"
        ):
            view["status"] = "SUPERSEDED"
            view["publication"] = {
                "eligible": False,
                "disposition": "WITHHELD",
                "reason": "This research belongs to an earlier intent version.",
            }
            return view
        execution_allowed = await self._allowed(principal, "pii.research.execute", identity)
        withheld_receipt = None
        withheld_draft = None
        try:
            await self.sessions.retained_record(principal, run_ref)
            if not self.rights.ready() or not await self.sessions.program_ready(launch.program):
                raise ProductError("UNAVAILABLE")
            await self.rights.revalidate_evidence(principal, run_ref)
            if self.world_knowledge:
                await self.world_knowledge.revalidate_run(principal, run_ref)
            financial = await self.sessions.financial_status(principal, run_ref)
            if self.demo_source_root is not None:
                view["demo_again_eligible"] = bool(
                    runtime
                    and runtime.snapshot.status in {"COMPLETED", "FAILED", "CANCELLED"}
                    and execution_allowed
                )
            usage.update(
                programme_actual_cost_usd=financial.actual_cost_usd,
                programme_unresolved_cost_usd=financial.unresolved_cost_usd,
                programme_unsettled_operation_count=financial.unsettled_operation_count,
            )
            view["rerun_eligible"] = (
                execution_allowed
                and await self.sessions.program_ready(self.program)
                and self._rerun_eligible(launch, runtime, financial)
            )
            completed_steps = int(runtime.working_state.get("iteration", 0)) if runtime else 0
            view["completed_steps"] = completed_steps
            view["resumed_from"] = launch.start.input.get("resume_from")
            view["resume_eligible"] = bool(
                runtime
                and runtime.snapshot.status == "FAILED"
                and completed_steps > 0
                and financial.unsettled_operation_count == 0
                and execution_allowed
                and (view["rerun_eligible"] or view.get("demo_again_eligible"))
            )
            completion = await self.sessions.completion(principal, run_ref)
            sources = await self.sessions.observations(principal, run_ref)
            permits = {
                permit.observation_ref: permit
                for permit in await self.sessions.permits(principal, run_ref)
            }
            view["retention_until"] = min(
                [launch.program.expires_at, *(permit.expires_at for permit in permits.values())]
            ).isoformat()
            view["observations"] = [
                {
                    "observation_ref": source.observation_ref,
                    "source_url": str(source.source_url),
                    "source_title": source.source_title,
                    **(
                        {"snapshot": source.snapshot.model_dump(mode="json")}
                        if source.snapshot
                        else {}
                    ),
                    "retrieved_at": source.retrieved_at.isoformat(),
                    "attribution_notice": permits[source.observation_ref].attribution_notice
                    if source.observation_ref in permits
                    else None,
                    "license_url": str(permits[source.observation_ref].license_url)
                    if source.observation_ref in permits
                    and permits[source.observation_ref].license_url
                    else None,
                    "source_mapping_url": str(permits[source.observation_ref].source_mapping_url)
                    if source.observation_ref in permits
                    and permits[source.observation_ref].source_mapping_url
                    else None,
                    **(
                        {
                            "acquisition_origin": permits[source.observation_ref].acquisition_origin
                            if source.observation_ref in permits
                            else None
                        }
                        if diagnostics
                        else {}
                    ),
                    **({"excerpt": source.excerpt} if diagnostics else {}),
                }
                for source in sources
            ]
            if completion:
                knowledge = completion.proposal.world_knowledge
                world_status = (
                    await self.sessions.world_commit_status(principal, run_ref)
                    if knowledge
                    else None
                )
                knowledge_blocked = knowledge is not None and world_status != "COMMITTED"
                conflict = world_status == "CONFLICT"
                view["knowledge_commit"] = world_status
                passage_veto = contains_source_passage(
                    research_narrative(completion.proposal),
                    restricted_passages(sources, permits.values()),
                )
                allowed = (
                    completion.disposition != "WITHHELD"
                    and not knowledge_blocked
                    and not passage_veto
                )
                view["publication"] = {
                    "eligible": allowed,
                    "disposition": "PUBLISHED" if allowed else "WITHHELD",
                    "reason": (
                        "The evaluated research is retained as an investigation record. "
                        "Its proposed understanding was not committed; another revision may "
                        "have won. A reconciled result is required before this interpretation "
                        "can be communicated as current. No final brief was published."
                        if conflict
                        else "World commitment is unconfirmed. The interpretation remains "
                        "uncommitted and final publication is withheld."
                        if knowledge_blocked and completion.disposition != "WITHHELD"
                        else completion.review.summary
                    ),
                }
                if passage_veto:
                    view["publication"]["reason"] = (
                        "Source-passage reproduction withheld; "
                        "internal evaluated research is retained."
                    )
                if allowed or diagnostics:
                    view["outcome"] = completion.proposal.outcome.model_dump(mode="json")
                    view["briefing"] = completion.proposal.briefing.model_dump(mode="json")
                    knowledge = completion.proposal.world_knowledge
                    if knowledge:
                        view["knowledge_commit"] = await self.sessions.world_commit_status(
                            principal, run_ref
                        )
                        view["developments"] = [
                            {
                                "title": u.title,
                                "explanation": u.reason,
                                "current": u.understanding if not knowledge_blocked else None,
                                "recorded": u.understanding,
                                "projection_status": "UNCOMMITTED"
                                if knowledge_blocked
                                else "HISTORICAL_COMMITTED",
                                "previous": u.previous_understanding,
                                "understanding_status": u.status,
                                "uncertainty": u.uncertainty,
                                "applicability": u.applicability,
                                "changes": list(u.change_kinds),
                                "time": u.temporal.model_dump(mode="json"),
                                "observed_at": completion.proposal.outcome.evaluated_at.isoformat(),
                                "evidence_refs": list(u.evidence_refs),
                                **(
                                    {
                                        "identity_ref": u.identity_ref,
                                        "kind": u.kind,
                                        "links": [x.model_dump(mode="json") for x in u.links],
                                    }
                                    if diagnostics
                                    else {}
                                ),
                            }
                            for u in knowledge.updates
                            if u.change_kinds or u.kind in {"CHANGE", "EVENT", "SIGNAL"}
                        ]
                        if diagnostics:
                            view["knowledge_proposal"] = knowledge.model_dump(mode="json")
                if diagnostics:
                    review = completion.review
                    view["evaluation"] = {
                        "verdict": review.verdict,
                        "summary": review.summary,
                        "criteria_version": review.assessment_version,
                        "evaluated_at": review.assessed_at.isoformat(),
                        "assessment_ref": review.assessment_ref,
                        "input_fingerprint": review.input_fingerprint,
                        "publication_disposition": completion.disposition,
                        "caveats": list(review.caveats),
                        "issues": [
                            {
                                "severity": "CAVEAT"
                                if issue.severity == "MINOR"
                                else issue.severity,
                                "message": issue.summary,
                                "finding_refs": list(issue.finding_refs),
                                "observation_refs": list(issue.observation_refs),
                            }
                            for issue in review.issues
                        ],
                        "checkpoints": [
                            {
                                "name": item.action_ref,
                                "status": item.assessment,
                                "summary": item.summary,
                                "observation_refs": [],
                            }
                            for item in review.checkpoints
                        ],
                    }
                if self.final_briefs is not None:
                    receipt = await self.final_briefs.composition(principal, run_ref)
                    view["final_brief_status"] = (
                        "WITHHELD"
                        if knowledge_blocked
                        else receipt["disposition"]
                        if receipt
                        else "NOT_COMPOSED"
                    )
                    if receipt and not knowledge_blocked:
                        final_event = next(
                            (
                                e
                                for e in await self.sessions.events(principal, run_ref)
                                if e.get("kind") == "brief.publication.completed"
                            ),
                            None,
                        )
                        if final_event:
                            result = final_event["data"]
                            if result["disposition"] == "WITHHELD":
                                withheld_receipt = receipt
                            view["publication"] = {
                                "eligible": result["disposition"] == "PUBLISHED",
                                "disposition": result["disposition"],
                                "reason": "Final brief durably published after publication gates."
                                if result["disposition"] == "PUBLISHED"
                                else "Final brief withheld: " + result["reason"],
                            }
            if diagnostics:
                view["events"] = list(await self.sessions.events(principal, run_ref))
                correction_admission = next(
                    (
                        event
                        for event in view["events"]
                        if event.get("kind") == "research.correction.admission"
                    ),
                    None,
                )
                if correction_admission is not None:
                    reason = correction_admission["data"]["reason"]
                    if reason == "PRIVACY_WRAPPER_CAPACITY_UNKNOWN":
                        snapshot = launch.start.input.get("research_capabilities")
                        pins = snapshot.get("versions") if isinstance(snapshot, dict) else None
                        if not isinstance(pins, dict) or "research-correction-privacy" not in pins:
                            reason = "PRIVACY_CORRECTION_NOT_ADMITTED"
                    view["correction_admission_reason"] = reason
                if self.final_briefs is not None:
                    view["composition"] = await self.final_briefs.composition(principal, run_ref)
                if self.briefs is not None:
                    history = await self.briefs.list(principal, identity)
                    view["final_publications"] = history["briefs"]
            if runtime and runtime.snapshot.status == "FAILED":
                view["error"] = (
                    "A technical failure stopped this run. "
                    "An uncertain charged operation will not be automatically repeated."
                )
                if completion is not None:
                    events = await self.sessions.events(principal, run_ref)
                    attention_failure = next(
                        (e for e in events if e.get("kind") == "attention.failed"), None
                    )
                    if attention_failure is not None:
                        category = attention_failure.get("data", {}).get("failure_category")
                        view["publication_stopped_at"] = "ATTENTION"
                        if category == "INDEPENDENT_REVIEW_VETO":
                            view["error"] = (
                                "Independent Attention review rejected the communication proposal. "
                                "The reviewed research is retained; no final brief was published."
                            )
                        elif isinstance(category, str) and category.startswith(
                            "ATTENTION_CORRECTION_"
                        ):
                            view["error"] = (
                                "Attention correction could not proceed within the remaining "
                                "resources. The reviewed research is retained; "
                                "no final brief was published."
                            )
            admitted = launch.start.input.get("admin_capabilities")
            if (
                self.demo_source_root is not None
                and isinstance(admitted, dict)
                and admitted.get("continue_after_review_rejection") is True
                and view["status"] in {"COMPLETED", "FAILED"}
            ):
                attention_enabled = "attention-review" in component_versions(launch.start)
                view["review_report"] = review_report_projection(
                    view,
                    tuple(view["events"])
                    if diagnostics
                    else await self.sessions.events(principal, run_ref),
                    receipt if completion is not None and self.final_briefs is not None else None,
                    attention_enabled=attention_enabled,
                    composition_enabled=admitted.get("enable_brief_composition") is True,
                    attention_findings=await self.attention.review_categories(
                        principal, identity, run_ref
                    )
                    if attention_enabled and self.attention is not None
                    else None,
                )
                if (
                    view["status"] == "COMPLETED"
                    and completion is not None
                    and withheld_receipt is not None
                ):
                    withheld_draft = withheld_draft_projection(
                        withheld_receipt,
                        restricted_passages(
                            sources, permits.values(), completion.proposal.assessments
                        ),
                    )
            await self.sessions.retained_record(principal, run_ref)
            await self.rights.revalidate_evidence(principal, run_ref)
            if self.world_knowledge:
                await self.world_knowledge.revalidate_run(principal, run_ref)
        except (PortError, ProductError) as error:
            if (
                isinstance(error, PortError)
                and error.error.category == ErrorCategory.PERSISTENCE_UNAVAILABLE
            ):
                raise
            withheld_draft = None
            view.update(
                status="REVOKED",
                observations=[],
                events=[],
                outcome=None,
                briefing=None,
                evaluation=None,
                developments=[],
                knowledge_proposal=None,
                knowledge_commit=None,
                composition=None,
                publication_stopped_at=None,
            )
            view.pop("review_report", None)
            view["publication"] = {
                "eligible": False,
                "disposition": "WITHHELD",
                "reason": "Research data is unavailable under current rights, "
                "retention or lifecycle controls.",
            }
        latest = await self._owned(principal, identity)
        if latest.edit_token != record.edit_token:
            raise ProductError("CONFLICT")
        if not await self._allowed(principal, "pii.context.read", identity):
            raise ProductError("NOT_FOUND")
        if not diagnostics:
            # Built before the passage projection below so restricted source wording
            # in any step summary is redacted exactly like the rest of the view.
            view["progress"] = progress_projection(await self.sessions.events(principal, run_ref))
        if view.get("observations"):
            citations = [
                {k: v for k, v in item.items() if k != "excerpt"} for item in view["observations"]
            ]
            retained = [item.get("excerpt") for item in view["observations"]]
            view = passage_safe_projection(
                view,
                restricted_passages(sources, permits.values()),
                narrative=research_narrative(completion.proposal) if completion else (),
            )
            for item, citation in zip(view["observations"], citations, strict=True):
                item.update(citation)
            if evaluation_excerpts:
                # Only the retained excerpt leaf is restored; other redactions stand.
                released = 0
                for item, excerpt in zip(view["observations"], retained, strict=True):
                    if excerpt is not None and item.get("excerpt") != excerpt:
                        item["excerpt"] = excerpt
                        released += 1
                view["evaluation_excerpts"] = {
                    "version": EVALUATION_EXCERPTS_VERSION,
                    "released_restricted_excerpts": released,
                    "notice": "Owner diagnostic copy for evaluation only; display rights "
                    "are unchanged and this text must not be republished.",
                }
        if withheld_draft is not None:
            view["withheld_draft"] = withheld_draft
        return view

    async def cancel(self, principal: Principal, identity: str, run_ref: str) -> dict[str, Any]:
        await self._owned(principal, identity)
        launch = await self.sessions.launch(principal, run_ref)
        if (
            launch is None
            or launch.admission.tracking_ref != identity
            or launch.focused_scope is not None
        ):
            raise ProductError("NOT_FOUND")
        if not await self._allowed(principal, "pii.research.execute", identity):
            raise ProductError("NOT_FOUND")
        await self.orchestrator.cancel_research(principal, launch.start.agent_run_id)
        return await self.read(principal, identity, run_ref)
