"""Generated identities are not card prose; content/credential checks stay strict."""

import pytest

from pib.memory.research_privacy import (
    contains_research_secret_or_payment_data,
    mask_research_opaque_identities,
)
from pib.memory.technical_privacy import contains_obvious_secret_or_payment_data

HASH = "b5f724f5c57ffa78045587476567e775d0c1c8855ce7f454eb051102a1e30a56"


@pytest.mark.parametrize("baseline", ["", ":gap-baseline"])
def test_original_review_event_masks_only_complete_application_issued_reference(baseline):
    identity = "res_abcdef4111111111111111abcdefabcd:research-action:3" + baseline + ":review"
    assert contains_obvious_secret_or_payment_data(identity)
    body = {"original_review_ref": identity}
    assert not contains_research_secret_or_payment_data(body)
    assert mask_research_opaque_identities(body) == {"original_review_ref": "opaque-identity"}
    for malformed in (
        "4111111111111111",
        "api_key=secret",
        "password=secret",
        "Card " + identity,
        identity + " extra prose",
        identity[:-1],
        "https://example.test/" + identity,
        identity.replace(":3", ":4111111111111111"),
    ):
        assert contains_research_secret_or_payment_data({"original_review_ref": malformed})
    for field in ("summary", "query", "excerpt", "unknown"):
        assert contains_research_secret_or_payment_data({field: identity})


def test_meaning_digest_field_alone_never_grants_privacy_exemption():
    from pib.core.communication_meaning import CommunicationMeaning
    from pib.core.final_brief import fingerprint
    from tests.meaning_digest_support import cardlike_meaning_digest

    meaning = cardlike_meaning_digest(
        CommunicationMeaning(
            need_ref="synthetic-need",
            status="READY",
            statements=(
                {
                    "finding_ref": "finding:1",
                    "meaning": "Synthetic result.",
                    "essential_qualifications": (),
                    "assessment_refs": ("assessment:1",),
                },
            ),
            essential_qualifications=(),
            unresolved_requirements=(),
            basis_refs=("outcome:1",),
        )
    )
    digest = fingerprint(meaning.model_dump(mode="json"))
    assert not contains_research_secret_or_payment_data(meaning.model_dump(mode="json"))
    for field in ("meaning_fingerprint", "summary", "unknown"):
        for value in (
            digest,
            digest + "x",
            "Digest " + digest,
            "4111 1111 1111 1111",
            "api_key=secret",
        ):
            assert contains_research_secret_or_payment_data({field: value})


@pytest.mark.parametrize("identity", ["obs_" + HASH[:32], "source:" + HASH])
def test_competing_observations_accept_only_whole_generated_references(identity):
    assert contains_obvious_secret_or_payment_data(identity)
    body = {"proposal": {"assessments": [{"competing_observation_refs": [identity]}]}}
    assert not contains_research_secret_or_payment_data(body)
    assert body["proposal"]["assessments"][0]["competing_observation_refs"] == [identity]
    for value in (
        "4111 1111 1111 1111",
        "password=secret",
        "api_key=" + identity,
        "Card " + identity,
        identity + " extra prose",
        identity[:-1],
        "https://example.test/" + identity,
    ):
        assert contains_research_secret_or_payment_data({"competing_observation_refs": [value]})
    for field in ("claim", "summary", "excerpt", "unknown"):
        assert contains_research_secret_or_payment_data({field: identity})


def test_historical_brief_list_accepts_only_complete_generated_identity_as_opaque():
    identity = "brf_" + "abcdef" + "4111111111111111" + "abcdefabcd"
    assert contains_obvious_secret_or_payment_data(identity)
    assert not contains_research_secret_or_payment_data({"brief_refs": [identity]})
    for value in (
        "4111111111111111",
        "api_key=" + identity,
        "password=secret",
        "-----BEGIN " + "PRIVATE KEY-----",
        "Card " + identity,
        identity + " extra prose",
        "https://example.test/" + identity,
        identity[:-1],
        identity + "z",
    ):
        assert contains_research_secret_or_payment_data({"brief_refs": [value]})
    for field in ("summary", "excerpt", "original_expression", "unknown"):
        assert contains_research_secret_or_payment_data({field: identity})
    assert contains_research_secret_or_payment_data(
        {"brief_refs": [identity, {"summary": identity}]}
    )


