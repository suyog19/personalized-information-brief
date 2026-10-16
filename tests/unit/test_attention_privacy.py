"""Typed opaque identity handling must not exempt narrative or actual secret/card text."""

import pytest

from pib.memory.research_privacy import contains_research_secret_or_payment_data


@pytest.mark.parametrize(
    "field",
    [
        "decision_ref",
        "context_fingerprint",
        "review_fingerprint",
        "operation_refs",
        "checked_refs",
        "edit_token",
        "historical_context_fingerprint",
    ],
)
def test_opaque_hex_is_not_card_but_literal_and_narrative_still_scan(field):
    opaque = "a" * 12 + "4111111111111111" + "b" * 4
    assert not contains_research_secret_or_payment_data({field: opaque})
    assert contains_research_secret_or_payment_data({field: "4111111111111111"})
    assert contains_research_secret_or_payment_data({"rationale": opaque})
    assert contains_research_secret_or_payment_data({field: "password=fixture-secret"})
