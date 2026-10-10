"""Deterministic engineering controls only. No provider or quality claims."""

import json
import subprocess
import sys
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

import controls as c
import workbench as w


class Safety(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.ledger = c.Ledger(self.root / "ledger.jsonl")

    def tearDown(self):
        self.temp.cleanup()

    def reserve(self, op="a", amount="0.01"):
        return self.ledger.reserve(op, op, amount)

    def test_tranche(self):
        self.reserve(amount="0.15")
        with self.assertRaises(ValueError):
            self.reserve("b")

    def test_overall_independent(self):
        with patch.object(c, "TRANCHE", Decimal("1")):
            self.reserve(amount="0.30")
            with self.assertRaises(ValueError):
                self.reserve("b")

    def test_invalid_amount(self):
        for amount in ("NaN", "Infinity", "-1"):
            with self.subTest(amount=amount), self.assertRaises(ValueError):
                self.reserve(amount=amount)

    def test_ambiguous_exposure_retained(self):
        self.reserve()
        self.ledger.record(kind="outcome", operation="a", status="AMBIGUOUS")
        self.assertEqual(self.ledger.exposure(self.ledger.events()), Decimal(".01"))
        self.assertIsNone(self.reserve())

    def test_id_replay(self):
        self.reserve()
        self.assertIsNone(self.ledger.reserve("a", "changed", ".01"))

    def test_payload_replay(self):
        self.reserve()
        self.assertIsNone(self.ledger.reserve("changed", "a", ".01"))

    def test_seal_blocks_free_and_paid(self):
        self.ledger.record(kind="seal")
        for amount in ("0", ".01"):
            with self.subTest(amount=amount), self.assertRaises(ValueError):
                self.reserve(amount=amount)

    def test_lock_other_process(self):
        with self.ledger.locked():
            code = (
                f"from controls import Ledger; Ledger({str(self.ledger.path)!r})"
                ".reserve('b','b','.01')"
            )
            result = subprocess.run([sys.executable, "-c", code], cwd=w.ROOT, capture_output=True)
            self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.ledger.events(), [])

    def test_dispatch_and_seal_lock(self):
        with (
            w.execution_lock(self.ledger),
            self.assertRaises(FileExistsError),
            w.execution_lock(self.ledger),
        ):
            pass

    def test_tamper(self):
        self.reserve()
        self.ledger.path.write_bytes(self.ledger.path.read_bytes().replace(b"0.01", b"0.02"))
        with self.assertRaises(ValueError):
            self.reserve("b")

    def test_partial_tail(self):
        self.reserve()
        with self.ledger.path.open("ab") as f:
            f.write(b"{")
        with self.assertRaises(ValueError):
            self.reserve("b")

    def test_floor_restore_and_divergence(self):
        self.reserve()
        floor = self.root / "floor.jsonl"
        floor.write_bytes(self.ledger.path.read_bytes())
        other = c.Ledger(self.root / "other.jsonl", floor)
        with other.locked():
            self.assertEqual(other.exposure(other.events()), Decimal(".01"))
        other.path.write_bytes(b"{}\n")
        with self.assertRaises(ValueError):
            other.reserve("b", "b", ".01")

    def test_secret_scrub(self):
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
        self.assertNotIn("id", out["session"])

    def test_non_windows_credential_access_blocked(self):
        with patch.object(c.sys, "platform", "linux"), self.assertRaises(ValueError):
            c.credential()

    def test_save_secret_guard(self):
        with self.assertRaises(ValueError):
            c.save(self.root / "x.json", {"a": "fixture"}, "fixture")
        self.assertFalse((self.root / "x.json").exists())

    def test_immutable_artifacts(self):
        c.save(self.root / "x.json", {})
        with self.assertRaises(FileExistsError):
            c.save(self.root / "x.json", {})

    def test_redirect(self):
        self.assertIsNone(w.NoRedirect().redirect_request(None, None, 302, "", {}, "https://x"))

    def test_credential_host(self):
        with self.assertRaises(ValueError):
            w.exchange({"url": "https://example.org"}, "fixture")

    def test_projection_no_content_or_url_keys(self):
        out = w.projection(
            {
                "sources": {"https://example.org/page": {"title": "fixture prose"}},
                "results": [{"title": "fixture prose", "url": "https://example.org"}],
                "usage": {"requests": 1},
            }
        )
        self.assertNotIn("fixture prose", json.dumps(out))
        self.assertNotIn("https://", json.dumps(out))
        self.assertEqual(out["source_count"], 1)
        self.assertEqual(out["provider_usage"]["requests"], 1)

    def fixture(self, request, key):
        return {
            "body": b'{"results":[]}',
            "http_status": 200,
            "headers": {},
            "duration_ms": 1,
            "started_at": w.now(),
            "finished_at": w.now(),
        }

    def test_capture_replay_no_dispatch(self):
        calls = []

        def transport(*args):
            calls.append(args)
            return self.fixture(*args)

        with patch.object(w, "ROOT", self.root):
            w.capture(
                "op", {"transport": "fixture"}, ".01", ".005", self.ledger, "fixture", transport
            )
            with self.assertRaises(ValueError):
                w.capture(
                    "op", {"transport": "fixture"}, ".01", ".005", self.ledger, "fixture", transport
                )
        self.assertEqual(len(calls), 1)

    def test_crash_after_reserve(self):
        def fail(*args):
            raise TimeoutError()

        with patch.object(w, "ROOT", self.root), self.assertRaises(TimeoutError):
            w.capture("op", {"transport": "fixture"}, ".01", ".005", self.ledger, "fixture", fail)
        self.assertEqual(self.ledger.exposure(self.ledger.events()), Decimal(".01"))
        self.assertIsNone(self.ledger.reserve("op", "other", ".01"))

    def test_dry_run_no_credential(self):
        for command in (["run", "web"], ["mcp", "web"], ["plan"]):
            result = subprocess.run(
                [sys.executable, "workbench.py", *command], cwd=w.ROOT, capture_output=True
            )
            self.assertEqual(result.returncode, 0)

    def test_reviewed_basket(self):
        total = sum((Decimal(v[4]) for v in w.CASES.values()), Decimal(".01"))
        self.assertEqual(total, Decimal(w.plan()["total_reserved_usd"]))
        self.assertLessEqual(total, c.TRANCHE)
        self.assertFalse(any("chat" in v[1] or "summarizer" in v[1] for v in w.CASES.values()))


if __name__ == "__main__":
    unittest.main()
