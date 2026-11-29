"""On-demand quality check of a published brief by an independent model.

Evaluation only: the judge reads the owner's published brief and the evidence frozen
with it, and records an opinion. It never changes, withholds or republishes the brief.
Money is controlled by the separately funded model port the caller supplies (its own
ledger and ceiling); this service reserves nothing, makes one attempt, and records
the provider-reported cost, or UNKNOWN when a dispatched call reports none.
"""

import asyncio
import contextlib
import hashlib
import json
from decimal import Decimal
from typing import Any, Protocol
from uuid import uuid4

from pydantic import ValidationError

from pib.application.models import ProductError
from pib.core.errors import ErrorCategory, PortError
from pib.identity.models import Principal
from pib.judge import core
from pib.model.binding import ModelBinding, model_binding
from pib.model.execution_trace import model_call_context
from pib.model.models import ModelRequest, ModelUsage
from pib.model.ports import ModelPort
from pib.model.wire_schema import accounting_schema_bytes

JUDGMENT_ID = "bjg_"
JUDGE_PROVIDER = "anthropic"
JUDGE_MODEL = "claude-opus-5-5"
MAX_OUTPUT_TOKENS = 16000
TYPICAL_OUTPUT_TOKENS = 5000
BYTES_PER_TOKEN = 3.5  # estimates shown to the owner only; never billing
MAX_INPUT_BYTES = 120_000
# Above the adapter's own 300 s HTTP timeout, so the provider's timeout (with its
# usage evidence) normally wins; this only bounds a stuck call.
JUDGE_TIMEOUT_SECONDS = 330
# Waiting for one of the process's two judge slots is bounded too, so a check that is
# genuinely still in progress never stays RUNNING longer than both limits together.
QUEUE_TIMEOUT_SECONDS = 330
# A RUNNING row older than this cannot belong to a live check (restart, crash or a
# failed settlement left it behind). The next check of that brief settles it as
# JUDGE_ABANDONED with an UNKNOWN cost instead of refusing as busy forever.
ABANDONED_AFTER_SECONDS = QUEUE_TIMEOUT_SECONDS + JUDGE_TIMEOUT_SECONDS + 120
MAX_HISTORY = 20
# Settlement for a check whose task was cancelled or failed unexpectedly. Whether the
# provider call was sent is not known, so the cost is UNKNOWN, never assumed zero.
INTERRUPTED = {
    "status": "FAILED",
    "failure_code": "JUDGE_INTERRUPTED",
    "model_calls": 1,
    "cost_status": "UNKNOWN",
    "cost_usd": None,
}
NOT_DISPATCHED = {
    ErrorCategory.AUTHORIZATION_DENIED,
    ErrorCategory.RESOURCE_LIMIT_REACHED,
    ErrorCategory.VERSION_INCOMPATIBLE,
}
FAILURES = {
    ErrorCategory.AUTHORIZATION_DENIED: "JUDGE_UNAVAILABLE",
    ErrorCategory.VERSION_INCOMPATIBLE: "JUDGE_UNAVAILABLE",
    ErrorCategory.MODEL_UNAVAILABLE: "JUDGE_UNAVAILABLE",
    ErrorCategory.RESOURCE_LIMIT_REACHED: "JUDGE_ALLOWANCE_EXHAUSTED",
    ErrorCategory.TIMEOUT: "JUDGE_TIMEOUT",
    ErrorCategory.INVALID_STRUCTURED_OUTPUT: "JUDGE_ANSWER_INVALID",
}


class BriefJudgeStore(Protocol):
    async def admit(
        self,
        principal: Principal,
        record: dict[str, Any],
        *,
        abandon_after_seconds: int | None = None,
    ) -> bool: ...
    async def complete(
        self, principal: Principal, judgment_id: str, result: dict[str, Any]
    ) -> None: ...
    async def list(
        self, principal: Principal, tracking_id: str, brief_ref: str, limit: int = 20
    ) -> list[dict[str, Any]]: ...


class BriefEvidence(Protocol):
    async def evaluation_record(
        self, principal: Principal, identity: str, brief_ref: str
    ) -> dict[str, Any]: ...


class RunEvents(Protocol):
    async def events(self, principal: Principal, run_ref: str) -> Any: ...
    async def observations(self, principal: Principal, run_ref: str) -> Any: ...


