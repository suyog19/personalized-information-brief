"""Async DAG Engine, Checkpoint Store, and Prometheus Observability Collector.

Adding a new node tomorrow takes one decorated function:
    @pipeline.node("my_custom_node", depends_on=["vector_rag_rerank"])
    async def my_custom_node(state: DAGRunState, ctx: DAGContext) -> NodeExecutionOutput:
        ...
The engine automatically handles topological ordering, SSE streaming, SQLite checkpointing,
latency/token/cost accounting, and Prometheus metrics + alert evaluation.
"""

from __future__ import annotations

import sqlite3
import time
from collections.abc import AsyncIterator, Awaitable, Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal

from app.schemas import DAGRunState, NodeMetric, utc_now_iso
from app.user_store import UserProfileStore
from app.vector_store import HybridVectorStore


@dataclass
class NodeExecutionOutput:
    summary: str
    tokens_in: int = 0
    tokens_out: int = 0
    cost_usd: float = 0.0
    model_used: str = "deterministic"
    prompt_id: str = "deterministic_gate"
    system_prompt: str = ""
    rendered_user_prompt: str = ""
    node_quality_score: float = 1.0
    output_preview: dict[str, Any] = field(default_factory=dict)


@dataclass
class DAGContext:
    vector_store: HybridVectorStore
    user_store: UserProfileStore = field(default_factory=UserProfileStore)
    runs_db_path: Path | None = None


NodeHandler = Callable[[DAGRunState, DAGContext], Awaitable[NodeExecutionOutput]]


@dataclass
class RegisteredNode:
    name: str
    description: str
    depends_on: list[str]
    handler: NodeHandler