@pytest.mark.parametrize(
    "field,prefix",
    [
        ("operation_ref", "tool:"),
        ("action_ref", "research-action:"),
        ("event_ref", "tool:"),
        ("input_fingerprint", ""),
        ("content_sha256", ""),
        ("assessment_ref", "research:"),
        ("research_review_fingerprint", ""),
        ("research_review_ref", "review:"),
        ("brief_ref", "brf_"),
        ("review_ref", "fidelity:"),
    ],
)
def test_typed_generated_hash_has_no_payment_false_positive(field, prefix):
    assert contains_obvious_secret_or_payment_data(HASH)
    assert not contains_research_secret_or_payment_data({field: prefix + HASH})


@pytest.mark.parametrize("field", ["query", "excerpt", "summary", "claim", "source_url", "unknown"])
def test_content_fields_preserve_conservative_scan(field):
    assert contains_research_secret_or_payment_data({field: "Card 4111 1111 1111 1111"})
    assert contains_research_secret_or_payment_data({field: HASH})


def test_identity_fields_never_exempt_actual_card_or_credential_assignment():
    for value in ("4111 1111 1111 1111", "api_key=" + HASH, "password=foo"):
        assert contains_research_secret_or_payment_data({"operation_ref": value})
    assert contains_research_secret_or_payment_data({"data": {"query": "api_key=secret"}})
    assert contains_research_secret_or_payment_data({"password=secret": "innocuous"})


@pytest.mark.parametrize(
    "field", ["action_ref", "investigation_fingerprint", "personalization_context_fingerprint"]
)
def test_review_technical_fields_never_exempt_card_credential_or_narrative_material(field):
    assert not contains_research_secret_or_payment_data({field: HASH})
    assert mask_research_opaque_identities({field: HASH}) == {field: "opaque-identity"}
    for value in ("4111 1111 1111 1111", "api_key=" + HASH, "password=secret"):
        assert contains_research_secret_or_payment_data({field: value})
    assert contains_research_secret_or_payment_data({"summary": HASH})
    assert contains_research_secret_or_payment_data({"checkpoints": [{"summary": HASH}]})


@pytest.mark.parametrize(
    "field", ["investigation_fingerprint", "personalization_context_fingerprint"]
)
def test_review_digest_projection_requires_complete_sha256_value(field):
    assert contains_obvious_secret_or_payment_data(HASH)
    for malformed in ("Digest " + HASH, HASH + "g", "https://example.test/" + HASH):
        assert contains_research_secret_or_payment_data({field: malformed})
        assert mask_research_opaque_identities({field: malformed}) == {field: malformed}


def test_nested_checkpoint_masks_only_typed_action_identity_without_changing_source():
    action = "research:" + HASH[:32] + ":research-action:0"
    original = {"checkpoints": [{"action_ref": action, "summary": "Inspected source."}]}
    assert contains_obvious_secret_or_payment_data(HASH[:32])
    assert not contains_research_secret_or_payment_data(original)
    assert original["checkpoints"][0]["action_ref"] == action
    assert mask_research_opaque_identities(original)["checkpoints"][0]["action_ref"] == (
        "research:opaque-identity:research-action:0"
    )


