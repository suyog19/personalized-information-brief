"""Authenticated ASGI ingress and a reconciler in the current monolith."""

import asyncio
import contextlib
import json
import os
from collections.abc import Awaitable, Callable
from pathlib import Path
from typing import TYPE_CHECKING, Any, Protocol

from pib.adapters.postgres.capabilities import PostgresCapabilities

if TYPE_CHECKING:
    from pib.bootstrap.feedback_execution import FeedbackDispatcher

from pydantic import ValidationError

from pib.adapters.model.presentation import (
    ModelIntentPresentationFidelity,
    ModelIntentPresentationRenderer,
)
from pib.adapters.model.provider_control import DatabaseControlledModel
from pib.adapters.platform_iam.authorization import PlatformIAM
from pib.adapters.postgres.canonical_intents import PostgresCanonicalIntentRepository
from pib.adapters.postgres.conversations import PostgresConversations
from pib.adapters.postgres.credential_audit import PostgresCredentialAudit
from pib.adapters.postgres.evidence import PostgresConversationRepository
from pib.adapters.postgres.evidence_lifecycle import PostgresEvidenceLifecycle
from pib.adapters.postgres.fulfilment import PostgresMonitoring
from pib.adapters.postgres.memory import PostgresMemory
from pib.adapters.postgres.operator_controls import PostgresOperatorProviderControls
from pib.adapters.postgres.presentations import PostgresIntentPresentationRepository
from pib.adapters.postgres.tracking import PostgresTrackingRepository
from pib.adapters.postgres.workbench import PostgresConversationHistory
from pib.adapters.secrets.configuration import configured_secret_store
from pib.api.product_api import ProductAPI
from pib.application.fulfilment import FulfilmentService
from pib.application.knowledge_product import KnowledgeProduct
from pib.application.orchestration.projection import FormationProjection
from pib.application.orchestration.service import ApplicationOrchestrator
from pib.application.presentation.service import IntentPresentationService
from pib.application.provider_credentials import ProviderCredentials
from pib.application.services.conversations import ConversationApplicationService
from pib.application.services.tracking import TrackingService
from pib.application.workbench import ResearchWorkbench
from pib.bootstrap.conversation_learning import ConversationLearningDispatcher
from pib.bootstrap.durable_runtime import DurableApplication, production_application
from pib.bootstrap.research import compose_research
from pib.bootstrap.retention import RetentionHousekeeper
from pib.core.errors import ErrorCategory, PortError
from pib.identity.models import Principal
from pib.model.ports import ModelPort
from pib.observability.models import TelemetryEvent
from pib.runtime.models import (
    CancelRequest,
    ResourceLimits,
    ResumeRequest,
    RunRequest,
    StartRequest,
)
from pib.runtime.policy import fail

Message = dict[str, Any]
Receive = Callable[[], Awaitable[Message]]
Send = Callable[[Message], Awaitable[None]]


class Authentication(Protocol):
    async def authenticate(self, bearer_token: str) -> Principal: ...