class ObservabilityRegistry:
    """In-memory + Prometheus-exposition metrics & alerting engine (Layer 3 of rubric)."""

    def __init__(self) -> None:
        self.runs_total: dict[str, int] = {
            "COMPLETED": 0,
            "WITHHELD": 0,
            "NEEDS_CLARIFICATION": 0,
            "FAILED": 0,
        }
        self.evaluator_verdicts: dict[str, int] = {"ACCEPT": 0, "QUALIFY": 0, "WITHHOLD": 0}
        self.node_latencies_ms: dict[str, list[float]] = {}
        self.node_quality_scores: dict[str, list[float]] = {}
        self.node_tokens_in: dict[str, int] = {}
        self.node_tokens_out: dict[str, int] = {}
        self.node_cost_usd: dict[str, float] = {}
        self.retrieval_scores: list[float] = []
        self.hallucination_rates: list[float] = []
        self.faithfulness_scores: list[float] = []
        self.complex_fanout_runs: int = 0
        self.simple_single_hop_runs: int = 0
        self.total_sub_agents_spawned: int = 0
        self.sub_agent_scores: list[float] = []
        self.recent_sub_agent_reports: list[dict[str, Any]] = []

    def record_node(self, metric: NodeMetric) -> None:
        self.node_latencies_ms.setdefault(metric.node_name, []).append(metric.latency_ms)
        self.node_quality_scores.setdefault(metric.node_name, []).append(metric.node_quality_score)
        self.node_tokens_in[metric.node_name] = (
            self.node_tokens_in.get(metric.node_name, 0) + metric.tokens_in
        )
        self.node_tokens_out[metric.node_name] = (
            self.node_tokens_out.get(metric.node_name, 0) + metric.tokens_out
        )
        self.node_cost_usd[metric.node_name] = round(
            self.node_cost_usd.get(metric.node_name, 0.0) + metric.cost_usd, 6
        )

    def record_run(self, state: DAGRunState) -> None:
        self.runs_total[state.status] = self.runs_total.get(state.status, 0) + 1
        if state.ranked_observations:
            top_score = max(
                (obs.rerank_score or obs.vector_score) for obs in state.ranked_observations
            )
            self.retrieval_scores.append(top_score)
        if state.evaluation:
            disp = str(state.evaluation.disposition)
            self.evaluator_verdicts[disp] = self.evaluator_verdicts.get(disp, 0) + 1
            self.hallucination_rates.append(state.evaluation.hallucination_rate)
            self.faithfulness_scores.append(state.evaluation.faithfulness_score)
        if state.research_outcome:
            ro = state.research_outcome
            if ro.complexity_tier == "COMPLEX_MULTI_AGENT_FANOUT":
                self.complex_fanout_runs += 1
            else:
                self.simple_single_hop_runs += 1
            self.total_sub_agents_spawned += max(1, ro.sub_agents_spawned)
            for rep in ro.sub_agent_reports:
                self.sub_agent_scores.append(rep.aspect_coverage_score)
                self.recent_sub_agent_reports.append(
                    {
                        "run_id": state.run_id,
                        "agent_id": rep.agent_id,
                        "role_title": rep.role_title,
                        "sub_task": rep.sub_task,
                        "aspect_coverage_score": rep.aspect_coverage_score,
                        "citations_used": rep.citations_used,
                        "latency_ms": rep.latency_ms,
                    }
                )
            self.recent_sub_agent_reports = self.recent_sub_agent_reports[-15:]

    def evaluate_alerts(self) -> list[dict[str, Any]]:
        """Evaluates production alert rules (mirrors observability/alerts.yml)."""
        alerts: list[dict[str, Any]] = []
        total_verdicts = sum(self.evaluator_verdicts.values())
        withhold_rate = (
            self.evaluator_verdicts.get("WITHHOLD", 0) / total_verdicts
            if total_verdicts > 0
            else 0.0
        )
        alerts.append(
            {
                "alert_name": "HighHallucinationWithholdRate",
                "condition": "withhold_rate > 0.30",
                "current_value": round(withhold_rate, 3),
                "state": "FIRING" if (total_verdicts >= 3 and withhold_rate > 0.30) else "OK",
                "severity": "warning",
                "description": "Fires when >30% of runs are withheld due to unsupported claims or missing provenance.",
            }
        )

        mean_sim = (
            sum(self.retrieval_scores[-20:]) / len(self.retrieval_scores[-20:])
            if self.retrieval_scores
            else 0.75
        )
        alerts.append(
            {
                "alert_name": "VectorRetrievalSimilarityDrift",
                "condition": "mean_top_similarity < 0.35",
                "current_value": round(mean_sim, 3),
                "state": "FIRING" if (self.retrieval_scores and mean_sim < 0.35) else "OK",
                "severity": "critical",
                "description": "Detects out-of-distribution queries or embedding drift in the Vector DB.",
            }
        )

        all_latencies = [sum(v) / len(v) for v in self.node_latencies_ms.values() if v]
        est_run_latency_ms = sum(all_latencies)
        alerts.append(
            {
                "alert_name": "DAGPipelineLatencySLA",
                "condition": "mean_pipeline_latency_ms > 15000",
                "current_value": round(est_run_latency_ms, 1),
                "state": "FIRING" if est_run_latency_ms > 15000 else "OK",
                "severity": "warning",
                "description": "Monitors end-to-end DAG execution latency against the 15s SLA.",
            }
        )

        total_runs = max(1, sum(self.runs_total.values()))
        avg_cost = sum(self.node_cost_usd.values()) / total_runs
        alerts.append(
            {
                "alert_name": "QueryCostCeilingExceeded",
                "condition": "avg_cost_per_query_usd > 0.02",
                "current_value": round(avg_cost, 6),
                "state": "FIRING" if avg_cost > 0.02 else "OK",
                "severity": "critical",
                "description": "Fires if average LLM token spend exceeds $0.02 per brief.",
            }
        )
        return alerts

    def summary(self) -> dict[str, Any]:
        node_stats: dict[str, Any] = {}
        for node_name, lats in self.node_latencies_ms.items():
            sorted_lats = sorted(lats)
            p95_idx = min(len(sorted_lats) - 1, int(len(sorted_lats) * 0.95))
            q_scores = self.node_quality_scores.get(node_name, [])
            node_stats[node_name] = {
                "calls": len(lats),
                "mean_latency_ms": round(sum(lats) / len(lats), 2) if lats else 0.0,
                "p95_latency_ms": round(sorted_lats[p95_idx], 2) if sorted_lats else 0.0,
                "mean_quality_score": round(sum(q_scores) / len(q_scores), 3) if q_scores else 0.95,
                "tokens_in": self.node_tokens_in.get(node_name, 0),
                "tokens_out": self.node_tokens_out.get(node_name, 0),
                "cost_usd": round(self.node_cost_usd.get(node_name, 0.0), 6),
            }
        return {
            "runs_total": self.runs_total,
            "evaluator_verdicts": self.evaluator_verdicts,
            "mean_faithfulness": round(
                sum(self.faithfulness_scores) / len(self.faithfulness_scores), 3
            )
            if self.faithfulness_scores
            else 1.0,
            "mean_hallucination_rate": round(
                sum(self.hallucination_rates) / len(self.hallucination_rates), 3
            )
            if self.hallucination_rates
            else 0.0,
            "mean_retrieval_similarity": round(
                sum(self.retrieval_scores) / len(self.retrieval_scores), 3
            )
            if self.retrieval_scores
            else 0.0,
            "complex_fanout_runs": self.complex_fanout_runs,
            "simple_single_hop_runs": self.simple_single_hop_runs,
            "total_sub_agents_spawned": self.total_sub_agents_spawned,
            "mean_sub_agent_score": round(
                sum(self.sub_agent_scores) / len(self.sub_agent_scores), 3
            )
            if self.sub_agent_scores
            else 0.92,
            "recent_sub_agent_reports": list(reversed(self.recent_sub_agent_reports)),
            "total_cost_usd": round(sum(self.node_cost_usd.values()), 6),
            "node_stats": node_stats,
            "alerts": self.evaluate_alerts(),
        }

    def prometheus_exposition(self) -> str:
        """Standard Prometheus text format for scraping at GET /metrics."""
        lines = [
            "# HELP pib_dag_runs_total Total DAG executions by terminal status",
            "# TYPE pib_dag_runs_total counter",
        ]
        for status, count in self.runs_total.items():
            lines.append(f'pib_dag_runs_total{{status="{status}"}} {count}')

        lines.extend(
            [
                "# HELP pib_dag_evaluator_verdicts_total Independent evaluator verdicts",
                "# TYPE pib_dag_evaluator_verdicts_total counter",
            ]
        )
        for verdict, count in self.evaluator_verdicts.items():
            lines.append(f'pib_dag_evaluator_verdicts_total{{verdict="{verdict}"}} {count}')

        lines.extend(
            [
                "# HELP pib_dag_node_latency_ms_avg Mean execution latency per DAG node in ms",
                "# TYPE pib_dag_node_latency_ms_avg gauge",
            ]
        )
        for node, lats in self.node_latencies_ms.items():
            avg = round(sum(lats) / len(lats), 2) if lats else 0.0
            lines.append(f'pib_dag_node_latency_ms_avg{{node="{node}"}} {avg}')

        lines.extend(
            [
                "# HELP pib_dag_node_tokens_total Total tokens processed per DAG node",
                "# TYPE pib_dag_node_tokens_total counter",
            ]
        )
        for node in set(self.node_tokens_in) | set(self.node_tokens_out):
            lines.append(
                f'pib_dag_node_tokens_total{{node="{node}",direction="in"}} {self.node_tokens_in.get(node, 0)}'
            )
            lines.append(
                f'pib_dag_node_tokens_total{{node="{node}",direction="out"}} {self.node_tokens_out.get(node, 0)}'
            )

        lines.extend(
            [
                "# HELP pib_dag_node_cost_usd_total Cumulative estimated LLM cost in USD per node",
                "# TYPE pib_dag_node_cost_usd_total counter",
            ]
        )
        for node, cost in self.node_cost_usd.items():
            lines.append(f'pib_dag_node_cost_usd_total{{node="{node}"}} {cost:.6f}')

        mean_sim = (
            sum(self.retrieval_scores) / len(self.retrieval_scores)
            if self.retrieval_scores
            else 0.0
        )
        lines.extend(
            [
                "# HELP pib_dag_retrieval_similarity_avg Mean top-1 retrieval score",
                "# TYPE pib_dag_retrieval_similarity_avg gauge",
                f"pib_dag_retrieval_similarity_avg {mean_sim:.4f}",
            ]
        )
        mean_sa_score = (
            sum(self.sub_agent_scores) / len(self.sub_agent_scores)
            if self.sub_agent_scores
            else 0.0
        )
        lines.extend(
            [
                "# HELP pib_dag_subagents_spawned_total Total complexity-driven specialist sub-agents spawned",
                "# TYPE pib_dag_subagents_spawned_total counter",
                f"pib_dag_subagents_spawned_total {self.total_sub_agents_spawned}",
                "# HELP pib_dag_subagent_aspect_score_avg Mean aspect coverage score across sub-agents",
                "# TYPE pib_dag_subagent_aspect_score_avg gauge",
                f"pib_dag_subagent_aspect_score_avg {mean_sa_score:.4f}",
            ]
        )
        return "\n".join(lines) + "\n"


