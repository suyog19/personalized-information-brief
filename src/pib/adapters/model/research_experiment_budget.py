"""Persistent aggregate allowance for the explicitly authorized local experiment.

SQLite is a content-free local allocation ledger, not PII domain persistence or a
second execution engine. Runtime still owns operation replay, retries and recovery.
Every failed/ambiguous dispatch keeps its maximum exposure. No reset/replenish API.
"""

import json
import math
import sqlite3
from pathlib import Path
from typing import Any

from pydantic import BaseModel

from pib.core.errors import ErrorCategory
from pib.model.models import ModelRequest, ModelResponse
from pib.model.ports import ModelPort
from pib.model.schema import structured_schema
from pib.runtime.policy import fail, fingerprint
from pib.tools.models import ToolRequest, ToolResponse
from pib.tools.ports import ToolProvider


class ExperimentBudget:
    def __init__(self, path: Path, phase: str) -> None:
        if not path.is_file() or phase not in {"development", "validation", "browser"}:
            raise ValueError("Existing explicitly approved experiment ledger required")
        self.path, self.phase = path, phase

    @staticmethod
    def initialize(path: Path) -> None:
        """One-time, exclusive creation for the 2026-10-09 $2 authorization only."""
        path.parent.mkdir(parents=True, exist_ok=True)
        # Exclusive creation prevents silently resetting an exhausted allowance.
        with path.open("xb"):
            pass
        with sqlite3.connect(path) as cx:
            cx.executescript("""
                CREATE TABLE policy(approval TEXT NOT NULL, ceiling REAL NOT NULL);
                INSERT INTO policy VALUES('user-handoff-2026-10-09-cumulative-USD2', 2.0);
                CREATE TABLE allocation(phase TEXT PRIMARY KEY, ceiling REAL NOT NULL);
                INSERT INTO allocation VALUES('prior',0.021),('development',0.979),
                                             ('validation',0.4),('browser',0.6);
                CREATE TABLE calls(operation_hash TEXT PRIMARY KEY, fingerprint TEXT NOT NULL,
                    phase TEXT NOT NULL, kind TEXT NOT NULL, status TEXT NOT NULL,
                    reserved REAL NOT NULL, charged REAL NOT NULL, metadata TEXT NOT NULL);
                INSERT INTO calls VALUES('prior-exa-2026-10-09','historical','prior',
                    'search','COMPLETED',0.021,0.021,
                    '{"searches":3,"billing":"unverified","basis":"configured_tariff"}');
            """)

    def reserve(self, operation_ref: str, request_hash: str, kind: str, maximum: float) -> str:
        if not math.isfinite(maximum) or maximum < 0:
            raise ValueError("Finite worst-case tariff required")
        key = fingerprint(operation_ref)
        with sqlite3.connect(self.path, timeout=10) as cx:
            cx.execute("BEGIN IMMEDIATE")
            if cx.execute("SELECT 1 FROM calls WHERE operation_hash=?", (key,)).fetchone():
                # Completed Runtime operations replay above this provider wrapper.
                # A second dispatch is never justified by aggregate ledger success.
                raise fail(
                    ErrorCategory.INVALID_OPERATION, "EXPERIMENT_OPERATION_ALREADY_DISPATCHED"
                )
            policy = cx.execute("SELECT approval,ceiling FROM policy").fetchone()
            phase_limit = cx.execute(
                "SELECT ceiling FROM allocation WHERE phase=?", (self.phase,)
            ).fetchone()
            total = cx.execute("SELECT coalesce(sum(charged),0) FROM calls").fetchone()[0]
            phase_total = cx.execute(
                "SELECT coalesce(sum(charged),0) FROM calls WHERE phase=?", (self.phase,)
            ).fetchone()[0]
            if (
                not policy
                or not policy[0]
                or not phase_limit
                or total + maximum > policy[1]
                or phase_total + maximum > phase_limit[0]
            ):
                raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "EXPERIMENT_AGGREGATE_CEILING")
            cx.execute(
                "INSERT INTO calls VALUES(?,?,?,?,?,?,?,?)",
                (key, request_hash, self.phase, kind, "STARTED", maximum, maximum, "{}"),
            )
        return key

    def settle(self, key: str, cost: float, metadata: dict[str, Any]) -> None:
        with sqlite3.connect(self.path, timeout=10) as cx:
            cx.execute("BEGIN IMMEDIATE")
            row = cx.execute(
                "SELECT reserved,status FROM calls WHERE operation_hash=?", (key,)
            ).fetchone()
            if not row or row[1] != "STARTED" or not math.isfinite(cost) or cost < 0:
                raise ValueError("Invalid experiment settlement")
            if cost > row[0]:
                raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "EXPERIMENT_TARIFF_EXCEEDED")
            cx.execute(
                "UPDATE calls SET status='COMPLETED',charged=?,metadata=? WHERE operation_hash=?",
                (cost, json.dumps(metadata, allow_nan=False), key),
            )

    def report(self) -> dict[str, Any]:
        with sqlite3.connect(self.path) as cx:
            cx.row_factory = sqlite3.Row
            calls = [dict(row) for row in cx.execute("SELECT * FROM calls ORDER BY rowid")]
            ceiling = cx.execute("SELECT ceiling FROM policy").fetchone()[0]
            allocations = dict(cx.execute("SELECT phase,ceiling FROM allocation"))
        charged = sum(call["charged"] for call in calls)
        outstanding = sum(call["reserved"] for call in calls if call["status"] == "STARTED")
        for call in calls:
            call["metadata"] = json.loads(call["metadata"])
        return {
            "ceiling_usd": ceiling,
            "allocations_usd": allocations,
            "estimated_settled_usd": charged - outstanding,
            "outstanding_reservations_usd": outstanding,
            "remaining_authorization_usd": ceiling - charged,
            "actual_provider_billing": "unverified",
            "calls": calls,
        }


