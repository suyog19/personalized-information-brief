"""Deterministic safety tests only; never semantic/provider evidence."""

import json
import subprocess
import sys
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

import workbench as w


class Safety(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.ledger = w.Ledger(self.root / "ledger.jsonl")

    def tearDown(self):
        self.temp.cleanup()

    def reserve(self, op="a", amount="0.01"):
        return self.ledger.reserve(op, op, Decimal(amount))

    def test_tranche_ceiling(self):
        self.reserve(amount="0.15")
        with self.assertRaises(ValueError):
            self.reserve("b", "0.001")

    def test_overall_ceiling_independent(self):
        with patch.object(w, "TRANCHE", Decimal("1")):
            self.reserve(amount="0.50")
            with self.assertRaises(ValueError):
                self.reserve("b", "0.001")

    def test_no_release_on_ambiguous_call(self):
        self.reserve()
        self.ledger.record(kind="outcome", operation="a", http_status=None)
        self.assertEqual(self.ledger.exposure(self.ledger.events()), Decimal("0.01"))
        self.assertIsNone(self.reserve())

    def test_stable_id_replay(self):
        self.reserve()
        self.assertIsNone(self.ledger.reserve("a", "different", Decimal("0.01")))

    def test_payload_replay(self):
        self.reserve()
        self.assertIsNone(self.ledger.reserve("different", "a", Decimal("0.01")))

    def test_sealing_blocks_even_free(self):
        self.ledger.record(kind="seal")
        with self.assertRaises(ValueError):
            self.reserve(amount="0")

    def test_invalid_costs(self):
        for v in ["-1", "NaN", "Infinity"]:
            with self.subTest(v=v), self.assertRaises(ValueError):
                self.reserve(amount=v)

    def test_concurrent_process_blocked(self):
        with self.ledger.locked():
            code = (
                "from workbench import Ledger; from pathlib import Path; Ledger(Path("
                + repr(str(self.ledger.path))
                + ')).reserve("b","b","0.01")'
            )
            result = subprocess.run([sys.executable, "-c", code], cwd=w.ROOT, capture_output=True)
            self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.ledger.events(), [])

    def test_tampered_chain(self):
        self.reserve()
        self.ledger.path.write_bytes(self.ledger.path.read_bytes().replace(b"0.01", b"0.02"))
        with self.assertRaises(ValueError):
            self.reserve("b")

    def test_partial_write(self):
        self.reserve()
        with self.ledger.path.open("ab") as f:
            f.write(b"{")
        with self.assertRaises(ValueError):
            self.reserve("b")

    def test_snapshot_restart_and_divergence(self):
        self.reserve()
        snapshot = self.root / "snapshot.jsonl"
        snapshot.write_bytes(self.ledger.path.read_bytes())
        other = w.Ledger(self.root / "other.jsonl", snapshot)
        with other.locked():
            self.assertEqual(other.exposure(other.events()), Decimal("0.01"))
        other.path.write_bytes(b"{}\n")
        with self.assertRaises(ValueError):
            other.reserve("x", "x", "0.01")

    def test_redaction(self):
        secret = "fixture+/secret"
        data = w.sanitize(
            {
                "Authorization": "Bearer " + secret,
                "session_id": "id",
                "msg": "echo " + secret + " " + w.urllib.parse.quote(secret, safe=""),
            },
            secret,
        )
        self.assertNotIn(secret, json.dumps(data))
        self.assertNotIn("id", data["session_id"])

    def test_write_rejects_secret(self):
        with self.assertRaises(ValueError):
            w.save(self.root / "out.json", {"x": "fixture"}, "fixture")
        self.assertFalse((self.root / "out.json").exists())

    def test_no_evidence_overwrite(self):
        p = self.root / "a.json"
        w.save(p, {"x": 1})
        with self.assertRaises(FileExistsError):
            w.save(p, {"x": 2})

    def test_redirect_blocked(self):
        self.assertIsNone(
            w.NoRedirect().redirect_request(None, None, 302, "", {}, "https://elsewhere")
        )

    def test_credential_destination(self):
        with self.assertRaises(ValueError):
            w.exchange("https://example.org", {}, "fixture")

    def test_sse_decode(self):
        self.assertEqual(
            w.parse(b'event: message\ndata: {"result":{"tools":[]}}\n')["result"]["tools"], []
        )

    def test_projection_preserves_usage(self):
        out = w.projection(
            {
                "usage": [{"name": "sku_search", "count": 1}],
                "results": [{"url": "https://example.org", "excerpts": ["source prose"]}],
                "session_id": "s",
            }
        )
        self.assertEqual(out["usage"][0]["count"], 1)
        self.assertNotIn("source prose", json.dumps(out))

    def test_embedded_mcp_usage(self):
        out = w.projection(
            {
                "result": {
                    "content": [
                        {
                            "type": "text",
                            "text": json.dumps({"usage": [{"name": "sku_search", "count": 1}]}),
                        }
                    ]
                }
            }
        )
        self.assertEqual(out["rpc_result"]["embedded_json"][0]["usage"][0]["count"], 1)

    def test_capture_replay_no_dispatch(self):
        calls = []

        def transport(*args):
            calls.append(args)
            return {
                "body": b'{"usage":[]}',
                "http_status": 200,
                "headers": {},
                "duration_ms": 1,
                "started_at": w.now(),
                "finished_at": w.now(),
            }

        with patch.object(w, "ROOT", self.root):
            w.capture(
                "op",
                "https://api.parallel.ai/v1/search",
                {},
                Decimal("0.01"),
                self.ledger,
                transport=transport,
            )
            w.capture(
                "op",
                "https://api.parallel.ai/v1/search",
                {},
                Decimal("0.01"),
                self.ledger,
                transport=transport,
            )
        self.assertEqual(len(calls), 1)

    def test_dispatch_exception_retains_hold(self):
        def fail(*args):
            raise TimeoutError()

        with self.assertRaises(TimeoutError):
            w.capture(
                "op",
                "https://api.parallel.ai/v1/search",
                {},
                Decimal("0.01"),
                self.ledger,
                transport=fail,
            )
        self.assertEqual(self.ledger.exposure(self.ledger.events()), Decimal("0.01"))
        self.assertIsNone(self.ledger.reserve("op", "other", "0.01"))

    def test_authenticated_mcp_execution_refused(self):
        with self.assertRaises(ValueError):
            w.discover("search", True, True)

    def test_reviewed_basket(self):
        self.assertLessEqual(Decimal(w.plan()["basket_reservation_usd"]), w.TRANCHE)
        for _, (path, request, _) in w.CASES.items():
            self.assertTrue(path.startswith("/v1/"))
            if path == "/v1/search":
                self.assertLessEqual(request["advanced_settings"]["max_results"], 3)


class EvidenceIntegrity(unittest.TestCase):
    def test_committed_evidence(self):
        from verify_evidence import verify

        self.assertTrue(verify()["passed"])

    def test_response_tampering_detected(self):
        import shutil

        from verify_evidence import verify

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "bundle"
            shutil.copytree(w.ROOT, root, ignore=shutil.ignore_patterns(".local", "__pycache__"))
            target = root / "evidence/PAR-EXEC-fast/response.json"
            target.write_bytes(target.read_bytes() + b" ")
            with self.assertRaises(AssertionError):
                verify(root)

    def test_schema_tampering_detected(self):
        import shutil

        from verify_evidence import verify

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "bundle"
            shutil.copytree(w.ROOT, root, ignore=shutil.ignore_patterns(".local", "__pycache__"))
            target = root / "schemas/latest-openapi.json"
            target.write_bytes(target.read_bytes() + b" ")
            with self.assertRaises(AssertionError):
                verify(root)


if __name__ == "__main__":
    unittest.main()
