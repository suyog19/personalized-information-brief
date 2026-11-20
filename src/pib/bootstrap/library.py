"""Compose Ask My Knowledge when its local embedding model is present."""

import os

from pib.adapters.embedding.bge_onnx import BgeOnnxEmbedder, EmbeddingUnavailable
from pib.adapters.postgres.database import Database
from pib.adapters.postgres.library import PostgresLibrary
from pib.application.library import LibraryIngestion, LibraryService
from pib.observability.models import TelemetryEvent
from pib.observability.ports import TelemetryPort


def compose_library(
    database: Database, telemetry: TelemetryPort
) -> tuple[LibraryService | None, LibraryIngestion | None]:
    """The Library is offered only when ingestion can genuinely complete.

    Without the pinned model files (for example a host test process) the routes
    answer UNAVAILABLE instead of accepting documents that could never be indexed.
    """
    if os.environ.get("PIB_LIBRARY", "on") == "off":
        return None, None
    try:
        embedder = BgeOnnxEmbedder.configured()
    except EmbeddingUnavailable:
        telemetry.emit(
            TelemetryEvent(
                name="library.unavailable",
                agent_run_id="library:startup",
                trace_ref="library:startup",
                attributes={"reason": "EMBEDDING_MODEL_UNAVAILABLE"},
            )
        )
        return None, None
    repository = PostgresLibrary(database)
    return (
        LibraryService(repository, embedder=embedder, telemetry=telemetry),
        LibraryIngestion(repository, embedder, telemetry),
    )
