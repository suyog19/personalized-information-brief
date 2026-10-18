"""INT-01 behavior-first capture tests: no models, searches, or paid providers.

Each logical case is explicitly tagged for JUnit evidence reporting. All input
variants are deterministic and synthetic. Semantic interpretation is NOT tested.
"""

from __future__ import annotations

import httpx
import pytest

from pib.api.product_api import ProductAPI
from pib.application.models import CreateTracking, ProductError
from pib.application.orchestration.projection import FormationProjection
from pib.application.orchestration.service import ApplicationOrchestrator
from pib.application.services.tracking import TrackingService
from pib.identity.models import Principal
from tests.presentation_support import service as presentation_service
from tests.unit import test_product_tracking as support


@pytest.fixture
def capture():
    repository, runtime, domain = support.Repository(), support.Runtime(), support.Domain()
    presentation, _, _, _ = presentation_service(reader=domain)
    repository.presentations = presentation.repository
    service = TrackingService(
        repository,
        ApplicationOrchestrator(runtime, support.VERSIONS),
        FormationProjection(presentation, domain, lambda _: domain),
        presentation,
    )
    return service, repository, runtime


def post_raw(api: ProductAPI, body: bytes, content_type: str) -> tuple[int, dict]:
    async def request() -> tuple[int, dict]:
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=api), base_url="http://test"
        ) as client:
            response = await client.post(
                "/api/v1/tracking",
                content=body,
                headers={
                    "authorization": "Bearer valid",
                    "content-type": content_type,
                },
            )
            return response.status_code, response.json()

    return support.run(request())


@pytest.mark.pii_case("INT-01-TC-001", behavior="INT-01-B01")
def test_free_text_without_structured_form(capture) -> None:
    service, repository, runtime = capture
    message = "Please keep me informed about meaningful advances in AI. Sources are optional."
    status, result, _ = support.http(
        ProductAPI(service, support.Authentication()), body={"message": message}
    )
    assert (status, result["state"]) == (202, "working")
    assert result["id"] in repository.records
    assert len(runtime.starts) == 1
    assert runtime.starts[0].input["latest_user_input"]["original_expression"] == message


@pytest.mark.pii_case("INT-01-TC-002", behavior="INT-01-B02")
@pytest.mark.parametrize(
    "message",
    [
        pytest.param("मला AI संशोधनाबद्दल माहिती द्या.", id="marathi"),
        pytest.param("Suivi des études en français — résumé.", id="accents"),
        pytest.param("Keep  double   spaces.\nSecond line?\n", id="whitespace"),
        pytest.param("Tell me what's new in AI 🤖 — with caveats.", id="emoji"),
    ],
)
def test_original_unicode_expression_is_unmodified(capture, message: str) -> None:
    service, repository, runtime = capture
    result = support.run(service.create(support.PRINCIPAL, CreateTracking(message=message)))
    record = repository.records[result.id]
    evidence = record.start.input["latest_user_input"]
    assert evidence["original_expression"] == message
    assert evidence["kind"] == "NATURAL_LANGUAGE"
    assert evidence["evidence_ref"].startswith("expression:")
    assert runtime.starts[0].input["latest_user_input"] == evidence


@pytest.mark.pii_case("INT-01-TC-003", behavior="INT-01-B03")
def test_capture_assigns_unique_server_owned_context(capture) -> None:
    service, repository, runtime = capture
    one = support.run(service.create(support.PRINCIPAL, CreateTracking(message="First request")))
    two = support.run(service.create(support.PRINCIPAL, CreateTracking(message="Second request")))
    first, second = repository.records[one.id].start, repository.records[two.id].start
    assert one.id != two.id
    assert first.agent_run_id != second.agent_run_id
    assert first.input["conversation_id"] != second.input["conversation_id"]
    assert (
        first.input["latest_user_input"]["evidence_ref"]
        != second.input["latest_user_input"]["evidence_ref"]
    )
    assert first.principal == second.principal == support.PRINCIPAL
    assert len(runtime.starts) == 2


@pytest.mark.pii_case("INT-01-TC-004", behavior="INT-01-B04")
@pytest.mark.parametrize(
    "body",
    [
        pytest.param({}, id="missing"),
        pytest.param({"message": None}, id="null"),
        pytest.param({"message": ""}, id="empty"),
        pytest.param({"message": "  \t "}, id="blank"),
        pytest.param({"message": 42}, id="numeric"),
        pytest.param({"message": []}, id="array"),
        pytest.param({"message": "x" * 8001}, id="too-long"),
    ],
)
def test_invalid_capture_has_no_side_effects(capture, body: dict) -> None:
    service, repository, runtime = capture
    status, value, _ = support.http(ProductAPI(service, support.Authentication()), body=body)
    assert status == 400
    assert value["error"]["code"] == "INVALID_REQUEST"
    assert not repository.records
    assert not runtime.starts


