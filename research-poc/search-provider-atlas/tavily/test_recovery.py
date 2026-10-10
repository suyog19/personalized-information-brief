"""Synthetic wire checks. No provider execution or real credential access."""

from __future__ import annotations

import json
import ssl
import tempfile
import unittest
from pathlib import Path
from typing import Any
from unittest.mock import patch

from controls import Ledger
from recovery import offline_once, prepare, validate_activation


class WireSafety(unittest.TestCase):
    def test_activation_has_zero_authority(self) -> None:
        validate_activation(Path(__file__).resolve().parent)

    def test_exact_original_rest_payloads(self) -> None:
        root = Path(__file__).resolve().parent
        cases = json.loads((root / "plan.json").read_bytes())["cases"][:15]
        for case in cases:
            wire = prepare(case)
            self.assertEqual(json.loads(wire.body), case["body"])
            self.assertEqual(
                (wire.host, wire.method, wire.path), ("api.tavily.com", "POST", case["path"])
            )
            self.assertNotIn("api_key", json.loads(wire.body))

    def test_single_attempt_all_failure_classes(self) -> None:
        for status in (200, 301, 307, 401, 429, 500, "timeout", "oversize", "malformed"):
            self.check_failure_class(status)

    def check_failure_class(self, status: int | str) -> None:
        with self.subTest(status=status), tempfile.TemporaryDirectory() as temp:
            ledger = Ledger(Path(temp) / "ledger.jsonl", "1", "0")
            case = {
                "id": "wire",
                "interface": "REST",
                "method": "POST",
                "path": "/search",
                "body": {"query": "synthetic", "search_depth": "basic"},
                "reserve_credits": "1",
                "reserve_usd": "0",
            }
            calls: list[object] = []

            class Fake:
                def __init__(self, host: str, **kwargs: Any) -> None:
                    assert ledger.events()[0]["kind"] == "reserve"
                    context = kwargs["context"]
                    assert host == "api.tavily.com" and kwargs["port"] == 443
                    assert context.check_hostname and context.verify_mode == ssl.CERT_REQUIRED
                    assert kwargs["timeout"] == 30

                def request(
                    self, method: str, url: str, body: bytes, headers: dict[str, str]
                ) -> None:
                    calls.append((method, url, json.loads(body)))
                    assert method == "POST" and url == "/search"
                    assert json.loads(body) == case["body"]
                    assert headers["Authorization"].startswith("Bearer atlas-fixture")
                    if status == "timeout":
                        raise TimeoutError()

                def getresponse(self) -> Fake:
                    return self

                @property
                def status(self) -> int:
                    return status if isinstance(status, int) else 200

                def read(self, amount: int) -> bytes:
                    assert amount == 1048577
                    if status == "oversize":
                        return b"x" * amount
                    if status == "malformed":
                        return b"invalid JSON"
                    return b'{"usage":{"credits":1},"results":[]}'

                def close(self) -> None:
                    pass

            with patch("socket.socket", side_effect=AssertionError("network denied")):
                if status == 200:
                    offline_once(case, ledger, Fake)
                else:
                    with self.assertRaises(RuntimeError):
                        offline_once(case, ledger, Fake)
            self.assertEqual(len(calls), 1)
            self.assertEqual(str(ledger.exposure(ledger.events(), "credits")), "1")
            if status != 200:
                self.assertEqual(ledger.events()[-1]["status"], "AMBIGUOUS")

    def test_zero_authority_prevents_factory(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            ledger = Ledger(Path(temp) / "ledger.jsonl")
            case = {
                "id": "wire",
                "interface": "REST",
                "method": "POST",
                "path": "/search",
                "body": {"query": "synthetic"},
                "reserve_credits": "1",
                "reserve_usd": "0",
            }
            with self.assertRaises(ValueError):
                offline_once(case, ledger, lambda *_a, **_kw: self.fail("connection constructed"))


if __name__ == "__main__":
    unittest.main()
