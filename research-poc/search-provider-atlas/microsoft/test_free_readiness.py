"""Offline failure/recovery and private-binding tests; synthetic IDs only."""

from __future__ import annotations

import copy
import tempfile
import unittest
from pathlib import Path
from typing import Any

from controls import digest, encode
from execution_plan import ROOT, load_plan
from free_readiness import FreeRehearsal, admission, bind, load_private, validate_binding
from test_offline import denied_network


class FreeReadinessTests(unittest.TestCase):
    def setUp(self) -> None:
        self.guard = denied_network()
        self.guard.__enter__()
        self.addCleanup(self.guard.__exit__, None, None, None)
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "free.jsonl"
        self.binding = bind(
            load_plan(),
            "11111111-1111-1111-1111-111111111111",
            "22222222-2222-2222-2222-222222222222",
        )
        self.rehearsal = FreeRehearsal(self.path, self.binding)
        self.rehearsal.own(0, True, "offline:cleanup")

    def start(self, operation: str, now: int = 1) -> int:
        return self.rehearsal.start(operation, now, "offline:cleanup")

    def ready_service(self) -> dict[str, Any]:
        return {
            "id": self.binding["boundPlan"]["serviceResourceId"],
            "location": "japaneast",
            "sku": {"name": "free"},
            "properties": {
                "semanticSearch": "free",
                "knowledgeRetrieval": "free",
                "disableLocalAuth": True,
                "provisioningState": "Succeeded",
                "status": "running",
            },
        }

    def setup(self) -> None:
        for op in ("create-rg", "create-service"):
            self.rehearsal.result(self.start(op), 201)

    def test_bound_plan_cannot_be_edited_even_with_rehashed_digest(self) -> None:
        for tier in ("basic", "standard", "serverless"):
            binding = copy.deepcopy(self.binding)
            binding["boundPlan"]["operations"][1]["body"]["sku"]["name"] = tier
            binding["boundSha256"] = digest(encode(binding["boundPlan"]))
            with self.assertRaises(ValueError):
                validate_binding(binding)

    def test_private_loader_refuses_repository_path_before_reading(self) -> None:
        with self.assertRaisesRegex(ValueError, "outside Git"):
            load_private(ROOT / "nonexistent-private-binding.json")

    def test_preexisting_scope_and_owner_reuse_rejected(self) -> None:
        fresh = FreeRehearsal(Path(self.tmp.name) / "other.jsonl", self.binding)
        with self.assertRaises(ValueError):
            fresh.own(0, False, "offline:cleanup")
        with self.assertRaises(ValueError):
            self.rehearsal.own(0, True, "offline:cleanup")
        with self.assertRaises(ValueError):
            self.rehearsal.start("delete-service", 1, "offline:other")

    def test_pending_creation_survives_restart_and_cleanup_after_expiry(self) -> None:
        self.rehearsal.result(self.start("create-rg"), 201)
        self.start("create-service")  # crash after persisted creation intent
        self.rehearsal = FreeRehearsal(self.path, self.binding)
        for op in ("create-service", "create-index"):
            with self.assertRaises(ValueError):
                self.start(op)
        ticket = self.start("delete-service", 1801)
        self.rehearsal.result(ticket, None)  # deletion response lost
        ticket = self.start("check-service-absent", 1802)
        self.rehearsal.result(ticket, 200)
        ticket = self.start("check-service-absent", 1803)
        self.rehearsal.result(ticket, 404)
        with self.assertRaisesRegex(ValueError, "closed ownership"):
            self.start("check-service-absent", 1804)

    def test_paid_or_unowned_observed_service_fences_experiment(self) -> None:
        self.setup()
        service = self.ready_service()
        service["sku"]["name"] = "basic"
        self.rehearsal.result(self.start("verify-service"), 200, service=service)
        with self.assertRaises(ValueError):
            self.start("create-index")
        self.rehearsal.result(self.start("delete-service"), 204)
        self.rehearsal.result(self.start("check-service-absent"), 404)

    def test_all_twenty_one_operations_complete_and_closed_lease(self) -> None:
        for operation in self.binding["boundPlan"]["operations"]:
            status = operation["expectedStatuses"][0]
            self.rehearsal.result(self.start(operation["id"]), status, service=self.ready_service())
        rows = self.rehearsal.rows()
        self.assertEqual(sum(r["kind"] == "free_start" for r in rows), 21)
        self.assertEqual(rows[-1]["state"], "deleted")
        self.assertEqual(self.rehearsal.ledger.exposure(rows), 0)

    def test_readiness_poll_limit_and_no_data_until_running(self) -> None:
        self.setup()
        service = self.ready_service()
        service["properties"]["provisioningState"] = "Creating"
        for _ in range(10):
            self.rehearsal.result(self.start("verify-service"), 200, service=service)
            with self.assertRaises(ValueError):
                self.start("create-index")
        with self.assertRaisesRegex(ValueError, "allowance exhausted"):
            self.start("verify-service")
        self.start("delete-service")

    def test_subscription_switch_rollback_and_stale_lock_fail_closed(self) -> None:
        other = bind(
            load_plan(),
            "33333333-3333-3333-3333-333333333333",
            "22222222-2222-2222-2222-222222222222",
        )
        with self.assertRaisesRegex(ValueError, "binding changed"):
            FreeRehearsal(self.path, other).start("create-rg", 1, "offline:cleanup")
        self.path.with_suffix(".lock").write_text("stale")
        with self.assertRaises(FileExistsError):
            self.start("create-rg")
        self.path.with_suffix(".lock").unlink()
        self.path.write_bytes(b"")
        with self.assertRaisesRegex(ValueError, "rollback"):
            self.start("create-rg")

    def test_local_evidence_cannot_authorize_provider_execution(self) -> None:
        self.assertTrue(admission(self.binding, {}))
        self.assertEqual(
            admission(
                self.binding,
                dict.fromkeys(
                    [
                        "offerVerified",
                        "spendingLimitOn",
                        "trialExpiryVerified",
                        "providerRegistered",
                        "freeSlotAvailable",
                        "regionalCapacityConfirmed",
                        "scopedRolesVerified",
                        "cleanupIdentityVerified",
                        "freshRatesVerified",
                        "executionAuthorized",
                    ],
                    True,
                ),
            ),
            ["NO-GO: offline build has no provider transport"],
        )

    def test_partial_retrieval_stops_second_query_but_allows_cleanup(self) -> None:
        for operation in self.binding["boundPlan"]["operations"]:
            if operation["id"] == "retrieve-one":
                self.rehearsal.result(self.start("retrieve-one"), 206)
                break
            self.rehearsal.result(
                self.start(operation["id"]),
                operation["expectedStatuses"][0],
                service=self.ready_service(),
            )
        with self.assertRaisesRegex(ValueError, "cleanup only"):
            self.start("retrieve-two")
        for operation in self.binding["boundPlan"]["operations"]:
            if operation["id"].startswith(("delete-", "check-")):
                self.rehearsal.result(self.start(operation["id"]), operation["expectedStatuses"][0])

    def test_absence_requires_delete_intent_and_polling_stays_bounded(self) -> None:
        with self.assertRaisesRegex(ValueError, "intent required"):
            self.start("check-service-absent")
        self.rehearsal.result(self.start("delete-service"), None)
        for _ in range(5):
            self.rehearsal.result(self.start("check-service-absent"), 200)
        with self.assertRaisesRegex(ValueError, "allowance exhausted"):
            self.start("check-service-absent")
        self.assertNotEqual(self.rehearsal.rows()[-1]["state"], "deleted")


if __name__ == "__main__":
    unittest.main()
