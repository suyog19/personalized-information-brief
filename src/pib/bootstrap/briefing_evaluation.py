"""Real DEV authority and adapter binding for the approved composer evaluation."""

import os
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager, nullcontext
from dataclasses import dataclass

from pib.adapters.model.provider_control import DatabaseControlledModel
from pib.adapters.platform_iam.authorization import PlatformIAM
from pib.adapters.postgres.database import Database
from pib.adapters.postgres.operator_controls import PostgresOperatorProviderControls
from pib.application.model_catalog import supported_model
from pib.core.final_brief import fingerprint
from pib.identity.models import AuthorizationRequest, Principal
from pib.model.binding import ModelBinding, model_binding
from pib.model.ports import ModelPort


@dataclass(frozen=True)
class AuthorizedEvaluationContext:
    model: ModelPort
    owner_hash: str
    check: Callable[[], Awaitable[None]]


@asynccontextmanager
async def authorized_evaluation_model(
    subject: str,
    *,
    provider_name: str = "openai",
    model_name: str = "gpt-6-sol",
    input_price_usd: float | None = None,
    output_price_usd: float | None = None,
) -> AsyncIterator[AuthorizedEvaluationContext]:
    if not supported_model(provider_name, model_name):
        raise ValueError("Unsupported evaluation provider/model")
    if provider_name == "anthropic" and (input_price_usd is None or output_price_usd is None):
        raise ValueError("Explicit approved evaluation tariff required")
    if (
        os.environ.get("AWS_PROFILE") != "pii-dev-workload"
        or not subject
        or subject != os.environ.get("PIB_EVALUATION_OWNER")
    ):
        raise ValueError("Actual configured DEV owner and workload credential source required")
    iam = PlatformIAM(
        os.environ.get("PIB_IAM_BASE_URL", "https://api-dev.suyogjoshi.com"), "ap-south-1"
    )
    principal = Principal(user_id=subject)

    async def check() -> None:
        for action in ("pii.context.read", "pii.runtime.start"):
            decision = await iam.authorize(
                AuthorizationRequest(
                    principal=principal,
                    action=action,
                    resource_ref="briefing-development-evaluation",
                )
            )
            if not decision.allowed or decision.policy_version != "pii-authorization-v0.1":
                raise ValueError("Fresh signed DEV IAM denied evaluation")

    await check()
    provider = DatabaseControlledModel(
        PostgresOperatorProviderControls(Database(os.environ["PIB_POSTGRES_DSN"])),
        expected_model=model_name,
        expected_provider=provider_name,
        standard_pricing=True,
        disable_cache_writes=True,
    )
    scope = (
        model_binding(ModelBinding(provider_name, model_name, input_price_usd, output_price_usd))
        if input_price_usd is not None and output_price_usd is not None
        else nullcontext()
    )
    with scope:
        yield AuthorizedEvaluationContext(
            provider, fingerprint(principal.model_dump(mode="json")), check
        )
