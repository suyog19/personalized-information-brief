"""Failure-oriented control tests under network denial, not semantic-quality evidence."""

from __future__ import annotations

import contextlib
import json
import socket
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from contracts import ROOT, validate, verify
from controls import Ledger, dispatch_provider, evidence, redact, single_attempt, verify_evidence


class OfflineTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        deny = patch.object(
            socket.socket, "connect", side_effect=AssertionError("network forbidden")
        )
        deny.start()
        self.addCleanup(deny.stop)
        self.caps = {
            "micro_usd": 100,
            "credit_micro_usd": 100,
            "tokens": 100,
            "queries": 2,
            "calls": 10,
            "byte_hours": 100,
            "pages": 1,
        }
        self.ledger = Ledger(self.root / "ledger.db", self.caps)

    def test_proposal_integrity_and_contracts(self) -> None:
        verify()

    def test_provider_dispatch_always_denied(self) -> None:
        with self.assertRaises(PermissionError):
            dispatch_provider()

    def test_each_meter_ceiling_independent(self) -> None:
        for meter, cap in self.caps.items():
            ledger = Ledger(self.root / f"{meter}.db", self.caps)
            with self.assertRaises(ValueError):
                ledger.reserve("offline:a", {"a": 1}, {meter: cap + 1})

    def test_credits_do_not_offset_gross_cash(self) -> None:
        self.ledger.reserve("offline:a", {"a": 1}, {"micro_usd": 100, "credit_micro_usd": 100})
        self.ledger.outcome("offline:a", "FAILED", {"micro_usd": 0})
        with self.assertRaises(ValueError):
            self.ledger.reserve("offline:b", {"b": 1}, {"micro_usd": 1})

    def test_negative_bool_unknown_and_unbounded_units(self) -> None:
        for vector in [{"tokens": -1}, {"calls": True}, {"unknown": 1}, {}, {"queries": None}]:
            with self.assertRaises(ValueError):
                self.ledger.reserve("offline:a", {"a": 1}, vector)  # type: ignore[arg-type]

    def test_restart_retains_and_fences_pending(self) -> None:
        self.ledger.reserve("offline:a", {"a": 1}, {"calls": 1})
        restarted = Ledger(self.root / "ledger.db", self.caps)
        self.assertFalse(restarted.reserve("offline:a", {"a": 1}, {"calls": 1}))
        with self.assertRaises(ValueError):
            restarted.reserve("offline:b", {"b": 1}, {"calls": 1})

    def test_payload_identity_drift_and_duplicate(self) -> None:
        self.ledger.reserve("offline:a", {"a": 1}, {"calls": 1})
        for op, body, hold in [
            ("offline:a", {"a": 2}, {"calls": 1}),
            ("offline:a", {"a": 1}, {"calls": 2}),
            ("offline:b", {"a": 1}, {"calls": 1}),
        ]:
            with self.assertRaises(ValueError):
                self.ledger.reserve(op, body, hold)

    def test_single_attempt_timeout_never_retries(self) -> None:
        calls = []

        def timeout(body: object) -> object:
            calls.append(body)
            raise TimeoutError("synthetic ambiguous timeout")

        for _ in range(2):
            with self.assertRaises((TimeoutError, ValueError)):
                single_attempt(self.ledger, "offline:a", {"a": 1}, {"calls": 1}, timeout)
        self.assertEqual(len(calls), 1)
        with self.assertRaises(ValueError):
            self.ledger.reserve("offline:b", {"b": 1}, {"calls": 1})
        self.assertTrue(
            self.ledger.reserve("offline:cleanup", {"delete": 1}, {"calls": 1}, cleanup=True)
        )

    def test_observed_overrun_fences_workload(self) -> None:
        self.ledger.reserve("offline:a", {"a": 1}, {"tokens": 1})
        self.ledger.outcome("offline:a", "COMPLETE", {"tokens": 2})
        with self.assertRaises(ValueError):
            self.ledger.reserve("offline:b", {"b": 1}, {"calls": 1})

    def test_rollback_and_tamper_detected(self) -> None:
        self.ledger.reserve("offline:a", {"a": 1}, {"calls": 1})
        with contextlib.closing(sqlite3.connect(self.ledger.path)) as db, db:
            db.execute("DELETE FROM events")
        with self.assertRaises(ValueError):
            self.ledger.reserve("offline:b", {"b": 1}, {"calls": 1})

    def test_cap_drift_detected(self) -> None:
        self.ledger.reserve("offline:a", {"a": 1}, {"calls": 1})
        changed = Ledger(self.ledger.path, {**self.caps, "calls": 11})
        with self.assertRaises(ValueError):
            changed.reserve("offline:b", {"b": 1}, {"calls": 1})

    def test_concurrent_writer_lock_fails_closed(self) -> None:
        with contextlib.closing(sqlite3.connect(self.ledger.path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            with self.assertRaises(sqlite3.OperationalError):
                self.ledger.reserve("offline:a", {"a": 1}, {"calls": 1})

    def resources(self) -> None:
        self.ledger.reserve("offline:lease", {"lease": 1}, {"byte_hours": 100}, now=1)
        self.ledger.outcome("offline:lease", "COMPLETE", {"byte_hours": 0})
        self.ledger.reserve("offline:cleanup", {"cleanup": 1}, {"calls": 4}, cleanup=True)
        self.state("planned")

    def state(self, state: str, observation: str = "", owner: str = "offline:owner") -> None:
        self.ledger.resource(
            "offline:store",
            owner,
            state,
            1800,
            lease="offline:lease",
            cleanup="offline:cleanup",
            observation=observation,
        )

    def test_resource_requires_reserved_storage_and_cleanup(self) -> None:
        with self.assertRaises(ValueError):
            self.state("planned")

    def test_delete_submission_not_verified_absence(self) -> None:
        self.resources()
        for state in ["creation_pending", "active", "deletion_pending"]:
            self.state(state)
        with self.assertRaises(ValueError):
            self.state("absent", "offline:one")
        self.state("absence_once", "offline:one")
        with self.assertRaises(ValueError):
            self.state("absent", "offline:one")
        self.state("absent", "offline:two")

    def test_wrong_resource_owner_rejected(self) -> None:
        self.resources()
        with self.assertRaises(ValueError):
            self.state("creation_pending", owner="offline:other")

    def test_expired_lease_cleanup_only(self) -> None:
        self.resources()
        with self.assertRaises(ValueError):
            self.ledger.reserve("offline:query", {"query": 1}, {"queries": 1}, now=1800)
        self.assertTrue(
            self.ledger.reserve("offline:delete", {"delete": 1}, {"calls": 1}, cleanup=True)
        )

    def test_redaction_nested_credentials_url_and_email(self) -> None:
        raw = {
            "authorization": "Bearer secret",
            "nested": [
                {"text": "contact sandbox@example.invalid Bearer secret", "apiKeyString": "secret"}
            ],
            "url": "https://user:pass@example.invalid/page?key=secret#secret",
            "promptTokenCount": 42,
        }
        safe = redact(raw)
        self.assertNotIn("secret", json.dumps(safe))
        self.assertEqual(safe["promptTokenCount"], 42)
        self.assertEqual(safe["url"], "https://example.invalid/page")

    def test_evidence_readable_linkage_and_tamper(self) -> None:
        folder = self.root / "evidence"
        evidence(
            folder,
            "offline:fixture",
            {"query": "violet"},
            {
                "title": "Synthetic violet policy",
                "url": "https://example.invalid/atlas",
                "marker": "VIOLET-17",
            },
        )
        verify_evidence(folder)
        self.assertIn("VIOLET-17", (folder / "response-readable.md").read_text())
        (folder / "fixture-output.json").write_text("{}")
        with self.assertRaises(ValueError):
            verify_evidence(folder)

    def test_discovery_checker_rejects_wrong_wire_name_and_bool_integer(self) -> None:
        spec = json.loads(
            (ROOT / "contracts/generativelanguage-v1beta-public-discovery.json").read_bytes()
        )
        schema = spec["schemas"]["GenerateContentRequest"]
        for body in [{"generation_config": {}}, {"generationConfig": {"maxOutputTokens": True}}]:
            with self.assertRaises(ValueError):
                validate(body, schema, spec["schemas"])


if __name__ == "__main__":
    unittest.main()