def _text_of(observation: Any) -> str | None:
    value = (
        observation.get("excerpt")
        if isinstance(observation, dict)
        else getattr(observation, "excerpt", None)
    )
    return value if isinstance(value, str) and value.strip() else None


def _ref_of(observation: Any) -> str | None:
    if isinstance(observation, dict):
        return observation.get("observation_ref")
    return getattr(observation, "observation_ref", None)


class JudgeBudget(Protocol):
    async def status(self) -> dict[str, Any] | None: ...
    async def add(self, usd: float) -> dict[str, Any]: ...


class IntentVersions(Protocol):
    async def get_version(
        self, principal: Principal, conversation_id: str, version: int
    ) -> Any: ...


def _dispatched(error: PortError) -> bool:
    evidence = error.error.model_execution
    if evidence is not None:
        return evidence.phase != "BEFORE_DISPATCH"
    return error.error.category not in NOT_DISPATCHED


def _money(value: Any) -> str | None:
    return None if value is None else format(Decimal(str(value)).quantize(Decimal("0.0001")), "f")


def judgment_view(row: dict[str, Any]) -> dict[str, Any]:
    """Owner projection; validation errors stay visible so an INVALID check is honest."""

    def at(value: Any) -> str | None:
        return str(value.isoformat()) if hasattr(value, "isoformat") else value and str(value)

    return {
        "id": row["judgment_id"],
        "brief_id": row["brief_ref"],
        "status": row["status"],
        "failure_code": row["failure_code"],
        "rubric_version": row["rubric_version"],
        "model": row["model_id"],
        "assessment": row["assessment"],
        "validation_errors": list(row["validation_errors"] or ()),
        "cost_status": row["cost_status"],
        "cost_usd": _money(row["cost_usd"]),
        "started_at": at(row["started_at"]),
        "completed_at": at(row["completed_at"]),
    }


