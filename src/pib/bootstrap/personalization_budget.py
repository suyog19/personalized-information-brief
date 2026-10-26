"""Normal local C5 composition must share one existing inclusive model allowance."""

import json
import math

from pib.adapters.model.local_acceptance_budget import LocalAcceptanceBudget
from pib.adapters.model.local_knowledge_privacy import LocalKnowledgePrivacy
from pib.adapters.model.provider_control import DatabaseControlledModel
from pib.adapters.model.scoped import ScopedModel
from pib.application.user_understanding import PrivacyReview
from pib.bootstrap.conversation_learning import LearningSanitizer
from pib.model.ports import ModelPort


def require_personalization_budget(
    model: ModelPort,
    privacy: PrivacyReview | None,
    approval_ref: str,
    ceiling_usd: float,
    input_price: float,
    output_price: float,
    sanitizer: LearningSanitizer | None = None,
) -> LocalAcceptanceBudget:
    """No new allowance, refill, network request or production fixture bypass.

    Lower-level capability tests can still inject fixtures. Normal paid composition
    uses the existing budget and policy adapters, sharing the exact funded provider.
    """
    if (
        not isinstance(model, LocalAcceptanceBudget)
        or not isinstance(privacy, LocalKnowledgePrivacy)
        or privacy.model is not model
        or (sanitizer is not None and sanitizer is not privacy)
    ):
        raise ValueError("C5 requires a shared persistent model and privacy allowance")
    provider = model.provider
    if (
        not isinstance(provider, (DatabaseControlledModel, ScopedModel))
        or not provider.standard_pricing
        or not provider.disable_cache_writes
    ):
        raise ValueError("C5 requires the explicit standard no-cache-write provider")
    try:
        ledger = json.loads(model.path.read_text(encoding="utf-8-sig"))
        amount = ledger["max_usd"]
        calls = ledger["calls"]
        rates = (
            ledger["input_token_price_ceiling_usd"],
            ledger["output_token_price_ceiling_usd"],
        )
        if (
            ledger["approval_ref"] != approval_ref
            or ledger.get("single_attempt_per_operation") is not True
            or not isinstance(ledger["max_calls"], int)
            or isinstance(ledger["max_calls"], bool)
            or ledger["max_calls"] <= 0
            or not all(
                isinstance(n, (int, float))
                and not isinstance(n, bool)
                and math.isfinite(n)
                and n > 0
                for n in (
                    amount,
                    ceiling_usd,
                    *rates,
                    model.input_price,
                    model.output_price,
                    input_price,
                    output_price,
                )
            )
            or amount > ceiling_usd
            or model.input_price < input_price
            or model.output_price < output_price
            or rates[0] < model.input_price
            or rates[1] < model.output_price
            or not isinstance(calls, list)
            or any(
                call["status"] != "COMPLETED"
                or call.get("input_tokens") is None
                or call.get("output_tokens") is None
                or not isinstance(call["charged_usd"], (int, float))
                or isinstance(call["charged_usd"], bool)
                or not math.isfinite(call["charged_usd"])
                or call["charged_usd"] < 0
                for call in calls
            )
            or sum(call["charged_usd"] for call in calls) > amount
        ):
            raise ValueError("C5 allowance, tariff or exposure incompatible")
    except (OSError, KeyError, TypeError, ValueError):
        raise ValueError("C5 inclusive allowance unavailable or incompatible") from None
    return model
