"""Deterministic plumbing tests. These establish no Exa capabilities."""

import contextlib
import io
import json
import os
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

import workbench as w


class WorkbenchTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.ledger = w.Ledger(self.root / "state" / "ledger.jsonl")

    def tearDown(self):
        self.temp.cleanup()

    def reserve(self, op="one", amount="0.02", fp=None):
        return self.ledger.reserve(op, fp or op, Decimal(amount))

    def test_all_cases_admitted_within_tranche(self):
        for name, (path, request) in w.CASES.items():
            self.reserve(name, str(w.reserve_cost(path, request)))
        with self.ledger.locked():
            events = self.ledger.events()
        self.assertEqual(w.Ledger.exposure(events), Decimal("0.232"))

    def test_exact_ceiling_then_block(self):
        self.reserve(amount="0.30")
        with self.assertRaises(ValueError):
            self.reserve("two", "0.001")

    def test_overall_ceiling_cannot_bypass_tranche(self):
        with self.assertRaises(ValueError):
            self.reserve(amount="2.00")

    def test_overall_ceiling_independently_enforced(self):
        with patch.object(w, "TRANCHE", Decimal("3.00")), self.assertRaises(ValueError):
            self.reserve(amount="2.001")

    def test_invalid_amounts_block(self):
        for value in ("-1", "NaN", "Infinity"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                self.reserve(amount=value)

    def test_duplicate_id_skips_even_changed_fingerprint(self):
        self.reserve()
        self.assertIsNone(self.reserve(fp="different"))

    def test_duplicate_payload_skips_even_changed_id(self):
        self.reserve(fp="same")
        self.assertIsNone(self.reserve("two", fp="same"))

    def test_error_or_low_estimate_does_not_release(self):
        self.reserve(amount="0.30")
        self.ledger.record(kind="outcome", operation="one", estimated_usd="0.001", http_status=500)
        with self.assertRaises(ValueError):
            self.reserve("two", "0.001")

    def test_restart_preserves_ambiguous_reservation(self):
        self.reserve()
        reopened = w.Ledger(self.ledger.path)
        self.assertIsNone(reopened.reserve("one", "one", Decimal("0.02")))

    def test_concurrent_lock_fails_closed(self):
        with self.ledger.locked(), self.assertRaises(ValueError):
            self.reserve()

    def test_partial_write_fails_closed(self):
        self.reserve()
        with self.ledger.path.open("ab") as f:
            f.write(b'{"kind":')
        with self.assertRaises(ValueError):
            self.reserve("two")

    def test_tampered_chain_fails_closed(self):
        self.reserve()
        text = self.ledger.path.read_text()
        self.ledger.path.write_text(text.replace('"0.02"', '"0.00"'))
        with self.assertRaises(ValueError):
            self.reserve("two")

    def test_committed_snapshot_seeds_clone_and_blocks_replay(self):
        self.reserve()
        snapshot = self.root / "snapshot.jsonl"
        self.ledger.export(snapshot)
        clone = w.Ledger(self.root / "clone.jsonl", snapshot)
        self.assertIsNone(clone.reserve("one", "one", Decimal("0.02")))
        self.assertEqual(clone.path.read_bytes(), snapshot.read_bytes())

    def test_divergent_snapshot_blocks(self):
        self.reserve()
        snapshot = self.root / "snapshot.jsonl"
        snapshot.write_bytes(b"different\n")
        with self.assertRaises(ValueError):
            w.Ledger(self.ledger.path, snapshot).reserve("two", "two", Decimal("0.02"))

    def test_seal_blocks_new_paid_operations(self):
        self.ledger.record(kind="seal")
        with self.assertRaises(ValueError):
            self.reserve()
        self.assertIsNotNone(self.reserve("metadata", "0"))

    def test_cost_bound_breach_blocks_subsequent_call(self):
        self.reserve()
        self.ledger.record(kind="outcome", cost_bound_breached=True)
        with self.assertRaises(ValueError):
            self.reserve("two")

    def test_arbitrary_parameters_and_expensive_operations_rejected(self):
        for endpoint, request in (
            ("/agent/runs", {"effort": "high"}),
            ("/search", {**w.BASE, "type": "auto", "numResults": 100}),
            ("/search", {**w.BASE, "type": "auto", "contents": {"summary": True}}),
        ):
            with self.subTest(endpoint=endpoint), self.assertRaises(ValueError):
                w.reserve_cost(endpoint, request)

    def test_credential_redaction_nested_echo_and_encoding(self):
        secret = "fake+key/test"
        value = {
            "x-api-key": secret,
            "items": [secret, "fake%2Bkey%2Ftest"],
            "Authorization": "Bearer abc",
            "mcp-session-id": "xyz",
            "text": "hello user@example.com",
        }
        output = json.dumps(w.sanitize(value, secret))
        for fragment in (secret, "fake%2Bkey%2Ftest", "user@example.com", "xyz", "Bearer abc"):
            self.assertNotIn(fragment, output)

    def test_artifact_boundary_rejects_secret(self):
        with patch.dict(os.environ, {"EXA_API_KEY": "fake-secret"}), self.assertRaises(ValueError):
            w.save(self.root / "artifact.json", {"echo": "fake-secret"})

    def test_page_material_not_persisted(self):
        body = {
            "requestId": "test",
            "costDollars": {"total": 0.007},
            "results": [
                {
                    "url": "https://docs.python.org/page?tracking=x",
                    "title": "UNIQUE TITLE",
                    "text": "UNIQUE PAGE TEXT",
                    "author": "PERSON",
                    "highlights": ["UNIQUE EXCERPT"],
                }
            ],
        }
        out = json.dumps(w.projection(body))
        for value in ("UNIQUE TITLE", "UNIQUE PAGE TEXT", "PERSON", "UNIQUE EXCERPT", "tracking=x"):
            self.assertNotIn(value, out)
        self.assertIn("docs.python.org", out)
        self.assertIn("sha256", out)

    def test_sse_parse(self):
        parsed = w.parse_response(
            {"body": b'event: message\ndata: {"jsonrpc":"2.0","id":2,"result":{"tools":[]}}\n\n'}
        )
        self.assertEqual(parsed["result"], {"tools": []})

    def test_missing_or_invalid_cost_is_ambiguous(self):
        for body in ({}, {"costDollars": {"total": "NaN"}}, {"costDollars": {"total": -1}}):
            self.assertIsNone(w.estimate(body))

    def test_paid_capture_reserves_before_transport_and_skips_replay(self):
        calls = []

        def transport(*args):
            self.assertTrue(self.ledger.path.exists())
            calls.append(args)
            return {
                "body": b'{"requestId":"test","costDollars":{"total":0.004},"results":[]}',
                "headers": {},
                "started_at": "t0",
                "finished_at": "t1",
                "elapsed_ms": 1,
                "http_status": 200,
            }

        with (
            patch.object(w, "ROOT", self.root),
            patch.dict(os.environ, {"EXA_API_KEY": "fake-secret"}),
            contextlib.redirect_stdout(io.StringIO()),
        ):
            for _ in range(2):
                w.capture(
                    "one",
                    "instant",
                    "https://api.exa.ai/search",
                    w.CASES["instant"][1],
                    Decimal("0.014"),
                    self.ledger,
                    authenticated=True,
                    transport=transport,
                )
        self.assertEqual(len(calls), 1)
        manifest = json.loads((self.root / "evidence/one/manifest.json").read_text())
        for name in ("request.json", "response.json"):
            self.assertEqual(
                w.digest((self.root / "evidence/one" / name).read_bytes()), manifest["sha256"][name]
            )

    def test_dry_run_cli_never_networks_or_reads_key(self):
        with (
            patch.object(w, "exchange", side_effect=AssertionError("network")),
            contextlib.redirect_stdout(io.StringIO()) as out,
        ):
            self.assertEqual(w.main(["run", "instant"]), 0)
        self.assertIn('"dispatched": false', out.getvalue())
        self.assertFalse(self.ledger.path.exists())

    def test_transport_timeout_retains_exposure_and_records_evidence(self):
        def transport(*args):
            return {
                "body": b"",
                "headers": {},
                "started_at": "t0",
                "finished_at": "t1",
                "elapsed_ms": 90000,
                "http_status": None,
                "transport_error": "TimeoutError",
            }

        with patch.object(w, "ROOT", self.root), contextlib.redirect_stdout(io.StringIO()):
            w.capture(
                "one",
                "instant",
                "https://api.exa.ai/search",
                w.CASES["instant"][1],
                Decimal("0.014"),
                self.ledger,
                transport=transport,
            )
        manifest = json.loads((self.root / "evidence/one/manifest.json").read_text())
        self.assertEqual(manifest["transport_error"], "TimeoutError")
        self.assertIsNone(manifest["provider_estimated_usd"])
        with self.ledger.locked():
            self.assertEqual(w.Ledger.exposure(self.ledger.events()), Decimal("0.014"))

    def test_missing_key_blocks_before_reservation(self):
        with patch.dict(os.environ, {}, clear=True), self.assertRaises(ValueError):
            w.capture(
                "one",
                "instant",
                "https://api.exa.ai/search",
                {},
                Decimal("0.014"),
                self.ledger,
                authenticated=True,
            )
        self.assertFalse(self.ledger.path.exists())

    def test_cli_disallows_arbitrary_case(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            w.main(["run", "agent-high", "--execute"])

    def test_authenticated_discovery_blocks_before_network(self):
        with (
            patch.object(w, "exchange", side_effect=AssertionError("network")),
            self.assertRaises(ValueError),
        ):
            w.discover(self.ledger, authenticated=True)

    def test_credential_destination_rejected_before_network(self):
        with self.assertRaises(ValueError):
            w.exchange("https://evil.example/", {}, authenticated=True)

    def test_redirects_disabled(self):
        self.assertIsNone(
            w.NoRedirect().redirect_request(None, None, 302, "", {}, "https://evil.example")
        )


if __name__ == "__main__":
    unittest.main()
