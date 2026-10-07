"""Product boundary tests use deterministic plumbing, not semantic evidence."""

import asyncio
import json
from types import SimpleNamespace

import pytest

from pib.api.product_api import ProductAPI
from pib.application.models import AnswerTracking, CreateTracking, ProductError
from pib.application.orchestration.policy import product_state
from pib.application.orchestration.projection import FormationProjection
from pib.application.orchestration.service import ApplicationOrchestrator
from pib.application.services.tracking import TrackingService
from pib.bootstrap.durable_runtime import deployed_versions
from pib.core.errors import ErrorCategory, PortError
from pib.identity.models import Principal
from pib.memory.models import ContextResult
from pib.persistence.models import ConversationEvidence
from pib.runtime.models import HumanInputRequest, RunSnapshot
from pib.runtime.policy import fail

PRINCIPAL = Principal(user_id="user:one")
VERSIONS = deployed_versions("test", "test")


def run(coroutine):
    with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:
        return runner.run(coroutine)


class Repository:
    def __init__(self):
        self.records = {}
        self.responses = {}

    async def create(self, record):
        self.records[record.id] = record

    async def get(self, principal, identity):
        value = self.records.get(identity)
        return value if value and value.start.principal == principal else None

    async def admitted(self, principal, identity):
        self.records[identity] = self.records[identity].model_copy(update={"admitted": True})

    async def project(self, principal, identity, view, ref=None, version=None, revision=0):
        self.records[identity] = self.records[identity].model_copy(
            update={
                "state": view.state,
                "canonical_ref": ref,
                "canonical_version": version,
            }
        )

    async def response(self, principal, identity, question):
        return self.responses.get((identity, question))

    async def reserve_response(self, command):
        key = (command.tracking_id, command.question_id)
        prior = self.responses.setdefault(key, command)
        if prior.answer_fingerprint != command.answer_fingerprint:
            raise ProductError("CONFLICT")
        return prior

    async def pending(self, principal, identity):
        return tuple(
            c for (i, _), c in self.responses.items() if i == identity and not c.dispatched
        )

    async def dispatched(self, command):
        self.responses[command.tracking_id, command.question_id] = command.model_copy(
            update={"dispatched": True}
        )


class Runtime:
    def __init__(self):
        self.starts = []
        self.resumes = []
        self.snapshots = {}
        self.fail_once = False

    async def start(self, request):
        self.starts.append(request)
        snapshot = self.snapshots.setdefault(
            request.agent_run_id,
            RunSnapshot(
                agent_run_id=request.agent_run_id,
                status="RUNNING",
                revision=1,
                versions=VERSIONS,
                usage={},
            ),
        )
        if self.fail_once:
            self.fail_once = False
            raise fail(ErrorCategory.PERSISTENCE_UNAVAILABLE, "lost_ack")
        return snapshot

    async def status(self, request):
        return self.snapshots[request.agent_run_id]

    async def resume(self, request):
        self.resumes.append(request)
        self.snapshots[request.agent_run_id] = RunSnapshot(
            agent_run_id=request.agent_run_id,
            status="RUNNING",
            revision=3,
            versions=VERSIONS,
            usage={},
        )
        if self.fail_once:
            self.fail_once = False
            raise fail(ErrorCategory.PERSISTENCE_UNAVAILABLE, "lost_ack")
        return self.snapshots[request.agent_run_id]


class Domain:
    async def get(self, principal, ref):
        if ref.startswith("choice:"):
            return ConversationEvidence(
                evidence_ref=ref,
                conversation_id=self.conversation,
                original_expression=ref.removeprefix("choice:"),
                role="user",
            )
        return None

    async def lookup(self, principal, request):
        return ContextResult(evidence=(), truncated=False)

    async def get_version(self, principal, conversation, version):
        return self.canonical


@pytest.fixture
def setup():
    repository, runtime, domain = Repository(), Runtime(), Domain()
    service = TrackingService(
        repository,
        ApplicationOrchestrator(runtime, VERSIONS),
        FormationProjection(domain, domain, lambda _: domain),
    )
    return service, repository, runtime, domain


def waiting(setup, mode="SINGLE_SELECT", **controls):
    service, repository, runtime, domain = setup
    created = run(service.create(PRINCIPAL, CreateTracking(message="Follow local plays")))
    record = repository.records[created.id]
    domain.conversation = record.start.input["conversation_id"]
    runtime.snapshots[record.start.agent_run_id] = RunSnapshot(
        agent_run_id=record.start.agent_run_id,
        status="WAITING_FOR_USER",
        revision=2,
        versions=VERSIONS,
        usage={},
        pending_input=HumanInputRequest(
            interaction_ref="interaction:one",
            input_schema_version="intent-response-v0.1",
            payload={
                "target": "city",
                "reason": "location required",
                "question": "Which city?",
                "candidate_refs": ["choice:Pune", "choice:Mumbai"],
                "response_mode": mode,
                "allow_other": True,
                "allow_skip": True,
                **controls,
            },
        ),
    )
    return run(service.current(PRINCIPAL, created.id))


