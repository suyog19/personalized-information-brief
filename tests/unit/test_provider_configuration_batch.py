"""Closed integer-only patch contract and actual Platform /me authorization path."""

import httpx
import pytest
from pydantic import ValidationError

from pib.api.product_api import ProductAPI
from pib.application.provider_administration import (
    ProviderConfigurationBatch,
    ProviderControlUpdate,
)
from tests.unit.test_platform_iam_recovery import adapter_fixture
from tests.unit.test_product_tracking import http


@pytest.mark.parametrize("budget", ["1.5", -1, "0.01", "NaN", "Infinity", 1000001])
def test_fractional_negative_and_unbounded_budgets_rejected_on_both_apis(budget):
    with pytest.raises(ValidationError):
        ProviderControlUpdate(expected_version=0, budget_usd=budget)
    with pytest.raises(ValidationError):
        ProviderConfigurationBatch.model_validate(
            {"updates": [{"provider": "exa", "expected_version": 0, "budget_usd": budget}]}
        )


@pytest.mark.parametrize(
    "patches",
    [
        [],
        [{"provider": "unknown", "expected_version": 0, "enabled": True}],
        [{"provider": "exa", "expected_version": 0}],
        [{"provider": "exa", "expected_version": 0, "enabled": None}],
        [{"provider": "exa", "expected_version": 0, "budget_usd": None}],
        [{"provider": "exa", "expected_version": 0, "model_id": None}],
        [{"provider": "openai", "expected_version": 0, "model_id": "unapproved"}],
        [{"provider": "exa", "expected_version": 0, "credential": "synthetic"}],
        [{"provider": "exa", "expected_version": 0, "enabled": True}] * 2,
    ],
)
def test_invalid_complete_batches_rejected(patches):
    with pytest.raises(ValidationError):
        ProviderConfigurationBatch.model_validate({"updates": patches})


@pytest.mark.parametrize("role,status", [("ADMIN", 200), ("USER", 404)])
def test_real_platform_admin_authorizes_batch_and_user_is_denied(monkeypatch, role, status):
    adapter, calls, _ = adapter_fixture(
        monkeypatch,
        [
            httpx.Response(
                200,
                json={"user": {"userId": "synthetic", "status": "ACTIVE", "roles": ["USER", role]}},
            )
        ],
    )

    class Administration:
        updates = []

        async def batch(self, principal, value):
            self.updates.append(value)
            return {"items": []}

    service = Administration()
    api = ProductAPI(None, adapter, administration=service)
    response, _, headers = http(
        api,
        path="/api/v1/admin/providers",
        method="PUT",
        body={
            "updates": [
                {"provider": "openai", "expected_version": 0, "model_id": None},
                {"provider": "exa", "expected_version": 0, "budget_usd": "0"},
            ]
        },
    )
    assert response == status and len(calls) == 1
    assert (b"cache-control", b"private, no-store") in headers
    assert len(service.updates) == (1 if role == "ADMIN" else 0)