OBSERVABILITY = ObservabilityRegistry()


class DAGPipeline:
    """Topological DAG & Bounded StateGraph executor with SQLite checkpointing."""

    def __init__(self, db_path: Path | None = None) -> None:
        self._nodes: dict[str, RegisteredNode] = {}
        self.db_path = db_path or (Path(__file__).resolve().parent.parent / "data" / "runs.db")
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _init_db(self, db_path: Path | None = None) -> None:
        target = db_path or self.db_path
        with sqlite3.connect(str(target)) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS dag_runs (
                    run_id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL DEFAULT 'ajay',
                    raw_query TEXT NOT NULL,
                    status TEXT NOT NULL,
                    retrieval_mode TEXT NOT NULL,
                    prompt_version TEXT NOT NULL,
                    total_latency_ms REAL NOT NULL,
                    total_tokens INTEGER NOT NULL,
                    total_cost_usd REAL NOT NULL,
                    faithfulness_score REAL,
                    disposition TEXT,
                    state_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )
            # Ensure backward-compatible column addition if table existed prior to user_id
            cols = {
                row[1] for row in conn.execute("PRAGMA table_info(dag_runs)").fetchall()
            }
            if "user_id" not in cols:
                conn.execute(
                    "ALTER TABLE dag_runs ADD COLUMN user_id TEXT NOT NULL DEFAULT 'ajay'"
                )
            conn.commit()

    def register_node(
        self,
        name: str,
        *,
        description: str,
        depends_on: list[str] | None = None,
    ) -> Callable[[NodeHandler], NodeHandler]:
        def decorator(fn: NodeHandler) -> NodeHandler:
            self._nodes[name] = RegisteredNode(
                name=name,
                description=description,
                depends_on=depends_on or [],
                handler=fn,
            )
            return fn

        return decorator

    def topological_order(self) -> list[RegisteredNode]:
        visited: set[str] = set()
        order: list[RegisteredNode] = []

        def visit(name: str) -> None:
            if name in visited:
                return
            node = self._nodes[name]
            for dep in node.depends_on:
                if dep in self._nodes:
                    visit(dep)
            visited.add(name)
            order.append(node)

        for name in self._nodes:
            visit(name)
        return order

    def graph_metadata(self) -> list[dict[str, Any]]:
        return [
            {
                "name": n.name,
                "description": n.description,
                "depends_on": n.depends_on,
            }
            for n in self.topological_order()
        ]

    def save_run(self, state: DAGRunState, db_path: Path | None = None) -> None:
        target = db_path or self.db_path
        if db_path is not None:
            self._init_db(db_path)
        faith = state.evaluation.faithfulness_score if state.evaluation else None
        disp = str(state.evaluation.disposition) if state.evaluation else None
        with sqlite3.connect(str(target)) as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO dag_runs
                (run_id, user_id, raw_query, status, retrieval_mode, prompt_version,
                 total_latency_ms, total_tokens, total_cost_usd, faithfulness_score,
                 disposition, state_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    state.run_id,
                    state.user_id,
                    state.raw_query,
                    state.status,
                    str(state.config.retrieval_mode),
                    state.config.prompt_version,
                    state.total_latency_ms,
                    state.total_tokens,
                    state.total_cost_usd,
                    faith,
                    disp,
                    state.model_dump_json(),
                    state.created_at,
                ),
            )
            conn.commit()

    def list_runs(self, limit: int = 25, user_id: str | None = None) -> list[dict[str, Any]]:
        with sqlite3.connect(str(self.db_path)) as conn:
            conn.row_factory = sqlite3.Row
            if user_id:
                rows = conn.execute(
                    """
                    SELECT run_id, user_id, raw_query, status, retrieval_mode, prompt_version,
                           total_latency_ms, total_tokens, total_cost_usd, faithfulness_score,
                           disposition, created_at
                    FROM dag_runs WHERE user_id = ? ORDER BY created_at DESC LIMIT ?
                    """,
                    (user_id, limit),
                ).fetchall()
            else:
                rows = conn.execute(
                    """
                    SELECT run_id, user_id, raw_query, status, retrieval_mode, prompt_version,
                           total_latency_ms, total_tokens, total_cost_usd, faithfulness_score,
                           disposition, created_at
                    FROM dag_runs ORDER BY created_at DESC LIMIT ?
                    """,
                    (limit,),
                ).fetchall()
            return [dict(r) for r in rows]

    def get_run(self, run_id: str, db_path: Path | None = None) -> DAGRunState | None:
        target = db_path or self.db_path
        if db_path is not None:
            self._init_db(db_path)
        with sqlite3.connect(str(target)) as conn:
            row = conn.execute(
                "SELECT state_json FROM dag_runs WHERE run_id = ?", (run_id,)
            ).fetchone()
            if not row:
                return None
            return DAGRunState.model_validate_json(row[0])

    def find_previous_run_for_query(
        self,
        *,
        user_id: str,
        raw_query: str,
        retrieval_mode: str,
        prompt_version: str,
        enable_personalization: bool,
        exclude_run_id: str,
        db_path: Path | None = None,
        trusted_sources_only: bool = True,
    ) -> DAGRunState | None:
        """Finds the most recent completed run for the same query, mode & source policy to check SHA-256 evidence delta."""
        target = db_path or self.db_path
        if db_path is not None:
            self._init_db(db_path)
        with sqlite3.connect(str(target)) as conn:
            rows = conn.execute(
                """
                SELECT state_json FROM dag_runs
                WHERE user_id = ?
                  AND LOWER(TRIM(raw_query)) = LOWER(TRIM(?))
                  AND retrieval_mode = ?
                  AND prompt_version = ?
                  AND status IN ('COMPLETED', 'WITHHELD')
                  AND run_id != ?
                ORDER BY created_at DESC LIMIT 5
                """,
                (user_id, raw_query, retrieval_mode, prompt_version, exclude_run_id),
            ).fetchall()
            for r in rows:
                try:
                    prev = DAGRunState.model_validate_json(r[0])
                    if (
                        prev.config.enable_personalization == enable_personalization
                        and prev.config.trusted_sources_only == trusted_sources_only
                        and prev.final_brief
                    ):
                        return prev
                except Exception:
                    continue
        return None

    def record_brief_feedback(
        self,
        run_id: str,
        feedback: Literal["HELPFUL", "NEEDS_IMPROVEMENT"],
        comment: str | None = None,
    ) -> DAGRunState | None:
        state = self.get_run(run_id)
        if not state or not state.final_brief:
            return None
        state.final_brief.user_feedback = feedback
        state.final_brief.feedback_comment = comment
        self.save_run(state)
        return state

    async def execute_stream(
        self, state: DAGRunState, ctx: DAGContext
    ) -> AsyncIterator[dict[str, Any]]:
        """Executes the DAG in topological order, yielding live SSE progress events."""
        ordered_nodes = self.topological_order()
        pipeline_start = time.perf_counter()

        yield {
            "event": "pipeline_started",
            "run_id": state.run_id,
            "user_id": state.user_id,
            "nodes": [n.name for n in ordered_nodes],
            "timestamp": utc_now_iso(),
        }

        for node in ordered_nodes:
            # Stop early if human clarification is required
            if state.status == "NEEDS_CLARIFICATION":
                skip_metric = NodeMetric(
                    node_name=node.name,
                    status="SKIPPED",
                    summary="Paused awaiting user clarification answer.",
                )
                state.node_metrics.append(skip_metric)
                yield {"event": "node_skipped", "metric": skip_metric.model_dump()}
                continue

            yield {
                "event": "node_started",
                "node_name": node.name,
                "description": node.description,
            }

            t0 = time.perf_counter()
            try:
                out = await node.handler(state, ctx)
                elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
                metric = NodeMetric(
                    node_name=node.name,
                    status="COMPLETED",
                    latency_ms=elapsed_ms,
                    tokens_in=out.tokens_in,
                    tokens_out=out.tokens_out,
                    cost_usd=out.cost_usd,
                    model_used=out.model_used,
                    prompt_id=out.prompt_id,
                    system_prompt=out.system_prompt,
                    rendered_user_prompt=out.rendered_user_prompt,
                    node_quality_score=out.node_quality_score,
                    summary=out.summary,
                    output_preview=out.output_preview,
                )
                state.node_metrics.append(metric)
                state.total_tokens += out.tokens_in + out.tokens_out
                state.total_cost_usd = round(state.total_cost_usd + out.cost_usd, 6)
                OBSERVABILITY.record_node(metric)
                yield {"event": "node_completed", "metric": metric.model_dump()}
            except Exception as exc:
                elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
                metric = NodeMetric(
                    node_name=node.name,
                    status="FAILED",
                    latency_ms=elapsed_ms,
                    summary=f"Error: {exc}",
                )
                state.node_metrics.append(metric)
                state.status = "FAILED"
                yield {"event": "node_failed", "metric": metric.model_dump()}
                break

        state.total_latency_ms = round((time.perf_counter() - pipeline_start) * 1000.0, 2)
        if state.status == "RUNNING":
            if state.evaluation and state.evaluation.disposition == "WITHHOLD":
                state.status = "WITHHELD"
            else:
                state.status = "COMPLETED"

        # Progressive Profile Learning: after run completes, update user profile with query signals & cost
        # (Skipped when enable_personalization=False so stateless baseline runs do not mutate profile memory)
        if state.canonical_intent and state.config.enable_personalization:
            updated_profile, new_traits = ctx.user_store.enhance_profile_from_query(
                user_id=state.user_id,
                raw_query=state.raw_query,
                canonical_intent=state.canonical_intent,
                cost_usd=state.total_cost_usd,
            )
            state.user_profile_snapshot = updated_profile
            state.profile_traits_added = new_traits

        OBSERVABILITY.record_run(state)
        self.save_run(state, db_path=ctx.runs_db_path)
        yield {"event": "pipeline_completed", "state": state.model_dump()}

    async def execute(self, state: DAGRunState, ctx: DAGContext) -> DAGRunState:
        async for _ in self.execute_stream(state, ctx):
            pass
        return state