def test_create_server_identity_and_crash_safe_admission(setup):
    service, repository, runtime, _ = setup
    runtime.fail_once = True
    created = run(service.create(PRINCIPAL, CreateTracking(message="Real original wording")))
    identity = next(iter(repository.records))
    assert created.id == identity and created.state == "working"
    view = run(service.current(PRINCIPAL, identity))
    assert view.state == "working"
    assert runtime.starts[0] == runtime.starts[1]
    assert runtime.starts[0].principal == PRINCIPAL
    assert (
        runtime.starts[0].input["latest_user_input"]["original_expression"]
        == "Real original wording"
    )
    assert repository.records[identity].admitted


def test_exact_choices_resume_same_run_and_duplicate(setup):
    service, repository, runtime, _ = setup
    view = waiting(setup)
    assert [o.label for o in view.question.options] == ["Pune", "Mumbai"]
    assert "interaction:" not in view.model_dump_json()
    answer = AnswerTracking(question_id=view.question.id, option_id=view.question.options[1].id)
    run(service.respond(PRINCIPAL, view.id, answer))
    request = runtime.resumes[0]
    assert request.agent_run_id == repository.records[view.id].start.agent_run_id
    assert request.expected_revision == 2
    assert request.response.payload["selected_candidate_refs"] == ["choice:Mumbai"]
    assert request.response.payload["original_expression"] == "Mumbai"
    run(service.respond(PRINCIPAL, view.id, answer))
    assert len(runtime.resumes) == 1
    with pytest.raises(ProductError, match="CONFLICT"):
        run(
            service.respond(
                PRINCIPAL,
                view.id,
                AnswerTracking(question_id=view.question.id, message="Different"),
            )
        )


def test_lost_resume_ack_reuses_exact_request(setup):
    service, _, runtime, _ = setup
    view = waiting(setup)
    runtime.fail_once = True
    with pytest.raises(PortError):
        run(
            service.respond(
                PRINCIPAL, view.id, AnswerTracking(question_id=view.question.id, message="Nashik")
            )
        )
    assert run(service.current(PRINCIPAL, view.id)).state == "working"
    assert runtime.resumes[0] == runtime.resumes[1]


@pytest.mark.parametrize(
    "answer",
    [
        {"message": "Nashik"},
        {"skip": True},
        {"option_ids": [0, 1]},
    ],
)
def test_open_skip_and_multiple(setup, answer):
    service, _, runtime, _ = setup
    view = waiting(setup, mode="MULTI_SELECT")
    if "option_ids" in answer:
        answer = {"option_ids": [o.id for o in view.question.options]}
    run(service.respond(PRINCIPAL, view.id, AnswerTracking(question_id=view.question.id, **answer)))
    assert len(runtime.resumes) == 1


@pytest.mark.parametrize(
    "answer",
    [
        {"option_id": "invented"},
        {"skip": True},
        {"message": "Other"},
        {"option_ids": [0, 1]},
    ],
)
def test_forbidden_controls_and_stale_question(setup, answer):
    service, _, runtime, _ = setup
    view = waiting(setup, allow_other=False, allow_skip=False)
    if "option_ids" in answer:
        answer = {"option_ids": [o.id for o in view.question.options]}
    with pytest.raises(ProductError, match="INVALID_REQUEST"):
        run(
            service.respond(
                PRINCIPAL, view.id, AnswerTracking(question_id=view.question.id, **answer)
            )
        )
    with pytest.raises(ProductError, match="CONFLICT"):
        run(
            service.respond(
                PRINCIPAL, view.id, AnswerTracking(question_id="q_" + "0" * 64, message="Stale")
            )
        )
    assert not runtime.resumes


def test_owner_isolation(setup):
    service, _, _, _ = setup
    view = waiting(setup)
    foreign = Principal(user_id="user:other")
    with pytest.raises(ProductError, match="NOT_FOUND"):
        run(service.current(foreign, view.id))
    with pytest.raises(ProductError, match="NOT_FOUND"):
        run(
            service.respond(
                foreign, view.id, AnswerTracking(question_id=view.question.id, message="Foreign")
            )
        )


