"""Clean Academic Demo fixture: no policy/grant/config operations in the user journey.

The runner must start a fresh installation via the existing dev.py --demo setup,
with tests.academic_demo_fixture as TEST-only model transport. No real model claims.
"""

import os
import subprocess
import time
from uuid import uuid4

import httpx
import pytest

from tests.integration.test_academic_demo_journey import poll

URL = os.environ.get("PIB_TEST_ACADEMIC_DEMO_URL")
pytestmark = pytest.mark.skipif(not URL, reason="Fresh isolated Academic Demo fixture required")


def test_automatically_prepared_library_two_users_research_review_brief_and_switching():
    with httpx.Client(base_url=URL, timeout=30) as client:
        assert client.get("/__academic_demo_fixture").json()["fixture"]
        prior_user_paths = []
        cohort_release = None
        for index, name in enumerate(("snapshot-alice", "snapshot-bob")):
            email = (
                ("user4@demo.test", "user6@demo.test")[index]
                if os.environ.get("PIB_TEST_DEMO_USERS") == "1"
                else f"{name}-{uuid4().hex}@example.test"
            )
            login = client.post("/auth/local/login", json={"emailId": email})
            assert login.status_code == 200
            headers = {"Authorization": "Bearer " + login.json()["accessToken"]}
            for other in prior_user_paths:
                assert client.get(other, headers=headers).status_code == 404
                assert client.get(other + "/research", headers=headers).status_code == 404
                assert client.get(other + "/briefs", headers=headers).status_code == 404
            # Only ordinary provider credential setup; no source-policy, grant or config operation.
            status = client.get("/api/v1/admin/providers/openai/credential", headers=headers).json()
            if status["status"] != "configured":
                response = client.put(
                    "/api/v1/admin/providers/openai/credential",
                    headers=headers,
                    json={
                        "expected_revision": status["revision"],
                        "credential": "academic-fixture-no-network",
                    },
                )
                assert response.status_code == 200
            create = client.post(
                "/api/v1/tracking",
                headers=headers,
                json={
                    "message": "Explain Python free threading and extension compatibility."
                    if os.environ.get("PIB_TEST_SNAPSHOT_T0") == "1"
                    else "Explain Cedar runtime concurrency and extension compatibility."
                },
            )
            assert create.status_code == 202, create.text
            path = "/api/v1/tracking/" + create.json()["id"]
            saved = poll(client, path, headers, lambda v: v["state"] in {"saved", "failed"})
            assert saved.json()["state"] == "saved", saved.text
            previous = None
            pinned = None
            first_snapshot = None
            for mode in ("SNAPSHOT", "LIVE", "SNAPSHOT"):
                before = (
                    client.get("/__academic_demo_fixture").json().get("live_source_requests", 0)
                )
                response = client.post(
                    path + "/research",
                    headers={**headers, "If-Match": saved.headers["etag"]},
                    json={"source_mode": mode, "previous_run": previous},
                )
                assert response.status_code == 202, response.text
                command = {"source_mode": mode, "previous_run": previous}
                duplicate = client.post(
                    path + "/research",
                    headers={**headers, "If-Match": saved.headers["etag"]},
                    json=command,
                )
                assert (
                    duplicate.status_code == 202
                    and duplicate.json()["run_id"] == response.json()["run_id"]
                )
                result = poll(
                    client,
                    path + "/research",
                    headers,
                    lambda v: v["run"] and v["run"]["status"] in {"COMPLETED", "FAILED"},
                    timeout=240,
                )
                run = result.json()["run"]
                assert run["status"] == "COMPLETED", result.text
                assert run["publication"]["eligible"] and run["source_binding"]["mode"] == mode
                brief = poll(client, path + "/briefs", headers, lambda v: bool(v["briefs"]))
                assert brief.json()["briefs"]
                if mode == "SNAPSHOT":
                    after = (
                        client.get("/__academic_demo_fixture").json().get("live_source_requests", 0)
                    )
                    assert before == after
                    assert run["observations"] and all(
                        s.get("snapshot") for s in run["observations"]
                    )
                    assert pinned is None or pinned == run["source_binding"]["release_sha256"]
                    pinned = run["source_binding"]["release_sha256"]
                    assert cohort_release is None or cohort_release == pinned
                    cohort_release = pinned
                    if os.environ.get("PIB_TEST_SNAPSHOT_T0") == "1":
                        from pib.bootstrap.demo_snapshots import APPROVED_RELEASES

                        choice = os.environ.get("PIB_TEST_SNAPSHOT_LIBRARY", "t0-v1")
                        assert pinned == APPROVED_RELEASES[choice]
                        assert all(
                            s["snapshot"]["kind"] == "authorized_excerpt"
                            for s in run["observations"]
                        )
                    if first_snapshot is None:
                        first_snapshot = run
                if first_snapshot:
                    historical = client.get(
                        path + "/research/" + first_snapshot["run_id"], headers=headers
                    )
                    assert historical.status_code == 200
                    assert historical.json()["source_binding"] == first_snapshot["source_binding"]
                    assert historical.json()["observations"] == first_snapshot["observations"]
                previous = run["run_id"]
            prior_user_paths.append(path)
        restart = os.environ.get("PIB_TEST_DEMO_RESTART_CONTAINER")
        if restart:
            assert restart.startswith("pib-snapshot-test-") and restart.endswith("-pii-runtime-1")
            subprocess.run(["docker", "restart", restart], check=True, stdout=subprocess.DEVNULL)
            deadline = time.monotonic() + 60
            while time.monotonic() < deadline:
                try:
                    if client.get("/__academic_demo_fixture").status_code == 200:
                        break
                except httpx.TransportError:
                    pass
                time.sleep(0.2)
            else:
                pytest.fail("Restarted TEST runtime did not become ready")
            assert client.get(path, headers=headers).status_code == 401
            login = client.post("/auth/local/login", json={"emailId": email})
            headers = {"Authorization": "Bearer " + login.json()["accessToken"]}
            historical = client.get(path + "/research/" + first_snapshot["run_id"], headers=headers)
            assert historical.status_code == 200
            assert historical.json()["source_binding"] == first_snapshot["source_binding"]
            assert historical.json()["observations"] == first_snapshot["observations"]
            assert client.get(path + "/briefs", headers=headers).json()["briefs"]


