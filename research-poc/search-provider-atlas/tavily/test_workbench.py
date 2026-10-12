"""Synthetic safety tests, never provider execution or retrieval quality evidence."""

from __future__ import annotations

import json
import multiprocessing
import tempfile
import unittest
from pathlib import Path
from typing import Any
from unittest.mock import patch

from controls import Ledger, amount, digest, encode, lock, redact
from evidence import verify_bundle, write_bundle
from transport import credential, dispatch
from validate_plan import validate
from workbench import fingerprint, run_synthetic


def reserve_child(path: str) -> None:
    try:
        Ledger(Path(path), "1", "0").reserve("same", "a" * 64, "1", "0")
    except (ValueError, FileExistsError):
        pass


class Safety(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.ledger = Ledger(self.root / "ledger.jsonl", "120", "1")
        self.case: dict[str, Any] = {
            "id": "synthetic",
            "interface": "REST",
            "path": "/search",
            "method": "POST",
            "body": {"query": "synthetic"},
            "reserve_credits": "2",
            "reserve_usd": "0",
        }

    def tearDown(self) -> None:
        self.temp.cleanup()

    def reserve(self) -> None:
        self.ledger.reserve("synthetic", fingerprint(self.case), "2", "0")

    def test_zero_authority(self) -> None:
        with self.assertRaises(ValueError):
            Ledger(self.root / "zero.jsonl").reserve("a", "a" * 64, "1", "0")

    def test_disabled_boundary_no_secret_read_or_socket(self) -> None:
        with (
            patch("os.getenv", side_effect=AssertionError),
            patch("socket.socket", side_effect=AssertionError),
        ):
            for fn in (dispatch, credential):
                with self.assertRaises(PermissionError):
                    fn()
        self.assertFalse(self.ledger.path.exists())

    def test_invalid_amounts(self) -> None:
        for value in ("NaN", "Infinity", "-1"):
            with self.assertRaises(ValueError):
                amount(value)

    def test_independent_usd_ceiling(self) -> None:
        with self.assertRaises(ValueError):
            Ledger(self.root / "cash.jsonl", "120", "0").reserve("a", "a" * 64, "1", ".01")

    def test_permanent_hold_even_zero_usage(self) -> None:
        run_synthetic(self.case, self.ledger, lambda *_: {"usage": {"credits": 0}})
        self.assertEqual(str(self.ledger.exposure(self.ledger.events(), "credits")), "2")

    def test_replay_id_and_hash(self) -> None:
        run_synthetic(self.case, self.ledger, lambda *_: {})
        for op, fp in (("synthetic", "b" * 64), ("other", fingerprint(self.case))):
            with self.assertRaises(ValueError):
                self.ledger.reserve(op, fp, "1", "0")

    def test_crash_fence(self) -> None:
        self.reserve()
        with self.assertRaises(ValueError):
            self.ledger.reserve("other", "b" * 64, "1", "0")

    def test_no_retry_unknown_outcome(self) -> None:
        calls = []

        def fail(*args: object) -> dict[str, Any]:
            calls.append(args)
            raise TimeoutError("possible dispatched call")

        with self.assertRaises(RuntimeError):
            run_synthetic(self.case, self.ledger, fail)
        self.assertEqual(len(calls), 1)
        with self.assertRaises(ValueError):
            self.ledger.reserve("other", "b" * 64, "1", "0")

    def test_integrity_torn_append(self) -> None:
        self.reserve()
        with self.ledger.path.open("ab") as stream:
            stream.write(b"{")
        with self.assertRaises(ValueError):
            self.ledger.events()

    def test_integrity_tamper(self) -> None:
        self.reserve()
        self.ledger.path.write_bytes(self.ledger.path.read_bytes().replace(b'"2"', b'"0"'))
        with self.assertRaises(ValueError):
            self.ledger.events()

    def test_committed_floor_divergence(self) -> None:
        self.reserve()
        floor = self.root / "floor.jsonl"
        floor.write_bytes(self.ledger.path.read_bytes())
        self.ledger.path.write_bytes(b"{}\n")
        with self.assertRaises(ValueError):
            Ledger(self.ledger.path, floor=floor).events()

    def test_cross_process_admission(self) -> None:
        path = str(self.root / "concurrent.jsonl")
        children = [multiprocessing.Process(target=reserve_child, args=(path,)) for _ in range(4)]
        for child in children:
            child.start()
        for child in children:
            child.join(20)
            self.assertEqual(child.exitcode, 0)
        rows = Ledger(Path(path), "1", "0").events()
        self.assertEqual(len(rows), 1)

    def test_stale_lock_fails_closed(self) -> None:
        with lock(self.ledger.path.with_suffix(".lock")):
            with self.assertRaises(FileExistsError):
                self.reserve()

    def research(self) -> dict[str, Any]:
        return {
            **self.case,
            "path": "/research",
            "reserve_credits": "110",
            "body": {"input": "synthetic", "model": "mini", "stream": False},
        }

    def test_research_terminal_not_deletion(self) -> None:
        count = 0

        def fake(*_: object) -> dict[str, Any]:
            nonlocal count
            count += 1
            return (
                {"request_id": "fixture-job"}
                if count == 1
                else {"status": "completed", "usage": {"credits": 5}}
            )

        run_synthetic(self.research(), self.ledger, fake)
        self.assertEqual(count, 2)
        self.assertFalse(self.ledger.open_jobs(self.ledger.events()))
        self.assertIn("NOT deleted", self.ledger.events()[-2]["meaning"])

    def test_research_poll_exhaustion_fences_no_cancel(self) -> None:
        calls: list[str] = []

        def fake(method: str, *_: object) -> dict[str, Any]:
            calls.append(method)
            return {"request_id": "fixture-job", "status": "in_progress"}

        run_synthetic(self.research(), self.ledger, fake, max_polls=2)
        self.assertEqual(calls, ["POST", "GET", "GET"])
        with self.assertRaises(ValueError):
            self.ledger.reserve("other", "b" * 64, "1", "0")
        with self.assertRaises(ValueError):
            self.ledger.seal()

    def test_unknown_job_identity_fences(self) -> None:
        with self.assertRaises(RuntimeError):
            run_synthetic(self.research(), self.ledger, lambda *_: {})
        self.assertEqual(self.ledger.events()[-1]["status"], "AMBIGUOUS")

    def test_stream_is_blocked_before_reservation(self) -> None:
        case = self.research()
        case["body"]["stream"] = True
        with self.assertRaises(ValueError):
            run_synthetic(case, self.ledger, lambda *_: {})
        self.assertFalse(self.ledger.path.exists())

    def test_usage_breach_auto_fences(self) -> None:
        run_synthetic(self.case, self.ledger, lambda *_: {"usage": {"credits": 3}})
        with self.assertRaises(ValueError):
            self.ledger.reserve("other", "b" * 64, "1", "0")

    def test_seal_immutable(self) -> None:
        run_synthetic(self.case, self.ledger, lambda *_: {})
        self.ledger.seal()
        with self.assertRaises(ValueError):
            self.ledger.reserve("other", "b" * 64, "1", "0")
        with self.assertRaises(ValueError):
            self.ledger.record(kind="outcome", operation="synthetic", status="AMBIGUOUS")

    def test_job_ownership(self) -> None:
        self.reserve()
        self.ledger.record(kind="job", operation="synthetic", job_id="fixture-job")
        with self.assertRaises(ValueError):
            self.ledger.record(kind="cleanup_verified", operation="other", job_id="fixture-job")

    def test_redaction(self) -> None:
        secret = "synthetic/a+b"
        value = redact(
            {
                "Authorization": "Bearer synthetic",
                "value": secret,
                "url": "https://user:pass@example.com/a?api_key=synthetic#token",
            },
            secret,
        )
        self.assertNotIn(secret, json.dumps(value))
        self.assertEqual(value["url"], "https://example.com/a")

    def test_evidence_integrity_rights_and_classification(self) -> None:
        response = {
            "results": [
                {
                    "url": "https://example.com",
                    "title": "Synthetic source",
                    "raw_content": "omit article",
                    "content": "omit generated",
                }
            ]
        }
        write_bundle(
            self.root,
            "fixture",
            {},
            response,
            level="SYNTHETIC",
            reservation_hash="a" * 64,
            wire=encode(response),
        )
        verify_bundle(self.root / "fixture")
        machine = (self.root / "fixture/response.json").read_text()
        self.assertNotIn("omit", machine)
        self.assertIn("Synthetic source", machine)
        self.assertFalse(
            json.loads((self.root / "fixture/manifest.json").read_bytes())["provider_execution"]
        )
        with self.assertRaises(FileExistsError):
            write_bundle(
                self.root,
                "fixture",
                {},
                {},
                level="SYNTHETIC",
                reservation_hash="a" * 64,
                wire=b"{}",
            )
        (self.root / "fixture/response.json").write_bytes(b"{}")
        with self.assertRaises(ValueError):
            verify_bundle(self.root / "fixture")

    def test_case_hash_changes_with_body_or_cost(self) -> None:
        self.assertNotEqual(
            fingerprint(self.case), fingerprint({**self.case, "reserve_credits": "3"})
        )
        self.assertEqual(len(digest(encode(self.case))), 64)

    def test_all_planned_schemas_and_arithmetic(self) -> None:
        self.assertEqual(validate()["credits"], "249")


if __name__ == "__main__":
    unittest.main()
