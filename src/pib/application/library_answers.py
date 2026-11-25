"""Ask My Knowledge: cited answers from the owner's own Library.

Flow: search the owner's passages (free) -> writer drafts cited sentences -> an
independent checker judges each sentence -> deterministic verification keeps only
sentences with verbatim support -> the answer, or an honest NOT_FOUND, is stored.

Model calls go through the application's existing model port, so the existing
funding ceiling, ledger and uncertain-charge handling apply unchanged; this module
creates no allowance and settles nothing. Without a usable model the answer fails
visibly as MODEL_UNAVAILABLE and the matching passages are still shown.
"""

import asyncio
import json
import time
from collections.abc import Callable
from decimal import Decimal
from typing import Any, TypeVar
from uuid import uuid4

from pydantic import BaseModel, ValidationError

from pib.application.library import (
    COLLECTION_ID,
    DOCUMENT_ID,
    MAX_SEARCH_DOCUMENTS,
    LibraryService,
    clean_text,
)
from pib.application.models import ProductError
from pib.core.errors import ErrorCategory, PortError
from pib.identity.models import Principal
from pib.library.answer import (
    CHECKER_INSTRUCTIONS,
    CHECKER_SCHEMA,
    CHECKER_VERSION,
    MAX_CHECKER_OUTPUT_TOKENS,
    MAX_PASSAGES,
    MAX_WRITER_OUTPUT_TOKENS,
    WRITER_INSTRUCTIONS,
    WRITER_SCHEMA,
    WRITER_VERSION,
    AnswerCheck,
    AnswerDraft,
    Passage,
    VerifiedAnswer,
    checker_input,
    location,
    verify,
    writer_input,
)
from pib.library.context import CONTEXT_VERSION
from pib.library.models import LibraryConflict
from pib.library.ports import LibraryRepository
from pib.library.search import SEARCH_VERSION
from pib.model.binding import ModelBinding, current_binding, model_binding
from pib.model.execution_trace import (
    ExecutionTraceService,
    Invocation,
    invocation_context,
    model_call_context,
)
from pib.model.models import ModelRequest, ModelResponse, ModelUsage
from pib.model.ports import ModelPort
from pib.model.wire_schema import accounting_schema_bytes
from pib.observability.models import TelemetryEvent
from pib.observability.ports import TelemetryPort

T = TypeVar("T", bound=BaseModel)
ANSWER_ID = "ans_"
MAX_QUESTION_CHARACTERS = 2000
MAX_CONCURRENT_ANSWERS = 4
ANSWER_TIMEOUT_SECONDS = 150
MAX_INPUT_BYTES = 65536
# Refusals that happen before any provider dispatch cannot have charged anything.
NOT_DISPATCHED = {
    ErrorCategory.AUTHORIZATION_DENIED,
    ErrorCategory.RESOURCE_LIMIT_REACHED,
    ErrorCategory.VERSION_INCOMPATIBLE,
}
FAILURES = {
    ErrorCategory.AUTHORIZATION_DENIED: "MODEL_UNAVAILABLE",
    ErrorCategory.VERSION_INCOMPATIBLE: "MODEL_UNAVAILABLE",
    ErrorCategory.MODEL_UNAVAILABLE: "MODEL_UNAVAILABLE",
    ErrorCategory.RESOURCE_LIMIT_REACHED: "ANSWER_BUDGET_EXHAUSTED",
    ErrorCategory.TIMEOUT: "ANSWER_TIMEOUT",
    ErrorCategory.INVALID_STRUCTURED_OUTPUT: "ANSWER_INVALID",
}
# A simulated-providers demo has no AI by design; say so instead of "failed".
UNAVAILABLE_CODES = {"SIMULATED_MODEL_CAPABILITY_UNAVAILABLE"}


class _CallFailed(Exception):
    def __init__(self, code: str) -> None:
        self.code = code