def product_api(
    application: DurableApplication,
    authentication: Authentication,
    knowledge: KnowledgeProduct | None = None,
    *,
    conversation_funded: bool = False,
) -> ProductAPI:
    from pib.bootstrap.execution_trace import configure_execution_trace, execution_trace_service

    execution_trace = configure_execution_trace(application.database)
    if execution_trace is not None and knowledge is not None:
        execution_trace.restore_check = knowledge.capability.restore_fence.verify
    canonical = PostgresCanonicalIntentRepository(application.database)
    from pib.application.personalization import AuthorizedPersonalization

    research = compose_research(
        application,
        personalization=AuthorizedPersonalization(knowledge.capability) if knowledge else None,
        privacy=knowledge.capability.service.privacy_review if knowledge else None,
        funded_model=application.model if conversation_funded else None,
    )
    monitoring = FulfilmentService(
        PostgresMonitoring(application.database),
        PostgresTrackingRepository(application.database),
        canonical,
        application.service.authorization,
        research,
        capabilities=PostgresCapabilities(application.database),
        demo_cadence=research is not None and research.demo_source_root is not None,
        assessment_only=os.environ.get("PIB_COMPANION_E001_SNAPSHOT_ONLY") == "1",
    )
    configuration = application.repository.deployed_versions
    # Presentation invalidation follows presentation-relevant model identity only.
    # Runtime configuration changes must not regenerate otherwise identical copy.
    configuration_version = configuration.model_provider + ":" + configuration.model
    presentation = IntentPresentationService(
        canonical,
        PostgresIntentPresentationRepository(application.database),
        ModelIntentPresentationRenderer(
            application.model,
            configuration_version=configuration_version,
            input_token_price_usd=application.input_token_price_usd,
            output_token_price_usd=application.output_token_price_usd,
        ),
        ModelIntentPresentationFidelity(
            application.model,
            configuration_version=configuration_version,
            input_token_price_usd=application.input_token_price_usd,
            output_token_price_usd=application.output_token_price_usd,
        ),
        application.telemetry,
        trace_service=execution_trace_service(application.database),
        allow_revision=os.environ.get("PIB_COMPANION_E001_SNAPSHOT_ONLY") != "1",
    )
    from pib.adapters.model.local_acceptance_budget import LocalAcceptanceBudget

    orchestrator = ApplicationOrchestrator(
        application.runtime,
        application.repository.deployed_versions,
        formation_capacity=application.model.output_capacity_policy
        if isinstance(application.model, LocalAcceptanceBudget)
        else None,
    )
    orchestrator.version_resolver = application.repository.version_resolver
    from pib.bootstrap.model_selection import (
        demo_model_allowed,
        selection_scope,
        uses_demo_model_selection,
    )

    async def demo_readiness() -> str | None:
        from pib.adapters.secrets.configuration import credential_configured

        selected = await PostgresOperatorProviderControls(application.database).active()
        if not selected["enabled"] or not selected["model_id"]:
            return "Enable the demo LLM in Administration before creating a request."
        from pib.bootstrap.research import load_research_configuration

        program = load_research_configuration(
            Path(os.environ["PIB_RESEARCH_CONFIGURATION"])
        ).program
        if not conversation_funded and uses_demo_model_selection(program):
            if not demo_model_allowed(
                selected["provider"],
                selected["model_id"],
                program.input_token_price_usd,
                program.output_token_price_usd,
            ):
                return "Select an enabled model within the demo's pricing limits in Administration."
        elif (selected["provider"], selected["model_id"]) != (
            program.model_provider,
            program.model,
        ):
            return (
                f"Select the demo programme's {program.model_provider} / "
                f"{program.model} LLM in Administration."
            )
        if not await credential_configured(selected["provider"]):
            return "Add your own provider API key in Administration before creating a request."
        return None

    from pib.bootstrap.demo_snapshots import academic_snapshot_environment
    from pib.bootstrap.developer_auth import LocalIdentity
    from pib.bootstrap.library import compose_library

    library, library_ingestion, library_answers = compose_library(
        application.database,
        application.telemetry,
        model=application.model,
        configuration_version=configuration_version,
        input_token_price_usd=application.input_token_price_usd,
        output_token_price_usd=application.output_token_price_usd,
        trace_service=execution_trace_service(application.database),
    )

    workbench_tenant = (
        f"local-demo:{authentication.instance}"
        if isinstance(authentication, LocalIdentity) and authentication.email_mode
        else None
    )
    tracking_service = TrackingService(
        PostgresTrackingRepository(application.database),
        orchestrator,
        FormationProjection(
            presentation,
            PostgresConversationRepository(application.database),
            lambda conversation: PostgresMemory(application.database, conversation),
            runtime_records=application.repository,
        ),
        presentation,
        knowledge.capability if knowledge else None,
    )
    from pib.bootstrap.brief_judge import compose_brief_judge

    library_assumptions = None
    if library is not None and library_answers is not None:
        from pib.adapters.postgres.library_assumptions import PostgresAssumptions
        from pib.application.library_assumptions import AssumptionWatch

        library_assumptions = AssumptionWatch(
            PostgresAssumptions(application.database),
            library,
            library_answers,
            application.telemetry,
            tracking=tracking_service,
            briefs=research.briefs if research is not None else None,
        )
    return ProductAPI(
        tracking_service,
        authentication,
        knowledge,
        ResearchWorkbench(
            PostgresTrackingRepository(application.database),
            canonical,
            PostgresConversationHistory(application.database),
            application.service.authorization,
            dev_owners=frozenset(
                Principal(user_id=identity.strip(), tenant_id=workbench_tenant)
                for identity in os.environ.get("PIB_RESEARCH_WORKBENCH_DEV_OWNERS", "").split(",")
                if identity.strip()
            )
            if os.environ.get("PIB_DEPLOYMENT_ENVIRONMENT") == "DEV"
            else frozenset(),
            research=research,
            monitoring=monitoring,
            # Explicit DEV-only opt-in; dev.py passes it only for the localhost demo.
            evaluation_excerpts=os.environ.get("PIB_DEPLOYMENT_ENVIRONMENT") == "DEV"
            and os.environ.get("PIB_RESEARCH_WORKBENCH_EVALUATION_EXCERPTS") == "1",
        ),
        research,
        monitoring,
        conversations=ConversationApplicationService(
            PostgresConversations(application.database),
            research.briefs,
            knowledge.capability.restore_fence,
            canonical,
        )
        if research and research.briefs and knowledge
        else None,
        administration=PostgresOperatorProviderControls(application.database),
        execution_trace=execution_trace,
        trace_service=execution_trace_service(application.database),
        capabilities=PostgresCapabilities(application.database),
        credentials=ProviderCredentials(
            configured_secret_store(), PostgresCredentialAudit(application.database)
        ),
        source_policy=(
            access.service
            if research is not None
            and (access := getattr(research.rights, "source_policy", None)) is not None
            else None
        ),
        request_scope=lambda: selection_scope(
            application.database,
            application.input_token_price_usd,
            application.output_token_price_usd,
        ),
        academic_source_selection=academic_snapshot_environment(),
        library=library,
        library_ingestion=library_ingestion,
        library_answers=library_answers,
        library_assumptions=library_assumptions,
        brief_judge=compose_brief_judge(application.database, research, canonical),
        execution_readiness=demo_readiness
        if isinstance(authentication, LocalIdentity)
        and authentication.email_mode
        and os.environ.get("PIB_DEV_PROVIDERS") == "live"
        else None,
    )


