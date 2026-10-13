"""Real API shape with deterministic transport fixtures; no semantic/live evidence."""

import json
from datetime import UTC, datetime

import httpx
import pytest

from pib.evaluation import research_live_study as live
from pib.runtime.policy import fingerprint
from tests.integration.test_integrated_research_storage import program
from tests.unit.test_research_study import manifest


@pytest.fixture
def boundary(tmp_path, monkeypatch):
    monkeypatch.setattr(live, "PRIVATE", tmp_path)
    approved = program()
    approved = approved.model_copy(
        update={
            "approved_budget_usd": 28,
            "uat_reserve_usd": 6,
            "limits": approved.limits.model_copy(update={"max_cost_usd": 1.4}),
        }
    )
    ledger = tmp_path / "ledger.json"
    ledger.write_text(
        json.dumps(
            {
                "approval_ref": approved.approval_ref,
                "max_usd": 2,
                "max_calls": 60,
                "calls": [],
            }
        )
    )
    proof = {
        "schema_version": "research-preflight-v0.1",
        "passed": True,
        "checked_at": datetime.now(UTC).isoformat(),
        "owner_hash": "fixture-owner",
        "program_ref": approved.program_ref,
        "program_fingerprint": fingerprint(approved.model_dump(mode="json")),
        "local_formation_budget": {
            "approval_ref": approved.approval_ref,
            "max_usd": 2,
            "max_calls": 60,
            "selected_path_hash": fingerprint(
                "/acceptance/integrated-iteration0-agent1-budget.json"
            ),
        },
        "checks": {"fixture": True},
        "iam": {
            name: {"passed": True}
            for name in (
                "research_allow",
                "context_allow",
                "research_deny",
                "context_deny",
            )
        },
    }
    return dict(
        output=tmp_path / "out",
        manifest=manifest(),
        mode="baseline",
        program=approved,
        owner_hash="fixture-owner",
        formation_ledger=ledger,
        proof=proof,
        bearer="fixture-secret-bearer",
    )


class API:
    def __init__(self):
        self.calls = []
        self.started = False
        self.needs_input = False
        self.lost_create = False
        self.lost_start = False
        self.identity = "trk_" + "a" * 32
        self.run_id = "res_" + "c" * 32

    @property
    def view(self):
        return {
            "run_id": self.run_id,
            "canonical_ref": "intent:fixture",
            "canonical_version": 1,
            "status": "COMPLETED",
            "usage": {"cost_usd": 0.01, "reserved_cost_usd": 0},
        }

    def __call__(self, request):
        self.calls.append((request.method, request.url.path, request.content))
        path = request.url.path
        if path == "/api/v1/capabilities":
            value = {"research_workbench": True}
        elif path == "/api/v1/tracking":
            assert json.loads(request.content) == {"message": "A fixture need"}
            if self.lost_create:
                raise httpx.ReadTimeout("fixture", request=request)
            value = {"id": self.identity}
        elif path.endswith("/workbench"):
            assert request.headers["If-Match"] == '"' + "b" * 32 + '"'
            value = {
                "canonical": {"canonical_ref": "intent:fixture", "version": 1},
                "research": self.view if self.started else None,
            }
        elif path.endswith("/research"):
            if request.method == "POST":
                self.started = True
                assert json.loads(request.content) == {}
                if self.lost_start:
                    self.lost_start = False
                    raise httpx.ReadTimeout("fixture", request=request)
                value = self.view
            else:
                value = {"available": True, "run": self.view if self.started else None}
        elif "/research/" in path:
            value = self.view
        else:
            return httpx.Response(
                200,
                json={"state": "needs_input" if self.needs_input else "saved"},
                headers={"etag": '"' + "b" * 32 + '"'},
            )
        return httpx.Response(200, json=value)


def study(boundary, api, **extra):
    client = httpx.Client(base_url="http://127.0.0.1:8123", transport=httpx.MockTransport(api))
    return live.LiveStudy(client=client, **boundary, **extra)


def mutations(api):
    return [path for method, path, _ in api.calls if method == "POST"]


def test_actual_product_sequence_and_completed_resume_no_second_billing(boundary):
    api = API()
    study(boundary, api).run()
    assert len(mutations(api)) == 2
    exported = json.loads((boundary["output"] / "exports.json").read_text())
    assert exported[0]["authorized_export"] is True
    assert exported[0]["binding"]["run_id"] == api.run_id
    study(boundary, api, resume=True).run()
    assert len(mutations(api)) == 2
    assert all(boundary["bearer"] not in p.read_text() for p in boundary["output"].glob("*.json"))


def test_lost_create_ack_never_recreates(boundary):
    api = API()
    api.lost_create = True
    with pytest.raises(live.StudyStop, match="acknowledgement"):
        study(boundary, api).run()
    with pytest.raises(live.StudyStop, match="CREATE acknowledgement lost"):
        study(boundary, api, resume=True).run()
    assert len(mutations(api)) == 1


def test_lost_start_ack_reads_same_run_without_second_post(boundary):
    api = API()
    api.lost_start = True
    with pytest.raises(live.StudyStop, match="acknowledgement"):
        study(boundary, api).run()
    study(boundary, api, resume=True).run()
    assert len(mutations(api)) == 2


