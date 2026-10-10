"""Deterministic campaign admission, transport and immutable-history tests."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from typing import Any

from campaign import CAP, CampaignLedger, once
from controls import digest, encode, lock


class Connection:
    calls = 0
    status = 200
    payload = b'{"usage":{"credits":1}}'
    error = False
    context: Any = None

    def __init__(self, host: str, **kwargs: Any) -> None:
        assert host == "api.tavily.com" and kwargs["port"] == 443
        type(self).context = kwargs["context"]

    def request(self, *args: Any) -> None:
        type(self).calls += 1
        if self.error:
            raise TimeoutError()

    def getresponse(self) -> Connection:
        return self

    def read(self, cap: int) -> bytes:
        return self.payload[:cap]

    def getheaders(self) -> list[tuple[str, str]]:
        return [("Content-Type", "application/json"), ("Authorization", "never retained")]

    def close(self) -> None:
        pass


class CampaignTests(unittest.TestCase):
    def setUp(self) -> None:
        Connection.calls = 0
        Connection.error = False
        Connection.payload = b'{"usage":{"credits":1}}'

    def test_single_attempt_including_error_and_redirect(self) -> None:
        for status in (200, 301, 401, 429, 500):
            Connection.status = status
            Connection.calls = 0
            observed, _, headers = once(
                "POST", "/search", {"query": "synthetic"}, "fixture", Connection
            )
            self.assertEqual((observed, Connection.calls), (status, 1))
            self.assertNotIn("authorization", headers)
            self.assertTrue(Connection.context.check_hostname)
        Connection.error = True
        Connection.calls = 0
        with self.assertRaises(TimeoutError):
            once("POST", "/search", {}, "fixture", Connection)
        self.assertEqual(Connection.calls, 1)

    def test_allowlist_and_stream_refusal(self) -> None:
        for method, path, body in [
            ("POST", "/feedback", {}),
            ("POST", "/research", {"model": "mini", "stream": True}),
            ("GET", "/research/../usage?include_usage=true", None),
            ("POST", "/search", {"api_key": "fixture"}),
        ]:
            with self.assertRaises(ValueError):
                once(method, path, body, "fixture", Connection)
        self.assertEqual(Connection.calls, 0)

    def test_receive_cap_no_retry(self) -> None:
        Connection.payload = b"x" * (CAP + 1)
        with self.assertRaises(ValueError):
            once("POST", "/search", {}, "fixture", Connection)
        self.assertEqual(Connection.calls, 1)

    def test_exposure_replay_concurrency_and_fenced_seal(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            ledger = CampaignLedger(Path(temp) / "ledger.jsonl", "249", "0")
            ledger.reserve("a", digest(encode("a")), "110", "0")
            ledger.observed("a", None, ambiguous=True)
            with self.assertRaises(ValueError):
                ledger.reserve("b", digest(encode("b")), "110", "0")
            sealed = ledger.close_campaign()
            self.assertTrue(sealed["fenced"])
            self.assertEqual(str(ledger.exposure(ledger.events(), "credits")), "110")
            with self.assertRaises(ValueError):
                ledger.reserve("a", digest(encode("a")), "1", "0")
            with lock(ledger.path.with_suffix(".lock")):
                with self.assertRaises(FileExistsError):
                    ledger.reserve("c", digest(encode("c")), "1", "0")
            self.assertTrue(json.loads(ledger.path.read_text().splitlines()[-1])["fenced"])

    def test_aggregate_and_cash_zero(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            ledger = CampaignLedger(Path(temp) / "ledger.jsonl", "249", "0")
            for identity, hold in (("core", "29"), ("a", "110"), ("b", "110")):
                ledger.reserve(identity, digest(encode(identity)), hold, "0")
                ledger.observed(identity, "0", ambiguous=False)
            for credits, cash in (("1", "0"), ("0", "0.001")):
                with self.assertRaises(ValueError):
                    ledger.reserve("excess", digest(encode("excess")), credits, cash)
            self.assertEqual(str(ledger.exposure(ledger.events(), "credits")), "249")


if __name__ == "__main__":
    unittest.main()
