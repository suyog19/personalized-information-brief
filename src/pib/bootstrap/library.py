"""Compose Ask My Knowledge when its local embedding model is present."""

import json
import os
from typing import Any

from pib.adapters.embedding.bge_onnx import BgeOnnxEmbedder, EmbeddingUnavailable
from pib.adapters.embedding.cross_encoder_onnx import CrossEncoderReranker
from pib.adapters.postgres.database import Database
from pib.adapters.postgres.library import PostgresLibrary
from pib.application.library import LibraryIngestion, LibraryService
from pib.application.library_answers import LibraryAnswers
from pib.model.content_free_trace import ContentFreeTraceSink
from pib.model.execution_trace import ExecutionTraceService
from pib.model.ports import ModelPort
from pib.observability.models import TelemetryEvent
from pib.observability.ports import TelemetryPort


def shared_wallet(model: ModelPort | None) -> Any:
    """Content-free view of the shared local model ledger, when this process has one.

    Read-only: totals and use only, never call details. None when the model is not
    a local ledger (the Library limit is then capped only by its own range).
    """
    from pib.adapters.model.local_acceptance_budget import LocalAcceptanceBudget, conversation_spend

    if not isinstance(model, LocalAcceptanceBudget):
        return None

    def read() -> dict[str, Any] | None:
        try:
            ledger = json.loads(model.path.read_text(encoding="utf-8-sig"))
            used = conversation_spend(ledger)
            return {
                "max_calls": int(ledger["max_calls"]),
                "max_usd": float(ledger["max_usd"]),
                "used_calls": len(ledger["calls"]),
                "used_or_held_usd": round(used, 6),
            }
        except Exception:
            return None  # Unreadable or unresolved: shown as unknown, never guessed.

    return read


def compose_library(
    database: Database,
    telemetry: TelemetryPort | None,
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
    if os.environ.get("PIB_LIBRARY", "on") == "off" or telemetry is None:
        # A composition without telemetry (some test harnesses) offers no Library.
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
    reranker = None
    if os.environ.get("PIB_LIBRARY_RERANKER", "on") != "off":
        try:
            reranker = CrossEncoderReranker.configured()
        except EmbeddingUnavailable:
            # Search still works in fused order; the response says it was not reranked.
            telemetry.emit(
                TelemetryEvent(
                    name="library.reranker.unavailable",
                    agent_run_id="library:startup",
                    trace_ref="library:startup",
                    attributes={"reason": "RERANKER_UNAVAILABLE"},
                )
            )
    repository = PostgresLibrary(database)
    service = LibraryService(repository, embedder=embedder, telemetry=telemetry, reranker=reranker)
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
        wallet=shared_wallet(model),
    )
    return service, LibraryIngestion(repository, embedder, telemetry), answers
