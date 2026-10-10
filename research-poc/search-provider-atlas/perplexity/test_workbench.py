"""Offline fixtures prove engineering controls, never provider quality."""

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

import controls as c
import workbench as w
from jsonschema import ValidationError


class Safety(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.ledger = c.Ledger(self.root / "ledger.jsonl")
        c.save(self.root / "execution-source/paid.json", {"fixture": True})
        c.save(self.root / "schemas/search-openapi.json", {"fixture": True})

    def tearDown(self):
        self.temp.cleanup()

    def reserve(self, op="a", amount="0.01", finish=True):
        event = self.ledger.reserve(op, op, amount)
        if finish and event:
            self.ledger.record(
                kind="outcome", operation=op, reserve_seq=event["seq"], status="SUCCEEDED"
            )
        return event

    def test_tranche(self):
        self.reserve(amount="0.15")
        with self.assertRaises(ValueError):
            self.reserve("b")

    def test_aggregate_independent(self):
        with patch.object(c, "TRANCHE", Decimal("1")):
            self.reserve(amount="0.30")
            with self.assertRaises(ValueError):
                self.reserve("b")

    def test_invalid_amount(self):
        for value in ("NaN", "Infinity", "-1"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                self.reserve(amount=value)

    def test_identity_and_fingerprint_replays(self):
        self.reserve()
        self.assertIsNone(self.ledger.reserve("a", "changed", ".01"))
        self.assertIsNone(self.ledger.reserve("changed", "a", ".01"))

    def test_unfinished_fences(self):
        self.reserve(finish=False)
        with self.assertRaises(ValueError):
            self.reserve("b")
        self.assertEqual(self.ledger.exposure(self.ledger.events()), Decimal(".01"))

    def test_ambiguous_fences_and_retains(self):
        self.reserve(finish=False)
        self.ledger.record(kind="outcome", operation="a", status="AMBIGUOUS")
        with self.assertRaises(ValueError):
            self.reserve("b")
        self.assertEqual(self.ledger.exposure(self.ledger.events()), Decimal(".01"))

    def test_seal_blocks_free_and_paid(self):
        self.ledger.record(kind="seal")
        for amount in ("0", ".01"):
            with self.subTest(amount=amount), self.assertRaises(ValueError):
                self.reserve(amount=amount)

    def test_lock_cross_process(self):
        with self.ledger.locked():
            code = (
                f"from controls import Ledger; Ledger({str(self.ledger.path)!r})"
                ".reserve('b','b','.01')"
            )
            result = subprocess.run([sys.executable, "-c", code], cwd=w.ROOT, capture_output=True)
            self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.ledger.events(), [])

    def test_execution_and_seal_share_lock(self):
        with (
            w.execution_lock(self.ledger),
            self.assertRaises(FileExistsError),
            w.execution_lock(self.ledger),
        ):
            pass

    def test_execution_lock_cross_process(self):
        with w.execution_lock(self.ledger):
            code = (
                "from controls import Ledger; from workbench import execution_lock; "
                f"lock=execution_lock(Ledger({str(self.ledger.path)!r})); lock.__enter__()"
            )
            result = subprocess.run([sys.executable, "-c", code], cwd=w.ROOT, capture_output=True)
            self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.ledger.events(), [])

    def test_metadata_network_denied(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("Node unavailable; CI runs this on Windows and Linux")
        script = (
            "const net=await import('node:net'); "
            "try {net.connect(443,'example.org'); process.exitCode=1;} "
            "catch(e) {if(!e.message.includes('denied')) process.exitCode=2;} "
            "try {await fetch('https://example.org'); process.exitCode=3;} "
            "catch(e) {if(!e.message.includes('denied')) process.exitCode=4;}"
        )
        result = subprocess.run(
            [
                node,
                "--import",
                (w.ROOT / "network-deny.mjs").as_uri(),
                "--input-type=module",
                "-e",
                script,
            ],
            capture_output=True,
            timeout=10,
        )
        self.assertEqual(result.returncode, 0)

    def test_price_gate_stale_and_tampered(self):
        rates = {
            "standard_usd": "0.005",
            "fast_usd": "0.001",
            "unit": "successful_request",
            "multi_query_same_unit": True,
            "token_charges": False,
        }
        checksum = c.save(self.root / "schemas/pricing-admission.json", rates)
        c.save(
            self.root / "schemas/pricing-manifest.json",
            {"retrieved_at": "2000-01-01T00:00:00+00:00", "admission_sha256": checksum},
        )
        with patch.object(w, "ROOT", self.root), self.assertRaises(ValueError):
            w.price_gate()
        (self.root / "schemas/pricing-admission.json").write_bytes(b"{}")
        with patch.object(w, "ROOT", self.root), self.assertRaises(ValueError):
            w.price_gate()

    def test_response_error_and_transport_fence(self):
        for name, payload in (
            ("timeout", {"transport_error": "TimeoutError"}),
            ("server", {"http_status": 503}),
            ("schema", {"body": b'{"results":[]}'}),
        ):

            def transport(*args, values=payload):
                return {**self.fixture(*args), **values}

            with patch.object(w, "ROOT", self.root), patch.object(w, "price_gate"):
                # Separate fixture ledgers represent independent trials; no provider calls.
                result = w.capture(
                    name,
                    w.rest_request("standard"),
                    "0.010",
                    "0.005",
                    c.Ledger(self.root / (name + ".jsonl")),
                    "fixture",
                    transport,
                )
            self.assertEqual(result["execution_status"], "AMBIGUOUS")

    def test_tamper(self):
        self.reserve()
        self.ledger.path.write_bytes(self.ledger.path.read_bytes().replace(b"0.01", b"0.02"))
        with self.assertRaises(ValueError):
            self.reserve("b")

    def test_partial_ledger(self):
        self.reserve()
        with self.ledger.path.open("ab") as f:
            f.write(b"{")
        with self.assertRaises(ValueError):
            self.reserve("b")

    def test_floor_restore_divergence(self):
        self.reserve()
        floor = self.root / "floor.jsonl"
        floor.write_bytes(self.ledger.path.read_bytes())
        other = c.Ledger(self.root / "other.jsonl", floor)
        with other.locked():
            self.assertEqual(other.exposure(other.events()), Decimal(".01"))
        other.path.write_bytes(b"{}\n")
        with self.assertRaises(ValueError):
            other.reserve("b", "b", ".01")

    def test_secret_redaction(self):
        secret = "fixture+/secret"
        out = c.sanitize(
            {
                "Authorization": "Bearer " + secret,
                "session": "id",
                "echo": secret + " " + w.urllib.parse.quote(secret, safe=""),
            },
            secret,
        )
        self.assertNotIn(secret, json.dumps(out))
        self.assertEqual(out["session"], "[REDACTED]")

    def test_non_windows_credential_block(self):
        with patch.object(c.sys, "platform", "linux"), self.assertRaises(ValueError):
            c.credential()

    def test_save_secret_guard(self):
        with self.assertRaises(ValueError):
            c.save(self.root / "x.json", {"a": "fixture"}, "fixture")
        self.assertFalse((self.root / "x.json").exists())

    def test_immutable_evidence(self):
        c.save(self.root / "x.json", {})
        with self.assertRaises(FileExistsError):
            c.save(self.root / "x.json", {})

    def test_redirect_block(self):
        self.assertIsNone(w.NoRedirect().redirect_request(None, None, 302, "", {}, "https://x"))

    def test_request_and_cost_allowlist(self):
        with self.assertRaises(ValueError):
            w.exchange({"url": "https://example.org"}, "fixture")
        with self.assertRaises(ValueError):
            w.capture("a", w.rest_request("standard"), "0", ".005", self.ledger, "fixture")

    def test_missing_price_gate(self):
        with patch.object(w, "ROOT", self.root), self.assertRaises(FileNotFoundError):
            w.price_gate()
        self.assertEqual(self.ledger.events(), [])

    def test_projection_locators_no_prose(self):
        out = w.projection(
            {
                "id": "test",
                "results": [
                    {
                        "title": "fixture prose",
                        "url": "https://docs.python.org/3/?tracking=x#f",
                        "snippet": "fixture prose",
                        "date": None,
                        "last_updated": "2026-10-01",
                    }
                ],
            }
        )
        self.assertNotIn("fixture prose", json.dumps(out))
        self.assertEqual(out["rows"][0]["url"], "https://docs.python.org/3/")

    def fixture(self, request, key):
        return {
            "body": b'{"id":"test","results":[]}',
            "http_status": 200,
            "headers": {},
            "duration_ms": 1,
            "started_at": w.now(),
            "finished_at": w.now(),
        }

    def test_capture_replay_no_network(self):
        calls = []

        def transport(*args):
            calls.append(args)
            return self.fixture(*args)

        with (
            patch.object(w, "ROOT", self.root),
            patch.object(w, "price_gate"),
            patch.object(w, "validate_response"),
        ):
            w.capture(
                "op",
                w.rest_request("standard"),
                "0.010",
                "0.005",
                self.ledger,
                "fixture",
                transport,
            )
            with self.assertRaises(ValueError):
                w.capture(
                    "op",
                    w.rest_request("standard"),
                    "0.010",
                    "0.005",
                    self.ledger,
                    "fixture",
                    transport,
                )
        self.assertEqual(len(calls), 1)

    def test_crash_retains_and_fences(self):
        def fail(*args):
            raise TimeoutError()

        with (
            patch.object(w, "ROOT", self.root),
            patch.object(w, "price_gate"),
            self.assertRaises(TimeoutError),
        ):
            w.capture(
                "op", w.rest_request("standard"), "0.010", "0.005", self.ledger, "fixture", fail
            )
        self.assertEqual(self.ledger.exposure(self.ledger.events()), Decimal(".01"))
        with self.assertRaises(ValueError):
            self.reserve("next")

    def test_malformed_success_fails_closed(self):
        def transport(*args):
            return {**self.fixture(*args), "body": b"not json"}

        with patch.object(w, "ROOT", self.root), patch.object(w, "price_gate"):
            outcome = w.capture(
                "op",
                w.rest_request("standard"),
                "0.010",
                "0.005",
                self.ledger,
                "fixture",
                transport,
            )
        self.assertEqual(outcome["execution_status"], "AMBIGUOUS")
        with self.assertRaises(ValueError):
            self.reserve("next")

    def test_response_contract_and_count(self):
        with self.assertRaises(ValidationError):
            w.validate_response({"results": []}, w.rest_request("standard"))
        with self.assertRaises(ValueError):
            w.validate_response(
                {
                    "id": "test",
                    "results": [{"title": "a", "url": "https://example.org", "snippet": "b"}] * 4,
                },
                w.rest_request("standard"),
            )

    def test_dry_runs(self):
        for command in (["plan"], ["run", "standard"]):
            result = subprocess.run(
                [sys.executable, "workbench.py", *command], cwd=w.ROOT, capture_output=True
            )
            self.assertEqual(result.returncode, 0)

    def test_fixed_basket(self):
        self.assertEqual(Decimal(w.plan()["total_reserved_usd"]), Decimal(".064"))
        self.assertLessEqual(Decimal(w.plan()["total_reserved_usd"]), c.TRANCHE)


if __name__ == "__main__":
    unittest.main()
