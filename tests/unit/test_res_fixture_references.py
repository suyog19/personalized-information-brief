"""Controlled publication identities must not resemble untyped payment data."""

import hashlib

import pytest

from pib.memory.research_privacy import contains_research_secret_or_payment_data
from tests.runtime.res_module_support import PASSAGES, ModuleModel


@pytest.mark.parametrize("case", ["ai", "cricket"])
def test_indexed_fixture_assessments_preserve_typed_digest_boundaries(monkeypatch, case):
    monkeypatch.setenv("PIB_TEST_RES_MODULE_CASE", case)
    monkeypatch.setenv("PIB_TEST_PORTFOLIO_CASE", "sequential-complement")
    model = ModuleModel(None, "supported")
    value = {
        "intent": {"canonical_ref": "intent:" + "a" * 64, "version": 1},
        "run_ref": "res_" + "a" * 32,
        "observations": [
            {
                "excerpt": text,
                "observation_ref": "source:" + hashlib.sha256(text.encode()).hexdigest(),
            }
            for text in PASSAGES[case]
        ],
        "observed_at": "2026-10-21T08:00:00Z",
    }
    # Vary only operation identity, never the authored evidence or expected meaning.
    # A privacy veto caused by generated metadata is still a fixture failure.
    for index in range(1024):
        publication = model.proposal(value, "controlled-reference-check:" + str(index))
        assert not contains_research_secret_or_payment_data(publication)
