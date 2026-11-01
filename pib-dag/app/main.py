"""FastAPI Server for PIB-DAG (Layer 3: Serving, SSE Streaming, User Personalization & Observability)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Literal
from uuid import uuid4

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, PlainTextResponse, StreamingResponse
from pydantic import BaseModel, Field

from app.dag_engine import DAGContext, OBSERVABILITY
from app.nodes import NODE_PROMPT_REGISTRY, PIPELINE
from app.providers import (
    CREDENTIALS,
    CURATED_BASELINE_HOST,
    TRUSTED_DOMAIN_SOURCES,
    TRUSTED_SOURCE_REGISTRY_VERSION,
)
from app.schemas import DAGRunState, RetrievalMode, RunConfiguration
from app.user_store import UserProfileStore
from app.vector_store import HybridVectorStore
from eval.evaluate import RESULTS_PATH, run_evaluation_suite

app = FastAPI(
    title="PIB-DAG: Personalized Information Brief (DAG Architecture)",
    version="1.1.0",
    description=(
        "7-Node DAG with User Profile Personalization, Auto-Location Capture, "
        "Hybrid Vector RAG, Cross-Model Evaluator Gate, and MLOps Observability."
    ),
)

STATIC_DIR = Path(__file__).resolve().parent / "static"
VECTOR_STORE = HybridVectorStore()
USER_STORE = UserProfileStore()
DAG_CTX = DAGContext(vector_store=VECTOR_STORE, user_store=USER_STORE)


class RunRequestPayload(BaseModel):
    user_id: str = "ajay"
    query: str = Field(min_length=1, max_length=2000)
    retrieval_mode: RetrievalMode = RetrievalMode.HYBRID_RERANKED
    prompt_version: str = "v2"
    researcher_provider: str = "auto"
    judge_provider: str = "auto"
    search_provider: str = "auto"
    top_k_chunks: int = 5
    enable_evaluator_gate: bool = True
    enable_adaptive_retry: bool = True
    enable_personalization: bool = True
    trusted_sources_only: bool = True
    force_fresh_synthesis: bool = False
    clarification_answer: str | None = None


class CorpusIngestPayload(BaseModel):
    url: str
    title: str
    content: str


class BriefFeedbackPayload(BaseModel):
    feedback: Literal["HELPFUL", "NEEDS_IMPROVEMENT"]
    comment: str | None = None


class ItemFeedbackPayload(BaseModel):
    action: Literal["PIN_BOOST", "MARK_SEEN", "DISLIKE_EXCLUDE"]
    observation_ref: str = ""
    claim_text: str = ""
    topic_hint: str = ""


@app.get("/healthz")
async def healthz() -> dict[str, Any]:
    return {
        "status": "ok",
        "architecture": "PIB-DAG-7-Node",
        "vector_chunks_indexed": VECTOR_STORE.count(),
        "users_count": len(USER_STORE.list_users()),
        "dag_nodes": [n["name"] for n in PIPELINE.graph_metadata()],
    }


@app.get("/")
async def index_page() -> FileResponse:
    return FileResponse(
        STATIC_DIR / "index.html",
        headers={"Cache-Control": "no-store, no-cache, must-revalidate, max-age=0"},
    )


@app.get("/api/v1/sources/trusted")
async def trusted_sources_registry() -> dict[str, Any]:
    """Domain-scoped Trusted Source-of-Truth allowlist used when trusted_sources_only=True."""
    return {
        "registry_version": TRUSTED_SOURCE_REGISTRY_VERSION,
        "curated_baseline_host": CURATED_BASELINE_HOST,
        "domains": TRUSTED_DOMAIN_SOURCES,
    }


@app.get("/api/v1/prompts/audit")
async def prompts_audit() -> dict[str, Any]:
    obs = OBSERVABILITY.summary()
    return {
        "prompt_registry": NODE_PROMPT_REGISTRY,
        "live_node_stats": obs.get("node_stats", {}),
    }


@app.get("/api/v1/dag/metadata")
async def dag_metadata() -> dict[str, Any]:
    return {
        "nodes": PIPELINE.graph_metadata(),
        "providers": CREDENTIALS.status(),
        "vector_chunks_count": VECTOR_STORE.count(),
        "users": [u.model_dump() for u in USER_STORE.list_users()],
    }


# ---------------------------------------------------------------------------
# User Authentication, Auto-Location & Progressive Personalization Endpoints
# ---------------------------------------------------------------------------
@app.get("/api/v1/users")
async def list_users() -> dict[str, Any]:
    return {"users": [u.model_dump() for u in USER_STORE.list_users()]}


@app.get("/api/v1/users/{user_id}")
async def get_user_profile(user_id: str) -> dict[str, Any]:
    return USER_STORE.get_user(user_id).model_dump()


@app.post("/api/v1/users")
async def upsert_user_profile(payload: dict[str, Any]) -> dict[str, Any]:
    profile = USER_STORE.create_or_update_user(payload)
    return profile.model_dump()


@app.post("/api/v1/users/{user_id}/erase-memory")
async def erase_user_memory(user_id: str) -> dict[str, Any]:
    profile = USER_STORE.erase_user_memory(user_id)
    return {
        "status": "memory_erased",
        "profile": profile.model_dump(),
    }


@app.post("/api/v1/users/{user_id}/item-feedback")
async def record_item_feedback(user_id: str, payload: ItemFeedbackPayload) -> dict[str, Any]:
    return USER_STORE.record_item_feedback(
        user_id=user_id,
        action=payload.action,
        observation_ref=payload.observation_ref,
        claim_text=payload.claim_text,
        topic_hint=payload.topic_hint,
    )


# ---------------------------------------------------------------------------
# DAG Execution & Brief Feedback Endpoints
# ---------------------------------------------------------------------------
@app.post("/api/v1/run")
async def run_dag_sync(payload: RunRequestPayload) -> dict[str, Any]:
    state = DAGRunState(
        run_id="run_" + uuid4().hex[:12],
        user_id=payload.user_id,
        raw_query=payload.query,
        config=RunConfiguration(
            retrieval_mode=payload.retrieval_mode,
            prompt_version="v1" if payload.prompt_version == "v1" else "v2",
            researcher_provider=payload.researcher_provider,
            judge_provider=payload.judge_provider,
            search_provider=payload.search_provider,
            top_k_chunks=payload.top_k_chunks,
            enable_evaluator_gate=payload.enable_evaluator_gate,
            enable_adaptive_retry=payload.enable_adaptive_retry,
            enable_personalization=payload.enable_personalization,
            trusted_sources_only=payload.trusted_sources_only,
            force_fresh_synthesis=payload.force_fresh_synthesis,
            clarification_answer=payload.clarification_answer,
        ),
    )
    await PIPELINE.execute(state, DAG_CTX)
    return state.model_dump()


@app.post("/api/v1/run/stream")
async def run_dag_stream(payload: RunRequestPayload) -> StreamingResponse:
    state = DAGRunState(
        run_id="run_" + uuid4().hex[:12],
        user_id=payload.user_id,
        raw_query=payload.query,
        config=RunConfiguration(
            retrieval_mode=payload.retrieval_mode,
            prompt_version="v1" if payload.prompt_version == "v1" else "v2",
            researcher_provider=payload.researcher_provider,
            judge_provider=payload.judge_provider,
            search_provider=payload.search_provider,
            top_k_chunks=payload.top_k_chunks,
            enable_evaluator_gate=payload.enable_evaluator_gate,
            enable_adaptive_retry=payload.enable_adaptive_retry,
            enable_personalization=payload.enable_personalization,
            trusted_sources_only=payload.trusted_sources_only,
            force_fresh_synthesis=payload.force_fresh_synthesis,
            clarification_answer=payload.clarification_answer,
        ),
    )

    async def event_generator():
        async for evt in PIPELINE.execute_stream(state, DAG_CTX):
            yield f"data: {json.dumps(evt)}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")


@app.post("/api/v1/run/compare-personalization")
async def compare_personalization_sync(payload: RunRequestPayload) -> dict[str, Any]:
    """Executes the same query with Personalization ON vs OFF to compare Intent & Brief differences."""
    state_pers = DAGRunState(
        run_id="run_pers_" + uuid4().hex[:8],
        user_id=payload.user_id,
        raw_query=payload.query,
        config=RunConfiguration(
            retrieval_mode=payload.retrieval_mode,
            prompt_version="v1" if payload.prompt_version == "v1" else "v2",
            researcher_provider=payload.researcher_provider,
            judge_provider=payload.judge_provider,
            search_provider=payload.search_provider,
            top_k_chunks=payload.top_k_chunks,
            enable_evaluator_gate=payload.enable_evaluator_gate,
            enable_adaptive_retry=payload.enable_adaptive_retry,
            enable_personalization=True,
            trusted_sources_only=payload.trusted_sources_only,
            force_fresh_synthesis=payload.force_fresh_synthesis,
            clarification_answer=payload.clarification_answer,
        ),
    )
    state_stateless = DAGRunState(
        run_id="run_base_" + uuid4().hex[:8],
        user_id=payload.user_id,
        raw_query=payload.query,
        config=RunConfiguration(
            retrieval_mode=payload.retrieval_mode,
            prompt_version="v1" if payload.prompt_version == "v1" else "v2",
            researcher_provider=payload.researcher_provider,
            judge_provider=payload.judge_provider,
            search_provider=payload.search_provider,
            top_k_chunks=payload.top_k_chunks,
            enable_evaluator_gate=payload.enable_evaluator_gate,
            enable_adaptive_retry=payload.enable_adaptive_retry,
            enable_personalization=False,
            trusted_sources_only=payload.trusted_sources_only,
            force_fresh_synthesis=payload.force_fresh_synthesis,
            clarification_answer=payload.clarification_answer,
        ),
    )
    await PIPELINE.execute(state_pers, DAG_CTX)
    await PIPELINE.execute(state_stateless, DAG_CTX)
    return {
        "personalized": state_pers.model_dump(),
        "stateless_baseline": state_stateless.model_dump(),
    }


@app.get("/api/v1/runs")
async def list_runs(user_id: str | None = None) -> dict[str, Any]:
    return {"runs": PIPELINE.list_runs(limit=25, user_id=user_id)}


@app.get("/api/v1/runs/{run_id}")
async def get_run(run_id: str) -> dict[str, Any]:
    state = PIPELINE.get_run(run_id)
    if not state:
        raise HTTPException(status_code=404, detail="Run not found")
    return state.model_dump()


@app.post("/api/v1/runs/{run_id}/feedback")
async def submit_brief_feedback(run_id: str, payload: BriefFeedbackPayload) -> dict[str, Any]:
    updated = PIPELINE.record_brief_feedback(
        run_id=run_id,
        feedback=payload.feedback,
        comment=payload.comment,
    )
    if not updated:
        raise HTTPException(status_code=404, detail="Run or brief not found")
    return updated.model_dump()


@app.get("/api/v1/corpus")
async def list_corpus() -> dict[str, Any]:
    return {
        "count": VECTOR_STORE.count(),
        "documents": VECTOR_STORE.list_documents(limit=50),
    }


@app.get("/api/v1/observations/{obs_ref}")
async def get_observation_detail(obs_ref: str) -> dict[str, Any]:
    obs = VECTOR_STORE.get_observation(obs_ref)
    if not obs:
        raise HTTPException(status_code=404, detail="Observation not found")
    return obs


@app.post("/api/v1/corpus/ingest")
async def ingest_corpus_doc(payload: CorpusIngestPayload) -> dict[str, Any]:
    obs = VECTOR_STORE.upsert_document(
        url=payload.url.strip(),
        title=payload.title.strip(),
        content=payload.content.strip(),
        source_type="user_ingested_document",
    )
    return {
        "ingested_chunks": len(obs),
        "observations": [o.model_dump() for o in obs],
        "total_chunks": VECTOR_STORE.count(),
    }


@app.get("/api/v1/config/keys")
async def get_keys_status() -> dict[str, Any]:
    return CREDENTIALS.status()


@app.post("/api/v1/config/keys")
async def update_keys(payload: dict[str, str]) -> dict[str, Any]:
    CREDENTIALS.update(payload)
    return CREDENTIALS.status()


@app.post("/api/v1/evaluate")
async def trigger_evaluation() -> dict[str, Any]:
    return await run_evaluation_suite(vector_store=VECTOR_STORE)


@app.get("/api/v1/evaluate/latest")
async def latest_evaluation() -> dict[str, Any]:
    if RESULTS_PATH.exists():
        return json.loads(RESULTS_PATH.read_text(encoding="utf-8"))
    return await run_evaluation_suite(vector_store=VECTOR_STORE)


@app.get("/api/v1/observability/summary")
async def observability_summary() -> dict[str, Any]:
    return OBSERVABILITY.summary()


@app.get("/metrics", response_class=PlainTextResponse)
async def prometheus_metrics() -> str:
    return OBSERVABILITY.prometheus_exposition()
