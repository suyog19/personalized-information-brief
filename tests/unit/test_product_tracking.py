"""Product boundary tests use deterministic plumbing, not semantic evidence."""

import asyncio
import json
from datetime import UTC, datetime

import pytest

from pib.api.product_api import ProductAPI
from pib.application.models import AnswerTracking, CreateTracking, ProductError
from pib.application.orchestration.policy import product_state
from pib.application.orchestration.projection import FormationProjection
from pib.application.orchestration.service import ApplicationOrchestrator
from pib.application.services.tracking import TrackingService
from pib.bootstrap.durable_runtime import deployed_versions
from pib.core.errors import ErrorCategory, PortError
from pib.core.intent import IntentSemanticPayload
from pib.identity.models import Principal
from pib.memory.models import ContextResult
from pib.persistence.models import ConversationEvidence
from pib.runtime.models import HumanInputRequest, RunSnapshot
from pib.runtime.policy import fail
from tests.presentation_support import canonical as presentation_canonical
from tests.presentation_support import service as presentation_service

PRINCIPAL = Principal(user_id="user:one")
VERSIONS = deployed_versions("test", "test")


def run(coroutine):
    with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:
        return runner.run(coroutine)


class Repository:
    def __init__(self):
        self.records = {}
        self.responses = {}
        self.changes = {}
        self.removed = set()

    async def create(self, record):
        self.records[record.id] = record

    async def get(self, principal, identity):
        value = self.records.get(identity)
        return (
            value
            if value and value.start.principal == principal and identity not in self.removed
            else None
        )

    async def list(self, principal):
        return tuple(
            r
            for r in self.records.values()
            if r.start.principal == principal and r.id not in self.removed
        )

    async def remove(self, principal, identity):
        record = self.records.get(identity)
        if record is None or record.start.principal != principal or record.removal_completed:
            raise ProductError("NOT_FOUND")
        self.removed.add(identity)
        if record.removed_at is None:
            record = record.model_copy(update={"removed_at": datetime.now(UTC)})
            self.records[identity] = record
        return record

    async def complete_removal(self, record):
        self.records[record.id] = self.records[record.id].model_copy(
            update={"removal_completed": True}
        )

    async def presentation_records(self, after):
        return tuple(
            r
            for r in sorted(self.records.values(), key=lambda r: r.id)
            if r.id not in self.removed
            and r.id > (after or "")
            and (
                r.state != "saved"
                or any(
                    scope[:2] == (r.start.principal.tenant_id, r.start.principal.user_id)
                    and key.canonical_ref == r.canonical_ref
                    and key.canonical_version == r.canonical_version
                    and scope not in self.presentations.values
                    for scope, key in self.presentations.requests.items()
                )
            )
        )

    async def pending_removals(self):
        return tuple(r for r in self.records.values() if r.removed_at and not r.removal_completed)

    async def change(self, principal, command):
        current = await self.get(principal, command.tracking_id)
        if current is None:
            raise ProductError("NOT_FOUND")
        key = (command.tracking_id, command.expected_token)
        if key in self.changes:
            if self.changes[key].message_fingerprint != command.message_fingerprint:
                raise ProductError("CONFLICT")
            return current
        if current.edit_token != command.expected_token or current.state != "saved":
            raise ProductError("CONFLICT")
        self.changes[key] = command
        self.records[current.id] = command.record
        return command.record

    async def admitted(self, principal, identity, run_id=None):
        self.records[identity] = self.records[identity].model_copy(update={"admitted": True})

    async def project(
        self, principal, identity, view, ref=None, version=None, revision=0, run_id=None
    ):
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
        self.cancels = []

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

    async def cancel(self, request):
        self.cancels.append(request)
        snapshot = self.snapshots[request.agent_run_id]
        if snapshot.revision != request.expected_revision:
            raise fail(ErrorCategory.CONCURRENCY_CONFLICT, "STALE_REVISION")
        self.snapshots[request.agent_run_id] = snapshot.model_copy(
            update={"status": "CANCELLED", "revision": snapshot.revision + 1, "pending_input": None}
        )
        if self.fail_once:
            self.fail_once = False
            raise fail(ErrorCategory.PERSISTENCE_UNAVAILABLE, "lost_cancel_ack")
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
    presentation, _, _, _ = presentation_service(reader=domain)
    repository.presentations = presentation.repository
    service = TrackingService(
        repository,
        ApplicationOrchestrator(runtime, VERSIONS),
        FormationProjection(presentation, domain, lambda _: domain),
        presentation,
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
    domain.canonical = presentation_canonical(
        goal={
            "text": "Track theatre",
            "authority": "CURRENT_USER",
            "evidence_refs": ["evidence:one"],
        },
        subjects=[
            {
                "text": "Marathi theatre",
                "authority": "CURRENT_USER",
                "evidence_refs": ["evidence:one"],
            }
        ],
    ).model_copy(update={"conversation_id": record.start.input["conversation_id"]})
    runtime.snapshots[record.start.agent_run_id] = RunSnapshot(
        agent_run_id=record.start.agent_run_id,
        status="COMPLETED",
        revision=4,
        versions=VERSIONS,
        usage={},
        result_ref="canonical:one@1",
    )
    run(service.current(PRINCIPAL, created.id))
    run(service.reconcile_presentations())
    view = run(service.current(PRINCIPAL, created.id))
    assert view.state == "saved" and view.title == "Marathi theatre"
    assert repository.records[created.id].canonical_ref == "canonical:one"
    assert repository.records[created.id].canonical_version == 1
    domain.canonical = None
    with pytest.raises(ProductError, match="UNAVAILABLE"):
        run(service.current(PRINCIPAL, created.id))


def test_revised_details_project_current_constraints_not_superseded_expressions(setup):
    service, repository, _, domain = setup
    created = run(service.create(PRINCIPAL, CreateTracking(message="Outdated expression")))
    record = repository.records[created.id]
    domain.conversation = record.start.input["conversation_id"]

    def meaning(text):
        return {
            "text": text,
            "authority": "CURRENT_USER",
            "evidence_refs": ["current:expression"],
        }

    domain.canonical = presentation_canonical(2).model_copy(
        update={
            "canonical_ref": "canonical:revised",
            "conversation_id": domain.conversation,
            "semantic_payload": IntentSemanticPayload.model_validate(
                {
                    "goal": meaning("Track events"),
                    "subjects": [meaning("Theatre")],
                    "requirements": [
                        {
                            "meaning": meaning("Sponsored events"),
                            "strength": "REQUIRED",
                            "polarity": "EXCLUDE",
                            "condition": meaning("Outside charity events"),
                        }
                    ],
                    "source_requirements": [
                        {
                            "meaning": meaning("Official venues"),
                            "strength": "PREFERRED",
                            "polarity": "INCLUDE",
                        }
                    ],
                    "geography": meaning("Pune"),
                    "cadence": meaning("Weekly"),
                    "unresolved_items": [
                        {
                            "item_ref": "unresolved:budget",
                            "target": "Budget",
                            "classification": "SAFE_TO_PRESERVE",
                            "reason": "Broad scope is supported",
                            "evidence_refs": ["current:expression"],
                        }
                    ],
                }
            ),
        }
    )
    run(service.presentation.ensure(PRINCIPAL, domain.conversation, "canonical:revised", 2))
    view = run(service.projection.saved(record, "canonical:revised", 2))
    assert view.title == "Theatre" and view.frequency_label == "Weekly"
    assert "Outdated expression" not in view.description
    assert view.description == "Track events"
    assert {d.label: d.value for d in view.details} == {
        "Required": "Exclude: Sponsored events (when: Outside charity events)",
        "Sources: Preferred": "Official venues",
        "Where": "Pune",
        "How often": "Weekly",
    }
    assert view.unresolved_information == ("Budget",)


def test_missing_choice_source_fails_closed_instead_of_exposing_refs(setup):
    service, _, _, domain = setup
    view = waiting(setup)

    async def missing(principal, ref):
        return None

    domain.get = missing
    with pytest.raises(ProductError, match="UNAVAILABLE"):
        run(service.current(PRINCIPAL, view.id))


def test_historical_item_lazy_backfill_and_http_reads_have_zero_model_calls(setup):
    service, repository, _, domain = setup
    created = run(service.create(PRINCIPAL, CreateTracking(message="Private transcript wording")))
    record = repository.records[created.id]
    domain.canonical = presentation_canonical().model_copy(
        update={"conversation_id": record.start.input["conversation_id"]},
    )
    repository.records[created.id] = record.model_copy(
        update={
            "state": "saved",
            "canonical_ref": domain.canonical.canonical_ref,
            "canonical_version": 1,
        }
    )
    model = service.presentation.renderer.model
    api = ProductAPI(service, Authentication())
    path = "/api/v1/tracking/" + created.id
    run(service.reconcile_presentations())
    assert not model.calls
    assert http(api, path=path, method="GET")[1]["state"] == "working"
    assert not model.calls
    run(service.reconcile_presentations())
    assert len(model.calls) == 2
    for _ in range(3):
        detail = http(api, path=path, method="GET")[1]
        listed = http(api, method="GET")[1]
        assert detail["title"] == "Astronomy"
        assert detail["description"] == listed["items"][0]["summary"] == "Follow astronomy"
        assert "Private transcript" not in json.dumps([detail, listed])
        assert "canonical_ref" not in detail and "provenance_refs" not in detail
    assert len(model.calls) == 2


@pytest.mark.parametrize("academic", [False, True])
def test_source_selector_is_independent_of_simulated_research_availability(setup, academic):
    service = setup[0]
    created = run(service.create(PRINCIPAL, CreateTracking(message="A local demo request")))
    api = ProductAPI(service, Authentication(), academic_source_selection=academic)
    status, value, _ = http(api, path=f"/api/v1/tracking/{created.id}/research", method="GET")
    assert status == 200 and value["available"] is False
    assert value.get("source_selection", False) is academic


def test_saved_read_rejects_edit_race_instead_of_returning_stale_presentation(setup):
    service, repository, _, domain = setup
    created = run(service.create(PRINCIPAL, CreateTracking(message="Private transcript")))
    record = repository.records[created.id]
    domain.canonical = presentation_canonical().model_copy(
        update={"conversation_id": record.start.input["conversation_id"]},
    )
    repository.records[created.id] = record.model_copy(
        update={
            "state": "saved",
            "canonical_ref": "canonical:one",
            "canonical_version": 1,
        }
    )
    run(
        service.presentation.ensure(
            PRINCIPAL, record.start.input["conversation_id"], "canonical:one", 1
        )
    )
    original = service.projection.saved

    async def racing(*args):
        view = await original(*args)
        repository.records[created.id] = repository.records[created.id].model_copy(
            update={"edit_token": "new-token", "state": "working"},
        )
        return view

    service.projection.saved = racing
    with pytest.raises(ProductError, match="CONFLICT"):
        run(service.current(PRINCIPAL, created.id))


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


@pytest.mark.parametrize(
    "method,suffix", [("GET", ""), ("DELETE", "/item"), ("POST", "/item/changes")]
)
def test_lifecycle_routes_require_authentication(setup, method, suffix):
    api = ProductAPI(setup[0], Authentication())
    path = "/api/v1/tracking" + suffix.replace("item", "trk_" + "a" * 32)
    assert http(api, path=path, method=method, token="bad", body={"message": "x"})[0] == 401


def test_list_and_remove_close_every_product_access_path(setup):
    service, repository, runtime, _ = setup
    created = run(service.create(PRINCIPAL, CreateTracking(message="Follow something")))
    api = ProductAPI(service, Authentication())
    path = "/api/v1/tracking/" + created.id
    assert http(api, method="GET")[1]["items"][0]["id"] == created.id
    assert http(api, path=path, method="DELETE")[:2] == (204, None)
    assert http(api, method="GET")[1] == {"items": []}
    assert http(api, path=path, method="GET")[0] == 404
    assert (
        http(
            api,
            path=path + "/changes",
            body={"message": "change"},
            extra_headers=((b"if-match", ('"' + "a" * 32 + '"').encode()),),
        )[0]
        == 404
    )
    assert (
        http(
            api,
            path=path + "/responses",
            body={"question_id": "q_" + "a" * 64, "message": "answer"},
        )[0]
        == 404
    )
    assert len(runtime.starts) == 1 and not runtime.resumes
    assert created.id in repository.records
    assert runtime.snapshots[runtime.starts[0].agent_run_id].status == "CANCELLED"
    assert http(api, path=path, method="DELETE")[0] == 404


def test_remove_waiting_cancels_and_stale_answer_cannot_resume(setup):
    service, repository, runtime, _ = setup
    view = waiting(setup)
    record = repository.records[view.id]
    run(service.remove(PRINCIPAL, view.id))
    assert runtime.snapshots[record.start.agent_run_id].status == "CANCELLED"
    with pytest.raises(ProductError, match="NOT_FOUND"):
        run(
            service.respond(
                PRINCIPAL, view.id, AnswerTracking(question_id=view.question.id, message="Pune")
            )
        )
    assert not runtime.resumes
    assert repository.records[view.id].removal_completed


@pytest.mark.parametrize("status", ["COMPLETED", "FAILED", "CANCELLED"])
def test_remove_terminal_skips_cancel_and_preserves_linkage(setup, status):
    service, repository, runtime, _ = setup
    created = run(service.create(PRINCIPAL, CreateTracking(message="Follow something")))
    record = repository.records[created.id]
    runtime.snapshots[record.start.agent_run_id] = RunSnapshot(
        agent_run_id=record.start.agent_run_id,
        status=status,
        revision=4,
        versions=VERSIONS,
        usage={},
        error={"category": "MODEL_UNAVAILABLE", "code": "test"} if status == "FAILED" else None,
        result_ref="canonical:one@2" if status == "COMPLETED" else None,
    )
    repository.records[created.id] = record.model_copy(
        update={"canonical_ref": "canonical:one", "canonical_version": 2}
    )
    run(service.remove(PRINCIPAL, created.id))
    assert not runtime.cancels and len(runtime.starts) == 1
    assert repository.records[created.id].canonical_version == 2


@pytest.mark.parametrize("recovery", ["delete", "reconciler"])
def test_remove_lost_cancel_ack_reconciles_durable_tombstone(setup, recovery):
    service, repository, runtime, _ = setup
    view = waiting(setup)
    runtime.fail_once = True
    with pytest.raises(PortError):
        run(service.remove(PRINCIPAL, view.id))
    assert run(repository.get(PRINCIPAL, view.id)) is None
    assert not repository.records[view.id].removal_completed
    # Reconstruct the service, as after a process restart; no request-local state.
    fresh = TrackingService(
        repository, service.orchestrator, service.projection, service.presentation
    )
    if recovery == "delete":
        run(fresh.remove(PRINCIPAL, view.id))
    else:
        run(fresh.reconcile_removals())
    assert repository.records[view.id].removal_completed
    assert len(runtime.cancels) == 1
    assert runtime.snapshots[repository.records[view.id].start.agent_run_id].status == "CANCELLED"


def test_remove_recovers_unacknowledged_admission_without_new_run(setup):
    service, repository, runtime, _ = setup
    runtime.fail_once = True
    view = run(service.create(PRINCIPAL, CreateTracking(message="Follow something")))
    assert not repository.records[view.id].admitted
    run(service.remove(PRINCIPAL, view.id))
    assert runtime.starts[0] == runtime.starts[1]
    assert runtime.snapshots[runtime.starts[0].agent_run_id].status == "CANCELLED"


def test_foreign_remove_cannot_touch_runtime(setup):
    service, _, runtime, _ = setup
    view = waiting(setup)
    with pytest.raises(ProductError, match="NOT_FOUND"):
        run(service.remove(Principal(user_id="foreign"), view.id))
    assert not runtime.cancels


def test_remove_rechecks_concurrent_runtime_progress(setup):
    service, repository, runtime, _ = setup
    view = waiting(setup)
    original = runtime.cancel

    async def racing(request):
        runtime.cancel = original
        snapshot = runtime.snapshots[request.agent_run_id]
        runtime.snapshots[request.agent_run_id] = snapshot.model_copy(
            update={"revision": snapshot.revision + 1}
        )
        raise fail(ErrorCategory.CONCURRENCY_CONFLICT, "STALE_REVISION")

    runtime.cancel = racing
    run(service.remove(PRINCIPAL, view.id))
    assert runtime.cancels[0].expected_revision == 3
    assert runtime.snapshots[repository.records[view.id].start.agent_run_id].status == "CANCELLED"


def test_edit_http_precondition_and_input_validation(setup):
    service, _, runtime, _ = setup
    created = run(service.create(PRINCIPAL, CreateTracking(message="Follow something")))
    api = ProductAPI(service, Authentication())
    path = "/api/v1/tracking/" + created.id + "/changes"
    assert http(api, path=path, body={"message": "change"})[0] == 400
    headers = ((b"if-match", ('"' + "a" * 32 + '"').encode()),)
    for body in ({}, {"message": " "}, {"message": "x", "user_id": "foreign"}):
        assert http(api, path=path, body=body, extra_headers=headers)[0] == 400
    assert http(api, path=path, body={"message": "change"}, extra_headers=headers)[0] == 409
    assert len(runtime.starts) == 1


def http(api, path="/api/v1/tracking", method="POST", body=None, token="valid", extra_headers=()):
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
                ]
                + list(extra_headers),
            },
            receive,
            send,
        )
        return (
            sent[0]["status"],
            json.loads(sent[1]["body"]) if sent[1]["body"] else None,
            sent[0]["headers"],
        )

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
