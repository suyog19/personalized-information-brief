"""Shared local policy loading and unpaid readiness, never restore certification."""

import json
import os
from dataclasses import dataclass
from importlib import import_module
from pathlib import Path

from pib.adapters.postgres.database import Database
from pib.adapters.postgres.local_restore_authority import LocalRestoreAuthority
from pib.adapters.postgres.restore_fence import PostgresRestoreFence
from pib.application.user_understanding import PrivacyReview
from pib.bootstrap.conversation_learning import LearningSanitizer
from pib.model.ports import ModelPort


@dataclass(frozen=True)
class LocalKnowledgeConfiguration:
    privacy: PrivacyReview | None
    sanitizer: LearningSanitizer | None
    restore_fence: PostgresRestoreFence | None

    @property
    def configured(self) -> bool:
        return all(
            value is not None for value in (self.privacy, self.sanitizer, self.restore_fence)
        )

    async def readiness(self) -> dict[str, bool]:
        reconciled = self.restore_fence is not None and await self.restore_fence.verify()
        return {
            "privacy_configured": self.privacy is not None,
            "sanitizer_configured": self.sanitizer is not None,
            "knowledge_configured": self.configured,
            "restore_reconciled": reconciled,
        }


def load_local_knowledge_configuration(
    database: Database, model: ModelPort | None = None
) -> LocalKnowledgeConfiguration:
    # Only trusted deployment config; never imported from an HTTP request.
    name = os.environ.get("PIB_LOCAL_KNOWLEDGE_POLICY_MODULE")
    try:
        policy = import_module(name) if name else None
    except ImportError:
        policy = None
    if (
        policy is not None
        and model is not None
        and callable(getattr(policy, "create_policy", None))
    ):
        instance = policy.create_policy(model)
        privacy = sanitizer = instance
    else:
        privacy = getattr(policy, "privacy", None)
        sanitizer = getattr(policy, "sanitizer", None)
    if not callable(getattr(privacy, "permit_narrative", None)):
        privacy = None
    if not callable(getattr(sanitizer, "sanitize", None)):
        sanitizer = None
    from pib.adapters.model.local_knowledge_privacy import LocalKnowledgePrivacy
    from pib.bootstrap.execution_trace import execution_trace_service

    for capability in (privacy, sanitizer):
        if isinstance(capability, LocalKnowledgePrivacy):
            capability.trace_service = execution_trace_service(database)
    diagnostics = os.environ.get("PIB_NARRATIVE_PRIVACY_DIAGNOSTICS", "")
    if diagnostics:
        from pib.adapters.model.local_acceptance_budget import LocalAcceptanceBudget
        from pib.adapters.model.local_knowledge_privacy import LocalKnowledgePrivacy
        from pib.adapters.postgres.telemetry import PostgresTelemetry

        if (
            diagnostics != "v0.1"
            or not isinstance(privacy, LocalKnowledgePrivacy)
            or not isinstance(model, LocalAcceptanceBudget)
            or privacy.model is not model
        ):
            raise ValueError("Narrative diagnostics require the explicit local funded policy")
        try:
            ledger = json.loads(model.path.read_text(encoding="utf-8-sig"))
            if ledger.get("single_attempt_per_operation") is not True:
                raise ValueError("Single-attempt ledger required")
        except (OSError, ValueError, AttributeError):
            raise ValueError(
                "Narrative diagnostics require the retained single-attempt ledger"
            ) from None
        privacy.enable_narrative_diagnostics(PostgresTelemetry(database.dsn))
    epoch = os.environ.get("PIB_KNOWLEDGE_RESTORE_EPOCH", "").strip()
    authority_path = os.environ.get("PIB_LOCAL_KNOWLEDGE_AUTHORITY")
    if authority_path:
        try:
            authority = json.loads(Path(authority_path).read_text())
            epoch = authority["epoch"] if authority["status"] == "INITIALIZED" else ""
        except (OSError, ValueError, KeyError):
            epoch = ""
    fence = (
        (
            LocalRestoreAuthority(database, epoch, Path(authority_path))
            if authority_path
            else PostgresRestoreFence(database, epoch)
        )
        if epoch
        else None
    )
    return LocalKnowledgeConfiguration(privacy, sanitizer, fence)