class BriefJudge:
    def __init__(
        self,
        briefs: BriefEvidence,
        runs: RunEvents,
        intents: IntentVersions,
        store: BriefJudgeStore,
        model: ModelPort | None,
        *,
        input_price_usd: float,
        output_price_usd: float,
        model_id: str = JUDGE_MODEL,
        unavailable_reason: str | None = None,
        budget: JudgeBudget | None = None,
    ) -> None:
        # SIMULATED: no AI by design. Budget states are checked per request.
        self.unavailable_reason = None if model is not None else unavailable_reason or "NOT_ENABLED"
        self.budget = budget
        self.briefs, self.runs, self.intents, self.store = briefs, runs, intents, store
        self.model = model
        self.model_id = model_id
        self.input_price = input_price_usd
        self.output_price = output_price_usd
        self._in_flight = asyncio.Semaphore(2)

    @property
    def available(self) -> bool:
        return self.model is not None and self.input_price > 0 and self.output_price > 0

    async def _case(
        self, principal: Principal, identity: str, brief_ref: str
    ) -> tuple[dict[str, Any], dict[str, Any]]:
        record = await self.briefs.evaluation_record(principal, identity, brief_ref)
        try:
            events = list(await self.runs.events(principal, record["run_ref"]) or ())
        except PortError:
            events = []  # The judge then sees no retrieval record; the brief is unaffected.
        # A published brief keeps its source list but deliberately not the page text;
        # the text lives with the run's retained observations while their permit lasts.
        try:
            retained = {
                _ref_of(o): _text_of(o)
                for o in await self.runs.observations(principal, record["run_ref"]) or ()
            }
        except PortError:
            retained = {}
        observations = [
            o | {"excerpt": retained.get(o["observation_ref"]) or _text_of(o) or ""}
            for o in record["observations"]
        ]
        intent = await self.intents.get_version(
            principal, record["conversation_id"], record["intent"]["canonical_version"]
        )
        payload = (
            intent.semantic_payload.model_dump(mode="json")
            if intent is not None and intent.canonical_ref == record["intent"]["canonical_ref"]
            else None
        )
        run = {
            "final_brief_status": "PUBLISHED",
            "publication": {"disposition": "PUBLISHED", "reason": "Published brief."},
            "observations": observations,
            "events": events,
            "briefing": None,
        }
        brief = {"published_at": record["published_at"], "content": record["content"]}
        return record, core.build_case(payload, run, brief)

    def _request(self, judgment_id: str, case: dict[str, Any]) -> ModelRequest:
        serialized = json.dumps(core.judge_input(case), ensure_ascii=False, separators=(",", ":"))
        if len(serialized.encode("utf-8")) > MAX_INPUT_BYTES:
            raise ProductError("JUDGE_INPUT_TOO_LARGE")
        return ModelRequest(
            operation_ref="brief-judge:" + judgment_id,
            instructions=core.instructions(),
            input_json=serialized,
            prompt_version=core.JUDGE_PROMPT_VERSION,
            output_schema_version=core.JUDGE_SCHEMA_VERSION,
            max_output_tokens=MAX_OUTPUT_TOKENS,
        )

    def _estimate(self, request: ModelRequest) -> dict[str, str]:
        incoming = (
            len(request.instructions.encode())
            + len(request.input_json.encode())
            + accounting_schema_bytes(core.JudgeAssessment, JUDGE_PROVIDER)
            + 2048
        )
        typical = incoming / BYTES_PER_TOKEN * self.input_price + (
            TYPICAL_OUTPUT_TOKENS * self.output_price
        )
        reserve = incoming * self.input_price + MAX_OUTPUT_TOKENS * self.output_price
        return {"typical_usd": _money(typical) or "0", "max_usd": _money(reserve) or "0"}

    async def _readiness(
        self, estimate: dict[str, str]
    ) -> tuple[str | None, dict[str, Any] | None]:
        """Why a check cannot start now (None = it can), and the budget it would draw on."""
        if not self.available:
            return self.unavailable_reason or "NOT_ENABLED", None
        if self.budget is None:
            return None, None  # Funded elsewhere (tests and non-demo composition).
        status = await self.budget.status()
        if status is None:
            return "NOT_ENABLED", None
        status = status | {
            "checks_left": int(
                Decimal(str(status["remaining_usd"])) // Decimal(estimate["max_usd"])
            )
            if Decimal(estimate["max_usd"]) > 0
            else 0
        }
        low = Decimal(str(status["remaining_usd"])) < Decimal(estimate["max_usd"])
        return ("ALLOWANCE_LOW" if low else None), status

    async def overview(self, principal: Principal, identity: str, brief_ref: str) -> dict[str, Any]:
        """Everything the Quality check tab needs: readiness, budget, estimate and history."""
        _, case = await self._case(principal, identity, brief_ref)
        rows = await self.store.list(principal, identity, brief_ref, MAX_HISTORY)
        estimate = self._estimate(self._request(JUDGMENT_ID + "0" * 32, case))
        reason, budget = await self._readiness(estimate)
        return {
            "available": reason is None,
            "unavailable_reason": reason,
            "budget": budget,
            "can_add_budget": self.budget is not None
            and self.available
            and "ADMIN" in principal.roles,
            "model": self.model_id,
            "rubric_version": core.RUBRIC_VERSION,
            "estimate": estimate,
            "findings": len(core.findings_of(case)),
            "sources": len(case["sources_read"]),
            # Grounding and citations can only be checked against sources with text.
            "sources_with_text": sum(bool(s["excerpt"]) for s in case["sources_read"]),
            "judgments": [judgment_view(r) for r in rows],
        }

    async def add_budget(self, principal: Principal, usd: float) -> dict[str, Any]:
        """Academic Demo owner exception: an Admin tops up the judge's own budget."""
        if self.budget is None or not self.available:
            raise ProductError("JUDGE_UNAVAILABLE")
        if "ADMIN" not in principal.roles:
            raise ProductError("NOT_FOUND")
        return await self.budget.add(usd)

    async def run(self, principal: Principal, identity: str, brief_ref: str) -> dict[str, Any]:
        if not self.available:
            raise ProductError("JUDGE_UNAVAILABLE")
        record, case = await self._case(principal, identity, brief_ref)
        judgment_id = JUDGMENT_ID + uuid4().hex
        request = self._request(judgment_id, case)
        reason, _ = await self._readiness(self._estimate(request))
        if reason is not None:
            raise ProductError(
                "JUDGE_ALLOWANCE_LOW" if reason == "ALLOWANCE_LOW" else "JUDGE_UNAVAILABLE"
            )
        admitted = await self.store.admit(
            principal,
            {
                "judgment_id": judgment_id,
                "tracking_id": identity,
                "brief_ref": brief_ref,
                "run_ref": record["run_ref"],
                "rubric_version": core.RUBRIC_VERSION,
                "prompt_version": core.JUDGE_PROMPT_VERSION,
                "model_provider": JUDGE_PROVIDER,
                "model_id": self.model_id,
                "input_sha256": hashlib.sha256(request.input_json.encode()).hexdigest(),
                "reserved_usd": self._estimate(request)["max_usd"],
            },
            abandon_after_seconds=ABANDONED_AFTER_SECONDS,
        )
        if not admitted:
            raise ProductError("JUDGE_BUSY")
        try:
            result = await self._judge(request, case)
        except BaseException:
            # Cancellation or an unexpected error must not leave the row RUNNING, which
            # would block every later check of this brief. Shield the settlement from a
            # repeated cancellation; if it still fails, admission reclaims the row later.
            with contextlib.suppress(BaseException):
                await asyncio.shield(self.store.complete(principal, judgment_id, INTERRUPTED))
            raise
        await self.store.complete(principal, judgment_id, result)
        rows = await self.store.list(principal, identity, brief_ref, MAX_HISTORY)
        return next(judgment_view(r) for r in rows if r["judgment_id"] == judgment_id)

    async def _judge(self, request: ModelRequest, case: dict[str, Any]) -> dict[str, Any]:
        assert self.model is not None
        binding = ModelBinding(JUDGE_PROVIDER, self.model_id, self.input_price, self.output_price)
        usage: ModelUsage | None = None
        dispatched = False
        try:
            async with asyncio.timeout(QUEUE_TIMEOUT_SECONDS):
                await self._in_flight.acquire()
        except TimeoutError:
            return self._failed("JUDGE_QUEUE_TIMEOUT", False, None)
        try:
            try:
                with model_binding(binding), model_call_context(request):
                    response = await asyncio.wait_for(
                        self.model.generate(request, core.JudgeAssessment),
                        JUDGE_TIMEOUT_SECONDS,
                    )
            finally:
                self._in_flight.release()
            dispatched, usage = True, response.usage
            assessment = core.JudgeAssessment.model_validate(response.output)
        except PortError as error:
            dispatched = _dispatched(error)
            evidence = error.error.model_execution
            if evidence is not None and evidence.cost_usd is not None:
                usage = ModelUsage(
                    input_tokens=evidence.input_tokens,
                    output_tokens=evidence.output_tokens,
                    cost_usd=evidence.cost_usd,
                )
            return self._failed(
                FAILURES.get(error.error.category, "JUDGE_FAILED"), dispatched, usage
            )
        except TimeoutError:
            return self._failed("JUDGE_TIMEOUT", True, None)
        except ValidationError:
            return self._failed("JUDGE_ANSWER_INVALID", dispatched, usage)
        errors = core.assessment_errors(assessment, case)
        return {
            "status": "INVALID" if errors else "COMPLETED",
            "assessment": assessment.model_dump(mode="json"),
            "validation_errors": errors,
            **self._cost(dispatched, usage),
        }

    def _failed(self, code: str, dispatched: bool, usage: ModelUsage | None) -> dict[str, Any]:
        return {"status": "FAILED", "failure_code": code, **self._cost(dispatched, usage)}

    def _cost(self, dispatched: bool, usage: ModelUsage | None) -> dict[str, Any]:
        if not dispatched:
            return {"model_calls": 0, "cost_status": "NONE", "cost_usd": Decimal(0)}
        cost = usage.cost_usd if usage is not None else None
        tokens = (usage.input_tokens, usage.output_tokens) if usage is not None else (None, None)
        if cost is None and tokens[0] is not None and tokens[1] is not None:
            cost = tokens[0] * self.input_price + tokens[1] * self.output_price
        if cost is None:
            return {"model_calls": 1, "cost_status": "UNKNOWN", "cost_usd": None}
        return {"model_calls": 1, "cost_status": "KNOWN", "cost_usd": Decimal(str(round(cost, 8)))}
