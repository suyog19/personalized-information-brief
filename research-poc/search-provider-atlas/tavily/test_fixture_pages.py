"""Offline isolation, historical-budget and publication gates."""

from __future__ import annotations

import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import fixture_pages as fixture
from recovery import prepare


class FixtureSafety(unittest.TestCase):
    def test_offline_package_and_historical_floor(self) -> None:
        with patch.object(fixture, "public_read", side_effect=AssertionError("network")):
            result = fixture.verify_local()
        self.assertEqual(result["asset_count"], 7)
        self.assertEqual(result["core_reservation"], "18")
        self.assertFalse(result["dispatch"])

    def test_publication_receipt_required_before_network(self) -> None:
        with patch.object(fixture, "public_read", side_effect=AssertionError("network")):
            with self.assertRaises(FileNotFoundError):
                fixture.verify_public()

    def test_origin_substitution_is_rejected(self) -> None:
        for origin in (
            "https://dev.suyogjoshi.com",
            "https://suyogjoshi.com",
            "https://other.pages.dev",
        ):
            with self.subTest(origin=origin), self.assertRaises(ValueError):
                fixture.bind_cases(origin)

    def test_active_content_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            fixture.Links().feed('<script src="/unsafe.js"></script>')

    def test_dispatch_paths_reject_traversal_before_network(self) -> None:
        for path in ("//other", "/../secret", "/atlas/?token=secret", "relative"):
            with self.subTest(path=path), self.assertRaises(ValueError):
                fixture.public_read(path)

    def test_no_search_or_research_replay(self) -> None:
        cases = fixture.bind_cases(fixture.ORIGIN)
        self.assertFalse(any("search" in c["id"] or "research" in c["id"] for c in cases))

    def test_prepared_rest_exact_payloads(self) -> None:
        import json

        for case in fixture.bind_cases(fixture.ORIGIN):
            if case["interface"] == "REST":
                wire = prepare(case)
                self.assertEqual(json.loads(wire.body), case["body"])
                self.assertEqual(wire.host, "api.tavily.com")
                self.assertEqual(wire.path, case["path"])

    def test_extra_worker_and_content_tamper_block_package(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            assets = Path(directory) / "assets"
            shutil.copytree(fixture.ASSETS, assets)
            with patch.object(fixture, "ASSETS", assets):
                (assets / "_worker.js").write_text("forbidden")
                with self.assertRaises(ValueError):
                    fixture.verify_local()
                (assets / "_worker.js").unlink()
                (assets / "atlas/a.html").write_text("changed calibration")
                with self.assertRaises(ValueError):
                    fixture.verify_local()

    def test_archive_reproduces_and_refuses_overwrite(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "fixture.zip"
            result = fixture.package(output)
            self.assertFalse(result["network"])
            with self.assertRaises(FileExistsError):
                fixture.package(output)


if __name__ == "__main__":
    unittest.main()