def _dispatched(error: PortError) -> bool:
    evidence = error.error.model_execution
    if evidence is not None:
        return evidence.phase != "BEFORE_DISPATCH"
    return error.error.category not in NOT_DISPATCHED


def _time(value: Any) -> str | None:
    return value.isoformat() if value is not None else None


def answer_view(row: dict[str, Any], citations: list[dict[str, Any]]) -> dict[str, Any]:
    """Citations whose document was deleted are gone (cascade): shown as deleted."""
    present = {c["citation_no"]: c for c in citations}
    numbers = sorted({n for s in row["sentences"] for n in s["citations"]})
    return {
        "id": row["answer_id"],
        "question": row["question"],
        "outcome": row["outcome"],
        "failure_code": row["failure_code"],
        "answer": row["answer_text"],
        "sentences": [
            {"text": s["text"], "citations": list(s["citations"])} for s in row["sentences"]
        ],
        "unanswered_part": row["unanswered_part"],
        "citations": [
            {
                "number": n,
                "deleted": False,
                "document_id": present[n]["document_id"],
                "title": present[n]["title"],
                "version": present[n]["version"],
                "passage": present[n]["chunk_no"],
                "locator": present[n]["locator"],
                "location": location(present[n]["locator"]),
                "quote": present[n]["quote"],
            }
            if n in present
            else {"number": n, "deleted": True}
            for n in numbers
        ],
        "removed_sentences": row["removed_sentences"],
        # What the independent check removed and why (empty for older answers).
        "removed": [{"text": r["text"], "reason": r["reason"]} for r in row.get("removed") or []],
        "previous_answer_id": row["previous_answer_id"],
        "scope": row["scope"],
        "model": {"provider": row["model_provider"], "model": row["model_id"]},
        "cost": {
            "status": row["cost_status"],
            "usd": float(row["cost_usd"]) if row["cost_usd"] is not None else None,
            "input_tokens": row["input_tokens"],
            "output_tokens": row["output_tokens"],
            "model_calls": row["model_calls"],
        },
        "versions": {
            "writer": row["prompt_version"],
            "checker": row["checker_version"],
            "search": row["retrieval_version"],
        },
        "created_at": _time(row["created_at"]),
    }


