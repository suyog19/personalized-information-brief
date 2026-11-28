import asyncio
import json
import re
from collections.abc import Awaitable, Callable
from contextlib import AbstractAsyncContextManager, AsyncExitStack
from dataclasses import asdict
from typing import Any, Protocol, TypeVar
from urllib.parse import parse_qs, unquote
from uuid import uuid4

from pydantic import ValidationError

from pib.application.brief_judge import BriefJudge
from pib.application.capabilities import CapabilityAdministration, CapabilityPatch
from pib.application.fulfilment import FulfilmentService
from pib.application.knowledge_product import (
    ControlMutation,
    CorrectionMutation,
    DeleteMutation,
    KnowledgeProduct,
    OwnerMutation,
)
from pib.application.library import MAX_FILE_BYTES as LIBRARY_MAX_FILE_BYTES
from pib.application.library import LibraryIngestion, LibraryService
from pib.application.library_answers import LibraryAnswers
from pib.application.library_assumptions import AssumptionWatch
from pib.application.models import (
    AnswerTracking,
    CreateTracking,
    ProductError,
    TrackingList,
    TrackingView,
)
from pib.application.provider_administration import (
    ProviderAdministration,
    ProviderConfigurationBatch,
    ProviderControlUpdate,
    is_admin,
)
from pib.application.provider_credentials import (
    CredentialMutation,
    CredentialUpdate,
    ProviderCredentials,
)
from pib.application.services.conversations import (
    ConversationApplicationService,
    OpenConversation,
    SubmitConversation,
)
from pib.application.services.research import ResearchApplicationService
from pib.application.services.tracking import TrackingService
from pib.application.source_policy import SourcePolicyService
from pib.application.workbench import ResearchWorkbench
from pib.core.attention import AttentionFeedback
from pib.core.errors import ErrorCategory, PortError
from pib.core.types import Contract
from pib.identity.models import Principal
from pib.memory.user_knowledge import KnowledgeConflict, KnowledgeDenied
from pib.model.execution_trace import (
    ExecutionTraceService,
    Invocation,
    flush_trace,
    invocation_context,
    prepare_trace,
)
from pib.persistence.research_execution import utc_now
from pib.runtime.policy import fingerprint
from pib.tools.source_policy import PolicyConflict, SourcePolicy

Message = dict[str, Any]
Receive = Callable[[], Awaitable[Message]]
Send = Callable[[Message], Awaitable[None]]
Command = TypeVar("Command", bound=Contract)


def parse(command: type[Command], value: dict[str, Any]) -> Command:
    try:
        return command.model_validate(value)
    except ValidationError:
        raise ProductError("INVALID_REQUEST") from None


class Authentication(Protocol):
    async def authenticate(self, bearer_token: str) -> Principal: ...


ERRORS = {
    "SNAPSHOT_UNAVAILABLE": (
        503,
        "The approved local snapshot library is unavailable or ineligible.",
    ),
    "PROVIDER_CONFIGURATION_REQUIRED": (
        503,
        "Configure an enabled LLM and your own provider credential in Administration.",
    ),
    "KNOWLEDGE_PRIVACY_DENIED": (
        422,
        "This information was not admitted by the privacy review. No knowledge was saved.",
    ),
    "CREDENTIAL_CHANGE_UNCONFIRMED": (
        503,
        "Credential change unconfirmed. Refresh status before retrying.",
    ),
    "LIBRARY_UNAVAILABLE": (503, "Your document library is not available in this installation."),
    "LIBRARY_FILE_TOO_LARGE": (413, "This file is larger than the 25 MB limit."),
    "LIBRARY_UNSUPPORTED_TYPE": (
        415,
        "Upload a PDF, Word (.docx), PowerPoint (.pptx), Markdown or plain text file.",
    ),
    "LIBRARY_STORAGE_LIMIT": (
        409,
        "Your library has reached its 500 MB limit. Delete documents to add more.",
    ),
    "LIBRARY_DOCUMENT_LIMIT": (409, "Your library has reached its document limit."),
    "LIBRARY_COLLECTION_LIMIT": (409, "You have reached the collection limit."),
    "LIBRARY_LIMIT_ABOVE_WALLET": (
        409,
        "The Ask My Knowledge limit cannot be higher than the shared model allowance.",
    ),
    "LIBRARY_DOCUMENT_NOT_READY": (409, "This document is still being processed."),
    "ASSUMPTION_QUERY_PRIVATE": (
        422,
        "A search phrase may reveal private details. Edit it to a general topic first.",
    ),
    "ASSUMPTION_WATCH_LIMIT": (
        409,
        "You are watching the most statements allowed (10). Stop watching one first.",
    ),
    "ASSUMPTION_QUOTE_NOT_FOUND": (
        422,
        "Those words are not in the current version of this document. Copy them exactly, "
        "or leave the quote empty.",
    ),
    "ASSUMPTION_DUPLICATE": (409, "This document already has that statement."),
    "ASSUMPTION_OWN_LIMIT": (
        409,
        "This document has the most statements of your own allowed (30). Remove one first.",
    ),
    "WATCH_LIMIT_ABOVE_ANSWERS": (
        409,
        "The Assumption Watch monthly limit cannot be higher than the Ask My Knowledge limit.",
    ),
    "LIBRARY_BUSY": (429, "Several questions are being answered. Try again in a moment."),
    "LIBRARY_QUEUE_LIMIT": (
        429,
        "Several documents are still being processed. Try again when they finish.",
    ),
    "JUDGE_UNAVAILABLE": (
        503,
        "The quality check is not available on this installation right now.",
    ),
    "JUDGE_BUSY": (409, "This brief is already being checked. Try again when it finishes."),
    "JUDGE_ALLOWANCE_LOW": (
        409,
        "The quality-check budget is too low for another check. Add budget first.",
    ),
    "JUDGE_ALLOWANCE_LIMIT": (409, "The quality-check budget cannot go above USD 100 in total."),
    "JUDGE_INPUT_TOO_LARGE": (409, "This brief and its sources are too large to check."),
    "NOT_AUTHENTICATED": (401, "Please sign in to continue."),
    "NOT_FOUND": (404, "We couldn't find that item."),
    "CONFLICT": (409, "This has changed since you opened it. Please refresh and try again."),
    "INVALID_REQUEST": (400, "Please check your answer and try again."),
    "UNAVAILABLE": (503, "Something went wrong. Please try again."),
}