class RuntimeAPI:
    def __init__(
        self,
        application: DurableApplication,
        authentication: Authentication,
        ceilings: ResourceLimits | None = None,
        product: ProductAPI | None = None,
        retention: RetentionHousekeeper | None = None,
        learning: ConversationLearningDispatcher | None = None,
        monitoring_interval_seconds: float = 15,
    ) -> None:
        if not 0 < monitoring_interval_seconds <= 60:
            raise ValueError("bounded monitoring polling interval required")
        self.monitoring_interval_seconds = monitoring_interval_seconds
        self.application = application
        self.authentication = authentication
        self.ceilings = ceilings or ResourceLimits()
        self.worker_initialized = False
        self.product = product
        self.retention = retention
        self.learning = learning
        self.feedback: FeedbackDispatcher | None = None

    async def reconcile_retention(self) -> None:
        while True:
            if self.retention is not None:
                try:
                    await self.retention.sweep()
                except PortError:
                    self.application.telemetry.emit(
                        TelemetryEvent(
                            name="privacy.retention.unavailable",
                            agent_run_id="privacy:retention",
                            trace_ref="privacy:retention",
                            attributes={"outcome": "PENDING"},
                        )
                    )
            await asyncio.sleep(60)

    async def reconcile_library(self) -> None:
        # Local, unpaid document indexing; durable claims survive restarts.
        while True:
            processed = 0
            ingestion = self.product.library_ingestion if self.product is not None else None
            if ingestion is not None:
                try:
                    processed = await ingestion.sweep()
                except Exception:
                    self.application.telemetry.emit(
                        TelemetryEvent(
                            name="library.ingestion.unavailable",
                            agent_run_id="library:reconciler",
                            trace_ref="library:reconciler",
                            attributes={"outcome": "PENDING"},
                        )
                    )
            await asyncio.sleep(0.2 if processed else 2)

    async def reconcile_assumptions(self) -> None:
        # Paid, capped background checks of new briefs against watched statements.
        from pib.application.library_assumptions import SWEEP_SECONDS

        while True:
            await asyncio.sleep(SWEEP_SECONDS)
            watch = self.product.library_assumptions if self.product is not None else None
            if watch is not None:
                try:
                    await watch.sweep()
                except Exception:
                    self.application.telemetry.emit(
                        TelemetryEvent(
                            name="library.assumptions.unavailable",
                            agent_run_id="library:assumptions",
                            trace_ref="library:assumptions",
                            attributes={"outcome": "PENDING"},
                        )
                    )

    async def reconcile(self) -> None:
        while True:
            try:
                await self.application.runtime.reconcile()
            except PortError:
                pass  # accepted commands stay in the PostgreSQL outbox
            if self.product is not None:
                try:
                    await self.product.service.reconcile_removals()
                except PortError:
                    pass  # durable product tombstones retain incomplete cancellation
            if self.retention is not None and self.retention.research is not None:
                try:
                    await self.retention.research.reconcile()
                except PortError:
                    pass  # research revocations remain durable for a later authorized pass
            await asyncio.sleep(1)

    async def reconcile_learning(self) -> None:
        while True:
            if self.learning is not None:
                try:
                    async with self.execution_scope():
                        await self.learning.sweep()
                except Exception:
                    self.learning.diagnostic("learning:reconciler", "UNAVAILABLE")
            if self.feedback is not None:
                try:
                    async with self.execution_scope():
                        await self.feedback.sweep()
                except Exception:
                    self.application.telemetry.emit(
                        TelemetryEvent(
                            name="feedback.dispatch.unavailable",
                            agent_run_id="feedback:reconciler",
                            trace_ref="feedback:reconciler",
                            attributes={"outcome": "PENDING"},
                        )
                    )
            await asyncio.sleep(1)

    async def reconcile_monitoring(self) -> None:
        while True:
            if self.product is not None and self.product.monitoring is not None:
                try:
                    await self.product.monitoring.sweep()
                except Exception:
                    self.application.telemetry.emit(
                        TelemetryEvent(
                            name="fulfilment.reconcile.unavailable",
                            agent_run_id="fulfilment:reconciler",
                            trace_ref="fulfilment:reconciler",
                            attributes={"outcome": "PENDING"},
                        )
                    )  # durable schedules survive an unavailable sweep
            await asyncio.sleep(self.monitoring_interval_seconds)

    async def reconcile_presentations(self) -> None:
        # Paid presentation work must not delay Runtime/removal reconciliation.
        while True:
            if self.product is not None:
                try:
                    if self.product.request_scope is None:
                        await self.product.service.reconcile_presentations()
                    else:
                        async with self.product.request_scope():
                            await self.product.service.reconcile_presentations()
                except PortError:
                    pass
            await asyncio.sleep(1)

    def execution_scope(self) -> contextlib.AbstractAsyncContextManager[None]:
        if self.product is not None and self.product.request_scope is not None:
            return self.product.request_scope()
        return contextlib.nullcontext()

    async def __call__(self, scope: Message, receive: Receive, send: Send) -> None:
        if scope["type"] == "lifespan":
            task: asyncio.Task[None] | None = None
            presentations: asyncio.Task[None] | None = None
            retention: asyncio.Task[None] | None = None
            learning: asyncio.Task[None] | None = None
            monitoring: asyncio.Task[None] | None = None
            library: asyncio.Task[None] | None = None
            assumptions: asyncio.Task[None] | None = None
            try:
                while True:
                    message = await receive()
                    if message["type"] == "lifespan.startup":
                        try:
                            await self.application.database.open()
                            source_policy = getattr(self.product, "source_policy", None)
                            if source_policy is not None:
                                await source_policy.read()
                            self.application.runtime.start_worker()
                            self.worker_initialized = True
                            task = asyncio.create_task(self.reconcile())
                            presentations = asyncio.create_task(self.reconcile_presentations())
                            retention = asyncio.create_task(self.reconcile_retention())
                            monitoring = asyncio.create_task(self.reconcile_monitoring())
                            library = asyncio.create_task(self.reconcile_library())
                            assumptions = asyncio.create_task(self.reconcile_assumptions())
                            if self.learning is not None:
                                learning = asyncio.create_task(self.reconcile_learning())
                        except Exception:
                            await send(
                                {
                                    "type": "lifespan.startup.failed",
                                    "message": "Runtime startup unavailable",
                                }
                            )
                            return
                        await send({"type": "lifespan.startup.complete"})
                    elif message["type"] == "lifespan.shutdown":
                        break
            finally:
                for pending in (
                    assumptions,
                    library,
                    monitoring,
                    learning,
                    retention,
                    presentations,
                    task,
                ):
                    if pending is not None:
                        pending.cancel()
                try:
                    for pending in (
                        assumptions,
                        library,
                        monitoring,
                        learning,
                        retention,
                        presentations,
                        task,
                    ):
                        if pending is not None:
                            with contextlib.suppress(asyncio.CancelledError):
                                await pending
                finally:
                    try:
                        if self.worker_initialized:
                            await asyncio.to_thread(self.application.runtime.stop_worker)
                            self.worker_initialized = False
                    finally:
                        await self.application.database.close()
            await send({"type": "lifespan.shutdown.complete"})
            return
        elif scope["type"] == "http":
            if self.product is not None and scope["path"].startswith("/api/"):
                await self.product(scope, receive, send)
            else:
                await self.http(scope, receive, send)

    async def http(self, scope: Message, receive: Receive, send: Send) -> None:
        code = 200
        result: dict[str, Any] = {}
        try:
            if scope["method"] == "GET" and scope["path"] == "/healthz":
                from pib.bootstrap.local_dev import infrastructure_health

                result = await infrastructure_health(self.application.database)
                result["workflow_worker"] = self.worker_initialized and await asyncio.to_thread(
                    self.application.runtime.worker.wait_for_worker_ready, timeout=0.1
                )
                if not all(result.values()):
                    code = 503
                await send(
                    {
                        "type": "http.response.start",
                        "status": code,
                        "headers": [(b"content-type", b"application/json")],
                    }
                )
                await send({"type": "http.response.body", "body": json.dumps(result).encode()})
                return
            headers = dict(scope.get("headers", []))
            authorization = headers.get(b"authorization", b"").decode("ascii")
            if not authorization.startswith("Bearer ") or len(authorization) > 8192:
                raise fail(ErrorCategory.AUTHORIZATION_DENIED, "BEARER_REQUIRED")
            principal = await self.authentication.authenticate(authorization[7:])
            method, path = scope["method"], scope["path"]
            if method == "GET" and path.startswith("/v0.1/runs/"):
                run_id = path.removeprefix("/v0.1/runs/")
                snapshot = await self.application.runtime.status(
                    RunRequest(
                        agent_run_id=run_id,
                        principal=principal,
                    )
                )
            elif method == "POST" and path in ("/v0.1/runs", "/v0.1/resume", "/v0.1/cancel"):
                body = bytearray()
                async with asyncio.timeout(10):
                    while True:
                        message = await receive()
                        if message["type"] != "http.request":
                            raise ValueError("disconnected request")
                        body.extend(message.get("body", b""))
                        if len(body) > 262144:
                            raise ValueError("request limit")
                        if not message.get("more_body"):
                            break
                value = json.loads(body)
                if not isinstance(value, dict) or "principal" in value:
                    raise ValueError("principal belongs to authenticated ingress")
                value["principal"] = principal.model_dump(mode="json")
                if path == "/v0.1/runs":
                    request = StartRequest.model_validate(value)
                    if any(
                        amount > self.ceilings.model_dump()[field]
                        for field, amount in request.limits.model_dump().items()
                    ):
                        raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "DEPLOYMENT_LIMIT")
                    snapshot = await self.application.runtime.start(request)
                    code = 202
                elif path == "/v0.1/resume":
                    snapshot = await self.application.runtime.resume(
                        ResumeRequest.model_validate(value)
                    )
                    code = 202
                else:
                    snapshot = await self.application.runtime.cancel(
                        CancelRequest.model_validate(value)
                    )
            else:
                raise fail(ErrorCategory.INVALID_OPERATION, "ROUTE_UNAVAILABLE")
            result = snapshot.model_dump(mode="json")
        except PortError as error:
            code = {
                ErrorCategory.AUTHORIZATION_DENIED: 403,
                ErrorCategory.CONCURRENCY_CONFLICT: 409,
                ErrorCategory.VERSION_INCOMPATIBLE: 409,
                ErrorCategory.PERSISTENCE_UNAVAILABLE: 503,
                ErrorCategory.RESOURCE_LIMIT_REACHED: 429,
            }.get(error.error.category, 400)
            result = {"error": error.error.model_dump(mode="json")}
        except (ValueError, ValidationError, UnicodeError, TimeoutError):
            code, result = 400, {"error": {"code": "INVALID_REQUEST"}}
        await send(
            {
                "type": "http.response.start",
                "status": code,
                "headers": [
                    (b"content-type", b"application/json"),
                    (b"cache-control", b"no-store"),
                ],
            }
        )
        await send({"type": "http.response.body", "body": json.dumps(result).encode("utf-8")})


