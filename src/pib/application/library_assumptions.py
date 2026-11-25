"""Assumption Watch: watch a document's outside-world statements against new briefs.

1. Extract (owner action, one paid call under the Library answer limit): the model
   proposes statements, each with a quote that code verifies occurs in its passage,
   and topic-level search words that code screens for obvious private details.
2. Watch (owner action): the owner confirms one statement and approves its search
   words. Only those words become a normal followed item through the usual intent
   formation, so no document text reaches search tools. The document is linked to
   that item so its briefs also show related passages.
3. Check (background, one paid call per new brief, same limit): each new published
   brief of that item is compared once with the statement. A related verdict is
   kept only when both quotes occur verbatim. The result is a labelled note beside
   the brief: PIB's automatic check, never a reviewed brief or evidence.

The background check stops when the limit is reached, and does nothing while any
Library charge is uncertain.
"""

import asyncio
import json
import time
from decimal import Decimal
from typing import Any, Protocol
from uuid import uuid4

from pib.application.library import DOCUMENT_ID, LibraryService
from pib.application.library_answers import LibraryAnswers, _CallFailed, _time
from pib.application.models import CreateTracking, ProductError
from pib.core.errors import PortError
from pib.identity.models import Principal
from pib.library.answer import location
from pib.library.assumptions import (
    CHECK_INSTRUCTIONS,
    CHECK_SCHEMA,
    CHECK_VERSION,
    EXTRACTOR_INSTRUCTIONS,
    EXTRACTOR_SCHEMA,
    EXTRACTOR_VERSION,
    MAX_CHECK_FINDINGS,
    MAX_CHECK_OUTPUT_TOKENS,
    MAX_EXTRACT_OUTPUT_TOKENS,
    MAX_EXTRACT_PASSAGES,
    MAX_EXTRACT_TEXT_BYTES,
    MAX_QUERIES,
    AssumptionCheck,
    Extraction,
    SourcePassage,
    check_input,
    clean_query,
    extractor_input,
    private_terms,
    screen_query,
    verify_check,
    verify_extraction,
)
from pib.library.models import LibraryLimit
from pib.model.execution_trace import Invocation, invocation_context
from pib.model.models import ModelUsage
from pib.model.wire_schema import accounting_schema_bytes
from pib.observability.models import TelemetryEvent
from pib.observability.ports import TelemetryPort

ASSUMPTION_ID = "asm_"
MAX_WATCHED = 10
MAX_CHECKS_PER_SWEEP = 5
MAX_WATCHES_PER_SWEEP = 50
SWEEP_SECONDS = 300
MAX_CONCURRENT_EXTRACTIONS = 2
EXTRACT_TIMEOUT_SECONDS = 150
CHECK_TIMEOUT_SECONDS = 60
CHALLENGES = {"CONTRADICTS", "CHANGES"}
LABEL = (
    "PIB's automatic check of your document against this brief. It is not part of "
    "the reviewed brief."
)


class AssumptionStore(Protocol):
    async def source(self, principal: Principal, document_id: str) -> dict[str, Any] | None: ...
    async def save_extraction(
        self, principal: Principal, record: dict[str, Any], items: list[dict[str, Any]]
    ) -> None: ...
    async def latest_extraction(
        self, principal: Principal, document_id: str
    ) -> dict[str, Any] | None: ...
    async def assumptions(
        self,
        principal: Principal,
        *,
        document_id: str | None = None,
        tracking_id: str | None = None,
        watched_only: bool = False,
    ) -> list[dict[str, Any]]: ...
    async def assumption(
        self, principal: Principal, assumption_id: str
    ) -> dict[str, Any] | None: ...
    async def set_status(self, principal: Principal, assumption_id: str, status: str) -> bool: ...
    async def watch(
        self,
        principal: Principal,
        assumption_id: str,
        queries: list[str],
        tracking_id: str,
        identity: dict[str, Any],
        maximum: int,
    ) -> bool: ...
    async def unwatch(self, principal: Principal, assumption_id: str) -> bool: ...
    async def watched(self, limit: int) -> list[dict[str, Any]]: ...
    async def checked_briefs(self, tenant: str, owner: str, assumption_id: str) -> set[str]: ...
    async def save_check(
        self, tenant: str, owner: str, assumption_id: str, brief_ref: str, record: dict[str, Any]
    ) -> bool: ...
    async def checks_for_brief(
        self, principal: Principal, tracking_id: str, brief_ref: str
    ) -> list[dict[str, Any]]: ...
    async def freshness(self, principal: Principal) -> dict[str, dict[str, int]]: ...


