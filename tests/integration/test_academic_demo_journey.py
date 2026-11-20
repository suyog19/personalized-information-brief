"""HTTP -> real PostgreSQL/Dapr demo journey, deterministic transport-only fixtures.

Requires tests.academic_demo_fixture as the normal container entrypoint. No paid
provider acceptance claim. Refuses a normal server before configuring any key.
"""

import json
import os
import subprocess
import time
from uuid import uuid4

import httpx
import pytest

URL = os.environ.get("PIB_TEST_ACADEMIC_DEMO_URL")
pytestmark = pytest.mark.skipif(not URL, reason="Isolated academic demo fixture server required")


def poll(client, path, headers, predicate, timeout=90):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        response = client.get(path, headers=headers)
        if response.status_code == 409:
            time.sleep(0.2)  # A concurrent learning commit advanced the generation fence.
            continue
        assert response.status_code == 200, response.text
        if predicate(response.json()):
            return response
        time.sleep(0.2)
    pytest.fail("Demo did not reach expected state: " + response.text)


def test_intent_research_review_brief_learning_and_multiple_emails():
    with httpx.Client(base_url=URL, timeout=30) as client:
        marker = client.get("/__academic_demo_fixture")
        assert marker.status_code == 200 and marker.json()["fixture"] is True

        def login(email):
            response = client.post("/auth/local/login", json={"emailId": email})
            assert response.status_code == 200, response.text
            return {"Authorization": "Bearer " + response.json()["accessToken"]}

        email = "alice-" + uuid4().hex + "@example.test"
        alice, bob = login(email), login("bob-" + uuid4().hex + "@example.test")
        who = client.get("/me", headers=alice).json()["user"]
        assert who["roles"] == ["USER", "ADMIN"]
        assert client.get("/api/v1/admin/providers", headers=alice).status_code == 200
        credential_path = "/api/v1/admin/providers/openai/credential"
        status = client.get(credential_path, headers=alice).json()
        assert (
            client.put(
                credential_path,
                headers=alice,
                json={
                    "expected_revision": status["revision"],
                    "credential": "academic-fixture-no-network",
                },
            ).status_code
            == 200
        )
        assert client.get("/api/v1/capabilities", headers=alice).json()["execution_issue"] is None

        def controls(learning, personalization):
            view = client.get("/api/v1/knowledge", headers=alice).json()
            response = client.post(
                "/api/v1/knowledge/controls",
                headers=alice,
                json={
                    "expected_generation": view["generation"],
                    "idempotency_key": uuid4().hex,
                    "learning_enabled": learning,
                    "personalization_enabled": personalization,
                },
            )
            assert response.status_code == 200, response.text
            return response.json()

        view = client.get("/api/v1/knowledge", headers=alice).json()
        assert not view["controls"]["learning_enabled"] and not view["narratives"]
        controls(True, True)

        def create(message, learn=False):
            response = client.post(
                "/api/v1/tracking",
                headers=alice,
                json={
                    "message": message,
                    "learn_from_conversation": learn,
                },
            )
            assert response.status_code == 202, response.text
            path = "/api/v1/tracking/" + response.json()["id"]
            saved = poll(client, path, alice, lambda v: v["state"] in {"saved", "failed"})
            assert saved.json()["state"] == "saved", saved.text
            return path, saved

        path, saved = create(
            "Explain the measurement at https://source.example/measurement. "
            "I prefer concise explanations.",
            True,
        )
        learned = poll(client, "/api/v1/knowledge", alice, lambda v: bool(v["narratives"]))
        assert learned.json()["narratives"][0]["prose"] == "Prefers concise explanations."
        assert client.get("/api/v1/knowledge", headers=bob).json()["narratives"] == []
        assert client.get(path, headers=bob).status_code == 404
        assert client.get(path + "/research", headers=bob).status_code == 404
        assert client.get(path + "/briefs", headers=bob).status_code == 404
        current = client.get(path + "/research", headers=alice)
        assert current.json()["available"], current.text
        start = client.post(
            path + "/research", headers={**alice, "If-Match": saved.headers["etag"]}, json={}
        )
        assert start.status_code == 202, start.text
        researched = poll(
            client,
            path + "/research",
            alice,
            lambda v: v["run"] and v["run"]["status"] in {"COMPLETED", "FAILED"},
        )
        run = researched.json()["run"]
        assert run["status"] == "COMPLETED", researched.text
        assert len(run["observations"]) == 1, researched.text
        assert run["publication"]["eligible"], researched.text
        briefs = poll(client, path + "/briefs", alice, lambda v: bool(v["briefs"]))
        assert briefs.json()["briefs"]
        marker = client.get("/__academic_demo_fixture").json()
        assert marker.get("LearningResponse", 0) and marker.get("FidelityResponse", 0)
        assert any(count for name, count in marker.items() if "ResearchReview" in name)
        assert marker.get("PrivacyDecision", 0)  # Existing non-Attention Task Privacy route.
        before = marker.get("personalized_formation", 0)
        create("Explain a second public measurement.")
        assert client.get("/__academic_demo_fixture").json()["personalized_formation"] > before
        controls(False, False)
        before = client.get("/__academic_demo_fixture").json()["personalized_formation"]
        create("Explain a third measurement after revoking consent.")
        assert client.get("/__academic_demo_fixture").json()["personalized_formation"] == before
        # Re-login identity stays stable, while logout invalidates the old token.
        assert client.post("/auth/logout", headers=alice).status_code == 200
        assert client.get(path, headers=alice).status_code == 401
        alice = login(email.upper())
        assert client.get("/me", headers=alice).json()["user"]["userId"] == who["userId"]
        assert client.get(path, headers=alice).status_code == 200
        assert client.get("/api/v1/knowledge", headers=alice).json()["narratives"]
        container = os.environ.get("PIB_TEST_DEMO_RESTART_CONTAINER")
        if container:
            info = json.loads(subprocess.check_output(["docker", "inspect", container]))[0]
            assert "PIB_ACADEMIC_DEMO=1" in info["Config"]["Env"]
            assert info["Config"]["Entrypoint"] == ["python", "-m", "tests.academic_demo_fixture"]
            subprocess.run(["docker", "restart", container], check=True, stdout=subprocess.DEVNULL)
            deadline = time.monotonic() + 60
            while time.monotonic() < deadline:
                try:
                    if client.get("/__academic_demo_fixture").status_code == 200:
                        break
                except httpx.TransportError:
                    pass
                time.sleep(0.2)
            else:
                pytest.fail("Restarted fixture did not become ready")
            assert client.get(path, headers=alice).status_code == 401
            alice = login(email)
            assert client.get("/me", headers=alice).json()["user"]["userId"] == who["userId"]
            assert client.get(path, headers=alice).json()["state"] == "saved"
            assert client.get(path + "/briefs", headers=alice).json()["briefs"]
            assert client.get(credential_path, headers=alice).json()["status"] == "configured"
            assert client.get("/api/v1/knowledge", headers=alice).json()["narratives"]
            controls(True, True)
            create("Explain another measurement with my retained explanation preference.")
            assert client.get("/__academic_demo_fixture").json()["personalized_formation"] > 0
