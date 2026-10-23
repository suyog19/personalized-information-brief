"""Persistent accounting for distinct immutable approved Development allowances."""

import json
import math
import sqlite3
from collections.abc import Awaitable, Callable, Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any, cast

from pydantic import BaseModel

from pib.core.final_brief import fingerprint
from pib.evaluation.milestone import append_event
from pib.model.models import ModelRequest, ModelResponse
from pib.model.ports import ModelPort
from pib.model.schema import structured_schema

SCOPE = "cluster1-semantic-evaluation-2026-10-14"


class EvaluationStop(RuntimeError):
    """No further provider operation is authorized."""


class BriefEvaluationLedger:
    def __init__(
        self,
        path: Path,
        *,
        max_calls: int = 38,
        max_usd: float = 6,
        scope: str = SCOPE,
        max_output_tokens: int = 5000,
    ) -> None:
        if not 1 <= max_calls <= 38 or not math.isfinite(max_usd) or not 0 < max_usd <= 6:
            raise EvaluationStop("Allowance cannot exceed 38 calls or USD 6")
        if not scope.strip() or not 1 <= max_output_tokens <= 5000:
            raise EvaluationStop("Explicit scope and bounded output required")
        self.path = path
        self.max_output_tokens = max_output_tokens
        self.limits = {"scope": scope, "max_calls": max_calls, "max_micro_usd": int(max_usd * 1e6)}
        # Preserve the historical immutable allowance shape for default callers.
        if max_output_tokens != 5000:
            self.limits["max_output_tokens"] = max_output_tokens
        marker = path.with_suffix(".initialized")
        if marker.exists() != path.exists():
            raise EvaluationStop("Incomplete/lost allowance files; preserve and reconcile")
        path.parent.mkdir(parents=True, exist_ok=True)
        with self.connection() as cx:
            cx.execute("CREATE TABLE IF NOT EXISTS allowance(body TEXT NOT NULL)")
            cx.execute(
                "CREATE TABLE IF NOT EXISTS calls(ref TEXT PRIMARY KEY,digest TEXT NOT NULL,"
                "reservation INTEGER NOT NULL,amount INTEGER NOT NULL,status TEXT NOT NULL,"
                "receipt TEXT NOT NULL)"
            )
            row = cx.execute("SELECT body FROM allowance").fetchone()
            if row is None:
                if marker.exists():
                    raise EvaluationStop("Missing allowance identity; no reset permitted")
                cx.execute("INSERT INTO allowance VALUES(?)", (json.dumps(self.limits),))
            elif json.loads(row[0]) != self.limits:
                raise EvaluationStop("Existing immutable allowance differs")
        if not marker.exists():
            with marker.open("x", encoding="utf-8") as stream:
                stream.write(scope)

    @contextmanager
    def connection(self) -> Iterator[sqlite3.Connection]:
        cx = sqlite3.connect(self.path, timeout=10)
        try:
            cx.execute("PRAGMA synchronous=FULL")
            cx.execute("BEGIN IMMEDIATE")
            yield cx
            cx.commit()
        except BaseException:
            cx.rollback()
            raise
        finally:
            cx.close()

    def reserve(self, request: ModelRequest, output_type: type[BaseModel]) -> ModelResponse | None:
        schema = structured_schema(output_type)
        digest = fingerprint([request.model_dump(mode="json"), schema])
        bound = (
            len(request.instructions.encode())
            + len(request.input_json.encode())
            + len(json.dumps(schema).encode())
            + 1024
        )
        probe = request.operation_ref.startswith("briefing-dev-v0.3:probe:")
        if bound > (8000 if probe else 48000) or request.max_output_tokens > (
            min(1000, self.max_output_tokens) if probe else self.max_output_tokens
        ):
            raise EvaluationStop("Request exceeds approved per-call envelope")
        reservation = bound * 2 + request.max_output_tokens * 10
        with self.connection() as cx:
            old = cx.execute(
                "SELECT digest,status,receipt FROM calls WHERE ref=?", (request.operation_ref,)
            ).fetchone()
            if old:
                if old[0] != digest:
                    raise EvaluationStop("Operation identity reused with changed input/schema")
                if old[1] != "SUCCEEDED":
                    raise EvaluationStop("Failed/uncertain operation cannot be dispatched again")
                return ModelResponse.model_validate(json.loads(old[2])["response"])
            total, amount, pending = cx.execute(
                "SELECT count(*),coalesce(sum(amount),0),"
                "sum(status IN ('RESERVED','UNKNOWN','OVERRUN')) FROM calls"
            ).fetchone()
            case_prefix = request.operation_ref.rsplit(":", 2)[0]
            case_count = sum(
                ref.rsplit(":", 2)[0] == case_prefix
                for (ref,) in cx.execute("SELECT ref FROM calls")
            )
            probe_count = sum(":probe:" in ref for (ref,) in cx.execute("SELECT ref FROM calls"))
            if (
                pending
                or total >= self.limits["max_calls"]
                or amount + reservation > self.limits["max_micro_usd"]
                or (not probe and case_count >= 4)
                or (probe and probe_count >= 2)
            ):
                raise EvaluationStop("Call/cost/uncertain-charge allowance exhausted; no dispatch")
            receipt = {
                "request": request.model_dump(mode="json"),
                "schema_sha256": fingerprint(schema),
                "input_token_bound": bound,
                "model": "gpt-6-sol",
                "scope": self.limits["scope"],
            }
            cx.execute(
                "INSERT INTO calls VALUES(?,?,?,?,?,?)",
                (
                    request.operation_ref,
                    digest,
                    reservation,
                    reservation,
                    "RESERVED",
                    json.dumps(receipt),
                ),
            )
        return None

    def finish(
        self,
        request: ModelRequest,
        response: ModelResponse | None,
        metadata: dict[str, Any],
        error: str | None = None,
    ) -> None:
        usage = response.usage.model_dump() if response else metadata.get("usage") or {}
        incoming, outgoing = usage.get("input_tokens"), usage.get("output_tokens")
        with self.connection() as cx:
            row = cx.execute(
                "SELECT reservation,receipt,status FROM calls WHERE ref=?", (request.operation_ref,)
            ).fetchone()
            if row is None or row[2] != "RESERVED":
                raise EvaluationStop("Settlement lacks one reserved operation")
            receipt = json.loads(row[1])
            known = all(
                isinstance(v, int) and not isinstance(v, bool) and v >= 0
                for v in (incoming, outgoing)
            )
            amount = cast(int, incoming) * 2 + cast(int, outgoing) * 10 if known else row[0]
            if usage.get("cost_usd") is not None:
                cost = usage["cost_usd"]
                if not isinstance(cost, (int, float)) or not math.isfinite(cost) or cost < 0:
                    raise EvaluationStop("Invalid provider usage; reservation retained")
                amount = max(amount, math.ceil(cost * 1e6))
            status = ("SUCCEEDED" if response else "FAILED") if known else "UNKNOWN"
            if amount > row[0] or metadata.get("service_tier") not in (None, "default", "standard"):
                amount = max(amount, row[0])
                status = "OVERRUN"
            receipt.update(
                {
                    "response": response.model_dump(mode="json") if response else None,
                    "provider_metadata": metadata,
                    "error_code": error,
                }
            )
            cx.execute(
                "UPDATE calls SET amount=?,status=?,receipt=? WHERE ref=?",
                (amount, status, json.dumps(receipt), request.operation_ref),
            )
        if status in {"UNKNOWN", "OVERRUN"}:
            raise EvaluationStop("Unresolved charge or provider overrun preserved; stop dispatch")

    def summary(self) -> dict[str, Any]:
        with self.connection() as cx:
            rows = cx.execute("SELECT amount,status FROM calls").fetchall()
        return {
            **self.limits,
            "calls": len(rows),
            "exposure_usd": sum(r[0] for r in rows) / 1e6,
            "known_cost_usd": sum(r[0] for r in rows if r[1] in {"SUCCEEDED", "FAILED"}) / 1e6,
            "unresolved_exposure_usd": sum(
                r[0] for r in rows if r[1] not in {"SUCCEEDED", "FAILED"}
            )
            / 1e6,
        }


class AccountedBriefModel:
    def __init__(
        self,
        inner: ModelPort,
        ledger: BriefEvaluationLedger,
        events: Path,
        *,
        preflight: Callable[[], Awaitable[None]] | None = None,
    ) -> None:
        self.inner, self.ledger, self.events = inner, ledger, events
        self.preflight = preflight

    async def generate(self, request: ModelRequest, output_type: type[BaseModel]) -> ModelResponse:
        if self.preflight:
            await self.preflight()
        prior = self.ledger.reserve(request, output_type)
        if prior:
            return prior
        try:
            response = await self.inner.generate(request, output_type)
        except BaseException as error:
            metadata = getattr(self.inner, "last_response_metadata", {})
            code = getattr(getattr(error, "error", None), "code", "PROVIDER_OPERATION_INTERRUPTED")
            self.ledger.finish(request, None, metadata, code)
            raise
        self.ledger.finish(request, response, getattr(self.inner, "last_response_metadata", {}))
        append_event(
            self.events, {"operation_ref": request.operation_ref, "usage": self.ledger.summary()}
        )
        return response