def test_clarification_stops_then_resumes_same_tracking_item(boundary):
    api = API()
    api.needs_input = True
    with pytest.raises(live.StudyStop, match="clarification"):
        study(boundary, api).run()
    assert len(mutations(api)) == 1
    api.needs_input = False  # owner response through normal product path, transport fixture only
    study(boundary, api, resume=True).run()
    assert len(mutations(api)) == 2


def test_preflight_exact_owner_program_and_formation_binding(boundary):
    live.validate_preflight(boundary["proof"], boundary["program"], boundary["owner_hash"])
    for field in ("owner_hash", "program_fingerprint", "program_ref"):
        altered = {**boundary["proof"], field: "wrong"}
        with pytest.raises(live.StudyStop, match="preflight"):
            live.validate_preflight(altered, boundary["program"], boundary["owner_hash"])


def test_exclusive_operator_lock_and_private_output(boundary, tmp_path):
    with live.operator_lock(boundary["output"]):
        with pytest.raises(live.StudyStop, match="lock"):
            with live.operator_lock(boundary["output"]):
                pytest.fail("Second dispatch acquired same operator lock")
    assert not (boundary["output"] / ".operator.lock").exists()
    with pytest.raises(live.StudyStop, match="private"):
        live.private_path(tmp_path.parent / "outside")
    with pytest.raises(live.StudyStop, match="local PIB"):
        live.validate_base_url("https://untrusted.example")


def test_bearer_is_never_exported(boundary):
    runner = study(boundary, API())
    with pytest.raises(live.StudyStop, match="bearer"):
        runner.write(boundary["output"] / "leak.json", {"token": boundary["bearer"]})
    assert not (boundary["output"] / "leak.json").exists()


class RetestAPI(API):
    def __init__(self):
        super().__init__()
        self.parent_id = "res_" + "e" * 32
        self.eligible = True
        self.unknown_exposure = 0
        self.unsettled = 0
        self.missing_versions = False
        self.unchanged_versions = False
        self.same_identity = False

    @property
    def parent(self):
        return {
            **super().view,
            "run_id": self.parent_id,
            "status": "FAILED",
            "rerun_eligible": self.eligible,
            "usage": {
                "reserved_cost_usd": 0,
                "programme_unresolved_cost_usd": self.unknown_exposure,
                "programme_unsettled_operation_count": self.unsettled,
            },
            "versions": None
            if self.missing_versions
            else {
                "prompt": "research-vOld",
                "schema_version": "research-schema-v0.3",
                "semantic_policy": "research-policy-v0.1",
            },
        }

    @property
    def view(self):
        return {
            **super().view,
            "run_id": self.parent_id if self.same_identity else self.run_id,
            "rerun_of": self.parent_id,
            "versions": {
                "prompt": "research-vOld" if self.unchanged_versions else "research-vNext",
                "schema_version": "research-schema-v0.3",
                "semantic_policy": "research-policy-v0.1",
            },
        }

    def __call__(self, request):
        if request.url.path.endswith("/research/" + self.parent_id):
            self.calls.append((request.method, request.url.path, request.content))
            return httpx.Response(200, json=self.parent)
        if request.url.path.endswith("/research"):
            self.calls.append((request.method, request.url.path, request.content))
            if request.method == "POST":
                assert json.loads(request.content) == {"rerun_of": self.parent_id}
                self.started = True
                return httpx.Response(200, json=self.view)
            return httpx.Response(
                200, json={"available": True, "run": self.view if self.started else self.parent}
            )
        return super().__call__(request)


def retest(boundary, api):
    boundary = {**boundary, "mode": "retest"}
    baseline = {
        "owner_hash": boundary["owner_hash"],
        "program_ref": boundary["program"].program_ref,
        "cases": {
            "fixture-case": {
                "phase": "EXPORTED",
                "expression_sha256": live.text_fingerprint("A fixture need"),
                "tracking_id": api.identity,
                "run_id": api.parent_id,
                "canonical_ref": "intent:fixture",
                "canonical_version": 1,
            }
        },
    }
    return study(boundary, api, baseline=baseline)


def test_secure_cli_uses_server_eligibility_and_new_linked_version_for_failed_retest(boundary):
    api = RetestAPI()
    retest(boundary, api).run()
    assert mutations(api) == ["/api/v1/tracking/" + api.identity + "/research"]
    exported = json.loads((boundary["output"] / "exports.json").read_text())
    assert exported[0]["binding"]["run_id"] == api.run_id != api.parent_id


@pytest.mark.parametrize(
    "defect", ["eligible", "unknown_exposure", "unsettled", "missing_versions"]
)
def test_secure_cli_blocks_ineligible_failed_parent_before_paid_command(boundary, defect):
    api = RetestAPI()
    setattr(
        api,
        defect,
        False if defect == "eligible" else 0.105736 if defect == "unknown_exposure" else 1,
    )
    with pytest.raises(live.StudyStop):
        retest(boundary, api).run()
    assert mutations(api) == []


@pytest.mark.parametrize("defect", ["unchanged_versions", "same_identity"])
def test_secure_cli_does_not_count_cached_or_unchanged_parent_as_retest(boundary, defect):
    api = RetestAPI()
    setattr(api, defect, True)
    with pytest.raises(live.StudyStop):
        retest(boundary, api).run()
    assert len(mutations(api)) == 1
    assert not (boundary["output"] / "exports.json").exists()
