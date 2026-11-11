"""Fresh admission identities; existing programme/tariff grants remain independent."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from pib.adapters.postgres.database import Database
from pib.adapters.postgres.operator_controls import PostgresOperatorProviderControls
from pib.application.model_catalog import supported_model
from pib.core.errors import ErrorCategory
from pib.core.types import VersionEnvelope
from pib.model.binding import ModelBinding, model_binding
from pib.runtime.policy import fail


async def selected_versions(database: Database, base: VersionEnvelope) -> VersionEnvelope:
    row = await PostgresOperatorProviderControls(database).active()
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