class ExperimentModel:
    def __init__(
        self, provider: ModelPort, budget: ExperimentBudget, input_price: float, output_price: float
    ) -> None:
        if min(input_price, output_price) <= 0:
            raise ValueError("Verified positive model tariffs required")
        self.provider, self.budget = provider, budget
        self.input_price, self.output_price = input_price, output_price

    async def generate(self, request: ModelRequest, output_type: type[BaseModel]) -> ModelResponse:
        maximum = (
            len(request.instructions.encode())
            + len(request.input_json.encode())
            + len(json.dumps(structured_schema(output_type)).encode())
            + 1024
        ) * self.input_price + request.max_output_tokens * self.output_price
        key = self.budget.reserve(
            request.operation_ref,
            fingerprint([request.model_dump(mode="json"), structured_schema(output_type)]),
            "review" if request.prompt_version.startswith("research-fidelity") else "model",
            maximum,
        )
        response = await self.provider.generate(request, output_type)
        usage = response.usage
        cost = maximum
        if usage.input_tokens is not None and usage.output_tokens is not None:
            reported_cost = usage.cost_usd
            if reported_cost is None:
                cost = (
                    usage.input_tokens * self.input_price + usage.output_tokens * self.output_price
                )
            else:
                cost = reported_cost
        self.budget.settle(
            key,
            cost,
            {
                "input_tokens": usage.input_tokens,
                "output_tokens": usage.output_tokens,
                "provider_response_ref": response.provider_response_ref,
                "model": response.model,
                "basis": "provider_cost" if usage.cost_usd is not None else "configured_tariff",
            },
        )
        return response


class ExperimentTool:
    def __init__(self, provider: ToolProvider, budget: ExperimentBudget, maximum: float) -> None:
        self.provider, self.budget, self.maximum = provider, budget, maximum

    async def execute(self, request: ToolRequest) -> ToolResponse:
        key = self.budget.reserve(
            request.operation_ref,
            fingerprint(request.model_dump(mode="json")),
            "search" if request.tool_name == "public_search" else "inspection",
            self.maximum,
        )
        response = await self.provider.execute(request)
        self.budget.settle(
            key,
            response.cost_usd,
            {
                "provider_response_ref": response.provider_response_ref,
                "error_code": response.error.code if response.error else None,
                "basis": "configured_tariff",
                "provider_reported_estimate_usd": response.content.get(
                    "provider_reported_estimate_usd"
                ),
            },
        )
        return response