@pytest.mark.parametrize(
    "field",
    [
        "identity_ref",
        "identity_refs",
        "candidate_ref",
        "proposed_signal_refs",
        "target_ref",
        "source_run_refs",
        "new_world_identity_refs",
        "origin_ref",
    ],
)
def test_world_reference_fields_preserve_opaque_metadata_but_still_scan_secrets(field):
    value = "wld_" + HASH[:32]
    assert not contains_research_secret_or_payment_data({field: [value]})
    for secret in ("Card 4111 1111 1111 1111", "api_key=" + HASH):
        assert contains_research_secret_or_payment_data({field: [secret]})
    assert contains_research_secret_or_payment_data({"understanding": HASH})
    assert contains_research_secret_or_payment_data({"previous_understanding": HASH})
    assert contains_research_secret_or_payment_data({"rationale": HASH})


def test_typed_reference_lists_keep_context_but_unknown_lists_do_not():
    assert not contains_research_secret_or_payment_data({"observation_refs": ["obs:" + HASH]})
    assert not contains_research_secret_or_payment_data({"evidence_refs": ["evidence:" + HASH]})
    assert not contains_research_secret_or_payment_data({"basis_refs": ["evidence:" + HASH]})
    assert not contains_research_secret_or_payment_data({"review_refs": ["fidelity:" + HASH]})
    for value in ("4111 1111 1111 1111", "api_key=" + HASH, "password=foo"):
        assert contains_research_secret_or_payment_data({"evidence_refs": [value]})
        assert contains_research_secret_or_payment_data({"basis_refs": [value]})
        assert contains_research_secret_or_payment_data({"review_refs": [value]})
    assert contains_research_secret_or_payment_data({"caveats": ["obs:" + HASH]})


def test_untyped_event_numbers_cannot_bypass_literal_payment_guard():
    assert contains_research_secret_or_payment_data({"data": {"card_number": 4111111111111111}})
    assert contains_research_secret_or_payment_data({"data": {"card_number": 4111111111111111.0}})
    assert not contains_research_secret_or_payment_data({"usage": {"input_tokens": 12000}})


@pytest.mark.parametrize("field", ["cost_usd", "cost_reservation_usd", "latency_ms"])
def test_calculated_metric_fraction_is_not_card_prose(field):
    # Exact value recovered from the failed real PostgreSQL/Dapr veto journey.
    value = 0.09789800000000001
    assert contains_obvious_secret_or_payment_data(str(value))
    assert not contains_research_secret_or_payment_data({field: value})
    assert contains_research_secret_or_payment_data({field: str(value)})
    assert contains_research_secret_or_payment_data({field: 4111111111111111.0})
    assert contains_research_secret_or_payment_data({field: "api_key=secret"})
    assert contains_research_secret_or_payment_data({"unknown": value})


@pytest.mark.parametrize("field", ["duplicate_ref", "original_ref"])
def test_historical_duplicate_typed_ids_do_not_become_payment_data(field):
    from pib.memory.research_privacy import contains_research_secret_or_payment_data as denied

    # Valid card digits inside an opaque 32-character identity must not be read as
    # narrative payment data. Literal cards and credentials remain rejected.
    opaque = "wld_" + "abcdef" + "4111111111111111" + "abcdefabcd"
    assert not denied({field: opaque})
    assert denied({field: "4111111111111111"})
    assert denied({field: "api_key=sk-abcdefghijklmnopqrstuvwxyz"})
    assert denied({"summary": opaque})


def test_selection_receipt_accepts_only_complete_runtime_generated_operation_reference():
    identity = "specialization:" + HASH
    assert contains_obvious_secret_or_payment_data(identity)
    body = {"review_context": {"selection_operation_ref": identity}}
    assert not contains_research_secret_or_payment_data(body)
    assert mask_research_opaque_identities(body) == {
        "review_context": {"selection_operation_ref": "opaque-identity"}
    }
    for value in (
        "4111 1111 1111 1111",
        "api_key=" + identity,
        "password=secret",
        "Card " + identity,
        identity + " extra prose",
        identity[:-1],
        "https://example.test/" + identity,
    ):
        assert contains_research_secret_or_payment_data({"selection_operation_ref": value})
    for field in ("summary", "query", "claim", "unknown"):
        assert contains_research_secret_or_payment_data({field: identity})
