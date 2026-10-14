"""Read-only authority/version tests. No semantic-quality claims or paid calls."""

import json

import pytest

from pib.api.product_api import ProductAPI
from pib.application.models import ProductError
from pib.application.orchestration.service import ApplicationOrchestrator
from pib.application.workbench import ConversationHistory, ResearchWorkbench
from pib.bootstrap.durable_runtime import deployed_versions
from pib.identity.models import AuthorizationDecision, Principal
from tests.presentation_support import OWNER, canonical, run


class Tracking:
    def __init__(self, record):
        self.record = record
        self.reads = 0

    async def get(self, principal, identity):
        self.reads += 1
        return (
            self.record
            if self.record and principal == OWNER and identity == self.record.id
            else None
        )


class Canonical:
    def __init__(self, intent):
        self.intent = intent
        self.calls = []

    async def get_version(self, principal, conversation, version):
        self.calls.append((principal, conversation, version))
        return self.intent


class History:
    def __init__(self):
        self.calls = 0
        self.after_read = lambda: None

    async def read(self, record):
        self.calls += 1
        self.after_read()
        return ConversationHistory(status="UNAVAILABLE", limitations=("No retained history.",))


class Authorization:
    def __init__(self):
        self.allowed = True
        self.calls = []

    async def authorize(self, request):
        self.calls.append(request)
        return AuthorizationDecision(
            allowed=self.allowed, policy_version="test", reason_code="test"
        )


def setup():
    intent = canonical(version=3)
    record = ApplicationOrchestrator(None, deployed_versions("test", "test")).create_record(
        OWNER, "Original words"
    )
    record = record.model_copy(
        update={
            "state": "saved",
            "canonical_ref": intent.canonical_ref,
            "canonical_version": 3,
            "start": record.start.model_copy(
                update={"input": {"conversation_id": intent.conversation_id}}
            ),
        }
    )
    tracking, reader, history, authorization = (
        Tracking(record),
        Canonical(intent),
        History(),
        Authorization(),
    )
    workbench = ResearchWorkbench(
        tracking, reader, history, authorization, dev_owners=frozenset({OWNER})
    )
    return workbench, tracking, reader, history, authorization


def test_exact_accepted_version_no_semantic_dispatch_or_latest_lookup():
    workbench, tracking, reader, history, authorization = setup()
    result = run(workbench.read(OWNER, tracking.record.id, tracking.record.edit_token))
    assert result.canonical == canonical(version=3)
    assert reader.calls == [(OWNER, "conversation:one", 3)]
    assert result.research_status == "NOT_RESEARCHED"
    assert history.calls == 1
    assert all(call.action == "pii.context.read" for call in authorization.calls)


def test_opaque_evidence_digest_does_not_withhold_authorized_canonical_view():
    workbench, tracking, reader, _, _ = setup()
    digest = "b5f724f5c57ffa78045587476567e775d0c1c8855ce7f454eb051102a1e30a56"
    payload = reader.intent.semantic_payload
    goal = payload.goal.model_copy(update={"evidence_refs": ("evidence:" + digest,)})
    reader.intent = reader.intent.model_copy(
        update={"semantic_payload": payload.model_copy(update={"goal": goal})}
    )
    result = run(workbench.read(OWNER, tracking.record.id, tracking.record.edit_token))
    assert result.canonical.semantic_payload.goal.evidence_refs == ("evidence:" + digest,)


@pytest.mark.parametrize("text", ["Card 4111 1111 1111 1111", "api_key=secret"])
def test_workbench_keeps_narrative_payment_and_secret_withholding(text):
    workbench, tracking, reader, history, _ = setup()
    payload = reader.intent.semantic_payload
    reader.intent = reader.intent.model_copy(
        update={
            "semantic_payload": payload.model_copy(
                update={"goal": payload.goal.model_copy(update={"text": text})}
            )
        }
    )
    with pytest.raises(ProductError, match="UNAVAILABLE"):
        run(workbench.read(OWNER, tracking.record.id, tracking.record.edit_token))
    assert history.calls == 0


@pytest.mark.parametrize("defect", [None, "version", "reference", "superseded", "revoked"])
def test_selected_saved_run_keeps_exact_current_canonical_and_read_only_authority(defect):
    workbench, tracking, _, _, _ = setup()
    calls = []
    ref = "res_" + "7" * 32

    class Research:
        async def current(self, *args, **kwargs):
            raise AssertionError("Selected run must not be replaced by latest attempt")

        async def read(self, principal, identity, run_ref, *, diagnostics=False):
            calls.append((principal, identity, run_ref, diagnostics))
            return {
                "run_id": ref,
                "canonical_ref": "other"
                if defect == "reference"
                else tracking.record.canonical_ref,
                "canonical_version": 4 if defect == "version" else 3,
                "status": "SUPERSEDED"
                if defect == "superseded"
                else "REVOKED"
                if defect == "revoked"
                else "COMPLETED",
            }

    workbench.research = Research()
    if defect:
        with pytest.raises(ProductError, match="CONFLICT"):
            run(workbench.read(OWNER, tracking.record.id, tracking.record.edit_token, run_ref=ref))
    else:
        result = run(
            workbench.read(OWNER, tracking.record.id, tracking.record.edit_token, run_ref=ref)
        )
        assert result.research["run_id"] == ref
        assert result.research_available is False
    assert calls == [(OWNER, tracking.record.id, ref, True)]