class Tracking(Protocol):
    async def create(self, principal: Principal, command: CreateTracking) -> Any: ...


class Briefs(Protocol):
    async def list(
        self, principal: Principal, identity: str, *, before: str | None = None
    ) -> dict[str, Any]: ...
    async def read(
        self, principal: Principal, identity: str, brief_ref: str, *, sources_only: bool = False
    ) -> dict[str, Any]: ...


def _assumption_id(value: str) -> str:
    if not (
        isinstance(value, str)
        and value.startswith(ASSUMPTION_ID)
        and len(value) == len(ASSUMPTION_ID) + 32
        and all(c in "0123456789abcdef" for c in value[len(ASSUMPTION_ID) :])
    ):
        raise ProductError("INVALID_REQUEST")
    return value


def _queries(values: list[Any], title: str, filename: str) -> list[dict[str, Any]]:
    terms = private_terms(title, filename)
    return [{"text": v, "flags": screen_query(v, terms)} for v in values]


def assumption_view(row: dict[str, Any]) -> dict[str, Any]:
    check = None
    if row.get("check_verdict"):
        check = {
            "brief_id": row["check_brief_ref"],
            "verdict": row["check_verdict"],
            "challenged": row["check_verdict"] in CHALLENGES,
            "finding_quote": row["check_finding_quote"],
            "statement_quote": row["check_statement_quote"],
            "explanation": row["check_explanation"],
            "checked_at": _time(row["checked_at"]),
        }
    return {
        "id": row["assumption_id"],
        "document_id": row["document_id"],
        "document_title": row.get("title"),
        "version": row["version"],
        "kind": row["kind"],
        "statement": row["statement"],
        "quote": row["quote"],
        "location": location(row["locator"]),
        "proposed_queries": row["proposed_queries"],
        "status": row["status"],
        "approved_queries": row["approved_queries"],
        "tracking_id": row["tracking_id"],
        "watched_at": _time(row["watched_at"]),
        "checks": row.get("checks", 0),
        "latest_check": check,
    }


