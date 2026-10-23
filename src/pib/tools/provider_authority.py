"""Bounded extension of existing discovery rights/tariff inputs, not Admin policy."""

from typing import Literal, Self

from pydantic import Field, model_validator

from pib.core.types import Contract
from pib.tools.research import DiscoveryRightsGrant


class ProviderDiscoveryAuthority(Contract):
    version: Literal["provider-discovery-authority-v0.1"] = "provider-discovery-authority-v0.1"
    rights: DiscoveryRightsGrant
    tariff_ref: str = Field(min_length=1, max_length=256)
    # Existing adapter maximum tariff exposure, not a budget/enablement switch.
    max_cost_usd: float = Field(gt=0, le=1, allow_inf_nan=False)
    cost_per_unit_usd: float | None = Field(default=None, gt=0, le=1, allow_inf_nan=False)
    fast_tariff_ref: str | None = Field(default=None, min_length=1, max_length=256)
    fast_cost_per_unit_usd: float | None = Field(default=None, gt=0, le=1, allow_inf_nan=False)

    @model_validator(mode="after")
    def coherent(self) -> Self:
        if self.cost_per_unit_usd is not None and self.cost_per_unit_usd > self.max_cost_usd:
            raise ValueError("Unit tariff exceeds adapter exposure bound")
        if bool(self.fast_tariff_ref) != (self.fast_cost_per_unit_usd is not None):
            raise ValueError("Fast tariff requires both reference and price")
        if (
            self.fast_cost_per_unit_usd is not None
            and self.fast_cost_per_unit_usd > self.max_cost_usd
        ):
            raise ValueError("Fast tariff exceeds adapter exposure bound")
        return self
