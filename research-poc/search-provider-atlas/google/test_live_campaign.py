"""No-network checks for the explicitly authorized campaign adapter."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from live_campaign import CAMPAIGN_DIR, Campaign, check_path, generation, request


class LiveSafetyTests(unittest.TestCase):
    def test_sealed_history_cannot_read_credentials_or_dispatch(self) -> None:
        campaign = object.__new__(Campaign)
        campaign.directory = CAMPAIGN_DIR
        with patch("live_campaign.credential") as key:
            with self.assertRaises(PermissionError):
                request(campaign, "new-call", "GET", "/v1beta/models/gemini-2.5-flash")
            key.assert_not_called()

    def test_new_admission_counts_historical_reservations(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "future-admission.json").write_text('{"historical_reserved_micro_usd":1759900}')
            ledger = Campaign(root)
            with self.assertRaises(ValueError):
                ledger.reserve("new", {}, "contingency", 3_300_000, False)

    def test_aggregate_budget_does_not_reset_for_new_instance(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            ledger = Campaign(root)
            ledger.reserve("one", {}, "generation", 500_000, False)
            ledger.record("one", 200, {})
            ledger = Campaign(root)
            ledger.reserve("two", {}, "generation", 500_000, False)
            ledger.record("two", 200, {})
            with self.assertRaises(ValueError):
                ledger.reserve("three", {}, "generation", 1, False)

    def test_ambiguous_attempt_retains_bound_and_allows_cleanup_only(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            ledger = Campaign(Path(directory))
            ledger.reserve("create", {}, "contingency", 0, False)
            with self.assertRaises(ValueError):
                ledger.reserve("recreate", {}, "contingency", 0, False)
            ledger.record("create", 0, {}, True)
            with self.assertRaises(ValueError):
                ledger.reserve("generate", {}, "generation", 500_000, False)
            ledger.reserve("cleanup", {}, "contingency", 0, True)

    def test_request_id_cannot_be_replayed(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            ledger = Campaign(Path(directory))
            ledger.reserve("one", {}, "generation", 500_000, False)
            ledger.record("one", 400, {})
            with self.assertRaises(ValueError):
                ledger.reserve("one", {}, "generation", 500_000, False)

    def test_hash_head_fences_truncated_ledger(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            ledger = Campaign(root)
            ledger.reserve("one", {}, "generation", 500_000, False)
            with ledger.db() as db:
                db.execute("DELETE FROM events")
            with self.assertRaises(ValueError):
                ledger.reserve("two", {}, "generation", 500_000, False)

    def test_no_foreign_or_key_bearing_transport_paths(self) -> None:
        for path in ["https://other.example/", "/v1beta/files?key=secret", "/v1beta/../admin"]:
            with self.assertRaises(ValueError):
                check_path(path)

    def test_generation_has_no_search_or_background_options(self) -> None:
        body = generation("Owned synthetic input")
        self.assertNotIn("tools", body)
        self.assertEqual(body["generationConfig"]["candidateCount"], 1)
        self.assertEqual(body["generationConfig"]["maxOutputTokens"], 1024)
