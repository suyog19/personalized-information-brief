"""Deterministic control-plane contract checks (no database or provider calls)."""
from decimal import Decimal

import pytest

from pib.adapters.postgres.operator_controls import (
    PostgresOperatorProviderControls,
    ProviderControlUpdate,
    is_operator,
)
from pib.application.models import ProductError
from pib.identity.models import Principal


def test_operator_privilege_must_come_from_trusted_principal() -> None:
    assert not is_operator(Principal(user_id="ordinary"))
    assert is_operator(Principal(user_id="owner", roles=("ADMIN",)))
    assert is_operator(Principal(user_id="support", roles=("OPERATOR",)))


def test_roles_are_ephemeral_not_serialized_into_runtime_identity() -> None:
    principal = Principal(user_id="owner", roles=("ADMIN",))
    assert "roles" not in principal.model_dump(mode="json")


def test_zero_defaults_do_not_grant_paid_execution() -> None:
    request = ProviderControlUpdate(expected_version=0)
    assert request.enabled is False
    assert request.automatic_paid_execution is False
    assert request.max_operation_usd == Decimal(0)
    assert request.aggregate_budget_usd == Decimal(0)


@pytest.mark.parametrize(
    "value",
    ["secret-value", "sk-secret", "AKIAsecret", "https://example.com/plain-key"],
)
def test_secret_reference_must_use_an_external_secret_store(value: str) -> None:
    candidate = ProviderControlUpdate(expected_version=0, credential_reference=value)
    with pytest.raises(ProductError):
        candidate.bounded()


def test_projection_does_not_expose_unrelated_db_values() -> None:
    row = {
        "provider": "openai", "operation": "responses",
        "enabled": False, "automatic_paid_execution": False,
        "max_operation_usd": Decimal(0), "aggregate_budget_usd": Decimal(0),
        "spent_usd": Decimal(0), "reserved_usd": Decimal(0), "version": 0,
        "credential_reference": None, "internal_private_value": "do-not-return",
    }
    projected = PostgresOperatorProviderControls.projection(row)
    assert "internal_private_value" not in projected
    assert projected["enabled"] is False
    assert projected["aggregate_budget_usd"] == "0"