class ProductAPI:
    def __init__(
        self,
        service: TrackingService,
        authentication: Authentication,
        knowledge: KnowledgeProduct | None = None,
        workbench: ResearchWorkbench | None = None,
        research: ResearchApplicationService | None = None,
        monitoring: FulfilmentService | None = None,
        conversations: ConversationApplicationService | None = None,
        administration: ProviderAdministration | None = None,
        credentials: ProviderCredentials | None = None,
        capabilities: CapabilityAdministration | None = None,
        request_scope: Callable[[], AbstractAsyncContextManager[None]] | None = None,
        execution_trace: Any = None,
        trace_service: ExecutionTraceService | None = None,
        source_policy: SourcePolicyService | None = None,
        execution_readiness: Callable[[], Awaitable[str | None]] | None = None,
        academic_source_selection: bool = False,
        library: LibraryService | None = None,
        library_ingestion: LibraryIngestion | None = None,
        library_answers: LibraryAnswers | None = None,
        library_assumptions: AssumptionWatch | None = None,
        brief_judge: BriefJudge | None = None,
    ) -> None:
        self.brief_judge = brief_judge
        self.library = library
        self.library_assumptions = library_assumptions
        self.library_ingestion = library_ingestion
        self.library_answers = library_answers
        self.trace_service = trace_service
        self.execution_readiness = execution_readiness
        self.academic_source_selection = academic_source_selection
        self.source_policy = source_policy
        self.execution_trace = execution_trace
        self.capabilities = capabilities
        self.administration = administration
        self.credentials = credentials
        self.conversations = conversations
        self.monitoring = monitoring
        self.research = research
        self.workbench = workbench
        self.knowledge = knowledge
        self.service = service
        self.authentication = authentication
        self.request_scope = request_scope

    async def body(self, receive: Receive) -> dict[str, Any]:
        body = bytearray()
        try:
            async with asyncio.timeout(10):
                while True:
                    message = await receive()
                    if message["type"] != "http.request":
                        raise ProductError("INVALID_REQUEST")
                    body.extend(message.get("body", b""))
                    if len(body) > 32768:
                        raise ProductError("INVALID_REQUEST")
                    if not message.get("more_body"):
                        break
            value = json.loads(body)
        except (ValueError, UnicodeError, TimeoutError):
            raise ProductError("INVALID_REQUEST") from None
        if not isinstance(value, dict):
            raise ProductError("INVALID_REQUEST")
        return value

    async def __call__(self, scope: Message, receive: Receive, send: Send) -> None:
        selection_scope = AsyncExitStack()
        status = 200
        response_headers = []
        trace_context_owned = False
        view: TrackingView | TrackingList | None
        try:
            headers = dict(scope.get("headers", []))
            try:
                authorization = headers.get(b"authorization", b"").decode("ascii")
            except UnicodeError:
                raise ProductError("NOT_AUTHENTICATED") from None
            if not authorization.startswith("Bearer ") or not 7 < len(authorization) <= 8192:
                raise ProductError("NOT_AUTHENTICATED")
            try:
                principal = await self.authentication.authenticate(authorization[7:])
            except PortError as error:
                if error.error.code == "PLATFORM_AUTHENTICATION_UNAVAILABLE":
                    raise ProductError("UNAVAILABLE") from None
                raise ProductError("NOT_AUTHENTICATED") from None
            method, path = scope["method"], scope["path"]
            if self.trace_service is not None and not path.startswith("/api/v1/admin/"):
                selection_scope.enter_context(
                    invocation_context(
                        Invocation(
                            principal,
                            "application:" + uuid4().hex,
                            "",
                            "application-request",
                            "application",
                            "application",
                            recorder=self.trace_service,
                            execution_kind="APPLICATION",
                            defer_io=True,
                        )
                    )
                )
                trace_context_owned = True
                await prepare_trace()
            if self.request_scope is not None and not path.startswith("/api/v1/admin/"):
                await selection_scope.enter_async_context(self.request_scope())
            if path.startswith("/api/v1/admin/"):
                if self.administration is None or not is_admin(principal):
                    raise ProductError("NOT_FOUND")
                if path.startswith("/api/v1/admin/llm-traces"):
                    if self.execution_trace is None:
                        raise ProductError("NOT_FOUND")
                    if path == "/api/v1/admin/llm-traces/settings":
                        if scope.get("query_string", b""):
                            raise ProductError("INVALID_REQUEST")
                        if method not in {"GET", "PATCH"}:
                            raise ProductError("NOT_FOUND")
                        if (
                            method == "PATCH"
                            and headers.get(b"content-type", b"").split(b";", 1)[0]
                            != b"application/json"
                        ):
                            raise ProductError("INVALID_REQUEST")
                        patch = await self.body(receive) if method == "PATCH" else None
                        result = await self.execution_trace.settings(principal, patch)
                    elif path == "/api/v1/admin/llm-traces" and method == "GET":
                        try:
                            if len(scope.get("query_string", b"")) > 16384:
                                raise ProductError("INVALID_REQUEST")
                            query = parse_qs(
                                scope.get("query_string", b"").decode("ascii"),
                                strict_parsing=True,
                                max_num_fields=6,
                            )
                        except (ValueError, UnicodeError):
                            raise ProductError("INVALID_REQUEST") from None
                        if any(len(values) != 1 for values in query.values()):
                            raise ProductError("INVALID_REQUEST")
                        result = await self.execution_trace.index(
                            principal, {k: v[0] for k, v in query.items()}
                        )
                        if self.trace_service is not None:
                            result["capture_failure_count"] = self.trace_service.capture_failures
                    elif path == "/api/v1/admin/llm-traces/outcomes" and method == "GET":
                        try:
                            if len(scope.get("query_string", b"")) > 4096:
                                raise ProductError("INVALID_REQUEST")
                            query = parse_qs(
                                scope.get("query_string", b"").decode("ascii"),
                                strict_parsing=True,
                                max_num_fields=4,
                            )
                        except (ValueError, UnicodeError):
                            raise ProductError("INVALID_REQUEST") from None
                        if any(len(values) != 1 for values in query.values()):
                            raise ProductError("INVALID_REQUEST")
                        result = await self.execution_trace.outcomes(
                            principal, {k: v[0] for k, v in query.items()}
                        )
                    else:
                        match = re.fullmatch(
                            r"/api/v1/admin/llm-traces/artifacts/([0-9]{1,19})", path
                        )
                        if not match or method != "GET":
                            raise ProductError("NOT_FOUND")
                        if scope.get("query_string", b"") or not 0 < int(match[1]) < 2**63:
                            raise ProductError("INVALID_REQUEST")
                        result = await self.execution_trace.artifact(principal, int(match[1]))
                    await self.reply(send, 200, result)
                    return
                if scope.get("query_string", b""):
                    raise ProductError("INVALID_REQUEST")
                if path == "/api/v1/admin/assumption-watch-limit":
                    if self.library_assumptions is None:
                        raise ProductError("NOT_FOUND")
                    if method == "GET":
                        cap = await self.library_assumptions.limit()
                    elif method == "PATCH":
                        if (
                            headers.get(b"content-type", b"").split(b";", 1)[0]
                            != b"application/json"
                        ):
                            raise ProductError("INVALID_REQUEST")
                        cap = await self.library_assumptions.change_limit(
                            principal, await self.body(receive)
                        )
                    else:
                        raise ProductError("NOT_FOUND")
                    await self.reply(send, 200, cap)
                    return
                if path == "/api/v1/admin/library-limit":
                    if self.library_answers is None:
                        raise ProductError("NOT_FOUND")
                    if method == "GET":
                        limit = await self.library_answers.limit()
                    elif method == "PATCH":
                        if (
                            headers.get(b"content-type", b"").split(b";", 1)[0]
                            != b"application/json"
                        ):
                            raise ProductError("INVALID_REQUEST")
                        limit = await self.library_answers.change_limit(
                            principal, await self.body(receive)
                        )
                    else:
                        raise ProductError("NOT_FOUND")
                    await self.reply(send, 200, limit)
                    return
                if path == "/api/v1/admin/capabilities":
                    if self.capabilities is None:
                        raise ProductError("UNAVAILABLE")
                    if method == "GET":
                        settings = await self.capabilities.read(principal)
                    elif method == "PATCH":
                        if (
                            headers.get(b"content-type", b"").split(b";", 1)[0]
                            != b"application/json"
                        ):
                            raise ProductError("INVALID_REQUEST")
                        capability_patch = parse(CapabilityPatch, await self.body(receive))
                        if capability_patch.continue_after_review_rejection is not None and (
                            not self.academic_source_selection or self.research is None
                        ):
                            raise ProductError("NOT_FOUND")
                        settings = await self.capabilities.update(principal, capability_patch)
                    else:
                        raise ProductError("NOT_FOUND")
                    setting = "continue_after_review_rejection"
                    body = settings.model_dump(mode="json", exclude={setting})
                    if self.academic_source_selection and self.research is not None:
                        body[setting] = settings.continue_after_review_rejection
                    await self.reply(send, 200, body)
                    return
                if path in {"/api/v1/admin/source-policy", "/api/v1/admin/source-policy/stage"}:
                    if self.source_policy is None:
                        raise ProductError("UNAVAILABLE")
                    self.source_policy.authorize(principal)
                    if path.endswith("/stage") and method == "POST":
                        if (
                            headers.get(b"content-type", b"").split(b";", 1)[0]
                            != b"application/json"
                        ):
                            raise ProductError("INVALID_REQUEST")
                        digest = await self.source_policy.stage(
                            principal, parse(SourcePolicy, await self.body(receive))
                        )
                        result = {"staged_digest": digest}
                    elif path == "/api/v1/admin/source-policy" and method == "GET":
                        state = await self.source_policy.read()
                        result = {"state": state.model_dump(mode="json") if state else None}
                    else:
                        raise ProductError("NOT_FOUND")
                    await self.reply(send, 200, result)
                    return
                credential_route = re.fullmatch(
                    r"/api/v1/admin/providers/([a-z][a-z0-9_]{0,63})/credential", path
                )
                if credential_route:
                    if self.credentials is None:
                        raise ProductError("UNAVAILABLE")
                    provider = credential_route[1]
                    self.credentials.authorize(principal, provider)
                    if method == "GET":
                        credential_result = await self.credentials.status(principal, provider)
                        await self.reply(
                            send,
                            503 if credential_result["status"] == "unavailable" else 200,
                            credential_result,
                        )
                    elif method in {"PUT", "DELETE"}:
                        if (
                            headers.get(b"content-type", b"").split(b";", 1)[0]
                            != b"application/json"
                        ):
                            raise ProductError("INVALID_REQUEST")
                        command = CredentialUpdate if method == "PUT" else CredentialMutation
                        credential_result = await self.credentials.mutate(
                            principal, provider, parse(command, await self.body(receive))
                        )
                        await self.reply(send, 200, credential_result)
                    else:
                        raise ProductError("NOT_FOUND")
                    return
                if method == "GET" and path == "/api/v1/admin/providers":
                    result = await self.administration.list(principal)
                elif method == "PUT" and path == "/api/v1/admin/providers":
                    if headers.get(b"content-type", b"").split(b";", 1)[0] != b"application/json":
                        raise ProductError("INVALID_REQUEST")
                    result = await self.administration.batch(
                        principal, parse(ProviderConfigurationBatch, await self.body(receive))
                    )
                elif method == "PUT":
                    if headers.get(b"content-type", b"").split(b";", 1)[0] != b"application/json":
                        raise ProductError("INVALID_REQUEST")
                    root = re.fullmatch(r"/api/v1/admin/providers/([a-z][a-z0-9_]{0,63})", path)
                    if root:
                        result = await self.administration.update(
                            principal,
                            root[1],
                            parse(ProviderControlUpdate, await self.body(receive)),
                        )
                        await self.reply(send, 200, result)
                        return
                    raise ProductError("NOT_FOUND")
                else:
                    raise ProductError("NOT_FOUND")
                await self.reply(send, 200, result)
                return
            conversation_route = re.fullmatch(
                r"/api/v1/tracking/(trk_[a-f0-9]{32})/briefs/(brf_[a-f0-9]{32})/conversations"
                r"(?:/(cvt_[a-f0-9]{32})(?:/(turns|close|cancel|remove))?)?",
                path,
            )
            if conversation_route:
                if self.conversations is None:
                    raise ProductError("UNAVAILABLE")
                if scope.get("query_string", b""):
                    raise ProductError("INVALID_REQUEST")
                identity, brief_ref, thread_ref, action = conversation_route.groups()
                if method == "GET" and action is None:
                    result = (
                        await self.conversations.read(principal, identity, brief_ref, thread_ref)
                        if thread_ref
                        else await self.conversations.list(principal, identity, brief_ref)
                    )
                elif method == "POST":
                    if headers.get(b"content-type", b"").split(b";", 1)[0] != b"application/json":
                        raise ProductError("INVALID_REQUEST")
                    body = await self.body(receive)
                    if thread_ref is None:
                        result = await self.conversations.create(
                            principal, identity, brief_ref, parse(OpenConversation, body)
                        )
                    elif action == "turns":
                        result = await self.conversations.submit(
                            principal,
                            identity,
                            brief_ref,
                            thread_ref,
                            parse(SubmitConversation, body),
                        )
                    elif action in {"close", "remove"}:
                        if (
                            set(body) != {"expected_revision"}
                            or type(body["expected_revision"]) is not int
                            or body["expected_revision"] < 0
                        ):
                            raise ProductError("INVALID_REQUEST")
                        await self.conversations.parent(principal, identity, brief_ref)
                        transition = (
                            self.conversations.repository.close
                            if action == "close"
                            else self.conversations.repository.remove
                        )
                        await transition(
                            principal, identity, brief_ref, thread_ref, body["expected_revision"]
                        )
                        result = (
                            {"removed": True}
                            if action == "remove"
                            else await self.conversations.read(
                                principal, identity, brief_ref, thread_ref
                            )
                        )
                    elif action == "cancel":
                        if (
                            set(body) != {"turn_id"}
                            or not isinstance(body["turn_id"], str)
                            or not re.fullmatch(r"ctn_[a-f0-9]{32}", body["turn_id"])
                            or self.conversations.dispatcher is None
                        ):
                            raise ProductError("INVALID_REQUEST")
                        current = await self.conversations.read(
                            principal, identity, brief_ref, thread_ref
                        )
                        if body["turn_id"] not in {t["id"] for t in current["turns"]}:
                            raise ProductError("NOT_FOUND")
                        await self.conversations.dispatcher.cancel(principal, body["turn_id"])
                        result = await self.conversations.read(
                            principal, identity, brief_ref, thread_ref
                        )
                    else:
                        raise ProductError("INVALID_REQUEST")
                else:
                    raise ProductError("INVALID_REQUEST")
                await self.reply(send, 200, result)
                return
            if method == "GET" and path == "/api/v1/capabilities":
                allowed = self.workbench is not None and await self.workbench.permitted(principal)
                await self.reply(
                    send,
                    200,
                    {
                        "research_workbench": allowed,
                        **(
                            {"execution_issue": await self.execution_readiness()}
                            if self.execution_readiness is not None
                            else {}
                        ),
                        **(
                            {"provider_administration": True}
                            if self.administration is not None and is_admin(principal)
                            else {}
                        ),
                        **({"library": True} if self.library is not None else {}),
                        **({"brief_judge": True} if self.brief_judge is not None else {}),
                        **(
                            {"llm_execution_trace": True}
                            if self.execution_trace is not None and is_admin(principal)
                            else {}
                        ),
                    },
                )
                return
            diagnostics = re.fullmatch(r"/api/v1/tracking/(trk_[a-f0-9]{32})/workbench", path)
            feedback_route = re.fullmatch(
                r"/api/v1/tracking/(trk_[a-f0-9]{32})/briefs/(brf_[a-f0-9]{32})/feedback", path
            )
            if feedback_route:
                if method != "POST" or self.research is None or self.research.briefs is None:
                    raise ProductError("NOT_FOUND")
                if headers.get(b"content-type", b"").split(b";", 1)[0] != b"application/json":
                    raise ProductError("INVALID_REQUEST")
                body = await self.body(receive)
                if set(body) != {"idempotency_key", "kind", "expression", "scope"}:
                    raise ProductError("INVALID_REQUEST")
                key = body.pop("idempotency_key")
                if not isinstance(key, str) or not re.fullmatch(r"[a-zA-Z0-9-]{1,128}", key):
                    raise ProductError("INVALID_REQUEST")
                feedback = parse(
                    AttentionFeedback,
                    {
                        **body,
                        "feedback_ref": "atf_" + fingerprint(key)[:32],
                        "brief_ref": feedback_route[2],
                        "recorded_at": utc_now(),
                    },
                )
                await self.research.briefs.feedback(
                    principal, feedback_route[1], feedback_route[2], feedback
                )
                await self.reply(send, 200, {"recorded": True})
                return
            topic_library = re.fullmatch(
                r"/api/v1/tracking/(trk_[a-f0-9]{32})"
                r"(?:/briefs/(brf_[a-f0-9]{32}))?/library",
                path,
            )
            if topic_library:
                identity, brief_ref = topic_library.groups()
                if scope.get("query_string", b""):
                    raise ProductError("INVALID_REQUEST")
                if self.library is None:
                    raise ProductError("LIBRARY_UNAVAILABLE")
                await self.service.owned(principal, identity)
                if brief_ref is not None:
                    if method != "GET":
                        raise ProductError("INVALID_REQUEST")
                    if self.research is None or self.research.briefs is None:
                        raise ProductError("UNAVAILABLE")
                    # Read with the owner's rights; only its findings' text is used,
                    # locally, to search the documents linked to this item.
                    brief = await self.research.briefs.read(principal, identity, brief_ref)
                    findings = [
                        (str(item["finding_ref"]), str(item["text"]))
                        for item in brief["content"]["findings"]
                    ]
                    result = await self.library.related(principal, identity, findings)
                elif method == "GET":
                    result = await self.library.topic_links(principal, identity)
                elif method == "PUT":
                    content_type = headers.get(b"content-type", b"").split(b";", 1)[0]
                    if content_type != b"application/json":
                        raise ProductError("INVALID_REQUEST")
                    result = await self.library.set_topic_links(
                        principal, identity, await self.body(receive)
                    )
                else:
                    raise ProductError("INVALID_REQUEST")
                await self.reply(send, 200, result)
                return
            if path == "/api/v1/brief-judge/budget":
                if self.brief_judge is None or method != "POST" or scope.get("query_string", b""):
                    raise ProductError("NOT_FOUND")
                if headers.get(b"content-type", b"").split(b";", 1)[0] != b"application/json":
                    raise ProductError("INVALID_REQUEST")
                body = await self.body(receive)
                usd = body.get("usd")
                if (
                    set(body) != {"usd"}
                    or isinstance(usd, bool)
                    or not isinstance(usd, (int, float))
                ):
                    raise ProductError("INVALID_REQUEST")
                await self.reply(
                    send, 200, await self.brief_judge.add_budget(principal, float(usd))
                )
                return
            judgments = re.fullmatch(
                r"/api/v1/tracking/(trk_[a-f0-9]{32})/briefs/(brf_[a-f0-9]{32})/judgments", path
            )
            if judgments:
                if self.brief_judge is None or scope.get("query_string", b""):
                    raise ProductError("NOT_FOUND")
                identity, brief_ref = judgments.groups()
                await self.service.owned(principal, identity)
                if method == "GET":
                    await self.reply(
                        send, 200, await self.brief_judge.overview(principal, identity, brief_ref)
                    )
                    return
                if method != "POST":
                    raise ProductError("NOT_FOUND")
                if headers.get(b"content-type", b"").split(b";", 1)[0] != b"application/json":
                    raise ProductError("INVALID_REQUEST")
                if await self.body(receive):
                    raise ProductError("INVALID_REQUEST")
                await self.reply(
                    send, 200, await self.brief_judge.run(principal, identity, brief_ref)
                )
                return
            brief_checks = re.fullmatch(
                r"/api/v1/tracking/(trk_[a-f0-9]{32})/briefs/(brf_[a-f0-9]{32})/assumptions",
                path,
            )
            if brief_checks:
                if method != "GET" or scope.get("query_string", b""):
                    raise ProductError("INVALID_REQUEST")
                if self.library_assumptions is None:
                    raise ProductError("LIBRARY_UNAVAILABLE")
                identity, brief_ref = brief_checks.groups()
                await self.service.owned(principal, identity)
                await self.reply(
                    send,
                    200,
                    await self.library_assumptions.brief_checks(principal, identity, brief_ref),
                )
                return
            brief_route = re.fullmatch(
                r"/api/v1/tracking/(trk_[a-f0-9]{32})/briefs"
                r"(?:/(brf_[a-f0-9]{32})(/sources)?)?",
                path,
            )
            if brief_route:
                identity, brief_ref, sources = brief_route.groups()
                if method != "GET":
                    raise ProductError("INVALID_REQUEST")
                if self.research is None or self.research.briefs is None:
                    raise ProductError("UNAVAILABLE")
                try:
                    raw_query = scope.get("query_string", b"")
                    if len(raw_query) > 1024:
                        raise ProductError("INVALID_REQUEST")
                    query = parse_qs(raw_query.decode("ascii"), keep_blank_values=True)
                except UnicodeError:
                    raise ProductError("INVALID_REQUEST") from None
                if set(query) - {"before"} or any(len(v) != 1 for v in query.values()):
                    raise ProductError("INVALID_REQUEST")
                before = query.get("before", [None])[0]
                if before is not None and not re.fullmatch(r"brf_[a-f0-9]{32}", before):
                    raise ProductError("INVALID_REQUEST")
                result = (
                    await self.research.briefs.read(
                        principal, identity, brief_ref, sources_only=bool(sources)
                    )
                    if brief_ref
                    else await self.research.briefs.list(principal, identity, before=before)
                )
                await self.reply(send, 200, result)
                return
            if method == "GET" and diagnostics:
                if self.workbench is None:
                    raise ProductError("NOT_FOUND")
                token = headers.get(b"if-match", b"").decode("ascii", errors="ignore")
                if not re.fullmatch(r'"[a-f0-9]{32}"', token):
                    raise ProductError("INVALID_REQUEST")
                query = scope.get("query_string", b"")
                selected = None
                if query:
                    selection_match = re.fullmatch(rb"run_id=(res_[a-f0-9]{32})", query)
                    if selection_match is None:
                        raise ProductError("INVALID_REQUEST")
                    selected = selection_match[1].decode("ascii")
                details = await self.workbench.read(
                    principal, diagnostics[1], token[1:-1], run_ref=selected
                )
                await self.reply(send, 200, details.model_dump(mode="json"))
                return
            monitoring_route = re.fullmatch(
                r"/api/v1/tracking/(trk_[a-f0-9]{32})/monitoring(?:/(pause|res"
                "ume|complete|reactivate))?",
                path,
            )
            if monitoring_route:
                identity, action = monitoring_route.groups()
                if self.monitoring is None:
                    await self.service.owned(principal, identity)
                    if method == "GET" and action is None:
                        await self.reply(
                            send,
                            200,
                            {
                                "status": "NOT_MONITORED",
                                "reason": "Monitoring is unavailable.",
                                "next_investigation": None,
                                "history": [],
                            },
                        )
                        return
                    raise ProductError("UNAVAILABLE")
                if method == "GET" and action is None:
                    query = scope.get("query_string", b"")
                    cursor = re.fullmatch(rb"before=(occ_[a-f0-9]{32})", query) if query else None
                    if query and cursor is None:
                        raise ProductError("INVALID_REQUEST")
                    result = await self.monitoring.read(
                        principal, identity, before=cursor[1].decode("ascii") if cursor else None
                    )
                elif method == "POST" and action:
                    if (
                        headers.get(b"content-type", b"").split(b";", 1)[0] != b"application/json"
                        or await self.body(receive) != {}
                    ):
                        raise ProductError("INVALID_REQUEST")
                    token = headers.get(b"if-match", b"").decode("ascii", errors="ignore")
                    if not re.fullmatch(r'"[a-f0-9]{32}"', token):
                        raise ProductError("INVALID_REQUEST")
                    result = await self.monitoring.control(principal, identity, token[1:-1], action)
                else:
                    raise ProductError("NOT_FOUND")
                await self.reply(send, 200, result)
                return
            research_route = re.fullmatch(
                r"/api/v1/tracking/(trk_[a-f0-9]{32})/research(?:/(res_[a-f0-9]{32})(/cancel)?)?",
                path,
            )
            if research_route:
                identity, run_ref, cancel = research_route.groups()
                if self.research is None:
                    await self.service.owned(principal, identity)
                    if method == "GET" and run_ref is None:
                        await self.reply(
                            send,
                            200,
                            {
                                "available": False,
                                "run": None,
                                **(
                                    {"source_selection": True}
                                    if self.academic_source_selection
                                    else {}
                                ),
                            },
                        )
                        return
                    raise ProductError("UNAVAILABLE")
                if method == "GET" and run_ref is None:
                    research_result = await self.research.current(principal, identity)
                elif method == "GET" and run_ref is not None and cancel is None:
                    research_result = await self.research.read(principal, identity, run_ref)
                elif method == "POST" and (run_ref is None or cancel):
                    if headers.get(b"content-type", b"").split(b";", 1)[0] != b"application/json":
                        raise ProductError("INVALID_REQUEST")
                    command_body = await self.body(receive)
                    rerun_of = command_body.get("rerun_of")
                    resume_from = command_body.get("resume_from")
                    source_command = "source_mode" in command_body
                    if source_command and (
                        run_ref is not None
                        or getattr(self.research, "demo_source_root", None) is None
                        or not set(command_body).issubset(
                            {"source_mode", "previous_run", "resume_from"}
                        )
                        or "previous_run" not in command_body
                        or not isinstance(command_body["source_mode"], str)
                        or command_body["source_mode"] not in {"LIVE", "SNAPSHOT"}
                        or command_body["previous_run"] is not None
                        and (
                            not isinstance(command_body["previous_run"], str)
                            or not re.fullmatch(r"res_[a-f0-9]{32}", command_body["previous_run"])
                        )
                        or (
                            resume_from is not None
                            and (
                                not isinstance(resume_from, str)
                                or not re.fullmatch(r"res_[a-f0-9]{32}", resume_from)
                            )
                        )
                    ):
                        raise ProductError("INVALID_REQUEST")
                    if (
                        not source_command
                        and command_body != {}
                        and (
                            run_ref is not None
                            or set(command_body) not in ({"rerun_of"}, {"resume_from"})
                            or (
                                "rerun_of" in command_body
                                and (
                                    not isinstance(rerun_of, str)
                                    or not re.fullmatch(r"res_[a-f0-9]{32}", rerun_of)
                                )
                            )
                            or (
                                "resume_from" in command_body
                                and (
                                    not isinstance(resume_from, str)
                                    or not re.fullmatch(r"res_[a-f0-9]{32}", resume_from)
                                )
                            )
                        )
                    ):
                        raise ProductError("INVALID_REQUEST")
                    if run_ref is None:
                        if (
                            self.execution_readiness is not None
                            and await self.execution_readiness()
                        ):
                            raise ProductError("PROVIDER_CONFIGURATION_REQUIRED")
                        token = headers.get(b"if-match", b"").decode("ascii", errors="ignore")
                        if not re.fullmatch(r'"[a-f0-9]{32}"', token):
                            raise ProductError("INVALID_REQUEST")
                        if source_command:
                            research_result = await self.research.start(
                                principal,
                                identity,
                                token[1:-1],
                                source_mode=command_body["source_mode"],
                                previous_run=command_body["previous_run"],
                                resume_from=resume_from,
                            )
                        else:
                            research_result = await self.research.start(
                                principal, identity, token[1:-1], rerun_of, resume_from=resume_from
                            )
                    else:
                        research_result = await self.research.cancel(principal, identity, run_ref)
                    status = 202
                else:
                    raise ProductError("NOT_FOUND")
                await self.reply(send, status, research_result)
                return
            if path == "/api/v1/library" or path.startswith("/api/v1/library/"):
                if scope.get("query_string", b""):
                    raise ProductError("INVALID_REQUEST")
                result, status = await self.library_route(principal, method, path, headers, receive)
                await self.reply(send, status, result)
                return
            match = re.fullmatch(r"/api/v1/tracking/(trk_[a-f0-9]{32})(/responses|/changes)?", path)
            if method == "POST":
                content_type = headers.get(b"content-type", b"").split(b";", 1)[0]
                if content_type != b"application/json":
                    raise ProductError("INVALID_REQUEST")
            if path.startswith("/api/v1/knowledge"):
                result, status = await self.knowledge_route(principal, method, path, receive)
                await self.reply(send, status, result)
                return
            if method == "POST" and path == "/api/v1/tracking":
                if self.execution_readiness is not None and await self.execution_readiness():
                    raise ProductError("PROVIDER_CONFIGURATION_REQUIRED")
                view = await self.service.create(
                    principal, parse(CreateTracking, await self.body(receive))
                )
                status = 202
            elif method == "GET" and path == "/api/v1/tracking":
                view = await self.service.list(principal)
            elif match and method == "GET" and not match[2]:
                view, token = await self.service.read(principal, match[1])
                response_headers.append((b"etag", ('"' + token + '"').encode()))
            elif match and method == "POST" and match[2] == "/changes":
                token = headers.get(b"if-match", b"").decode("ascii", errors="ignore")
                if not re.fullmatch(r'"[a-f0-9]{32}"', token):
                    raise ProductError("INVALID_REQUEST")
                view = await self.service.change(
                    principal,
                    match[1],
                    parse(CreateTracking, await self.body(receive)),
                    token[1:-1],
                )
                status = 202
            elif match and method == "DELETE" and not match[2]:
                await self.service.remove(principal, match[1])
                status = 204
                view = None
            elif match and method == "POST" and match[2] == "/responses":
                view = await self.service.respond(
                    principal, match[1], parse(AnswerTracking, await self.body(receive))
                )
                status = 202
            else:
                raise ProductError("NOT_FOUND")
            result = view.model_dump(mode="json", exclude_none=True) if view else {}
        except (KnowledgeConflict, PolicyConflict):
            status, message = ERRORS["CONFLICT"]
            result = {"error": {"code": "CONFLICT", "message": message}}
        except KnowledgeDenied:
            status, message = ERRORS["UNAVAILABLE"]
            result = {"error": {"code": "UNAVAILABLE", "message": message}}
        except ProductError as error:
            code = error.code if error.code in ERRORS else "UNAVAILABLE"
            status, message = ERRORS[code]
            result = {"error": {"code": code, "message": message}}
        except PortError as error:
            code = {
                ErrorCategory.CONCURRENCY_CONFLICT: "CONFLICT",
                ErrorCategory.AUTHORIZATION_DENIED: "NOT_FOUND",
            }.get(error.error.category, "UNAVAILABLE")
            status, message = ERRORS[code]
            result = {"error": {"code": code, "message": message}}
        except Exception:
            # Transport error boundary must never return infrastructure details.
            status, message = ERRORS["UNAVAILABLE"]
            result = {"error": {"code": "UNAVAILABLE", "message": message}}
        finally:
            try:
                if trace_context_owned:
                    await flush_trace()
            finally:
                await selection_scope.aclose()
        await send(
            {
                "type": "http.response.start",
                "status": status,
                "headers": [
                    (b"content-type", b"application/json"),
                    (b"cache-control", b"private, no-store"),
                ]
                + response_headers,
            }
        )
        await send(
            {
                "type": "http.response.body",
                "body": b"" if status == 204 else json.dumps(result).encode("utf-8"),
            }
        )

    async def upload(self, receive: Receive, headers: dict[bytes, bytes]) -> bytes:
        """Raw file body, bounded by the Library's per-file limit."""
        declared = headers.get(b"content-length")
        if declared is not None and (
            not declared.isdigit() or int(declared) > LIBRARY_MAX_FILE_BYTES
        ):
            raise ProductError("LIBRARY_FILE_TOO_LARGE")
        body = bytearray()
        try:
            async with asyncio.timeout(300):
                while True:
                    message = await receive()
                    if message["type"] != "http.request":
                        raise ProductError("INVALID_REQUEST")
                    body.extend(message.get("body", b""))
                    if len(body) > LIBRARY_MAX_FILE_BYTES:
                        raise ProductError("LIBRARY_FILE_TOO_LARGE")
                    if not message.get("more_body"):
                        break
        except TimeoutError:
            raise ProductError("INVALID_REQUEST") from None
        return bytes(body)

    async def library_route(
        self,
        principal: Principal,
        method: str,
        path: str,
        headers: dict[bytes, bytes],
        receive: Receive,
    ) -> tuple[dict[str, Any], int]:
        if self.library is None:
            raise ProductError("LIBRARY_UNAVAILABLE")
        library = self.library

        def header(name: bytes) -> str | None:
            value = headers.get(name)
            if value is None:
                return None
            try:
                return unquote(value.decode("ascii"), errors="strict")
            except (UnicodeError, ValueError):
                raise ProductError("INVALID_REQUEST") from None

        async def json_body() -> dict[str, Any]:
            if headers.get(b"content-type", b"").split(b";", 1)[0] != b"application/json":
                raise ProductError("INVALID_REQUEST")
            return await self.body(receive)

        if path == "/api/v1/library" and method == "GET":
            overview = await library.overview(principal)
            if self.library_answers is not None:
                limit = await self.library_answers.limit()
                overview["answers"] = {
                    k: limit[k]
                    for k in (
                        "max_calls",
                        "max_usd",
                        "used_calls",
                        "used_usd",
                        "approximate_questions_left",
                    )
                }
            if self.library_assumptions is not None:
                freshness = await self.library_assumptions.freshness(principal)
                empty = {"watched": 0, "challenged": 0, "proposed": 0}
                for item in overview["documents"]:
                    item["assumptions"] = freshness.get(item["id"], empty)
                overview["assumption_watch"] = {
                    "watched": sum(v["watched"] for v in freshness.values()),
                    "challenged": sum(v["challenged"] for v in freshness.values()),
                }
            return overview, 200
        if path == "/api/v1/library/documents" and method == "POST":
            filename = header(b"x-pib-filename")
            if filename is None:
                raise ProductError("INVALID_REQUEST")
            content = await self.upload(receive, headers)
            return (
                await library.upload(
                    principal,
                    filename,
                    content,
                    header(b"x-pib-title"),
                    header(b"x-pib-collection"),
                ),
                202,
            )
        document = re.fullmatch(r"/api/v1/library/documents/(doc_[a-f0-9]{32})(/content)?", path)
        if document:
            identity, content_route = document.groups()
            if content_route:
                if method != "PUT":
                    raise ProductError("NOT_FOUND")
                filename = header(b"x-pib-filename")
                if filename is None:
                    raise ProductError("INVALID_REQUEST")
                content = await self.upload(receive, headers)
                return await library.replace(principal, identity, filename, content), 202
            if method == "GET":
                return await library.document(principal, identity), 200
            if method == "PATCH":
                return await library.rename(principal, identity, await json_body()), 200
            if method == "DELETE":
                return await library.delete(principal, identity), 200
            raise ProductError("NOT_FOUND")
        watch = self.library_assumptions
        assumptions = re.fullmatch(
            r"/api/v1/library/documents/(doc_[a-f0-9]{32})/assumptions(/own)?", path
        )
        if assumptions:
            if watch is None:
                raise ProductError("LIBRARY_UNAVAILABLE")
            owned_doc, own = assumptions.group(1), assumptions.group(2)
            if own and method == "POST":
                return await watch.add_own(principal, owned_doc, await json_body()), 200
            if own:
                raise ProductError("NOT_FOUND")
            if method == "GET":
                return await watch.document(principal, owned_doc), 200
            if method == "POST":
                return await watch.extract(principal, owned_doc), 200
            raise ProductError("NOT_FOUND")
        if path == "/api/v1/library/watch" and method == "GET":
            if watch is None:
                raise ProductError("LIBRARY_UNAVAILABLE")
            return await watch.watch_list(principal), 200
        if path == "/api/v1/library/watch/preferences":
            if watch is None:
                raise ProductError("LIBRARY_UNAVAILABLE")
            if method == "GET":
                return await watch.preferences(principal), 200
            if method == "PATCH":
                return await watch.set_preferences(principal, await json_body()), 200
            raise ProductError("NOT_FOUND")
        assumption = re.fullmatch(
            r"/api/v1/library/assumptions/(asm_[a-f0-9]{32})"
            r"(/watch|/unwatch|/screen|/settings|/check)?",
            path,
        )
        if assumption:
            if watch is None:
                raise ProductError("LIBRARY_UNAVAILABLE")
            identity, action = assumption.groups()
            if action is None and method == "PATCH":
                return await watch.set_status(principal, identity, await json_body()), 200
            if action == "/screen" and method == "POST":
                return await watch.screen(principal, identity, await json_body()), 200
            if action == "/watch" and method == "POST":
                body = await json_body()
                if self.execution_readiness is not None and await self.execution_readiness():
                    raise ProductError("PROVIDER_CONFIGURATION_REQUIRED")
                return await watch.watch(principal, identity, body), 200
            if action == "/unwatch" and method == "POST":
                return await watch.unwatch(principal, identity), 200
            if action == "/settings" and method == "PATCH":
                return await watch.update_settings(principal, identity, await json_body()), 200
            if action == "/check" and method == "POST":
                return await watch.check_now(principal, identity), 200
            raise ProductError("NOT_FOUND")
        if path.startswith("/api/v1/library/answers"):
            answers = self.library_answers
            if answers is None:
                raise ProductError("LIBRARY_UNAVAILABLE")
            if path == "/api/v1/library/answers" and method == "POST":
                return await answers.ask(principal, await json_body()), 200
            if path == "/api/v1/library/answers" and method == "GET":
                return await answers.history(principal), 200
            answer = re.fullmatch(r"/api/v1/library/answers/(ans_[a-f0-9]{32})", path)
            if answer and method == "GET":
                return await answers.read(principal, answer.group(1)), 200
            if answer and method == "DELETE":
                return await answers.delete(principal, answer.group(1)), 200
            raise ProductError("NOT_FOUND")
        if path == "/api/v1/library/search" and method == "POST":
            return await library.search(principal, await json_body()), 200
        if path == "/api/v1/library/collections" and method == "POST":
            return await library.create_collection(principal, await json_body()), 201
        collection = re.fullmatch(
            r"/api/v1/library/collections/(col_[a-f0-9]{32})"
            r"(?:/documents/(doc_[a-f0-9]{32}))?",
            path,
        )
        if collection:
            identity, member = collection.groups()
            if member is not None and method in {"PUT", "DELETE"}:
                return (
                    await library.set_member(principal, identity, member, method == "PUT"),
                    200,
                )
            if member is None and method == "PATCH":
                return await library.rename_collection(principal, identity, await json_body()), 200
            if member is None and method == "DELETE":
                return await library.delete_collection(principal, identity), 200
        raise ProductError("NOT_FOUND")

    async def reply(self, send: Send, status: int, result: dict[str, Any]) -> None:
        await send(
            {
                "type": "http.response.start",
                "status": status,
                "headers": [
                    (b"content-type", b"application/json"),
                    (b"cache-control", b"private, no-store"),
                ],
            }
        )
        await send({"type": "http.response.body", "body": json.dumps(result).encode("utf-8")})

    async def knowledge_route(
        self, principal: Principal, method: str, path: str, receive: Receive
    ) -> tuple[dict[str, Any], int]:
        if self.knowledge is None:
            if method == "GET" and path == "/api/v1/knowledge":
                return {"status": "UNAVAILABLE"}, 200
            raise ProductError("UNAVAILABLE")
        product = self.knowledge
        if method == "GET" and path == "/api/v1/knowledge":
            return await product.view(principal), 200
        correction = re.fullmatch(
            r"/api/v1/knowledge/corrections/(knowledge-correction:[a-f0-9]{64})", path
        )
        if method == "GET" and correction:
            return await product.correction_status(principal, correction[1]), 200
        if method != "POST":
            raise ProductError("NOT_FOUND")
        value = await self.body(receive)
        if path == "/api/v1/knowledge/controls":
            controls = parse(ControlMutation, value)
            await product.capability.set_controls(
                principal,
                learning=controls.learning_enabled,
                personalization=controls.personalization_enabled,
                expected_generation=controls.expected_generation,
                idempotency_key=controls.idempotency_key,
            )
        elif path == "/api/v1/knowledge/corrections":
            if self.execution_readiness is not None and await self.execution_readiness():
                raise ProductError("PROVIDER_CONFIGURATION_REQUIRED")
            try:
                return await product.correct(principal, parse(CorrectionMutation, value)), 202
            except PortError as error:
                # Only this pre-write, authenticated correction admission veto is
                # safe to explain. Other authorization denials remain opaque.
                if (
                    error.error.category == ErrorCategory.AUTHORIZATION_DENIED
                    and error.error.code == "CORRECTION_PRIVACY_DENIED"
                ):
                    raise ProductError("KNOWLEDGE_PRIVACY_DENIED") from None
                raise
        elif path == "/api/v1/knowledge/delete":
            delete = parse(DeleteMutation, value)
            result = await product.capability.delete(
                principal,
                delete.narrative_id,
                expected_generation=delete.expected_generation,
                idempotency_key=delete.idempotency_key,
            )
            return {"deletion": asdict(result), "knowledge": await product.view(principal)}, 200
        elif path == "/api/v1/knowledge/clear":
            clear = parse(OwnerMutation, value)
            result = await product.capability.clear_all(
                principal,
                expected_generation=clear.expected_generation,
                idempotency_key=clear.idempotency_key,
            )
            return {"deletion": asdict(result), "knowledge": await product.view(principal)}, 200
        else:
            raise ProductError("NOT_FOUND")
        return await product.view(principal), 200
