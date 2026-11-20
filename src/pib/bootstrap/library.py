"""Compose Ask My Knowledge when its local embedding model is present."""

import os

from pib.adapters.embedding.bge_onnx import BgeOnnxEmbedder, EmbeddingUnavailable
from pib.adapters.postgres.database import Database
from pib.adapters.postgres.library import PostgresLibrary
from pib.application.library import LibraryIngestion, LibraryService
from pib.application.library_answers import LibraryAnswers
from pib.model.content_free_trace import ContentFreeTraceSink
from pib.model.execution_trace import ExecutionTraceService
from pib.model.ports import ModelPort
from pib.observability.models import TelemetryEvent
from pib.observability.ports import TelemetryPort


def compose_library(
    database: Database,
    telemetry: TelemetryPort,
    *,
    model: ModelPort | None = None,
    configuration_version: str = "",
    input_token_price_usd: float = 0,
    output_token_price_usd: float = 0,
    trace_service: ExecutionTraceService | None = None,
) -> tuple[LibraryService | None, LibraryIngestion | None, LibraryAnswers | None]:
    """The Library is offered only when ingestion can genuinely complete.

    Without the pinned model files (for example a host test process) the routes
    answer UNAVAILABLE instead of accepting documents that could never be indexed.
    Answers use the application's existing funded model port and its ceiling and
    ledger; without a usable model they fail visibly while search keeps working.
    """
    if os.environ.get("PIB_LIBRARY", "on") == "off":
        return None, None, None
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
        return None, None, None
    repository = PostgresLibrary(database)
    service = LibraryService(repository, embedder=embedder, telemetry=telemetry)
    # Library prompts carry document text, which must vanish when the owner deletes
    # the document, so their traces keep call facts only, never bodies.
    library_trace = (
        ExecutionTraceService(ContentFreeTraceSink(trace_service.sink, "LIBRARY_DOCUMENT_TEXT"))
        if trace_service is not None
        else None
    )
    answers = LibraryAnswers(
        repository,
        service,
        model,
        telemetry,
        configuration_version=configuration_version,
        input_token_price_usd=input_token_price_usd,
        output_token_price_usd=output_token_price_usd,
        trace_service=library_trace,
    )
    return service, LibraryIngestion(repository, embedder, telemetry), answers
