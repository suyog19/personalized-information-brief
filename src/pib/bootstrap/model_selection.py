"""Fresh admission identities; existing programme/tariff grants remain independent."""

import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from pib.adapters.postgres.database import Database
from pib.adapters.postgres.operator_controls import PostgresOperatorProviderControls
from pib.application.model_catalog import STANDARD_TOKEN_PRICES, TARIFF_VERSION, supported_model
from pib.bootstrap.demo_snapshots import academic_snapshot_environment
from pib.core.errors import ErrorCategory
from pib.core.types import VersionEnvelope
from pib.model.binding import ModelBinding, model_binding
from pib.persistence.research_execution import ResearchProgram
from pib.runtime.policy import fail


def demo_model_selection_scope() -> bool:
    cloud_origin = os.environ.get("PIB_ACADEMIC_CLOUD_ORIGIN")
    cloud_proxy = os.environ.get("PIB_ACADEMIC_CLOUD_PROXY")
    return (
        academic_snapshot_environment()
        and os.environ.get("PIB_DEV_PROVIDERS") == "live"
        and bool(cloud_origin) == bool(cloud_proxy)
    )


def uses_demo_model_selection(program: ResearchProgram) -> bool:
    """Apply the Academic Demo approval to the installation's original programme."""
    installation = os.environ.get("PIB_DEV_INSTANCE")
    return (
        demo_model_selection_scope()
        and bool(installation)
        and program.program_ref == f"academic-demo-{installation}"
        and program.approval_ref == f"academic-demo-v1:{installation}"
        and program.stage == "DEVELOPMENT"
        and program.model_provider == "openai"
        and program.tariff_ref == TARIFF_VERSION
    )


def demo_model_allowed(
    provider: str, model: str | None, input_ceiling: float, output_ceiling: float
) -> bool:
    if (
        provider not in {"openai", "gemini", "anthropic", "groq", "cerebras", "openrouter"}
        or model is None
        or not supported_model(provider, model)
    ):
        return False
    rates = STANDARD_TOKEN_PRICES[provider].get(model)
    return rates is not None and rates[0] <= input_ceiling and rates[1] <= output_ceiling


async def selected_versions(
    database: Database,
    base: VersionEnvelope,
    *,
    demo_tariff: tuple[float, float] | None = None,
) -> VersionEnvelope:
    row = await PostgresOperatorProviderControls(database).active()
    if demo_tariff is not None and (
        not row["enabled"] or not demo_model_allowed(row["provider"], row["model_id"], *demo_tariff)
    ):
        raise fail(ErrorCategory.VERSION_INCOMPATIBLE, "DEMO_LLM_CONFIGURATION_REQUIRED")
    if not supported_model(row["provider"], row["model_id"]):
        raise fail(ErrorCategory.VERSION_INCOMPATIBLE, "LLM_MODEL_UNSELECTED")
    return base.model_copy(
        update={
            "model_provider": row["provider"],
            "model": row["model_id"],
        }
    )


@asynccontextmanager
async def selection_scope(
    database: Database, input_price: float, output_price: float
) -> AsyncIterator[None]:
    row = await PostgresOperatorProviderControls(database).active()
    if not supported_model(row["provider"], row["model_id"]):
        yield
        return
    with model_binding(ModelBinding(row["provider"], row["model_id"], input_price, output_price)):
        yield
