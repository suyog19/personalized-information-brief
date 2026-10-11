"""Fresh-lifecycle proposal and approval tests, with all networking denied."""

from __future__ import annotations

import copy
import json
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from controls import digest, encode
from execution_plan import load_plan
from fresh_plan import bind_fresh, build, load_fresh
from live_execution import Run, execute
from test_offline import denied_network


class FreshTests(unittest.TestCase):
    def setUp(self) -> None:
        guard = denied_network()
        guard.__enter__()
        self.addCleanup(guard.__exit__, None, None, None)
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name)
        self.plan = load_fresh()
        binding = bind_fresh(
            "11111111-1111-1111-1111-111111111111", "22222222-2222-2222-2222-222222222222"
        )
        binding_path = self.directory / "binding.json"
        binding_path.write_bytes(encode(binding))
        self.manifest = {
            "authorizedMicroUsd": 0,
            "freshLifecycle": True,
            "freeBinding": str(binding_path),
            "runDirectory": str(self.directory),
        }
        (self.directory / "authorization.json").write_bytes(encode(self.manifest))
        self.run_state = Run(self.directory)

    def approve(self) -> None:
        now = int(time.time())
        record = {
            "approved": True,
            "attemptId": self.plan["attemptId"],
            "authorizationSha256": self.run_state.binding,
            "boundSha256": self.run_state.plan_hashes["free"],
            "approvedAt": now,
            "expires": now + 1800,
        }
        (self.directory / "approval.json").write_bytes(encode(record))

    def test_pending_cannot_authenticate_or_dispatch(self) -> None:
        with patch("live_execution.subprocess.run") as oauth:
            with self.assertRaisesRegex(RuntimeError, "pending explicit"):
                self.run_state.token("https://management.azure.com/")
            oauth.assert_not_called()
        with patch("live_execution.subprocess.Popen") as process:
            with self.assertRaisesRegex(RuntimeError, "pending explicit"):
                execute(self.run_state)
            process.assert_not_called()
        self.assertFalse((self.directory / "execution.jsonl").exists())

    def test_original_document_and_query_bodies_are_identical(self) -> None:
        original = {o["id"]: o for o in load_plan()["operations"]}
        for operation in self.plan["operations"][3:13]:
            self.assertEqual(operation["body"], original[operation["id"]]["body"])
            self.assertEqual(operation["bodySha256"], original[operation["id"]]["bodySha256"])
        self.assertEqual(sum(o["maxAttempts"] for o in self.plan["operations"]), 34)
        self.assertEqual(len(self.plan["operations"]), 26)
        self.assertNotEqual(self.plan["serviceName"], load_plan()["serviceName"])

    def test_new_manifest_rejects_old_approval(self) -> None:
        self.approve()
        p = self.directory / "approval.json"
        approval = json.loads(p.read_text())
        approval["attemptId"] = "a7f31c9b"
        p.write_bytes(encode(approval))
        with self.assertRaisesRegex(ValueError, "another attempt"):
            self.run_state.approved()

    def test_approval_cannot_renew_after_admission(self) -> None:
        self.approve()
        approval = self.run_state.approved()
        self.run_state.append(
            {"kind": "reserve", "micro_usd": 0, "approvalSha256": digest(encode(approval))}
        )
        approval["expires"] += 1
        (self.directory / "approval.json").write_bytes(encode(approval))
        with self.assertRaisesRegex(ValueError, "changed after"):
            self.run_state.approved()

    def test_basic_not_in_fresh_allowlist(self) -> None:
        self.approve()
        with self.assertRaisesRegex(ValueError, "tier outside"):
            self.run_state.request("basic", {})

    def test_approval_cannot_expand_fixed_lifetime(self) -> None:
        self.approve()
        path = self.directory / "approval.json"
        value = json.loads(path.read_text())
        value["expires"] += 3600
        path.write_bytes(encode(value))
        with self.assertRaisesRegex(ValueError, "fixed 30-minute"):
            self.run_state.approved()

    def test_group_with_any_resource_is_not_deleted(self) -> None:
        self.approve()
        self.run_state.append(
            {
                "kind": "reserve",
                "micro_usd": 0,
                "approvalSha256": digest(encode(self.run_state.approved())),
            }
        )
        self.run_state.append(
            {"kind": "result", "operation": "free:preflight-create-rg", "status": 404}
        )
        self.run_state.append({"kind": "start", "operation": "free:create-rg"})
        with patch.object(
            self.run_state,
            "request",
            return_value={"status": 200, "body": {"value": [{"id": "unexpected"}]}},
        ) as request:
            with self.assertRaisesRegex(RuntimeError, "recursive deletion denied"):
                self.run_state.clean_group("free")
            self.assertEqual(request.call_count, 1)

    def test_unowned_group_cannot_be_deleted(self) -> None:
        self.approve()
        with patch.object(self.run_state, "request") as request:
            with self.assertRaisesRegex(RuntimeError, "unowned group"):
                self.run_state.clean_group("free")
            request.assert_not_called()

    def test_new_region_and_sku_changes_fail_derivation(self) -> None:
        plan = build("0" * 32)
        changed = copy.deepcopy(plan)
        changed["region"] = "japanwest"
        self.assertNotEqual(changed, build(changed["attemptId"]))
        self.assertEqual(plan["fallback"], "NONE")
        self.assertEqual(plan["authorizedMicroUsd"], 0)


if __name__ == "__main__":
    unittest.main()
