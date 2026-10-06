"""Consumer contract evidence; no text interpretation or model-quality claims."""

import pytest

from pib.agents.intent_formation import models
from pib.core.intent_semantics import (
    INTENT_SEMANTICS_VERSION,
    Authority,
    Lifecycle,
    Polarity,
    SemanticContractViolation,
    Strength,
    UncertaintyKind,
    require_no_weaker_authority_override,
    require_preserved_primitives,
    require_preserved_uncertainty,
    require_supported_semantics_version,
    requirement_effect,
)


def test_preferred_banking_keeps_other_industries_eligible():
    banking = requirement_effect(Strength.PREFERRED, Polarity.INCLUDE, matches=True)
    other = requirement_effect(Strength.PREFERRED, Polarity.INCLUDE, matches=False)
    assert banking.eligible and banking.may_rank_higher
    assert other.eligible and not other.may_rank_higher


@pytest.mark.parametrize("matches", [True, False])
def test_allowed_negative_results_neither_gate_nor_receive_ranking_bonus(matches):
    effect = requirement_effect(Strength.ALLOWED, Polarity.INCLUDE, matches=matches)
    assert effect.eligible
    assert not effect.may_rank_higher


def test_required_salary_threshold_disqualifies_nonmatch():
    assert requirement_effect(Strength.REQUIRED, Polarity.INCLUDE, matches=True).eligible
    assert not requirement_effect(Strength.REQUIRED, Polarity.INCLUDE, matches=False).eligible


def test_required_source_check_is_not_source_exclusivity():
    # The unit is a completed acquisition plan, not the origin of every result.
    assert requirement_effect(Strength.REQUIRED, Polarity.INCLUDE, matches=True).eligible
    # For exclusive source scope the unit is a source: an unofficial one fails.
    assert not requirement_effect(Strength.EXCLUSIVE, Polarity.INCLUDE, matches=False).eligible
    assert requirement_effect(Strength.EXCLUSIVE, Polarity.INCLUDE, matches=True).eligible


def test_sponsored_event_exclusion_disqualifies_only_when_applicable():
    assert not requirement_effect(Strength.REQUIRED, Polarity.EXCLUDE, matches=True).eligible
    assert requirement_effect(Strength.REQUIRED, Polarity.EXCLUDE, matches=False).eligible
    readable_exception = requirement_effect(
        Strength.REQUIRED, Polarity.EXCLUDE, matches=True, applies=False
    )
    assert readable_exception.eligible and not readable_exception.may_rank_higher


def test_preference_to_avoid_overnight_flights_is_not_a_hard_exclusion():
    overnight = requirement_effect(Strength.PREFERRED, Polarity.EXCLUDE, matches=True)
    daytime = requirement_effect(Strength.PREFERRED, Polarity.EXCLUDE, matches=False)
    assert overnight.eligible and not overnight.may_rank_higher
    assert daytime.eligible and daytime.may_rank_higher


@pytest.mark.parametrize("strength", list(Strength))
def test_unknown_condition_cannot_bypass_requirement(strength):
    with pytest.raises(SemanticContractViolation, match="applicability"):
        requirement_effect(strength, Polarity.INCLUDE, matches=True, applies=None)


@pytest.mark.parametrize("strength", [Strength.ALLOWED, Strength.EXCLUSIVE])
@pytest.mark.parametrize("applies", [True, False, None])
def test_schema_permitted_undefined_pairs_do_not_acquire_invented_meaning(strength, applies):
    with pytest.raises(SemanticContractViolation, match="undefined"):
        requirement_effect(strength, Polarity.EXCLUDE, matches=True, applies=applies)


@pytest.mark.parametrize("original", list(Strength))
@pytest.mark.parametrize("consumed", list(Strength))
def test_consumption_cannot_change_strength(original, consumed):
    arguments = dict(
        original_strength=original,
        consumed_strength=consumed,
        original_polarity=Polarity.INCLUDE,
        consumed_polarity=Polarity.INCLUDE,
        original_lifecycle=Lifecycle.ONE_SHOT,
        consumed_lifecycle=Lifecycle.ONE_SHOT,
    )
    if original == consumed:
        require_preserved_primitives(**arguments)
    else:
        with pytest.raises(SemanticContractViolation):
            require_preserved_primitives(**arguments)