class AssumptionWatch:
    def __init__(
        self,
        store: AssumptionStore,
        library: LibraryService,
        answers: LibraryAnswers,
        telemetry: TelemetryPort,
        *,
        tracking: Tracking | None = None,
        briefs: Briefs | None = None,
    ) -> None:
        self.store = store
        self.library = library
        self.answers = answers
        self.telemetry = telemetry
        self.tracking = tracking
        self.briefs = briefs
        self._slots = asyncio.Semaphore(MAX_CONCURRENT_EXTRACTIONS)
        self._sweeping = asyncio.Lock()

    # ---- reads ---------------------------------------------------------------
    async def document(self, principal: Principal, document_id: str) -> dict[str, Any]:
        if not isinstance(document_id, str) or not DOCUMENT_ID.fullmatch(document_id):
            raise ProductError("INVALID_REQUEST")
        source = await self.store.source(principal, document_id)
        if source is None:
            if await self.library.repository.document(principal, document_id) is None:
                raise ProductError("NOT_FOUND")
        latest = await self.store.latest_extraction(principal, document_id)
        rows = await self.store.assumptions(principal, document_id=document_id)
        return {
            "document_id": document_id,
            "ready": source is not None and bool(source["chunks"]),
            "extraction": None
            if latest is None
            else {
                "outcome": latest["outcome"],
                "failure_code": latest["failure_code"],
                "version": latest["version"],
                "passages_read": latest["passages_read"],
                "passages_total": latest["passages_total"],
                "proposed": latest["proposed"],
                "rejected": latest["rejected"],
                "created_at": _time(latest["created_at"]),
            },
            "current_version": source["version"] if source else None,
            "assumptions": [assumption_view(r) for r in rows],
            "watch_limit": MAX_WATCHED,
            "watched_total": await self._watched_total(principal),
            "note": "Finding statements uses one paid model call under the Ask My "
            "Knowledge limit. Nothing is watched until you confirm it.",
        }

    async def _watched_total(self, principal: Principal) -> int:
        return len(await self.store.assumptions(principal, watched_only=True))

    async def watch_list(self, principal: Principal) -> dict[str, Any]:
        rows = [
            assumption_view(r) for r in await self.store.assumptions(principal, watched_only=True)
        ]
        return {
            "assumptions": rows,
            "watched": len(rows),
            "challenged": sum(
                1 for r in rows if r["latest_check"] and r["latest_check"]["challenged"]
            ),
            "watch_limit": MAX_WATCHED,
            "label": LABEL,
        }

    async def brief_checks(
        self, principal: Principal, tracking_id: str, brief_ref: str
    ) -> dict[str, Any]:
        rows = await self.store.checks_for_brief(principal, tracking_id, brief_ref)
        return {
            "brief_id": brief_ref,
            "label": LABEL,
            "checks": [
                {
                    "assumption_id": r["assumption_id"],
                    "document_id": r["document_id"],
                    "document_title": r["title"],
                    "statement": r["statement"],
                    "location": location(r["locator"]),
                    "verdict": r["verdict"],
                    "challenged": r["verdict"] in CHALLENGES,
                    "finding_id": r["finding_ref"],
                    "finding_quote": r["finding_quote"],
                    "statement_quote": r["assumption_quote"],
                    "explanation": r["explanation"],
                    "checked_at": _time(r["checked_at"]),
                }
                for r in rows
                if r["verdict"] not in {"UNRELATED", "FAILED"}
            ],
            "checked": len(rows),
        }

    async def freshness(self, principal: Principal) -> dict[str, dict[str, int]]:
        return await self.store.freshness(principal)

    # ---- extraction ----------------------------------------------------------
    async def extract(self, principal: Principal, document_id: str) -> dict[str, Any]:
        if not isinstance(document_id, str) or not DOCUMENT_ID.fullmatch(document_id):
            raise ProductError("INVALID_REQUEST")
        source = await self.store.source(principal, document_id)
        if source is None or not source["chunks"]:
            if await self.library.repository.document(principal, document_id) is None:
                raise ProductError("NOT_FOUND")
            raise ProductError("LIBRARY_DOCUMENT_NOT_READY")
        if self._slots.locked():
            raise ProductError("LIBRARY_BUSY")
        async with self._slots:
            await self._extract(principal, source)
        return await self.document(principal, document_id)

    @staticmethod
    def _passages(source: dict[str, Any]) -> list[SourcePassage]:
        passages: list[SourcePassage] = []
        size = 0
        for chunk in source["chunks"]:
            length = len(chunk["body"].encode("utf-8"))
            if len(passages) >= MAX_EXTRACT_PASSAGES or (
                passages and size + length > MAX_EXTRACT_TEXT_BYTES
            ):
                break
            size += length
            passages.append(
                SourcePassage(
                    len(passages) + 1,
                    source["version"],
                    chunk["chunk_no"],
                    chunk["body"],
                    chunk["locator"],
                    location(chunk["locator"]),
                )
            )
        return passages

    def _reservation(
        self, instructions: str, value: dict[str, Any], output_type: Any, tokens: int
    ) -> Decimal:
        answers = self.answers
        if not (answers.input_price > 0 and answers.output_price > 0):
            raise _CallFailed("ANSWER_UNPRICED")
        provider = answers.configuration_version.partition(":")[0]
        incoming = (
            len(instructions.encode())
            + len(json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode())
            + accounting_schema_bytes(output_type, provider)
            + 1024
        )
        return Decimal(
            str(round(incoming * answers.input_price + tokens * answers.output_price, 8))
        )

    def _settled(self, usage: list[ModelUsage | None]) -> tuple[str, Decimal | None]:
        if not usage:
            return "NONE", None
        known = [u for u in usage if u is not None]
        cost = self.answers._cost(known)
        if cost is None or len(known) != len(usage):
            return "UNKNOWN", Decimal(str(round(cost, 8))) if cost is not None else None
        return "KNOWN", Decimal(str(round(cost, 8)))

    async def _extract(self, principal: Principal, source: dict[str, Any]) -> None:
        started = time.monotonic()
        extraction_id = "asx_" + uuid4().hex
        passages = self._passages(source)
        terms = private_terms(source["title"], source["filename"])
        value = extractor_input(source["title"], passages)
        record: dict[str, Any] = {
            "extraction_id": extraction_id,
            "document_id": source["document_id"],
            "version": source["version"],
            "outcome": "FAILED",
            "failure_code": None,
            "extractor_version": EXTRACTOR_VERSION,
            "model_provider": None,
            "model_id": None,
            "passages_read": len(passages),
            "passages_total": len(source["chunks"]),
            "rejected": 0,
        }
        items: list[dict[str, Any]] = []
        usage: list[ModelUsage | None] = []
        admitted = False
        try:
            if self.answers.model is None:
                raise _CallFailed("MODEL_UNAVAILABLE")
            reserved = self._reservation(
                EXTRACTOR_INSTRUCTIONS, value, Extraction, MAX_EXTRACT_OUTPUT_TOKENS
            )
            admitted = await self.answers.repository.admit_answer(extraction_id, 1, reserved)
            if not admitted:
                raise _CallFailed("ANSWER_LIMIT_REACHED")
            run = "library-assumptions:" + extraction_id
            with invocation_context(
                Invocation(
                    principal=principal,
                    run_id=run,
                    conversation_id="library:" + extraction_id,
                    operation_ref=run,
                    prompt_version=EXTRACTOR_VERSION,
                    schema_version=EXTRACTOR_SCHEMA,
                    recorder=self.answers.trace_service,
                    execution_kind="APPLICATION",
                    versions={"extractor": EXTRACTOR_VERSION},
                )
            ):
                async with asyncio.timeout(EXTRACT_TIMEOUT_SECONDS):
                    response = await self.answers._call(
                        run + ":extract",
                        EXTRACTOR_VERSION,
                        EXTRACTOR_SCHEMA,
                        EXTRACTOR_INSTRUCTIONS,
                        value,
                        Extraction,
                        MAX_EXTRACT_OUTPUT_TOKENS,
                        usage,
                    )
            record.update(model_provider=response.provider, model_id=response.model)
            extraction = self.answers._validate(Extraction, response)
            verified, rejected = verify_extraction(extraction, passages, terms)
            record.update(outcome="EXTRACTED" if verified else "NONE_FOUND", rejected=rejected)
            items = [
                {
                    "assumption_id": ASSUMPTION_ID + uuid4().hex,
                    "chunk_no": item.passage.chunk_no,
                    "kind": item.kind,
                    "statement": item.statement,
                    "quote": item.quote,
                    "locator": item.passage.locator,
                    "queries": item.queries,
                }
                for item in verified
            ]
        except _CallFailed as failure:
            record["failure_code"] = failure.code
        except TimeoutError:
            record["failure_code"] = "ANSWER_TIMEOUT"
            usage.append(None)
        status, cost = self._settled(usage)
        record.update(model_calls=len(usage), cost_status=status, cost_usd=cost)
        await self.store.save_extraction(principal, record, items)
        if admitted:
            await self.answers.repository.settle_answer(
                extraction_id, known=status != "UNKNOWN", calls=len(usage), usd=cost or Decimal(0)
            )
        self._report("library.assumptions.extract", extraction_id, {
            "outcome": record["outcome"],
            "failure_code": record["failure_code"],
            "passages": len(passages),
            "passages_total": len(source["chunks"]),
            "proposed": len(items),
            "rejected": record["rejected"],
            "model_calls": len(usage),
            "cost_status": status,
            "extractor_version": EXTRACTOR_VERSION,
            "duration_ms": int((time.monotonic() - started) * 1000),
        })  # fmt: skip

    # ---- owner decisions -----------------------------------------------------
    async def set_status(
        self, principal: Principal, assumption_id: str, body: dict[str, Any]
    ) -> dict[str, Any]:
        _assumption_id(assumption_id)
        if set(body) != {"status"} or body["status"] not in {"PROPOSED", "DISMISSED"}:
            raise ProductError("INVALID_REQUEST")
        row = await self.store.assumption(principal, assumption_id)
        if row is None:
            raise ProductError("NOT_FOUND")
        if not await self.store.set_status(principal, assumption_id, body["status"]):
            raise ProductError("CONFLICT")
        found = await self.store.assumptions(principal, document_id=row["document_id"])
        return next(assumption_view(r) for r in found if r["assumption_id"] == assumption_id)

    async def screen(
        self, principal: Principal, assumption_id: str, body: dict[str, Any]
    ) -> dict[str, Any]:
        """Flags for edited search words, before the owner approves them. No model call."""
        row, queries = await self._approval(principal, assumption_id, body)
        return {"queries": _queries(queries, row["title"], row["filename"])}

    async def _approval(
        self, principal: Principal, assumption_id: str, body: dict[str, Any]
    ) -> tuple[dict[str, Any], list[str]]:
        _assumption_id(assumption_id)
        if set(body) != {"queries"} or not isinstance(body["queries"], list):
            raise ProductError("INVALID_REQUEST")
        try:
            queries = list(dict.fromkeys(clean_query(q) for q in body["queries"]))
        except ValueError:
            raise ProductError("INVALID_REQUEST") from None
        if not 1 <= len(queries) <= MAX_QUERIES:
            raise ProductError("INVALID_REQUEST")
        row = await self.store.assumption(principal, assumption_id)
        if row is None:
            raise ProductError("NOT_FOUND")
        return row, queries

    async def watch(
        self, principal: Principal, assumption_id: str, body: dict[str, Any]
    ) -> dict[str, Any]:
        if self.tracking is None:
            raise ProductError("UNAVAILABLE")
        row, queries = await self._approval(principal, assumption_id, body)
        if row["status"] != "PROPOSED":
            raise ProductError("CONFLICT")
        if any(q["flags"] for q in _queries(queries, row["title"], row["filename"])):
            raise ProductError("ASSUMPTION_QUERY_PRIVATE")
        if await self._watched_total(principal) >= MAX_WATCHED:
            raise ProductError("ASSUMPTION_WATCH_LIMIT")
        # Only the approved words reach intent formation and, through it, search.
        created = await self.tracking.create(
            principal,
            CreateTracking(
                message="Keep me informed about new developments on: " + "; ".join(queries) + "."
            ),
        )
        tracking_id = created.id
        try:
            watched = await self.store.watch(
                principal,
                assumption_id,
                queries,
                tracking_id,
                principal.model_dump(mode="json"),
                MAX_WATCHED,
            )
        except LibraryLimit:
            raise ProductError("ASSUMPTION_WATCH_LIMIT") from None
        if not watched:
            raise ProductError("CONFLICT")
        await self._link(principal, tracking_id, row["document_id"])
        found = await self.store.assumptions(principal, document_id=row["document_id"])
        view = next(assumption_view(r) for r in found if r["assumption_id"] == assumption_id)
        return {**view, "created_tracking_id": tracking_id}

    async def _link(self, principal: Principal, tracking_id: str, document_id: str) -> None:
        """Add the document to the new item's links so its briefs show related passages."""
        repository = self.library.repository
        try:
            links = await repository.topic_links(principal, tracking_id)
            if document_id not in links["documents"]:
                await repository.set_topic_links(
                    principal,
                    tracking_id,
                    [*links["documents"], document_id][-20:],
                    list(links["collections"]),
                )
        except PortError:
            pass  # the watch stands; the owner can link the document by hand

    async def unwatch(self, principal: Principal, assumption_id: str) -> dict[str, Any]:
        _assumption_id(assumption_id)
        row = await self.store.assumption(principal, assumption_id)
        if row is None:
            raise ProductError("NOT_FOUND")
        kept = row["tracking_id"]
        if not await self.store.unwatch(principal, assumption_id):
            raise ProductError("CONFLICT")
        found = await self.store.assumptions(principal, document_id=row["document_id"])
        view = next(assumption_view(r) for r in found if r["assumption_id"] == assumption_id)
        # The followed item is the owner's own and stays until they remove it.
        return {**view, "kept_tracking_id": kept}

    # ---- background check ----------------------------------------------------
    async def sweep(self, max_checks: int = MAX_CHECKS_PER_SWEEP) -> int:
        """Check new briefs of watched items; returns how many checks were stored."""
        if self.answers.model is None or self.briefs is None or self._sweeping.locked():
            return 0
        async with self._sweeping:
            usage = (await self.answers.repository.answer_limit())["usage"]
            if usage["unknown"]:
                return 0  # an uncertain charge stops all automatic spending
            done = 0
            for row in await self.store.watched(MAX_WATCHES_PER_SWEEP):
                if done >= max_checks:
                    break
                stored, stop = await self._check_watch(row, max_checks - done)
                done += stored
                if stop:
                    break
            return done

    async def _check_watch(self, row: dict[str, Any], budget: int) -> tuple[int, bool]:
        """Checks stored for one watch, and whether the sweep must stop."""
        assert self.briefs is not None
        principal = Principal.model_validate(row["principal"])
        tenant, owner = row["tenant_scope"], row["owner_scope"]
        try:
            listed = await self.briefs.list(principal, row["tracking_id"])
        except ProductError:
            return 0, False  # removed or not yet saved; nothing to check
        checked = await self.store.checked_briefs(tenant, owner, row["assumption_id"])
        done = 0
        for brief in reversed(listed["briefs"]):  # oldest first
            if done >= budget:
                break
            brief_ref = brief["brief_id"]
            if brief_ref in checked:
                continue
            try:
                content = (await self.briefs.read(principal, row["tracking_id"], brief_ref))[
                    "content"
                ]
            except ProductError:
                continue
            findings = [
                (str(f["finding_ref"]), str(f["text"])) for f in content.get("findings", [])
            ][:MAX_CHECK_FINDINGS]
            if not findings:
                continue
            outcome = await self._check(principal, tenant, owner, row, brief_ref, findings)
            if outcome == "STOP":
                return done, True
            done += 1
            if outcome == "UNKNOWN":
                return done, True
        return done, False

    async def _check(
        self,
        principal: Principal,
        tenant: str,
        owner: str,
        row: dict[str, Any],
        brief_ref: str,
        findings: list[tuple[str, str]],
    ) -> str:
        """STOP (limit reached, nothing stored), UNKNOWN (stored, stop) or STORED."""
        check_id = "asc_" + uuid4().hex
        texts = [text for _, text in findings]
        value = check_input(row["statement"], row["quote"], texts)
        usage: list[ModelUsage | None] = []
        record: dict[str, Any] = {
            "check_id": check_id,
            "verdict": "FAILED",
            "failure_code": None,
            "finding_ref": None,
            "finding_quote": None,
            "statement_quote": None,
            "explanation": None,
            "check_version": CHECK_VERSION,
            "model_provider": None,
            "model_id": None,
        }
        try:
            reserved = self._reservation(
                CHECK_INSTRUCTIONS, value, AssumptionCheck, MAX_CHECK_OUTPUT_TOKENS
            )
        except _CallFailed:
            return "STOP"
        if not await self.answers.repository.admit_answer(check_id, 1, reserved):
            return "STOP"
        try:
            run = "library-assumption-check:" + check_id
            with invocation_context(
                Invocation(
                    principal=principal,
                    run_id=run,
                    conversation_id="library:" + check_id,
                    operation_ref=run,
                    prompt_version=CHECK_VERSION,
                    schema_version=CHECK_SCHEMA,
                    recorder=self.answers.trace_service,
                    execution_kind="APPLICATION",
                    versions={"check": CHECK_VERSION},
                )
            ):
                async with asyncio.timeout(CHECK_TIMEOUT_SECONDS):
                    response = await self.answers._call(
                        run + ":check",
                        CHECK_VERSION,
                        CHECK_SCHEMA,
                        CHECK_INSTRUCTIONS,
                        value,
                        AssumptionCheck,
                        MAX_CHECK_OUTPUT_TOKENS,
                        usage,
                    )
            record.update(model_provider=response.provider, model_id=response.model)
            kept = verify_check(
                self.answers._validate(AssumptionCheck, response),
                row["statement"],
                row["quote"],
                texts,
            )
            record.update(
                verdict=kept["verdict"],
                finding_ref=findings[kept["finding"] - 1][0] if kept["finding"] else None,
                finding_quote=kept["finding_quote"],
                statement_quote=kept["statement_quote"],
                explanation=kept["explanation"],
            )
        except _CallFailed as failure:
            record["failure_code"] = failure.code
        except TimeoutError:
            record["failure_code"] = "ANSWER_TIMEOUT"
            usage.append(None)
        status, cost = self._settled(usage)
        exhausted = record["failure_code"] == "ANSWER_BUDGET_EXHAUSTED"
        if not exhausted or usage:
            record.update(model_calls=len(usage), cost_status=status, cost_usd=cost)
            await self.store.save_check(tenant, owner, row["assumption_id"], brief_ref, record)
        await self.answers.repository.settle_answer(
            check_id, known=status != "UNKNOWN", calls=len(usage), usd=cost or Decimal(0)
        )
        self._report("library.assumptions.check", check_id, {
            "verdict": record["verdict"],
            "failure_code": record["failure_code"],
            "findings": len(findings),
            "model_calls": len(usage),
            "cost_status": status,
            "check_version": CHECK_VERSION,
        })  # fmt: skip
        if status == "UNKNOWN":
            return "UNKNOWN"
        return "STOP" if exhausted else "STORED"

    def _report(self, name: str, ref: str, attributes: dict[str, Any]) -> None:
        # Bounded facts only: never statements, quotes, findings or titles.
        self.telemetry.emit(
            TelemetryEvent(name=name, agent_run_id=ref, trace_ref=ref, attributes=attributes)
        )
