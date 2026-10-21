"""Frozen minimal scope, input/role/secret boundaries; no external requests."""

from datetime import UTC, datetime
from decimal import Decimal

import pytest
from pydantic import ValidationError

from pib.adapters.postgres.operator_controls import (
    PostgresOperatorProviderControls,
)
from pib.application.provider_administration import ProviderControlUpdate, is_admin
from pib.identity.models import Principal


def test_only_platform_admin_claim_can_authorize():
    assert is_admin(Principal(user_id="admin", roles=("ADMIN",)))
    for role in ((), ("USER",), ("OPERATOR",)):
        assert not is_admin(Principal(user_id="user", roles=role))


def test_roles_never_enter_durable_runtime_identity():
    assert Principal(user_id="admin", roles=("ADMIN",)).model_dump() == {
        "user_id": "admin",
        "tenant_id": None,
    }


def test_ephemeral_admin_role_does_not_change_owner_equality_or_hash():
    admin = Principal(user_id="same-owner", tenant_id="same-tenant", roles=("ADMIN",))
    retained = Principal.model_validate(admin.model_dump())
    assert admin == retained and hash(admin) == hash(retained)
    assert len({admin, retained}) == 1
    assert admin != Principal(user_id="same-owner", tenant_id="other-tenant")
    assert admin != Principal(user_id="other-owner", tenant_id="same-tenant")


def test_only_three_administrative_fields_and_conflict_version():
    value = ProviderControlUpdate(expected_version=0)
    assert value.model_dump() == {
        "expected_version": 0,
        "enabled": False,
        "budget_usd": Decimal(0),
        "model_id": None,
    }


@pytest.mark.parametrize(
    "extra",
    [
        "spending_enabled",
        "automatic_paid_execution",
        "per_user_budget_usd",
        "per_task_budget_usd",
        "max_operation_usd",
        "credential_reference",
        "roles",
    ],
)
def test_out_of_scope_fields_are_rejected(extra):
    with pytest.raises(ValidationError):
        ProviderControlUpdate.model_validate({"expected_version": 0, extra: True})


@pytest.mark.parametrize("budget", ["-1", "NaN", "Infinity", "1000001", "0.0000000000001"])
def test_invalid_budgets_rejected(budget):
    with pytest.raises(ValidationError):
        ProviderControlUpdate(expected_version=0, budget_usd=budget)


@pytest.mark.parametrize(
    "patch",
    [
        {"expected_version": True},
        {"expected_version": -1},
        {"expected_version": 0, "enabled": "true"},
    ],
)
def test_ambiguous_types_are_rejected(patch):
    with pytest.raises(ValidationError):
        ProviderControlUpdate.model_validate(patch)


def test_projection_has_only_safe_provider_totals():
    row = {
        "provider": "brave",
        "enabled": True,
        "budget_usd": Decimal(5),
        "model_id": None,
        "spent_usd": Decimal("1.5"),
        "reserved_usd": Decimal("0.25"),
        "unresolved_usd": Decimal("0.1"),
        "version": 2,
        "updated_by": "admin",
        "updated_at": datetime.now(UTC),
        "credential_reference": "do-not-expose",
        "user_receipts": "private",
    }
    result = PostgresOperatorProviderControls.projection(row)
    assert result["budget_usd"] == "5"
    assert "spent_usd" not in result and "reserved_usd" not in result
    assert "credential_reference" not in result and "user_receipts" not in result
