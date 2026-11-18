"""Computed resource hashes are metadata; event content remains protected."""

from functools import cache

import pytest

from pib.bootstrap.research_execution import timeline_data
from pib.core.errors import PortError
from pib.memory.research_privacy import (
    contains_research_secret_or_payment_data as denied,
)
from pib.memory.research_privacy import (
    mask_research_opaque_identities,
)
from pib.memory.technical_privacy import contains_obvious_secret_or_payment_data
from pib.runtime.policy import fingerprint

RESOURCE_DIGESTS = (
    "scope_fingerprint",
    "plan_fingerprint",
    "funding_fingerprint",
    "capacity_policy_ref",
)


@cache
def generated_resource_digest():
    # Search a public synthetic input, rather than pinning a failed run/owner ID
    # or replacing a model result. This is a real SHA256, not payment information.
    return next(
        digest
        for index in range(100000)
        if contains_obvious_secret_or_payment_data(
            digest := fingerprint(["synthetic-resource-integrity", index])
        )
    )


@pytest.fixture(scope="module")
def computed_digest():
    return generated_resource_digest()


@pytest.mark.parametrize("field", RESOURCE_DIGESTS)
def test_complete_computed_digest_survives_full_timeline_guard_unchanged(field, computed_digest):
    data = {"envelope": {field: computed_digest}}
    assert not denied(data)
    assert timeline_data(data) == data
    assert data["envelope"][field] == computed_digest
    assert mask_research_opaque_identities(data) == {"envelope": {field: "opaque-identity"}}


@pytest.mark.parametrize("field", RESOURCE_DIGESTS)
@pytest.mark.parametrize(
    "shape",
    ["card", "numeric-card", "credential", "private-key", "prose", "url", "suffix", "truncated"],
)
def test_resource_field_never_exempts_prohibited_or_malformed_values(field, shape, computed_digest):
    value = {
        "card": "4111 1111 1111 1111",
        "numeric-card": 4111111111111111,
        "credential": "api_key=synthetic-test-only",
        "private-key": "-----BEGIN " + "PRIVATE KEY-----",
        "prose": "The value is " + computed_digest,
        "url": "https://source.example/" + computed_digest,
        "suffix": computed_digest + "g",
        "truncated": "a4111111111111111" + "a" * 14,
    }[shape]
    assert contains_obvious_secret_or_payment_data(str(value))
    with pytest.raises(PortError, match="RESEARCH_EVENT_PRIVACY_DENIED"):
        timeline_data({"envelope": {field: value}})


@pytest.mark.parametrize(
    "field", ["summary", "excerpt", "query", "unknown", "original_expression", "other_fingerprint"]
)
def test_hash_like_narrative_stays_strict_even_alongside_permitted_metadata(field, computed_digest):
    data = {"envelope": {"scope_fingerprint": computed_digest}, field: computed_digest}
    with pytest.raises(PortError, match="RESEARCH_EVENT_PRIVACY_DENIED"):
        timeline_data(data)


def test_nested_secret_cannot_hide_beyond_timeline_projection_boundary(computed_digest):
    data = {
        "envelope": {"scope_fingerprint": computed_digest},
        "details": ["x" * 20000, {"note": "password=synthetic-test-only"}],
    }
    with pytest.raises(PortError, match="RESEARCH_EVENT_PRIVACY_DENIED"):
        timeline_data(data)
