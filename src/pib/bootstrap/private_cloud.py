"""Explicit private cloud-dev exception; existing accounting remains authoritative.

Immutable disjoint allocations totaling at most $10 are conservative. Research
(including its model reservations) also consumes its programme allocation. This can
count research model fees twice, but can never advertise either cap as $10.
No allowance creation, reset, settlement or reservation release occurs here.
"""

import json
import os
from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from decimal import Decimal, InvalidOperation
from pathlib import Path

from pib.bootstrap.developer_auth import LocalIdentity
from pib.identity.models import AuthorizationDecision, AuthorizationRequest
from pib.runtime.policy import fingerprint


def private_cloud_live() -> bool:
    if os.environ.get("PIB_PRIVATE_CLOUD_LIVE") != "1":
        return False
    if any(
        os.environ.get(key) != value
        for key, value in {
            "PIB_DEV_LAUNCHER": "1",
            "PIB_DEPLOYMENT_ENVIRONMENT": "DEV",
            "PIB_DEV_AUTH": "synthetic",
            "PIB_DEV_PROVIDERS": "live",
        }.items()
    ):
        raise ValueError("Private cloud live requires dedicated synthetic DEV composition")
    return True


class PrivateCloudIdentity(LocalIdentity):
    async def authorize(self, request: AuthorizationRequest) -> AuthorizationDecision:
        if request.action == "intent.canonicalize":
            return AuthorizationDecision(
                allowed=request.principal == self.personas["user"],
                policy_version="private-cloud-iam-v0.1",
                reason_code="PRIVATE_CLOUD_OWNER",
            )
        decision = await super().authorize(request)
        if request.action in {"pii.runtime.start", "pii.research.execute", "pii.knowledge.learn"}:
            if request.principal != self.personas["user"]:
                return AuthorizationDecision(
                    allowed=False,
                    policy_version="private-cloud-iam-v0.1",
                    reason_code="PRIVATE_CLOUD_PAID_OWNER_REQUIRED",
                )
        return decision


def capture_pin(ledger: dict[str, object]) -> str:
    """Pin funding limits, never mutable call receipts or outstanding holds."""
    return fingerprint(
        {
            key: ledger[key]
            for key in (
                "approval_ref",
                "max_usd",
                "max_calls",
                "single_attempt_per_operation",
                "input_token_price_ceiling_usd",
                "output_token_price_ceiling_usd",
            )
        }
    )


def validate_campaign() -> None:
    """Basic capture/research allocations; unrelated brief conversations stay off."""
    from pib.bootstrap.research import load_research_configuration

    if not private_cloud_live():
        raise ValueError("Private cloud live opt-in required")
    if os.environ.get("PIB_LOCAL_CONVERSATION_CONFIG") or os.environ.get(
        "PIB_LOCAL_BUDGET_CONTINUATION"
    ):
        raise ValueError("Private basic capture cannot adopt brief-conversation funding")
    try:
        ledger = json.loads(Path(os.environ["PIB_LOCAL_ACCEPTANCE_LEDGER"]).read_text())
        configuration = load_research_configuration(Path(os.environ["PIB_RESEARCH_CONFIGURATION"]))
        program = configuration.program
        owner = LocalIdentity(os.environ["PIB_DEV_INSTANCE"]).personas["user"]
        model_cap = Decimal(str(ledger["max_usd"]))
        research_cap = Decimal(str(program.approved_budget_usd))
        if not (
            model_cap.is_finite()
            and research_cap.is_finite()
            and model_cap > 0
            and research_cap > 0
            and model_cap + research_cap <= 10
            and ledger["single_attempt_per_operation"] is True
            and isinstance(ledger["max_calls"], int)
            and not isinstance(ledger["max_calls"], bool)
            and ledger["max_calls"] > 0
            and not any(key.startswith("conversation_") for key in ledger)
            and program.model_provider == "openai"
            and program.model == "gpt-6-sol"
            and program.approval_ref == ledger["approval_ref"]
            and Decimal(str(ledger["input_token_price_ceiling_usd"])) >= Decimal("0.0000055")
            and Decimal(str(ledger["output_token_price_ceiling_usd"])) >= Decimal("0.0000165")
            and program.input_token_price_usd == ledger["input_token_price_ceiling_usd"]
            and program.output_token_price_usd == ledger["output_token_price_ceiling_usd"]
            and os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
            == "https://api.openai.com/v1"
            and configuration.valid()
            and configuration.discovery_mode == "EXA_METADATA"
            and configuration.discovery_admitted()
            and not configuration.provider_discovery_authority
            and ledger["private_cloud_campaign"]
            == {
                "version": "private-cloud-basic-campaign-v0.1",
                "instance": os.environ["PIB_DEV_INSTANCE"],
                "owner": owner.model_dump(mode="json"),
                "research_fingerprint": fingerprint(configuration.model_dump(mode="json")),
                "capture_fingerprint": capture_pin(ledger),
                "model_ceiling_usd": str(model_cap),
                "research_ceiling_usd": str(research_cap),
            }
        ):
            raise ValueError("Private cloud campaign allocation or pin mismatch")
    except (OSError, KeyError, TypeError, InvalidOperation) as error:
        raise ValueError(
            "Private cloud requires an existing pinned basic campaign totaling at most $10"
        ) from error


# Only the dedicated local bootstrap opens this scope. Environment flags alone
# must never authorize the lower-level product/research factories.
_composition: ContextVar[tuple[object, object] | None] = ContextVar(
    "private_cloud_composition", default=None
)


@contextmanager
def private_composition(model: object, identity: object) -> Iterator[None]:
    from pib.adapters.model.local_acceptance_budget import LocalAcceptanceBudget
    from pib.adapters.model.provider_control import DatabaseControlledModel
    from pib.bootstrap.developer_runtime import validate_local_mode

    validate_local_mode(dedicated=True)
    validate_campaign()
    if (
        not isinstance(model, LocalAcceptanceBudget)
        or model.pre_dispatch_check is not validate_campaign
        or not isinstance(model.provider, DatabaseControlledModel)
        or model.provider.expected_provider != "openai"
        or model.provider.expected_model != "gpt-6-sol"
        or not model.provider.standard_pricing
        or not model.provider.disable_cache_writes
        or not isinstance(identity, PrivateCloudIdentity)
    ):
        raise ValueError("Private cloud requires its funded wrapper and local identity")
    token = _composition.set((model, identity))
    try:
        yield
    finally:
        _composition.reset(token)


def require_private_composition(model: object, identity: object | None = None) -> None:

    context = _composition.get()
    if (
        context is None
        or model is not context[0]
        or (identity is not None and identity is not context[1])
    ):
        raise ValueError("Private cloud requires dedicated funded composition context")
    validate_campaign()
