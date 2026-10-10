"""Offline engineering evidence; never a Firecrawl semantic or service evaluation."""

from __future__ import annotations

import hashlib
import hmac
import json
import multiprocessing
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from controls import Ledger, digest, encode, lock, redact, webhook_valid
from evidence import preserve, verify
from multipart import parse_payload
from transport import RestTransport
from workbench import ROOT, run_case


def worker(path, ready, outcome):
    ledger = Ledger(Path(path), "2", "0")
    ready.wait()
    try:
        ledger.reserve("race", digest(b"race"), "2", "0")
        outcome.put("reserved")
    except (ValueError, FileExistsError):
        outcome.put("refused")


class ControlsTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / "ledger.jsonl"
        self.ledger = Ledger(self.path, "4", "0.01")

    def tearDown(self):
        self.temp.cleanup()

    def reserve(self, name="a", credits="2", usd="0"):
        return self.ledger.reserve(name, digest(name.encode()), credits, usd)

    def test_credit_and_cash_ceiling_independent(self):
        for credits, cash in [
            ("5", "0"),
            ("0", "0.02"),
            ("NaN", "0"),
            ("1", "Infinity"),
            ("-1", "0"),
        ]:
            with self.assertRaises(ValueError):
                self.reserve(credits=credits, usd=cash)
        self.assertFalse(self.path.exists())

    def test_owned_multipart_fixture_bound_and_no_arbitrary_upload(self):
        payload, content_type = parse_payload(
            {"fixture_file": "fixtures/one-page.pdf", "parsers": [{"type": "pdf", "maxPages": 1}]}
        )
        self.assertIn(b"%PDF-", payload)
        self.assertIn(b'"maxPages": 1', payload)
        self.assertIn("boundary=atlas-", content_type)
        self.assertLess(len(payload), 10_000)
        for filename in ("../secret.pdf", "C:/private.pdf", "fixtures/page-two.html"):
            with self.assertRaises(ValueError):
                parse_payload({"fixture_file": filename})

    def test_reservation_precedes_transport_crash_and_fences_restart(self):
        case = json.loads((ROOT / "plan.json").read_text())["cases"][0]
        observed = []

        def crash(*args):
            observed.extend(self.ledger.events())
            raise TimeoutError("secret provider error")

        with self.assertRaisesRegex(ValueError, "ambiguous"):
            run_case(case, self.ledger, crash)
        self.assertEqual(observed[0]["kind"], "reserve")
        self.assertEqual(self.ledger.exposure(self.ledger.events(), "credits"), 4)
        with self.assertRaises(ValueError):
            self.reserve("b")

    def test_replay_and_unfinished_outcome(self):
        self.reserve()
        with self.assertRaisesRegex(ValueError, "replay"):
            self.reserve()
        with self.assertRaisesRegex(ValueError, "unfinished"):
            self.reserve("b")
        self.ledger.record(kind="outcome", operation="a", status="SUCCEEDED")
        with self.assertRaisesRegex(ValueError, "duplicate"):
            self.ledger.record(kind="outcome", operation="a", status="SUCCEEDED")

    def test_seal_and_cross_process_lock(self):
        self.ledger.seal()
        with self.assertRaisesRegex(ValueError, "sealed"):
            self.reserve()
        with lock(self.path.with_suffix(".execution.lock")):
            with self.assertRaises(FileExistsError):
                self.ledger.seal()

    def test_process_race_only_one_reservation(self):
        context = multiprocessing.get_context("spawn")
        ready, outcome = context.Event(), context.Queue()
        processes = [
            context.Process(target=worker, args=(str(self.path), ready, outcome)) for _ in range(2)
        ]
        for process in processes:
            process.start()
        ready.set()
        results = [outcome.get(timeout=15) for _ in processes]
        for process in processes:
            process.join(timeout=15)
            self.assertEqual(process.exitcode, 0)
        self.assertCountEqual(results, ["reserved", "refused"])
        self.assertEqual(len(self.ledger.events()), 1)

    def test_torn_and_tampered_ledger(self):
        self.reserve()
        raw = self.path.read_bytes()
        self.path.write_bytes(raw[:-1])
        with self.assertRaises(ValueError):
            self.ledger.events()
        self.path.write_bytes(raw.replace(b'"credits":"2"', b'"credits":"3"'))
        with self.assertRaises(ValueError):
            self.ledger.events()

    def test_floor_divergence(self):
        floor = Path(self.temp.name) / "floor.jsonl"
        self.reserve()
        floor.write_bytes(self.path.read_bytes())
        self.path.unlink()
        ledger = Ledger(self.path, "4", "0", floor)
        with lock(self.path.with_suffix(".lock")):
            self.assertEqual(ledger.events()[0]["operation"], "a")
        self.path.write_bytes(b"\n")
        with self.assertRaises(ValueError):
            ledger.events()

    def test_jobs_fence_seal_and_new_admission(self):
        self.reserve()
        self.ledger.record(kind="job", operation="a", job_id="job-a", family="Crawl")
        self.ledger.record(kind="outcome", operation="a", status="SUCCEEDED")
        with self.assertRaises(ValueError):
            self.reserve("b")
        with self.assertRaises(ValueError):
            self.ledger.seal()
        self.ledger.record(
            kind="cleanup_verified", operation="a", job_id="job-a", status="completed"
        )
        self.ledger.seal()

    def test_crawl_cancel_and_browser_cleanup_injected_transport(self):
        plan = json.loads((ROOT / "plan.json").read_text())
        case = next(c for c in plan["cases"] if c["id"] == "crawl-cancel")
        responses = iter(
            [
                {"id": "job-a"},
                {"success": True},
                {"errors": []},
                {"status": "cancelled", "creditsUsed": 1},
            ]
        )
        run_case(case, self.ledger, lambda *args: next(responses))
        self.assertFalse(self.ledger.open_jobs(self.ledger.events()))

    def test_webhook_authenticity_and_malformed_signature(self):
        raw, secret = b'{"id":"synthetic"}', b"offline-fixture"
        signature = "sha256=" + hmac.new(secret, raw, hashlib.sha256).hexdigest()
        self.assertTrue(webhook_valid(raw, signature, secret))
        self.assertFalse(webhook_valid(raw + b" ", signature, secret))
        self.assertFalse(webhook_valid(raw, "sha256=00", secret))

    def test_browser_delete_does_not_accept_active_session(self):
        case = next(
            c
            for c in json.loads((ROOT / "plan.json").read_text())["cases"]
            if c["id"] == "browser-code"
        )
        responses = iter(
            [{"id": "browser-a"}, {}, {}, {"sessions": [{"id": "browser-a", "status": "active"}]}]
        )
        with self.assertRaises(ValueError):
            run_case(case, self.ledger, lambda *args: next(responses))
        self.assertEqual(self.ledger.open_jobs(self.ledger.events()), {"browser-a"})

    def test_polling_exhaustion_cancels_once_and_preserves_fence(self):
        case = next(
            c
            for c in json.loads((ROOT / "plan.json").read_text())["cases"]
            if c["id"] == "crawl-complete"
        )
        calls = []

        def pending(method, path, body):
            calls.append((method, path))
            return {"id": "job-a"} if method == "POST" else {"status": "scraping"}

        with self.assertRaises(ValueError):
            run_case(case, self.ledger, pending, pause=lambda seconds: None)
        self.assertEqual(calls.count(("GET", "/crawl/job-a")), 12)
        self.assertEqual(calls.count(("DELETE", "/crawl/job-a")), 1)
        self.assertEqual(self.ledger.open_jobs(self.ledger.events()), {"job-a"})

    def test_response_cost_breach_fences_next_operation(self):
        case = json.loads((ROOT / "plan.json").read_text())["cases"][0]
        result = run_case(case, self.ledger, lambda *args: {"creditsUsed": 5})
        self.assertTrue(result["bound_breached"])
        with self.assertRaisesRegex(ValueError, "bound breach"):
            self.reserve("b", "0")

    def test_cleanup_cannot_close_another_operations_job(self):
        self.reserve()
        self.ledger.record(kind="job", operation="a", job_id="job-a", family="Crawl")
        self.ledger.record(kind="outcome", operation="a", status="SUCCEEDED")
        with self.assertRaises(ValueError):
            self.ledger.record(kind="cleanup_verified", operation="b", job_id="job-a")

    def test_redaction_and_evidence_integrity(self):
        value = {
            "authorization": "secret",
            "cdpUrl": "wss://capability",
            "text": "Bearer xyz a@b.com",
            "url": "https://user:pass@example.com/path?token=x#secret",
        }
        safe = redact(value)
        self.assertNotIn("xyz", encode(safe).decode())
        self.assertEqual(safe["url"], "https://example.com/path")
        directory = Path(self.temp.name) / "fixture"
        preserve(
            directory, {"fixture": True}, value, level="OFFLINE_FIXTURE", rights="owned-synthetic"
        )
        verify(directory)
        (directory / "response.json").write_bytes(b"{}")
        with self.assertRaises(ValueError):
            verify(directory)

    def test_no_current_provider_authority_before_socket_or_credential(self):
        with patch("urllib.request.build_opener", side_effect=AssertionError("network")):
            with self.assertRaisesRegex(ValueError, "disabled"):
                RestTransport("fixture", "op", {("POST", "/search")})("POST", "/search", {})
        result = subprocess.run(
            [sys.executable, str(ROOT / "workbench.py"), "run", "search-basic", "--execute"],
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("no Firecrawl execution authorized", result.stdout)


if __name__ == "__main__":
    unittest.main()