@pytest.mark.pii_case("INT-01-TC-005", behavior="INT-01-B03")
@pytest.mark.parametrize(
    "field",
    [
        pytest.param("user_id", id="user-id"),
        pytest.param("tenant_id", id="tenant-id"),
        pytest.param("principal", id="principal"),
        pytest.param("limits", id="limits"),
    ],
)
def test_user_cannot_supply_trusted_capture_fields(capture, field: str) -> None:
    service, repository, runtime = capture
    status, value, _ = support.http(
        ProductAPI(service, support.Authentication()),
        body={"message": "Follow research", field: "forged"},
    )
    assert status == 400 and value["error"]["code"] == "INVALID_REQUEST"
    assert not repository.records
    assert not runtime.starts


@pytest.mark.pii_case("INT-01-TC-006", behavior="INT-01-B05")
def test_known_secret_message_is_rejected_before_admission(capture) -> None:
    service, repository, runtime = capture
    status, value, _ = support.http(
        ProductAPI(service, support.Authentication()),
        body={"message": "password=synthetic-secret-value"},
    )
    assert status == 400 and value["error"]["code"] == "INVALID_REQUEST"
    assert not repository.records
    assert not runtime.starts


@pytest.mark.pii_case("INT-01-TC-007", behavior="INT-01-B06")
@pytest.mark.parametrize(
    "token",
    [pytest.param("", id="missing"), pytest.param("bad", id="invalid")],
)
def test_capture_requires_authenticated_session(capture, token: str) -> None:
    service, repository, runtime = capture
    status, _, _ = support.http(
        ProductAPI(service, support.Authentication()),
        body={"message": "Keep me informed"},
        token=token,
    )
    assert status == 401
    assert not repository.records
    assert not runtime.starts


@pytest.mark.pii_case("INT-01-TC-008", behavior="INT-01-B06")
def test_other_owner_cannot_read_captured_need(capture) -> None:
    service, _, runtime = capture
    item = support.run(service.create(support.PRINCIPAL, CreateTracking(message="Owner's need")))
    with pytest.raises(ProductError, match="NOT_FOUND"):
        support.run(service.current(Principal(user_id="other-owner"), item.id))
    assert len(runtime.starts) == 1


@pytest.mark.pii_case("INT-01-TC-009", behavior="INT-01-B07")
def test_lost_ack_reuses_original_capture_identity(capture) -> None:
    service, repository, runtime = capture
    runtime.fail_once = True
    item = support.run(service.create(support.PRINCIPAL, CreateTracking(message="Capture once")))
    before = repository.records[item.id]
    assert not before.admitted
    assert support.run(service.current(support.PRINCIPAL, item.id)).state == "working"
    assert repository.records[item.id].admitted
    assert len(runtime.starts) == 2 and runtime.starts[0] == runtime.starts[1]
    assert repository.records[item.id].start == before.start
    assert len(repository.records) == 1


@pytest.mark.pii_case("INT-01-TC-010", behavior="INT-01-B08")
def test_acceptance_is_only_working_not_saved_or_monitoring(capture) -> None:
    service, _, runtime = capture
    status, value, _ = support.http(
        ProductAPI(service, support.Authentication()),
        body={"message": "Keep me updated weekly"},
    )
    assert status == 202 and value["state"] == "working"
    assert "saved" not in value and "monitoring" not in value
    assert "active" not in value
    assert len(runtime.starts) == 1


@pytest.mark.pii_case("INT-01-TC-011", behavior="INT-01-B08")
def test_backend_failure_has_sanitized_response(capture) -> None:
    service, _, runtime = capture

    async def failure(_request):
        raise RuntimeError("synthetic internal database token secret")

    runtime.start = failure
    status, result, _ = support.http(
        ProductAPI(service, support.Authentication()), body={"message": "Track a topic"}
    )
    assert status == 503 and result["error"]["code"] == "UNAVAILABLE"
    assert "synthetic internal database token secret" not in str(result)


@pytest.mark.pii_case("INT-01-TC-012", behavior="INT-01-B09")
@pytest.mark.parametrize(
    "body,content_type",
    [
        pytest.param(b'{"message":"Good request"}', "text/plain", id="wrong-type"),
        pytest.param(b'{"message":', "application/json", id="malformed-json"),
    ],
)
def test_invalid_wire_envelope_cannot_start_capture(
    capture, body: bytes, content_type: str
) -> None:
    service, repository, runtime = capture
    status, result = post_raw(ProductAPI(service, support.Authentication()), body, content_type)
    assert status == 400 and result["error"]["code"] == "INVALID_REQUEST"
    assert not repository.records and not runtime.starts


@pytest.mark.pii_case("INT-01-TC-013", behavior="INT-01-B09")
def test_oversized_wire_envelope_cannot_start_capture(capture) -> None:
    service, repository, runtime = capture
    body = b'{"message":"' + b"x" * 33000 + b'"}'
    status, result = post_raw(
        ProductAPI(service, support.Authentication()), body, "application/json"
    )
    assert status == 400 and result["error"]["code"] == "INVALID_REQUEST"
    assert not repository.records and not runtime.starts
