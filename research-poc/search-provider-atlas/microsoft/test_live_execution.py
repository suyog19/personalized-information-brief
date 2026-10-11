"""Network-denied tests of live-adapter admission and cleanup coordination only."""

from __future__ import annotations

import copy
import tempfile
import time
import unittest
from pathlib import Path
from typing import Any
from unittest.mock import patch

from controls import digest, encode
from execution_plan import load_plan
from free_readiness import bind
from live_execution import Run, capacity_error, service_safe
from test_offline import denied_network


class LiveSafetyTests(unittest.TestCase):
    def setUp(self) -> None:
        self.guard = denied_network()
        self.guard.__enter__()
        self.addCleanup(self.guard.__exit__, None, None, None)
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.directory = Path(self.tmp.name)
        binding = bind(
            load_plan(),
            "11111111-1111-1111-1111-111111111111",
            "22222222-2222-2222-2222-222222222222",
        )
        binding_path = self.directory / "binding.json"
        binding_path.write_bytes(encode(binding))
        self.manifest: dict[str, Any] = {
            "authorizedMicroUsd": 5_000_000,
            "expires": int(time.time()) + 1800,
            "freeBinding": str(binding_path),
            "cliPython": "never-run",
        }
        (self.directory / "authorization.json").write_bytes(encode(self.manifest))
        self.session = Run(self.directory)

    def test_tampered_operation_denied_before_authentication(self) -> None:
        operation = copy.deepcopy(self.session.operation("free", "create-service"))
        operation["body"]["sku"]["name"] = "standard"
        with patch.object(self.session, "token") as token, self.assertRaises(ValueError):
            self.session.request("free", operation)
        token.assert_not_called()

    def test_mutation_through_plan_reference_denied(self) -> None:
        operation = self.session.operation("basic", "create-service")
        operation["body"]["properties"]["replicaCount"] = 2
        with patch.object(self.session, "token") as token, self.assertRaises(ValueError):
            self.session.request("basic", operation)
        token.assert_not_called()

    def test_expiry_and_cleanup_fence_work(self) -> None:
        (self.directory / "cleanup.trigger").touch()
        with patch.object(self.session, "token", return_value="offline-token"):
            with self.assertRaisesRegex(RuntimeError, "cleanup started"):
                self.session.request("free", self.session.operation("free", "create-service"))
        self.assertEqual(self.session.rows(), [])

    def test_global_basket_reserves_cleanup(self) -> None:
        for ticket in range(1, 23):
            self.session.append({"kind": "start", "ticket": ticket, "operation": f"other:{ticket}"})
            self.session.append({"kind": "result", "ticket": ticket})
        with patch.object(self.session, "token", return_value="offline-token"):
            with self.assertRaisesRegex(RuntimeError, "reserved for cleanup"):
                self.session.request("free", self.session.operation("free", "create-service"))

    def test_uncertain_create_fences_work(self) -> None:
        self.session.append({"kind": "start", "ticket": 1, "operation": "free:create-service"})
        with patch.object(self.session, "token", return_value="offline-token"):
            with self.assertRaisesRegex(RuntimeError, "unfinished"):
                self.session.request("free", self.session.operation("free", "create-index"))

    def test_binding_drift_denied(self) -> None:
        self.session.append({"kind": "reserve", "micro_usd": 5_000_000})
        self.manifest["expires"] += 1
        (self.directory / "authorization.json").write_bytes(encode(self.manifest))
        with self.assertRaisesRegex(ValueError, "authorization changed"):
            Run(self.directory).rows()

    def test_only_explicit_capacity_allows_basic(self) -> None:
        self.assertTrue(
            capacity_error({"status": 409, "body": {"error": {"code": "FreeSkuNotAvailable"}}})
        )
        for code in ("AuthorizationFailed", "Conflict", "InvalidRequest", "QuotaExceeded"):
            self.assertFalse(capacity_error({"status": 409, "body": {"error": {"code": code}}}))

    def test_exact_billing_identity_required(self) -> None:
        plan = self.session.plans["basic"]
        body = {
            "id": plan["serviceResourceId"],
            "location": "japaneast",
            **copy.deepcopy(self.session.operation("basic", "create-service")["body"]),
        }
        self.assertTrue(service_safe(body, plan, "basic"))
        body["location"] = "Japan East"
        self.assertTrue(service_safe(body, plan, "basic"))
        body["location"] = "Japan West"
        self.assertFalse(service_safe(body, plan, "basic"))

        body["location"] = "Japan East"
        body["properties"]["replicaCount"] = 2
        self.assertFalse(service_safe(body, plan, "basic"))
        body["properties"]["replicaCount"] = 1
        body["properties"]["knowledgeRetrieval"] = "standard"
        self.assertFalse(service_safe(body, plan, "basic"))

    def recovery(self, absent: bool = True) -> Run:
        for ticket in range(1, 8):
            self.session.append({"kind": "start", "ticket": ticket, "operation": f"free:{ticket}"})
            self.session.append({"kind": "result", "ticket": ticket})
        if absent:
            self.session.append({"kind": "service_absent", "tier": "free"})
        destination = self.directory / "recovery"
        destination.mkdir()
        prior = self.directory / "execution.jsonl"
        authorization = {
            **self.manifest,
            "freeOnlyRecovery": True,
            "priorExecution": str(prior),
            "priorExecutionSha256": digest(prior.read_bytes()),
        }
        (destination / "authorization.json").write_bytes(encode(authorization))
        return Run(destination)

    def test_recovery_retains_original_request_count(self) -> None:
        recovery = self.recovery()
        self.assertEqual(recovery.request_offset, 7)
        for ticket in range(1, 16):
            recovery.append({"kind": "start", "ticket": ticket, "operation": f"free:{ticket}"})
            recovery.append({"kind": "result", "ticket": ticket})
        with patch.object(recovery, "token", return_value="offline-token"):
            with self.assertRaisesRegex(RuntimeError, "reserved for cleanup"):
                recovery.request("free", recovery.operation("free", "create-service"))

    def test_recovery_requires_prior_confirmed_absence(self) -> None:
        with self.assertRaisesRegex(ValueError, "absence unverified"):
            self.recovery(False)


if __name__ == "__main__":
    unittest.main()
