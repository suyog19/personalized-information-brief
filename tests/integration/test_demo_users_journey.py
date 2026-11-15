"""Combined actual API/store/Dapr demo fixture, never public DEV."""

import json
import os
import subprocess

import httpx
import pytest

from pib.demo_fixtures.users import load_fixture

URL = os.environ.get("PIB_TEST_ACADEMIC_DEMO_URL")
CONTAINER = os.environ.get("PIB_TEST_DEMO_RESTART_CONTAINER", "")
pytestmark = pytest.mark.skipif(
    not URL or os.environ.get("PIB_TEST_DEMO_USERS") != "1",
    reason="Explicit fresh combined Academic Demo fixture required",
)


def test_seeded_controls_actual_api_knowledge_and_foreign_owner_isolation():
    with httpx.Client(base_url=URL, timeout=30) as client:
        assert client.get("/__academic_demo_fixture").json()["fixture"]
        for user in load_fixture().users:
            login = client.post("/auth/local/login", json={"emailId": user.email})
            assert login.status_code == 200
            headers = {"Authorization": "Bearer " + login.json()["accessToken"]}
            view = client.get("/api/v1/knowledge", headers=headers)
            assert view.status_code == 200, view.text
            value = view.json()
            assert value["controls"]["personalization_enabled"] == user.personalization_enabled
            assert value["controls"]["learning_enabled"] is False
            assert {n["prose"] for n in value["narratives"]} == {s.prose for s in user.statements}
            assert all(n["basis"] == "EXPLICIT" and n["version"] == 1 for n in value["narratives"])
        arbitrary = client.post(
            "/auth/local/login", json={"emailId": "arbitrary-valid@example.test"}
        )
        assert arbitrary.status_code == 200
        headers = {"Authorization": "Bearer " + arbitrary.json()["accessToken"]}
        other = client.get("/api/v1/knowledge", headers=headers).json()
        assert other["narratives"] == [] and not other["controls"]["personalization_enabled"]


def test_store_reset_idempotency_interruption_drift_and_preservation():
    assert CONTAINER.startswith("pib-snapshot-test-") and CONTAINER.endswith("-pii-runtime-1")
    with httpx.Client(base_url=URL, timeout=30) as client:
        counters = client.get("/__academic_demo_fixture").json()
        result = subprocess.run(
            ["docker", "exec", CONTAINER, "python", "-m", "tests.demo_users_store_checks"],
            text=True,
            capture_output=True,
            check=False,
        )
        assert result.returncode == 0, result.stdout + result.stderr
        assert json.loads(result.stdout.splitlines()[-1])["store_checks"] == "PASS"
        assert client.get("/__academic_demo_fixture").json() == counters