class LibraryAnswers:
    def __init__(
        self,
        repository: LibraryRepository,
        library: LibraryService,
        model: ModelPort | None,
        telemetry: TelemetryPort,
        *,
        configuration_version: str = "",
        input_token_price_usd: float = 0,
        output_token_price_usd: float = 0,
        trace_service: ExecutionTraceService | None = None,
        wallet: Callable[[], dict[str, Any] | None] | None = None,
    ) -> None:
        self.repository = repository
        self.library = library
        self.wallet = wallet
        self.model = model
        self.telemetry = telemetry
        self.configuration_version = configuration_version
        self.input_price = input_token_price_usd
        self.output_price = output_token_price_usd
        self.trace_service = trace_service
        self._slots = asyncio.Semaphore(MAX_CONCURRENT_ANSWERS)

    # ---- reads -------------------------------------------------------------
    async def history(self, principal: Principal) -> dict[str, Any]:
        return {
            "answers": [
                {
                    "id": r["answer_id"],
                    "question": r["question"],
                    "outcome": r["outcome"],
                    "scope": r.get("scope") or {},
                    "created_at": _time(r["created_at"]),
                }
                for r in await self.repository.answers(principal)
            ]
        }

    async def read(self, principal: Principal, answer_id: str) -> dict[str, Any]:
        found = await self.repository.answer(principal, answer_id)
        if found is None:
            raise ProductError("NOT_FOUND")
        return answer_view(*found)

    async def delete(self, principal: Principal, answer_id: str) -> dict[str, Any]:
        if not await self.repository.delete_answer(principal, answer_id):
            raise ProductError("NOT_FOUND")
        return {"deleted": True, "id": answer_id}

    # ---- ask ---------------------------------------------------------------
    def _request(self, body: dict[str, Any]) -> tuple[str, dict[str, Any], str | None]:
        allowed = {"question", "collection_id", "document_ids", "previous_answer_id"}
        if "question" not in body or not set(body) <= allowed:
            raise ProductError("INVALID_REQUEST")
        question = clean_text(body["question"], MAX_QUESTION_CHARACTERS)
        scope: dict[str, Any] = {}
        collection_id = body.get("collection_id")
        if collection_id is not None:
            if not isinstance(collection_id, str) or not COLLECTION_ID.fullmatch(collection_id):
                raise ProductError("INVALID_REQUEST")
            scope["collection_id"] = collection_id
        document_ids = body.get("document_ids")
        if document_ids is not None:
            if (
                not isinstance(document_ids, list)
                or not 1 <= len(document_ids) <= MAX_SEARCH_DOCUMENTS
                or not all(isinstance(d, str) and DOCUMENT_ID.fullmatch(d) for d in document_ids)
                or len(set(document_ids)) != len(document_ids)
            ):
                raise ProductError("INVALID_REQUEST")
            scope["document_ids"] = document_ids
        previous = body.get("previous_answer_id")
        if previous is not None and (
            not isinstance(previous, str)
            or not previous.startswith(ANSWER_ID)
            or len(previous) != len(ANSWER_ID) + 32
        ):
            raise ProductError("INVALID_REQUEST")
        return question, scope, previous

    async def ask(self, principal: Principal, body: dict[str, Any]) -> dict[str, Any]:
        question, scope, previous_id = self._request(body)
        previous: dict[str, str] | None = None
        if previous_id is not None:
            found = await self.repository.answer(principal, previous_id)
            if found is None:
                raise ProductError("NOT_FOUND")
            row = found[0]
            previous = {"question": row["question"], "answer": row["answer_text"] or ""}
        if self._slots.locked():
            raise ProductError("LIBRARY_BUSY")
        async with self._slots:
            return await self._ask(principal, question, scope, previous, previous_id)

    async def _ask(
        self,
        principal: Principal,
        question: str,
        scope: dict[str, Any],
        previous: dict[str, str] | None,
        previous_id: str | None,
    ) -> dict[str, Any]:
        started = time.monotonic()
        answer_id = ANSWER_ID + uuid4().hex
        # A follow-up is searched together with the question it follows.
        query = question if previous is None else previous["question"] + " " + question
        found = await self.library.search(
            principal, {"query": query[:1000], "limit": MAX_PASSAGES, **scope}
        )
        # Each found passage reaches the writer with its neighbours in the same section.
        passages = [
            Passage(
                number,
                hit["document_id"],
                hit["title"],
                hit["version"],
                hit["passage"],
                hit["text"],
                hit["locator"],
                hit["parts"],
            )
            for number, hit in enumerate(
                await self.library.context(principal, found["results"], MAX_PASSAGES), 1
            )
        ]
        record: dict[str, Any] = {
            "answer_id": answer_id,
            "question": question,
            "previous_answer_id": previous_id,
            "scope": scope,
            "prompt_version": WRITER_VERSION,
            "checker_version": None,
            "retrieval_version": f"{SEARCH_VERSION}+{CONTEXT_VERSION}",
            "model_provider": None,
            "model_id": None,
            "outcome": "NOT_FOUND",
            "failure_code": None,
            "answer_text": None,
            "sentences": [],
            "unanswered_part": None,
            "removed_sentences": 0,
            "removed": [],
            "citations": [],
        }
        usage: list[ModelUsage | None] = []
        removal: dict[str, int] = {}
        admitted = False
        if passages:
            try:
                if self.model is not None:
                    # The answer's worst case must fit under the Library limit
                    # before any model call; the shared ledger then applies too.
                    reserved = self._reservation(question, passages, previous)
                    admitted = await self.repository.admit_answer(answer_id, 2, reserved)
                    if not admitted:
                        raise _CallFailed("ANSWER_LIMIT_REACHED")
                async with asyncio.timeout(ANSWER_TIMEOUT_SECONDS):
                    verified, draft = await self._generate(
                        principal, answer_id, question, passages, previous, record, usage
                    )
                if verified is not None and verified.sentences:
                    record.update(
                        outcome="ANSWERED",
                        answer_text=" ".join(text for text, _ in verified.sentences),
                        sentences=[
                            {"text": text, "citations": numbers}
                            for text, numbers in verified.sentences
                        ],
                        unanswered_part=draft.unanswered_part if draft else None,
                        citations=verified.citations,
                    )
                if verified is not None:
                    record["removed_sentences"] = verified.removed
                    record["removed"] = verified.removed_sentences
                    removal = verified.removal_reasons
            except _CallFailed as failure:
                record.update(outcome="FAILED", failure_code=failure.code)
            except TimeoutError:
                record.update(outcome="FAILED", failure_code="ANSWER_TIMEOUT")
                usage.append(None)  # an interrupted call may have been charged
        calls = len(usage)
        known = [u for u in usage if u is not None]
        cost = self._cost(known)
        record.update(
            model_calls=calls,
            input_tokens=sum(u.input_tokens or 0 for u in known) if known else None,
            output_tokens=sum(u.output_tokens or 0 for u in known) if known else None,
            cost_usd=Decimal(str(round(cost, 8))) if cost is not None else None,
            cost_status="NONE"
            if calls == 0
            else "KNOWN"
            if cost is not None and len(known) == calls
            else "UNKNOWN",
        )
        await self.repository.save_answer(principal, record)
        if admitted:
            await self.repository.settle_answer(
                answer_id,
                known=record["cost_status"] != "UNKNOWN",
                calls=calls,
                usd=record["cost_usd"] or Decimal(0),
            )
        self._report(answer_id, record, len(passages), removal, started)
        stored = await self.repository.answer(principal, answer_id)
        view = answer_view(*stored) if stored else {"id": answer_id, "outcome": record["outcome"]}
        # The closest passages are always returned: the honest fallback when the
        # answer is NOT_FOUND or the model is unavailable, and context otherwise.
        view["closest"] = found["results"]
        view["searched_documents"] = found["searched_documents"]
        view["processing_documents"] = found["processing_documents"]
        return view

    def _reservation(
        self, question: str, passages: list[Passage], previous: dict[str, str] | None
    ) -> Decimal:
        """Largest amount the writer and checker calls could cost (bytes as tokens)."""
        if not (self.input_price > 0 and self.output_price > 0):
            raise _CallFailed("ANSWER_UNPRICED")
        provider = self.configuration_version.partition(":")[0]
        writer = json.dumps(
            writer_input(question, passages, previous), ensure_ascii=False, separators=(",", ":")
        )
        incoming = (
            len(WRITER_INSTRUCTIONS.encode())
            + len(writer.encode())
            + accounting_schema_bytes(AnswerDraft, provider)
            + len(CHECKER_INSTRUCTIONS.encode())
            + MAX_INPUT_BYTES
            + accounting_schema_bytes(AnswerCheck, provider)
            + 2 * 1024
        )
        outgoing = MAX_WRITER_OUTPUT_TOKENS + MAX_CHECKER_OUTPUT_TOKENS
        return Decimal(str(round(incoming * self.input_price + outgoing * self.output_price, 8)))

    # ---- answer limit (Admin) ----------------------------------------------
    async def limit(self) -> dict[str, Any]:
        found = await self.repository.answer_limit()
        limit, usage = found["limit"], found["usage"]
        wallet = self.wallet() if self.wallet is not None else None
        return {
            "max_calls": limit["max_calls"],
            "max_usd": float(limit["max_usd"]),
            "version": limit["version"],
            "updated_at": _time(limit["updated_at"]),
            "updated_by": limit["updated_by"],
            "used_calls": usage["calls"],
            "used_usd": round(float(usage["usd"]), 6),
            "approximate_questions_left": max(0, (limit["max_calls"] - usage["calls"]) // 2),
            "open_reservations": usage["open"],
            "unknown_charges": usage["unknown"],
            "shared_wallet": wallet,
            "history": [
                {
                    "changed_at": _time(h["changed_at"]),
                    "changed_by": h["changed_by"],
                    "from": {"max_calls": h["old_max_calls"], "max_usd": float(h["old_max_usd"])},
                    "to": {"max_calls": h["new_max_calls"], "max_usd": float(h["new_max_usd"])},
                    "version": h["new_version"],
                }
                for h in found["history"]
            ],
            "note": "Raising this limit does not add money. It lets Ask My Knowledge use more "
            "of the shared model allowance, leaving less for other features.",
        }

    async def change_limit(self, principal: Principal, body: dict[str, Any]) -> dict[str, Any]:
        if set(body) != {"max_calls", "max_usd", "expected_version"}:
            raise ProductError("INVALID_REQUEST")
        calls, usd, version = body["max_calls"], body["max_usd"], body["expected_version"]
        if (
            type(calls) is not int
            or type(version) is not int
            or type(usd) not in (int, float)
            or not 0 <= calls <= 1_000_000
            or not 0 <= usd <= 1_000_000
            or usd != usd
        ):
            raise ProductError("INVALID_REQUEST")
        amount = Decimal(str(round(float(usd), 6)))
        wallet = self.wallet() if self.wallet is not None else None
        if wallet is not None and (
            calls > wallet["max_calls"] or amount > Decimal(str(wallet["max_usd"]))
        ):
            raise ProductError("LIBRARY_LIMIT_ABOVE_WALLET")
        try:
            await self.repository.set_answer_limit(principal, calls, amount, version)
        except LibraryConflict:
            raise ProductError("CONFLICT") from None
        return await self.limit()

    async def _generate(
        self,
        principal: Principal,
        answer_id: str,
        question: str,
        passages: list[Passage],
        previous: dict[str, str] | None,
        record: dict[str, Any],
        usage: list[ModelUsage | None],
    ) -> tuple[VerifiedAnswer | None, AnswerDraft | None]:
        if self.model is None:
            raise _CallFailed("MODEL_UNAVAILABLE")
        run = "library-answer:" + answer_id
        with invocation_context(
            Invocation(
                principal=principal,
                run_id=run,
                conversation_id="library:" + answer_id,
                operation_ref=run,
                prompt_version=WRITER_VERSION,
                schema_version=WRITER_SCHEMA,
                recorder=self.trace_service,
                execution_kind="APPLICATION",
                versions={"writer": WRITER_VERSION, "checker": CHECKER_VERSION},
            )
        ):
            written = await self._call(
                run + ":writer",
                WRITER_VERSION,
                WRITER_SCHEMA,
                WRITER_INSTRUCTIONS,
                writer_input(question, passages, previous),
                AnswerDraft,
                MAX_WRITER_OUTPUT_TOKENS,
                usage,
            )
            record.update(model_provider=written.provider, model_id=written.model)
            draft = self._validate(AnswerDraft, written)
            if draft.status == "NOT_FOUND":
                return None, draft
            cited = {n for s in draft.sentences for n in s.citations}
            if not cited <= {p.number for p in passages}:
                raise _CallFailed("ANSWER_INVALID")
            record["checker_version"] = CHECKER_VERSION
            try:
                checked = await self._call(
                    run + ":checker",
                    CHECKER_VERSION,
                    CHECKER_SCHEMA,
                    CHECKER_INSTRUCTIONS,
                    checker_input(draft, passages),
                    AnswerCheck,
                    MAX_CHECKER_OUTPUT_TOKENS,
                    usage,
                )
                check = self._validate(AnswerCheck, checked)
            except _CallFailed as failure:
                # Never publish an unchecked answer.
                raise _CallFailed(
                    "CHECK_UNAVAILABLE"
                    if failure.code != "ANSWER_BUDGET_EXHAUSTED"
                    else failure.code
                ) from None
            return verify(draft, check, passages), draft

    @staticmethod
    def _validate(output_type: type[T], response: ModelResponse) -> T:
        try:
            return output_type.model_validate(response.output)
        except ValidationError:
            raise _CallFailed("ANSWER_INVALID") from None

    async def _call(
        self,
        operation_ref: str,
        version: str,
        schema: str,
        instructions: str,
        value: dict[str, Any],
        output_type: type[BaseModel],
        max_output_tokens: int,
        usage: list[ModelUsage | None],
    ) -> ModelResponse:
        assert self.model is not None
        serialized = json.dumps(value, ensure_ascii=False, separators=(",", ":"))
        if len(serialized.encode("utf-8")) > MAX_INPUT_BYTES:
            raise _CallFailed("ANSWER_INPUT_LIMIT")
        binding = current_binding()
        if binding is None:
            provider, _, model = self.configuration_version.partition(":")
            binding = ModelBinding(provider, model, self.input_price, self.output_price)
        request = ModelRequest(
            operation_ref=operation_ref,
            instructions=instructions,
            input_json=serialized,
            prompt_version=version,
            output_schema_version=schema,
            max_output_tokens=max_output_tokens,
        )
        try:
            # One trace invocation per call, whatever adapter sits underneath.
            with model_binding(binding), model_call_context(request):
                response = await self.model.generate(request, output_type)
        except PortError as error:
            if _dispatched(error):
                usage.append(self._evidence_usage(error))
            if error.error.code in UNAVAILABLE_CODES:
                raise _CallFailed("MODEL_UNAVAILABLE") from None
            raise _CallFailed(FAILURES.get(error.error.category, "ANSWER_FAILED")) from None
        except asyncio.CancelledError:
            usage.append(None)
            raise
        usage.append(response.usage)
        return response

    @staticmethod
    def _evidence_usage(error: PortError) -> ModelUsage | None:
        """A dispatched failure counts only if the provider reported its usage."""
        evidence = error.error.model_execution
        if evidence is None or evidence.cost_usd is None:
            return None
        return ModelUsage(
            input_tokens=evidence.input_tokens,
            output_tokens=evidence.output_tokens,
            cost_usd=evidence.cost_usd,
        )

    def _cost(self, usage: list[ModelUsage]) -> float | None:
        total = 0.0
        for item in usage:
            cost = item.cost_usd
            if cost is None and item.input_tokens is not None and item.output_tokens is not None:
                if self.input_price > 0 and self.output_price > 0:
                    cost = (
                        item.input_tokens * self.input_price
                        + item.output_tokens * self.output_price
                    )
            if cost is None:
                return None
            total += cost
        return total

    def _report(
        self,
        answer_id: str,
        record: dict[str, Any],
        passages: int,
        removal: dict[str, int],
        started: float,
    ) -> None:
        # Bounded facts only: never the question, passages, answer or titles.
        self.telemetry.emit(
            TelemetryEvent(
                name="library.answer",
                agent_run_id="library-answer:" + answer_id,
                trace_ref="library-answer:" + answer_id,
                attributes={
                    "outcome": record["outcome"],
                    "failure_code": record["failure_code"],
                    "passages": passages,
                    "sentences": len(record["sentences"]),
                    "removed_sentences": record["removed_sentences"],
                    "removal_reasons": json.dumps(removal, sort_keys=True),
                    "model_calls": record["model_calls"],
                    "cost_status": record["cost_status"],
                    "cost_usd": float(record["cost_usd"])
                    if record["cost_usd"] is not None
                    else None,
                    "writer_version": WRITER_VERSION,
                    "checker_version": record["checker_version"],
                    "follow_up": record["previous_answer_id"] is not None,
                    "duration_ms": int((time.monotonic() - started) * 1000),
                },
            )
        )
