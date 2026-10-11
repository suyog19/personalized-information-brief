"""Deterministic, network-denied contracts and failure/recovery safety tests."""

from __future__ import annotations

import ast
import contextlib
import copy
import multiprocessing
import socket
import tempfile
import unittest
import urllib.request
from collections.abc import Iterator
from pathlib import Path
from typing import Any
from unittest.mock import patch

from contracts import (
    ROOT,
    azure_mcp_projection,
    check_references,
    decode_hosted_mcp,
    fixtures,
    validate_case,
    verify_integrity,
)
from controls import AUTHORIZED_MICRO_USD, Ledger, digest, dispatch_provider


@contextlib.contextmanager
def denied_network() -> Iterator[None]:
    with (
        patch.object(socket, "socket", side_effect=AssertionError("network denied")),
        patch.object(socket, "create_connection", side_effect=AssertionError("network denied")),
        patch.object(urllib.request, "urlopen", side_effect=AssertionError("network denied")),
    ):
        yield


def reserve_worker(path: str, gate: Any) -> None:
    with denied_network():
        gate.wait(10)
        ledger = Ledger(Path(path), 1000)
        try:
            ledger.reserve("offline:race", digest(b"race"), 100, 1)
        except FileExistsError:
            pass  # Fail closed on overlap; never remove another process's lock.


class OfflineTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "ledger.jsonl"
        self.ledger = Ledger(self.path, 1000)
        self.guard = denied_network()
        self.guard.__enter__()
        self.addCleanup(self.guard.__exit__, None, None, None)

    def reserve(self, operation: str = "offline:a", charge: int = 100) -> None:
        self.assertTrue(self.ledger.reserve(operation, digest(operation.encode()), charge, 1))

    def test_reopening_cannot_change_durable_ceiling(self) -> None:
        self.reserve()
        self.ledger.outcome("offline:a", "COMPLETE")
        for ceiling in (999, 1001, 25_000_000):
            with self.assertRaises(ValueError):
                Ledger(self.path, ceiling).reserve("offline:b", digest(b"b"), 100, 2)

    def resource(self) -> None:
        self.reserve("offline:lease", 200)
        self.ledger.outcome("offline:lease", "COMPLETE")
        self.ledger.plan_resource("offline:index", "offline:owner", "offline:lease", 100)

    def test_provider_dispatch_denied_even_with_ambient_credentials(self) -> None:
        with patch.dict(
            "os.environ", {"AZURE_TOKEN": "synthetic", "AZURE_SUBSCRIPTION_ID": "fake"}
        ):
            with self.assertRaises(PermissionError):
                dispatch_provider()
        self.assertEqual(AUTHORIZED_MICRO_USD, 0)

    def test_network_guard_is_active(self) -> None:
        with self.assertRaisesRegex(AssertionError, "network denied"):
            socket.create_connection(("example.invalid", 443))

    def test_implementation_imports_are_offline(self) -> None:
        allowed = {
            "__future__",
            "contextlib",
            "hashlib",
            "json",
            "os",
            "re",
            "collections",
            "pathlib",
            "typing",
            "jsonschema",
            "controls",
            "execution_plan",
            "free_readiness",
            "fresh_plan",
            "role_plan",
            "retrieval_plan",
        }
        for name in (
            "controls.py",
            "contracts.py",
            "execution_plan.py",
            "free_readiness.py",
            "fresh_plan.py",
            "role_plan.py",
            "retrieval_plan.py",
            "trial_readiness.py",
        ):
            tree = ast.parse((ROOT / name).read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                modules: list[str] = []
                if isinstance(node, ast.Import):
                    modules = [item.name for item in node.names]
                elif isinstance(node, ast.ImportFrom):
                    modules = [node.module or ""]
                for module in modules:
                    self.assertIn(module.split(".")[0], allowed)

    def test_all_captured_fixtures_validate(self) -> None:
        self.assertEqual(verify_integrity(), 3)
        value = fixtures()
        for case in value["fixtures"].values():
            validate_case(case)
        self.assertIn("never sent or observed", value["evidence"])

    def test_version_leak_is_rejected(self) -> None:
        value = copy.deepcopy(fixtures()["fixtures"]["preview-retrieve"])
        value["version"] = "2026-04-01"
        with self.assertRaises(ValueError):
            validate_case(value)

    def test_remote_schema_references_are_rejected(self) -> None:
        with self.assertRaises(ValueError):
            check_references({"$ref": "https://example.invalid/schema"}, {})

    def test_semantic_configuration_required(self) -> None:
        case = copy.deepcopy(fixtures()["fixtures"]["semantic"])
        del case["body"]["semanticConfiguration"]
        with self.assertRaises(ValueError):
            validate_case(case)

    def test_query_vectorization_is_excluded(self) -> None:
        case = copy.deepcopy(fixtures()["fixtures"]["vector"])
        case["body"]["vectorQueries"][0] = {
            "kind": "text",
            "text": "atlasfixture",
            "fields": "contentVector",
            "k": 3,
        }
        with self.assertRaises(ValueError):
            validate_case(case)

    def test_copilot_invalid_or_unreviewed_kql_is_rejected(self) -> None:
        for value in ("", 'Path:"unterminated', "Title:atlasfixture", "Path:* OR *"):
            case = copy.deepcopy(fixtures()["fixtures"]["copilot"])
            case["body"]["filterExpression"] = value
            with self.subTest(filter=value), self.assertRaises(ValueError):
                validate_case(case)

    def test_copilot_documented_limits(self) -> None:
        for key, value in (("maximumNumberOfResults", 26), ("queryString", "x" * 1501)):
            case = copy.deepcopy(fixtures()["fixtures"]["copilot"])
            case["body"][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                validate_case(case)

    def test_graph_private_index_option_excluded(self) -> None:
        case = copy.deepcopy(fixtures()["fixtures"]["graph"])
        case["body"]["requests"][0]["sharePointOneDriveOptions"] = {
            "includeContent": "privateContent"
        }
        with self.assertRaises(ValueError):
            validate_case(case)

    def test_mcp_projection_loses_activity_not_references(self) -> None:
        response = fixtures()["responses"]["rest_retrieve"]
        projected = azure_mcp_projection(response)
        self.assertEqual(set(projected), {"response", "references"})
        self.assertIn("activity", response)

    def test_hosted_mcp_json_string_differs_from_rest(self) -> None:
        response = fixtures()["responses"]["hosted_mcp"]
        self.assertEqual(decode_hosted_mcp(response)[0]["ref_id"], "0")
        self.assertNotIn("activity", response)
        self.assertNotIn("references", response)

    def test_copilot_score_may_be_absent(self) -> None:
        extract = fixtures()["responses"]["copilot"]["retrievalHits"][0]["extracts"][0]
        self.assertNotIn("relevanceScore", extract)

    def test_reservation_survives_restart_no_refund_on_failure(self) -> None:
        self.reserve()
        self.ledger.outcome("offline:a", "FAILED")
        reopened = Ledger(self.path, 1000)
        self.assertEqual(reopened.exposure(reopened.events()), 100)

    def test_duplicate_and_changed_idempotency_identity(self) -> None:
        self.reserve()
        self.assertFalse(self.ledger.reserve("offline:a", digest(b"offline:a"), 100, 2))
        with self.assertRaises(ValueError):
            self.ledger.reserve("offline:a", digest(b"changed"), 100, 2)

    def test_same_payload_cannot_be_renamed(self) -> None:
        self.reserve()
        self.ledger.outcome("offline:a", "COMPLETE")
        with self.assertRaises(ValueError):
            self.ledger.reserve("offline:b", digest(b"offline:a"), 100, 2)

    def test_unfinished_crash_fences_next_dispatch(self) -> None:
        self.reserve()
        with self.assertRaises(ValueError):
            Ledger(self.path, 1000).reserve("offline:b", digest(b"b"), 100, 2)

    def test_ambiguous_outcome_fences_tranche(self) -> None:
        self.reserve()
        self.ledger.outcome("offline:a", "AMBIGUOUS")
        with self.assertRaises(ValueError):
            self.ledger.reserve("offline:b", digest(b"b"), 100, 2)

    def test_observed_bound_breach_fences(self) -> None:
        self.reserve()
        self.ledger.outcome("offline:a", "COMPLETE", 101)
        self.assertTrue(self.ledger.events()[-1]["bound_breached"])
        with self.assertRaises(ValueError):
            self.ledger.reserve("offline:b", digest(b"b"), 1, 2)

    def test_budget_and_invalid_amounts(self) -> None:
        for value in (-1, True, 1.1):
            with self.subTest(value=value), self.assertRaises(ValueError):
                self.ledger.reserve("offline:a", digest(b"a"), value, 1)  # type: ignore[arg-type]
        with self.assertRaises(ValueError):
            self.ledger.reserve("offline:a", digest(b"a"), 1001, 1)

    def test_seal_is_durable(self) -> None:
        self.ledger.seal()
        with self.assertRaises(ValueError):
            Ledger(self.path, 1000).reserve("offline:a", digest(b"a"), 100, 1)

    def test_tamper_partial_and_rollback_fence(self) -> None:
        self.reserve()
        original = self.path.read_bytes()
        for mutation in (
            original.replace(b'"micro_usd":100', b'"micro_usd":0'),
            original[:-1],
            b"",
        ):
            self.path.write_bytes(mutation)
            with self.assertRaises(ValueError):
                self.ledger.events()
        self.path.write_bytes(original)

    def test_stale_lock_is_not_removed(self) -> None:
        lock = self.path.with_suffix(".lock")
        lock.write_text("unreconciled prior process")
        with self.assertRaises(FileExistsError):
            self.reserve()
        self.assertTrue(lock.exists())

    def test_multiple_processes_cannot_double_reserve(self) -> None:
        ctx = multiprocessing.get_context("spawn")
        gate = ctx.Event()
        processes = [
            ctx.Process(target=reserve_worker, args=(str(self.path), gate)) for _ in range(2)
        ]
        for process in processes:
            process.start()
        gate.set()
        for process in processes:
            process.join(20)
            if process.is_alive():
                process.terminate()
                process.join()
                self.fail("simulation process did not finish")
            self.assertEqual(process.exitcode, 0)
        self.assertEqual(self.ledger.exposure(self.ledger.events()), 100)

    def test_resource_requires_reserved_owned_lease(self) -> None:
        with self.assertRaises(ValueError):
            self.ledger.plan_resource("offline:index", "offline:owner", "offline:missing", 100)
        self.resource()
        with self.assertRaises(ValueError):
            self.ledger.resource_state("offline:index", "offline:stranger", "creation_pending")
        with self.assertRaises(ValueError):
            self.ledger.plan_resource("offline:other", "offline:owner", "offline:lease", 100)

    def test_no_real_resource_identifiers(self) -> None:
        with self.assertRaises(ValueError):
            self.ledger.plan_resource("/subscriptions/fake/resourceGroups/x", "owner", "x", 100)

    def test_creation_ambiguity_fences_but_cleanup_remains_possible(self) -> None:
        self.resource()
        self.ledger.resource_state("offline:index", "offline:owner", "creation_pending")
        self.ledger.resource_state("offline:index", "offline:owner", "ambiguous")
        with self.assertRaises(ValueError):
            self.ledger.reserve("offline:b", digest(b"b"), 100, 2)
        self.ledger.resource_state("offline:index", "offline:owner", "deletion_pending")
        self.ledger.resource_state("offline:index", "offline:owner", "deleted")
        self.assertEqual(self.ledger.exposure(self.ledger.events()), 200)

    def test_expired_resource_lease_allows_cleanup_only(self) -> None:
        self.resource()
        self.ledger.resource_state("offline:index", "offline:owner", "creation_pending")
        self.ledger.resource_state("offline:index", "offline:owner", "active")
        with self.assertRaises(ValueError):
            self.ledger.reserve("offline:b", digest(b"b"), 100, 100)
        self.ledger.resource_state("offline:index", "offline:owner", "deletion_pending")
        self.ledger.resource_state("offline:index", "offline:owner", "deleted")
        self.assertTrue(self.ledger.reserve("offline:b", digest(b"b"), 100, 101))

    def test_cleanup_needs_pending_delete_confirmation(self) -> None:
        self.resource()
        with self.assertRaises(ValueError):
            self.ledger.resource_state("offline:index", "offline:owner", "deleted")

    def test_no_fake_provider_evidence_written(self) -> None:
        self.reserve()
        self.ledger.outcome("offline:a", "COMPLETE")
        for row in self.ledger.events():
            self.assertEqual(row["evidence"], "OFFLINE_SIMULATION")
        self.assertFalse((Path(self.tmp.name) / "request.json").exists())
        self.assertFalse((Path(self.tmp.name) / "response.json").exists())

    def test_orphan_outcome_and_double_settlement_denied(self) -> None:
        with self.assertRaises(ValueError):
            self.ledger.outcome("offline:a", "COMPLETE")
        self.reserve()
        self.ledger.outcome("offline:a", "COMPLETE")
        with self.assertRaises(ValueError):
            self.ledger.outcome("offline:a", "COMPLETE")


if __name__ == "__main__":
    unittest.main()