@pytest.mark.parametrize(
    "case",
    [
        "disabled",
        "foreign",
        "tenant",
        "denied",
        "removed",
        "stale",
        "editing",
        "missing",
        "wrong_version",
    ],
)
def test_fail_closed(case):
    workbench, tracking, reader, history, authorization = setup()
    principal, identity, token = OWNER, tracking.record.id, tracking.record.edit_token
    expected = "NOT_FOUND"
    if case == "disabled":
        workbench.dev_owners = frozenset()
    if case == "foreign":
        principal = Principal(user_id="other")
    if case == "tenant":
        principal = OWNER.model_copy(update={"tenant_id": "other"})
    if case == "denied":
        authorization.allowed = False
    if case == "removed":
        tracking.record = None
    if case == "stale":
        token, expected = "0" * 32, "CONFLICT"
    if case == "editing":
        tracking.record = tracking.record.model_copy(update={"state": "working"})
        expected = "CONFLICT"
    if case == "missing":
        reader.intent = None
    if case == "wrong_version":
        reader.intent, expected = canonical(version=4), "CONFLICT"
    with pytest.raises(ProductError) as error:
        run(workbench.read(principal, identity, token))
    assert error.value.code == expected
    assert history.calls == 0
    if case in {"disabled", "foreign", "tenant", "denied"}:
        assert tracking.reads == 0


@pytest.mark.parametrize("race", ["edit", "delete", "revoke"])
def test_racing_change_never_returns_stale_private_body(race):
    workbench, tracking, _, history, authorization = setup()
    identity, token = tracking.record.id, tracking.record.edit_token

    def mutate():
        if race == "edit":
            tracking.record = tracking.record.model_copy(update={"edit_token": "f" * 32})
        if race == "delete":
            tracking.record = None
        if race == "revoke":
            authorization.allowed = False

    history.after_read = mutate
    with pytest.raises(ProductError):
        run(workbench.read(OWNER, identity, token))


def test_real_asgi_route_authentication_scope_and_no_store():
    workbench, tracking, _, _, _ = setup()

    class Authentication:
        async def authenticate(self, bearer):
            return OWNER

    api = ProductAPI(None, Authentication(), workbench=workbench)

    async def request(path, headers):
        sent = []

        async def receive():
            raise AssertionError("Read route must not consume a body")

        async def send(value):
            sent.append(value)

        await api({"method": "GET", "path": path, "headers": headers}, receive, send)
        return sent[0], json.loads(sent[1]["body"])

    path = f"/api/v1/tracking/{tracking.record.id}/workbench"
    start, _ = run(request(path, []))
    assert start["status"] == 401
    headers = [
        (b"authorization", b"Bearer test"),
        (b"if-match", f'"{tracking.record.edit_token}"'.encode()),
    ]
    start, value = run(request(path, headers))
    assert start["status"] == 200
    assert (b"cache-control", b"private, no-store") in start["headers"]
    assert value["canonical"]["version"] == 3
    assert "working_state" not in json.dumps(value)
    start, _ = run(request(path, headers[:1]))
    assert start["status"] == 400
    workbench.dev_owners = frozenset()
    start, value = run(request("/api/v1/capabilities", headers[:1]))
    assert start["status"] == 200 and value == {"research_workbench": False}
    start, _ = run(request(path, headers))
    assert start["status"] == 404


@pytest.mark.parametrize(
    "query",
    [
        b"run_id=invalid",
        b"other=res_" + b"7" * 32,
        b"\xff",
        b"run_id=res_" + b"7" * 32 + b"&run_id=res_" + b"8" * 32,
    ],
)
def test_selected_run_query_rejects_malformed_or_ambiguous_ids(query):
    workbench, tracking, _, _, _ = setup()

    class Authentication:
        async def authenticate(self, bearer):
            return OWNER

    async def exercise():
        responses = []

        async def receive():
            raise AssertionError("Read only")

        async def send(response):
            responses.append(response)

        await ProductAPI(None, Authentication(), workbench=workbench)(
            {
                "method": "GET",
                "path": f"/api/v1/tracking/{tracking.record.id}/workbench",
                "query_string": query,
                "headers": [
                    (b"authorization", b"Bearer test"),
                    (b"if-match", f'"{tracking.record.edit_token}"'.encode()),
                ],
            },
            receive,
            send,
        )
        assert responses[0]["status"] == 400

    run(exercise())
