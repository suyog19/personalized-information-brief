"""Network-denied trial budget/lease and separation from immutable Free proposal."""

from __future__ import annotations

import copy
import tempfile
import unittest
from pathlib import Path

from controls import digest, encode
from free_readiness import validate_binding
from test_offline import denied_network
from trial_readiness import bind_trial, load_trial, rehearse_funded_lease, validate_trial


class TrialReadinessTests(unittest.TestCase):
    def setUp(self) -> None:
        self.guard = denied_network()
        self.guard.__enter__()
        self.addCleanup(self.guard.__exit__, None, None, None)

    def test_paid_binding_cannot_pass_free_admission(self) -> None:
        binding = bind_trial(
            "11111111-1111-1111-1111-111111111111", "22222222-2222-2222-2222-222222222222"
        )
        with self.assertRaises(ValueError):
            validate_binding(binding)

    def test_target_upgrade_and_extra_capacity_changes_are_rejected(self) -> None:
        for field, value in (
            ("operationalTargetMicroUsd", 5_000_001),
            ("subscriptionUpgradeAllowed", True),
            ("hardProviderCapMicroUsd", 5_000_000),
            ("maxSearchUnits", 2),
        ):
            plan = copy.deepcopy(load_trial())
            plan[field] = value
            with self.assertRaises(ValueError):
                validate_trial(plan)

    def test_paid_premium_settings_fail_even_with_changed_body_hash(self) -> None:
        plan = copy.deepcopy(load_trial())
        service = next(o for o in plan["operations"] if o["id"] == "create-service")
        service["body"]["properties"]["semanticSearch"] = "standard"
        service["bodySha256"] = digest(encode(service["body"]))
        with self.assertRaises(ValueError):
            validate_trial(plan)

    def test_positive_funded_lease_reserves_target_and_preserves_cleanup(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ledger = rehearse_funded_lease(Path(tmp) / "trial.jsonl")
            self.assertEqual(ledger.exposure(ledger.events()), 5_000_000)
            ledger.resource_state("offline:basic-service", "offline:cleanup", "creation_pending")
            ledger.resource_state("offline:basic-service", "offline:cleanup", "ambiguous")
            with self.assertRaises(ValueError):
                ledger.reserve("offline:extra", digest(b"extra"), 1, 1801)
            ledger.resource_state("offline:basic-service", "offline:cleanup", "deletion_pending")
            ledger.resource_state("offline:basic-service", "offline:cleanup", "deleted")
            self.assertEqual(ledger.exposure(ledger.events()), 5_000_000)