def main(*, local_developer: bool = False) -> None:
    import argparse

    import uvicorn

    parser = argparse.ArgumentParser()
    parser.add_argument("--local", action="store_true")
    parser.add_argument("--migrate", action="store_true")
    parser.add_argument("--migrations", type=Path, default=Path("migrations"))
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    from pib.bootstrap.developer_runtime import validate_local_mode

    validate_local_mode(dedicated=local_developer)
    if local_developer and not args.local:
        raise ValueError("Dedicated developer composition must be local")
    demo = local_developer and os.environ.get("PIB_DEV_AUTH") == "simulated_email"
    base_url, region = (
        ("", "") if demo else (os.environ["PIB_IAM_BASE_URL"], os.environ["AWS_REGION"])
    )
    from pib.adapters.postgres.database import Database
    from pib.adapters.postgres.pool import PoolSettings
    from pib.adapters.postgres.telemetry import PostgresTelemetry

    database = Database(
        os.environ["PIB_POSTGRES_DSN"], pool_settings=PoolSettings.from_environment()
    )
    if args.migrate:
        with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:
            runner.run(database.migrate_all(args.migrations))
        return
    from pib.application.model_catalog import MODELS_BY_PROVIDER

    with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:
        selection = runner.run(PostgresOperatorProviderControls(database).active())
    provider_name = selection["provider"]
    model = selection["model_id"] or MODELS_BY_PROVIDER[provider_name][0]
    authentication: Any
    if local_developer and os.environ["PIB_DEV_AUTH"] in {"synthetic", "simulated_email"}:
        from pib.bootstrap.developer_auth import LocalIdentity

        authentication = LocalIdentity(os.environ["PIB_DEV_INSTANCE"], email_mode=demo)
    else:
        authentication = PlatformIAM(base_url, region)
    input_price = float(os.environ["PIB_INPUT_TOKEN_PRICE_USD"])
    output_price = float(os.environ["PIB_OUTPUT_TOKEN_PRICE_USD"])
    provider: ModelPort = DatabaseControlledModel(
        PostgresOperatorProviderControls(database),
    )
    if local_developer and os.environ.get("PIB_CLOUD_LIVE") == "1":
        provider = DatabaseControlledModel(
            PostgresOperatorProviderControls(database),
            expected_provider="openai",
            expected_model=MODELS_BY_PROVIDER["openai"][0],
            standard_pricing=True,
            disable_cache_writes=True,
        )
    if args.local:
        from pib.adapters.model.local_acceptance_budget import LocalAcceptanceBudget
        from pib.bootstrap.conversation_budget import ConversationFinancialBinding
        from pib.bootstrap.feedback_execution import FeedbackConfiguration
        from pib.bootstrap.local_knowledge_configuration import load_local_knowledge_configuration
        from pib.bootstrap.local_runtime import compose_local_runtime
        from pib.bootstrap.model_selection import demo_model_selection_scope
        from pib.bootstrap.research import load_research_configuration

        conversation_path = os.environ.get("PIB_LOCAL_CONVERSATION_CONFIG")
        if conversation_path and Path(conversation_path).stat().st_size > 16384:
            raise ValueError("Conversation financial binding exceeds its bounded configuration")
        conversation_binding = (
            ConversationFinancialBinding.model_validate_json(
                Path(conversation_path).read_text(encoding="utf-8-sig")
            )
            if conversation_path
            else None
        )
        feedback_path = os.environ.get("PIB_LOCAL_FEEDBACK_CONFIG")
        feedback_configuration = (
            FeedbackConfiguration.model_validate_json(Path(feedback_path).read_text())
            if feedback_path
            else None
        )
        personal_research = False
        output_capacity_policy = (
            conversation_binding.output_capacity_policy if conversation_binding else None
        )
        research_path = os.environ.get("PIB_RESEARCH_CONFIGURATION")
        if research_path:
            try:
                personal_research = bool(
                    load_research_configuration(
                        Path(research_path)
                    ).program.personalization_approval_ref
                )
                configured_capacity = load_research_configuration(
                    Path(research_path)
                ).effective_limits.output_capacity_policy
                if output_capacity_policy not in (None, configured_capacity):
                    raise ValueError("Runtime and conversation output capacities differ")
                output_capacity_policy = configured_capacity
            except (OSError, ValueError):
                pass  # Existing invalid research configuration remains disabled.
        budget_path = os.environ.get("PIB_LOCAL_ACCEPTANCE_LEDGER")
        from pib.bootstrap.local_budget import load_budget_continuation

        continuation = load_budget_continuation(
            os.environ.get("PIB_LOCAL_BUDGET_CONTINUATION"), budget_path
        )
        if feedback_configuration or personal_research or conversation_binding:
            if not budget_path:
                raise ValueError("C5 requires an explicit inclusive persistent allowance")
            expected_provider = conversation_binding.provider if conversation_binding else None
            if expected_provider is None and not demo_model_selection_scope():
                expected_provider = "openai"
            provider = DatabaseControlledModel(
                PostgresOperatorProviderControls(database),
                expected_provider=expected_provider,
                expected_model=conversation_binding.model if conversation_binding else None,
                standard_pricing=True,
                disable_cache_writes=True,
                timeout_seconds=180 if demo else 120,
            )
        if budget_path:
            provider = LocalAcceptanceBudget(
                provider,
                Path(budget_path),
                input_price,
                output_price,
                continuation=continuation,
                output_capacity_policy=output_capacity_policy,
                lock_timeout_seconds=float(os.environ.get("PIB_MODEL_LOCK_TIMEOUT_SECONDS", "300")),
            )
        if local_developer:
            if os.environ["PIB_DEV_PROVIDERS"] == "simulated":
                from pib.bootstrap.developer_runtime import UnavailableLocalModel

                if any((conversation_path, feedback_path, research_path, budget_path)):
                    raise ValueError("Simulated mode cannot load live execution configuration")
                provider = UnavailableLocalModel()
            elif not budget_path or not (conversation_binding or research_path):
                raise ValueError(
                    "Live developer mode requires explicit governed configuration and ledger"
                )
            elif os.environ["PIB_DEV_AUTH"] != "platform" and not demo:
                from pib.bootstrap.developer_runtime import PlatformRequiredLocalModel

                provider = PlatformRequiredLocalModel()
        # Pass the exact funded provider to both independent policy and consumers.
        knowledge_configuration = load_local_knowledge_configuration(database, provider)
        api = compose_local_runtime(
            database=database,
            model=provider,
            authentication=authentication,
            authorization=authentication,
            telemetry=PostgresTelemetry(database.dsn),
            provider_name="local-unavailable-v0.1"
            if local_developer and os.environ["PIB_DEV_PROVIDERS"] == "simulated"
            else provider_name,
            model_name="unavailable"
            if local_developer and os.environ["PIB_DEV_PROVIDERS"] == "simulated"
            else model,
            input_token_price_usd=input_price,
            output_token_price_usd=output_price,
            feedback_configuration=feedback_configuration,
            conversation_binding=conversation_binding,
            learning_limits=ResourceLimits(
                max_steps=10,
                max_model_calls=4,
                max_tool_calls=0,
                max_attempts=1,
                max_output_tokens=4096,
                max_total_tokens=250000,
                max_cost_usd=1,
                operation_timeout_seconds=180,
            )
            if demo
            else None,
            privacy=knowledge_configuration.privacy,
            sanitizer=knowledge_configuration.sanitizer,
            restore_fence=knowledge_configuration.restore_fence,
            dapr_host=os.environ.get("PIB_DAPR_HOST", "127.0.0.1"),
            dapr_port=os.environ.get("PIB_DAPR_PORT", "50001"),
        )
    else:
        app = production_application(
            dsn=database.dsn,
            model_name=model,
            provider_name=provider_name,
            model=provider,
            iam_base_url=base_url,
            aws_region=region,
            input_token_price_usd=input_price,
            output_token_price_usd=output_price,
            dapr_host=os.environ.get("PIB_DAPR_HOST", "127.0.0.1"),
            dapr_port=os.environ.get("PIB_DAPR_PORT", "50001"),
        )
        api = RuntimeAPI(
            app,
            authentication,
            product=product_api(app, authentication),
            retention=RetentionHousekeeper(
                app.database,
                PostgresEvidenceLifecycle(app.database, app.runtime, authentication),
                app.telemetry,
            ),
        )
    # psycopg's async Windows transport needs SelectorEventLoop. Uvicorn accepts
    # a factory; run its server in the same explicitly selected loop.
    surface: Any = api
    if browser_origin := os.environ.get("PIB_BROWSER_ORIGIN"):
        if not isinstance(authentication, PlatformIAM):
            raise ValueError("Browser sessions require real Platform IAM")
        from pib.api.browser_session import BrowserSession

        surface = BrowserSession(surface, origin=browser_origin, iam_base_url=base_url)
    if local_developer and os.environ["PIB_DEV_AUTH"] in {"synthetic", "simulated_email"}:
        from pib.bootstrap.developer_auth import LocalLogin

        surface = LocalLogin(
            api, authentication, cloud_origin=os.environ.get("PIB_ACADEMIC_CLOUD_ORIGIN")
        )
    config = uvicorn.Config(
        surface,
        host=args.host,
        port=args.port,
        access_log=False,
        loop="none",
        forwarded_allow_ips=os.environ.get("PIB_ACADEMIC_CLOUD_PROXY"),
    )
    with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:
        runner.run(uvicorn.Server(config).serve())


if __name__ == "__main__":
    main()