@pytest.mark.parametrize("original", list(Lifecycle))
@pytest.mark.parametrize("consumed", list(Lifecycle))
def test_lifecycle_cannot_change_or_materialize_a_guess(original, consumed):
    arguments = dict(
        original_strength=Strength.ALLOWED,
        consumed_strength=Strength.ALLOWED,
        original_polarity=Polarity.INCLUDE,
        consumed_polarity=Polarity.INCLUDE,
        original_lifecycle=original,
        consumed_lifecycle=consumed,
    )
    if original == consumed:
        require_preserved_primitives(**arguments)
    else:
        with pytest.raises(SemanticContractViolation):
            require_preserved_primitives(**arguments)


@pytest.mark.parametrize(
    "original,consumed",
    [(Polarity.INCLUDE, Polarity.EXCLUDE), (Polarity.EXCLUDE, Polarity.INCLUDE)],
)
def test_consumer_cannot_reverse_polarity(original, consumed):
    with pytest.raises(SemanticContractViolation):
        require_preserved_primitives(
            original_strength=Strength.REQUIRED,
            consumed_strength=Strength.REQUIRED,
            original_polarity=original,
            consumed_polarity=consumed,
            original_lifecycle=Lifecycle.BOUNDED,
            consumed_lifecycle=Lifecycle.BOUNDED,
        )


@pytest.mark.parametrize("current", [Authority.CURRENT_USER, Authority.CURRENT_STRUCTURED_RESPONSE])
@pytest.mark.parametrize(
    "weaker",
    [Authority.EARLIER_USER, Authority.EXPLICIT_CONTEXT, Authority.INFERRED, Authority.UNRESOLVED],
)
def test_current_explicit_user_cannot_be_replaced_by_conflicting_context(current, weaker):
    with pytest.raises(SemanticContractViolation):
        require_no_weaker_authority_override(current, weaker, conflicts=True)
    require_no_weaker_authority_override(current, weaker, conflicts=False)


def test_structured_response_outranks_earlier_candidate_context():
    with pytest.raises(SemanticContractViolation):
        require_no_weaker_authority_override(
            Authority.CURRENT_STRUCTURED_RESPONSE, Authority.EXPLICIT_CONTEXT, conflicts=True
        )


@pytest.mark.parametrize("kind", list(UncertaintyKind))
@pytest.mark.parametrize("retained,guessed", [(False, False), (True, True), (False, True)])
def test_unresolved_meaning_cannot_be_erased_or_guessed(kind, retained, guessed):
    with pytest.raises(SemanticContractViolation):
        require_preserved_uncertainty(kind, retained=retained, guessed=guessed)


def test_blocking_uncertainty_stops_even_if_retained():
    with pytest.raises(SemanticContractViolation, match="reassessment"):
        require_preserved_uncertainty(UncertaintyKind.BLOCKING, retained=True)


@pytest.mark.parametrize(
    "kind", [UncertaintyKind.MATERIAL_BUT_OPTIONAL, UncertaintyKind.SAFE_TO_PRESERVE]
)
def test_nonblocking_uncertainty_can_be_carried_forward(kind):
    require_preserved_uncertainty(kind, retained=True)


@pytest.mark.parametrize("version", ["", "v0.2", "v1", "latest"])
def test_unknown_or_missing_version_cannot_default_to_latest(version):
    with pytest.raises(SemanticContractViolation):
        require_supported_semantics_version(version)


def test_exact_semantic_version_and_shared_enum_identity():
    require_supported_semantics_version(INTENT_SEMANTICS_VERSION)
    for primitive in (Authority, Strength, Polarity, Lifecycle, UncertaintyKind):
        assert getattr(models, primitive.__name__) is primitive
