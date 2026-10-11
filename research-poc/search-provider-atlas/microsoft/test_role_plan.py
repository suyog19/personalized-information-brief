"""Network-denied role approval, identity, immutable scope and cleanup regressions."""

from __future__ import annotations

import base64
import copy
import json
import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from controls import digest, encode
from execution_plan import ROOT, load_plan
from live_execution import Run
from role_plan import bind_role, load_role, load_role_binding, role_matches
from test_offline import denied_network


class RoleTests(unittest.TestCase):
    def setUp(self) -> None:
        guard = denied_network()
        guard.__enter__()
        self.addCleanup(guard.__exit__, None, None, None)
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.directory = Path(temp.name)
        binding = bind_role(
            "1" * 8 + "-1111-1111-1111-" + "1" * 12,
            "2" * 8 + "-2222-2222-2222-" + "2" * 12,
            "3" * 8 + "-3333-3333-3333-" + "3" * 12,
        )
        self.plan = binding["boundPlan"]
        path = self.directory / "binding.json"
        path.write_bytes(encode(binding))
        manifest = {
            "freshLifecycle": True,
            "scopedDataRole": True,
            "authorizedMicroUsd": 0,
            "freeBinding": str(path),
            "runDirectory": str(self.directory),
            "cliPython": "not-executed",
            "cliConfigDir": str(self.directory),
            "dependencySha256": {
                name: digest((ROOT / name).read_bytes())
                for name in (
                    "role_plan.py",
                    "controls.py",
                    "execution_plan.py",
                    "fresh_plan.py",
                    "free_readiness.py",
                    "trial_readiness.py",
                    "contracts.py",
                )
            },
        }
        (self.directory / "authorization.json").write_bytes(encode(manifest))
        self.session = Run(self.directory)
        now = int(time.time())
        self.approval = {
            "approved": True,
            "scopedRoleApproved": True,
            "attemptId": self.plan["attemptId"],
            "authorizationSha256": self.session.binding,
            "boundSha256": self.session.plan_hashes["free"],
            "approvedAt": now,
            "expires": now + 1800,
        }
        (self.directory / "approval.json").write_bytes(encode(self.approval))

    def response(self) -> dict[str, object]:
        properties = copy.deepcopy(
            self.session.operation("free", "role-create")["body"]["properties"]
        )
        properties.update(scope=self.plan["serviceResourceId"], condition=None)
        return {
            "id": self.plan["serviceResourceId"]
            + "/providers/Microsoft.Authorization/roleAssignments/"
            + self.plan["roleAssignmentName"],
            "name": self.plan["roleAssignmentName"],
            "properties": properties,
        }

    def reserve(self) -> None:
        self.session.append(
            {"kind": "reserve", "micro_usd": 0, "approvalSha256": digest(encode(self.approval))}
        )

    def test_role_approval_required_before_oauth(self) -> None:
        self.approval.pop("scopedRoleApproved")
        (self.directory / "approval.json").write_bytes(encode(self.approval))
        with patch("live_execution.subprocess.run") as cli:
            with self.assertRaises(ValueError):
                self.session.token("https://search.azure.com/")
            cli.assert_not_called()

    def test_basket_unchanged_and_role_scope_service_only(self) -> None:
        original = load_plan()
        for old, new in zip(
            original["operations"][3:13], self.plan["operations"][3:13], strict=True
        ):
            self.assertEqual(old["body"], new["body"])
        self.assertEqual(len(load_role()["operations"]), 33)
        self.assertEqual(sum(o["maxAttempts"] for o in self.plan["operations"]), 41)
        for operation in self.plan["operations"][26:]:
            self.assertIn(self.plan["serviceResourceId"], operation["url"])
        self.assertEqual(self.plan["fallback"], "NONE")

    def test_private_binding_rejects_widened_role_scope(self) -> None:
        p = self.directory / "binding.json"
        binding = json.loads(p.read_text())
        binding["boundPlan"]["operations"][-5]["url"] = (
            "https://management.azure.com/subscriptions/other"
        )
        binding["boundSha256"] = digest(encode(binding["boundPlan"]))
        p.write_bytes(encode(binding))
        with self.assertRaisesRegex(ValueError, "binding drift"):
            load_role_binding(p)

    def test_role_response_rejects_wrong_scope_principal_or_condition(self) -> None:
        self.assertTrue(role_matches(self.response(), self.plan))
        for field, value in (
            ("scope", "/subscriptions/other"),
            ("principalId", "wrong"),
            ("condition", "restrictive"),
            ("principalType", "ServicePrincipal"),
        ):
            body = copy.deepcopy(self.response())
            body["properties"][field] = value  # type: ignore[index]
            self.assertFalse(role_matches(body, self.plan))

    def test_token_audience_and_principal_mismatch_stop_before_rest(self) -> None:
        for field, value in (("aud", "https://graph.microsoft.com/"), ("oid", "wrong")):
            claims = {
                "oid": self.plan["principalId"],
                "tid": self.plan["tenantId"],
                "aud": "https://search.azure.com/",
                field: value,
            }
            token = (
                "header."
                + base64.urlsafe_b64encode(encode(claims)).decode().rstrip("=")
                + ".signature"
            )
            returned = SimpleNamespace(
                returncode=0,
                stdout=json.dumps({"accessToken": token, "tenant": self.plan["tenantId"]}),
            )
            with patch("live_execution.subprocess.run", return_value=returned):
                with self.assertRaisesRegex(RuntimeError, "principal/audience"):
                    self.session.request("free", self.session.operation("free", "upload-six"))
            self.assertFalse(any(r["kind"] == "start" for r in self.session.rows()))

    def test_role_scope_mutation_denied_before_auth(self) -> None:
        operation = copy.deepcopy(self.session.operation("free", "role-create"))
        operation["body"]["properties"]["principalId"] = "another-user"
        with patch.object(self.session, "token") as oauth:
            with self.assertRaises(ValueError):
                self.session.request("free", operation)
            oauth.assert_not_called()

    def test_incomplete_effective_lookup_prevents_grant(self) -> None:
        with patch.object(
            self.session,
            "request",
            return_value={"status": 200, "body": {"value": [], "nextLink": "not-followed"}},
        ) as requests:
            with self.assertRaisesRegex(RuntimeError, "incomplete"):
                self.session.repair_role("free")
            self.assertEqual(requests.call_count, 1)

    def test_unexpected_existing_assignment_prevents_put(self) -> None:
        with patch.object(
            self.session,
            "request",
            side_effect=[
                {"status": 200, "body": {"value": []}},
                {"status": 200, "body": self.response()},
            ],
        ) as requests:
            with self.assertRaisesRegex(RuntimeError, "already exists"):
                self.session.repair_role("free")
            self.assertEqual(requests.call_count, 2)

    def test_exact_role_creation_and_effective_check_order(self) -> None:
        self.reserve()
        body = self.response()
        results = [
            {"status": 200, "body": {"value": []}},
            {"status": 404, "body": {}},
            {"status": 201, "body": body},
            {"status": 200, "body": body},
            {"status": 200, "body": {"value": [body]}},
        ]
        with patch.object(self.session, "request", side_effect=results) as requests:
            with patch("live_execution.time.time", side_effect=[0, 0, 301]):
                self.session.repair_role("free")
        self.assertEqual(
            [call.args[1]["id"] for call in requests.call_args_list],
            [
                "role-effective-before",
                "role-preflight",
                "role-create",
                "role-verify",
                "role-effective-after",
            ],
        )
        self.assertEqual(self.session.rows()[-1]["kind"], "role_propagation_wait")

    def test_role_cleanup_failure_still_deletes_service(self) -> None:
        self.reserve()
        self.session.append(
            {"kind": "result", "operation": "free:preflight-create-rg", "status": 404}
        )
        for operation in ("create-rg", "create-service", "role-create"):
            self.session.append({"kind": "start", "operation": "free:" + operation})
        (self.directory / "cleanup.trigger").touch()
        calls: list[str] = []

        def request(
            tier: str, operation: dict[str, object], *, cleanup: bool = False
        ) -> dict[str, object]:
            name = str(operation["id"])
            calls.append(name)
            return {"status": 403 if name == "role-absent" else 404, "body": {}}

        with (
            patch.object(self.session, "token", return_value="not-sent"),
            patch.object(self.session, "request", side_effect=request),
        ):
            self.session.cleanup()
        self.assertIn("delete-service", calls)
        self.assertNotIn("delete-owned-group", calls)
        self.assertTrue(any(r["kind"] == "service_absent" for r in self.session.rows()))
        self.assertFalse(any(r["kind"] == "role_absent" for r in self.session.rows()))


if __name__ == "__main__":
    unittest.main()
