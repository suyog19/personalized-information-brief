"""Deterministic request/evidence/replay safeguards, never semantic evidence."""

from __future__ import annotations

import io
import json
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest.mock import MagicMock, patch

from controls import Ledger, digest, encode
from fixture_host import HISTORICAL, assets
from live_tranche import Dispatcher, frozen_cases, project, run, usage


class LiveTests(unittest.TestCase):
    def test_fixture_and_basket(self) -> None:
        files = assets()
        for name, expected in HISTORICAL.items():
            self.assertEqual(digest(files[name]), expected)
        self.assertNotIn("CNAME", files)
        self.assertFalse(any(b"suyogjoshi.com" in raw for raw in files.values()))
        cases = frozen_cases()
        self.assertEqual(len(cases), 16)
        self.assertEqual(sum(int(c["reserve_credits"]) for c in cases), 60)
        self.assertFalse(any(c["id"] == "browser-code" for c in cases))

    def test_rights_projection_and_cumulative_usage(self) -> None:
        value = {"data": {"web": [{"url": "https://example.com", "markdown": "omit"}]}}
        self.assertEqual(project(value), {"data": {"web": [{"url": "https://example.com"}]}})
        self.assertEqual(usage([{"creditsUsed": 2}, {"creditsUsed": 2}]), 2)
        self.assertIsNone(usage({"success": True}))

    def rejection(self, code: int) -> None:
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            case = next(c for c in frozen_cases() if c["id"] == "scrape-basic")
            ledger = Ledger(base / "ledger.jsonl", "64", "0")
            opener = MagicMock()

            def reject(*args: object, **kwargs: object) -> None:
                self.assertEqual(ledger.events()[-1]["kind"], "request")
                raise urllib.error.HTTPError(
                    "https://api.firecrawl.dev/v2/scrape",
                    code,
                    "failure",
                    {},
                    io.BytesIO(encode({"success": False, "error": "test rejection"})),
                )

            opener.open.side_effect = reject
            with (
                patch("live_tranche.RUN", base),
                patch("urllib.request.build_opener", return_value=opener),
            ):
                result = run(case, ledger, "fc-test-secret")
                self.assertEqual(result["outcome"], "FAILED")
                self.assertEqual(result["http_statuses"], [code])
                self.assertEqual(opener.open.call_count, 1)
                response = json.loads(
                    (base / "evidence/scrape-basic-01/response.json").read_bytes()
                )
                self.assertEqual(response["response"]["error"], "test rejection")
                with self.assertRaises(ValueError):
                    run(case, ledger, "fc-test-secret")
                self.assertEqual(opener.open.call_count, 1)

    def test_http_failure_preserved(self) -> None:
        self.rejection(400)

    def test_http_200_body_failure(self) -> None:
        self.rejection(200)

    def test_request_path_body_and_lifecycle_ceiling(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            case = next(c for c in frozen_cases() if c["id"] == "crawl-complete")
            ledger = Ledger(Path(temp) / "ledger.jsonl", "64", "0")
            dispatch = Dispatcher(ledger, case, "fc-test-secret")
            with self.assertRaises(ValueError):
                dispatch.call("POST", "/interact", {})
            with self.assertRaises(ValueError):
                dispatch.call("POST", "/crawl", {"limit": 999})
            dispatch.job = "owned-job"
            dispatch.reads = 13
            with self.assertRaises(ValueError):
                dispatch.call("GET", "/crawl/owned-job", {})
            dispatch.deletes = 1
            with self.assertRaises(ValueError):
                dispatch.call("DELETE", "/crawl/owned-job", {})


if __name__ == "__main__":
    unittest.main()