def test_saved_projection_requires_exact_canonical_result_and_never_writes(setup):
    service, repository, runtime, domain = setup
    created = run(service.create(PRINCIPAL, CreateTracking(message="Follow theatre")))
    record = repository.records[created.id]
    domain.canonical = SimpleNamespace(
        canonical_ref="canonical:one",
        provenance_refs=(),
        semantic_payload=SimpleNamespace(
            goal=SimpleNamespace(text="Track theatre"),
            subjects=(SimpleNamespace(text="Marathi theatre"),),
        ),
    )
    runtime.snapshots[record.start.agent_run_id] = RunSnapshot(
        agent_run_id=record.start.agent_run_id,
        status="COMPLETED",
        revision=4,
        versions=VERSIONS,
        usage={},
        result_ref="canonical:one@1",
    )
    view = run(service.current(PRINCIPAL, created.id))
    assert view.state == "saved" and view.title == "Marathi theatre"
    assert repository.records[created.id].canonical_ref == "canonical:one"
    assert repository.records[created.id].canonical_version == 1
    domain.canonical = None
    with pytest.raises(ProductError, match="UNAVAILABLE"):
        run(service.current(PRINCIPAL, created.id))


def test_missing_choice_source_fails_closed_instead_of_exposing_refs(setup):
    service, _, _, domain = setup
    view = waiting(setup)

    async def missing(principal, ref):
        return None

    domain.get = missing
    with pytest.raises(ProductError, match="UNAVAILABLE"):
        run(service.current(PRINCIPAL, view.id))


@pytest.mark.parametrize(
    "status,ref,state",
    [
        ("CREATED", None, "working"),
        ("RUNNING", None, "working"),
        ("COMPLETED", "canonical:1@1", "saved"),
        ("COMPLETED", None, "error"),
        ("CANCELLED", None, "error"),
    ],
)
def test_transition_policy(status, ref, state):
    snapshot = RunSnapshot(
        agent_run_id="run:1", status=status, revision=1, versions=VERSIONS, usage={}, result_ref=ref
    )
    assert product_state(snapshot) == state


class Authentication:
    async def authenticate(self, token):
        if token != "valid":
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, "secret_internal_detail")
        return PRINCIPAL


def http(api, path="/api/v1/tracking", method="POST", body=None, token="valid"):
    async def call():
        sent = []

        async def receive():
            return {"type": "http.request", "body": json.dumps(body).encode()}

        async def send(message):
            sent.append(message)

        await api(
            {
                "type": "http",
                "method": method,
                "path": path,
                "headers": [
                    (b"authorization", ("Bearer " + token).encode()),
                    (b"content-type", b"application/json"),
                ],
            },
            receive,
            send,
        )
        return sent[0]["status"], json.loads(sent[1]["body"]), sent[0]["headers"]

    return run(call())


@pytest.mark.parametrize(
    "body",
    [
        None,
        [],
        {},
        {"message": " "},
        {"message": "x" * 8001},
        {"message": "x", "user_id": "attacker"},
        {"message": "x", "tenant_id": "tenant"},
        {"message": "x", "principal": {}},
        {"message": "x", "limits": {}},
    ],
)
def test_api_request_bounds_and_identity(setup, body):
    service, _, runtime, _ = setup
    status, value, headers = http(ProductAPI(service, Authentication()), body=body)
    assert status == 400
    assert value["error"]["code"] == "INVALID_REQUEST"
    assert (b"cache-control", b"private, no-store") in headers
    assert not runtime.starts


def test_api_auth_create_get_cross_user_and_internal_sanitization(setup):
    service, _, runtime, _ = setup
    api = ProductAPI(service, Authentication())
    assert http(api, body={"message": "x"}, token="bad")[0] == 401
    status, value, _ = http(api, body={"message": "Follow deep learning"})
    assert status == 202 and value["state"] == "working"
    assert http(api, path="/api/v1/tracking/" + value["id"], method="GET")[0] == 200
    assert http(api, path="/api/v1/tracking/trk_" + "f" * 32, method="GET")[0] == 404

    async def broken(request):
        raise RuntimeError("PostgreSQL provider token stack trace")

    runtime.start = broken
    status, value, _ = http(api, body={"message": "x"})
    assert status == 503 and "PostgreSQL" not in json.dumps(value)


def test_api_answer_mapping_and_all_routes_require_authentication(setup):
    service, _, runtime, _ = setup
    view = waiting(setup)
    api = ProductAPI(service, Authentication())
    path = "/api/v1/tracking/" + view.id
    answer = {"question_id": view.question.id, "message": "Nashik"}
    assert http(api, path=path, method="GET", token="")[0] == 401
    assert http(api, path=path + "/responses", body=answer, token="bad")[0] == 401
    status, value, _ = http(api, path=path + "/responses", body=answer)
    assert status == 202 and value["state"] == "working"
    assert runtime.resumes[0].response.payload["original_expression"] == "Nashik"
