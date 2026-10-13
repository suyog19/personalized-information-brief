"""Owner OTP wire/secret handling fixtures only; never contact IAM or send email."""

import json

import httpx
import pytest

from pib.evaluation.research_live_study import StudyStop
from pib.evaluation.research_study_login import login


def test_exact_otp_wire_and_no_secret_output(capsys):
    seen = []

    def handler(request):
        seen.append((request.url.path, json.loads(request.content)))
        if request.url.path.endswith("/request"):
            return httpx.Response(202, json={})
        return httpx.Response(200, json={"accessToken": "fixture-private-token"})

    with httpx.Client(
        base_url="https://api-dev.suyogjoshi.com", transport=httpx.MockTransport(handler)
    ) as client:
        token = login(client, "owner@example.org", lambda _: "123456")
    assert token == "fixture-private-token"
    assert seen == [
        ("/auth/otp/request", {"emailId": "owner@example.org"}),
        ("/auth/otp/verify", {"emailId": "owner@example.org", "otp": "123456"}),
    ]
    assert capsys.readouterr() == ("", "")


def test_previously_requested_otp_is_not_requested_again():
    seen = []

    def handler(request):
        seen.append(request.url.path)
        return httpx.Response(200, json={"accessToken": "fixture-token"})

    with httpx.Client(
        base_url="https://api-dev.suyogjoshi.com", transport=httpx.MockTransport(handler)
    ) as client:
        login(client, "owner@example.org", lambda _: "123456", request_otp=False)
    assert seen == ["/auth/otp/verify"]


@pytest.mark.parametrize("email", ["malformed", "owner\n@example.org", "a@b", "x" * 255])
def test_invalid_email_stops_before_any_request(email):
    def handler(request):
        pytest.fail("Invalid operator email must never reach IAM")

    with httpx.Client(
        base_url="https://api-dev.suyogjoshi.com", transport=httpx.MockTransport(handler)
    ) as client:
        with pytest.raises(StudyStop, match="valid owner email"):
            login(client, email, lambda _: "123456")


@pytest.mark.parametrize("status", [400, 429, 500])
def test_auth_failure_not_retried_and_no_body_leak(status):
    calls = []

    def handler(request):
        calls.append(request.url.path)
        return httpx.Response(status, json={"error": "fixture-secret-never-print"})

    with httpx.Client(
        base_url="https://api-dev.suyogjoshi.com", transport=httpx.MockTransport(handler)
    ) as client:
        with pytest.raises(StudyStop, match="OTP request failed") as failure:
            login(client, "owner@example.org", lambda _: "123456")
    assert "fixture-secret" not in str(failure.value)
    assert calls == ["/auth/otp/request"]
