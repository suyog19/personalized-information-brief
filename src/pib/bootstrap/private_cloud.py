"""Explicit private cloud-dev exception; existing accounting remains authoritative.

Fixed disjoint allocations are deliberately conservative: model <= $8 and one
owner/programme's research (including its model reservations) <= $2. This can
count research model fees twice, but can never advertise either cap as $10.
No allowance creation, reset, settlement or reservation release occurs here.
"""

import json
import os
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
        decision = await super().authorize(request)
        if request.action in {"pii.runtime.start", "pii.research.execute", "pii.knowledge.learn"}:
            if request.principal != self.personas["user"]:
                return AuthorizationDecision(
                    allowed=False,
                    policy_version="private-cloud-iam-v0.1",
                    reason_code="PRIVATE_CLOUD_PAID_OWNER_REQUIRED",
                )
        return decision


def validate_campaign() -> None:
    """Recheck fixed allocations and pins without modifying accounting history."""
    from pib.bootstrap.conversation_budget import ConversationFinancialBinding
    from pib.bootstrap.research import load_research_configuration

    if not private_cloud_live():
        raise ValueError("Private cloud live opt-in required")
    try:
        ledger = json.loads(Path(os.environ["PIB_LOCAL_ACCEPTANCE_LEDGER"]).read_text())
        binding = ConversationFinancialBinding.model_validate_json(
            Path(os.environ["PIB_LOCAL_CONVERSATION_CONFIG"]).read_text()
        )
        configuration = load_research_configuration(Path(os.environ["PIB_RESEARCH_CONFIGURATION"]))
        owner = LocalIdentity(os.environ["PIB_DEV_INSTANCE"]).personas["user"]
        pin = ledger["private_cloud_campaign"]
        model_cap = Decimal(str(ledger["max_usd"]))
        research_cap = Decimal(str(configuration.program.approved_budget_usd))
        if not (
            model_cap.is_finite()
            and research_cap.is_finite()
            and 0 < model_cap <= 8
            and 0 < research_cap <= 2
            and model_cap + research_cap <= 10
            and Decimal(str(binding.total_ceiling_usd)) == model_cap
            and binding.owner == owner
            and binding.provider == configuration.program.model_provider == "openai"
            and binding.programme_ref == configuration.program.program_ref
            and binding.approval_ref == configuration.program.approval_ref == ledger["approval_ref"]
            and binding.model == configuration.program.model
            and configuration.valid()
            and configuration.discovery_mode == "EXA_METADATA"
            and configuration.discovery_admitted()
            and not configuration.provider_discovery_authority
            and pin
            == {
                "version": "private-cloud-campaign-v0.1",
                "instance": os.environ["PIB_DEV_INSTANCE"],
                "research_fingerprint": fingerprint(configuration.model_dump(mode="json")),
                "binding_fingerprint": fingerprint(binding.model_dump(mode="json")),
                "model_ceiling_usd": str(model_cap),
                "research_ceiling_usd": str(research_cap),
            }
        ):
            raise ValueError("Private cloud campaign allocation or pin mismatch")
    except (OSError, KeyError, TypeError, InvalidOperation) as error:
        raise ValueError("Private cloud requires an existing pinned $8/$2 campaign") from error