@pytest.mark.skipif(
    os.environ.get("PIB_TEST_SNAPSHOT_LIBRARY") != "t0-v2", reason="Complete T0 fixture required"
)
@pytest.mark.parametrize(
    "email,intent,prefix",
    [
        (
            "user2@demo.test",
            "Explain coding agent command execution permissions and security mitigations.",
            "ai-",
        ),
        ("user8@demo.test", "Who won the India South Africa cricket final in 2024?", "cr-"),
        (
            "user9@demo.test",
            "Rodrigues India Australia women semifinal player of match and innings totals.",
            "cr-",
        ),
    ],
)
def test_complete_baseline_other_areas_publish_with_actual_replay_sources(email, intent, prefix):
    from pib.bootstrap.demo_snapshots import COMPLETE_T0_RELEASE

    with httpx.Client(base_url=URL, timeout=30) as client:
        login = client.post("/auth/local/login", json={"emailId": email})
        assert login.status_code == 200
        headers = {"Authorization": "Bearer " + login.json()["accessToken"]}
        before = client.get("/__academic_demo_fixture").json().get("live_source_requests", 0)
        created = client.post("/api/v1/tracking", headers=headers, json={"message": intent})
        assert created.status_code == 202, created.text
        path = "/api/v1/tracking/" + created.json()["id"]
        saved = poll(client, path, headers, lambda v: v["state"] in {"saved", "failed"})
        assert saved.json()["state"] == "saved", saved.text
        launched = client.post(
            path + "/research",
            headers={**headers, "If-Match": saved.headers["etag"]},
            json={"source_mode": "SNAPSHOT", "previous_run": None},
        )
        assert launched.status_code == 202, launched.text
        response = poll(
            client,
            path + "/research",
            headers,
            lambda v: v["run"] and v["run"]["status"] in {"COMPLETED", "FAILED"},
            timeout=240,
        )
        run = response.json()["run"]
        assert run["status"] == "COMPLETED" and run["publication"]["eligible"], response.text
        assert run["source_binding"]["release_sha256"] == COMPLETE_T0_RELEASE
        assert run["observations"] and all(
            o["snapshot"]["document_id"].startswith(prefix) for o in run["observations"]
        )
        brief = poll(client, path + "/briefs", headers, lambda v: bool(v["briefs"]))
        assert brief.json()["briefs"]
        assert before == client.get("/__academic_demo_fixture").json().get(
            "live_source_requests", 0
        )
