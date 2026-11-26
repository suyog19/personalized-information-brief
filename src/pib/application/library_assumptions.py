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

The owner can also type a statement of their own (from the document, or from a
cited answer sentence), with their own search words and an optional quote that code
finds in the document's current text. That makes no model call; watching it follows
the same approval step.

The background check stops when the limit is reached, and does nothing while any
Library charge is uncertain.
"""

import asyncio
import json
import re
import time
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from typing import Any, Protocol
from uuid import uuid4

from pib.application.library import DOCUMENT_ID, LibraryService
from pib.application.library_answers import LibraryAnswers, _CallFailed, _time
from pib.application.models import CreateTracking, ProductError
from pib.core.errors import PortError
from pib.identity.models import Principal
from pib.library.answer import _normal, location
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
MAX_OWN_PER_DOCUMENT = 30
KINDS = {"ASSUMPTION", "CLAIM", "NUMBER"}
MAX_STATEMENT_CHARACTERS = 400
MAX_QUOTE_CHARACTERS = 300
MAX_CHECKS_PER_SWEEP = 5
MAX_WATCHES_PER_SWEEP = 50
SWEEP_SECONDS = 300
MAX_CONCURRENT_EXTRACTIONS = 2
EXTRACT_TIMEOUT_SECONDS = 150
CHECK_TIMEOUT_SECONDS = 60
CHALLENGES = {"CONTRADICTS", "CHANGES"}
SEARCH_CADENCES = {"DAILY": "Every day", "WEEKLY": "Every week", "MONTHLY": "Every month"}
COMPARE_INTERVALS = {"IMMEDIATE": None, "DAILY": timedelta(days=1), "WEEKLY": timedelta(days=7)}
MAX_WATCH_YEARS = 5
DATE = re.compile(r"\d{4}-\d{2}-\d{2}")
LABEL = (
    "PIB's automatic check of your document against this brief. It is not part of "
    "the reviewed brief."
)


class AssumptionStore(Protocol):
    async def source(self, principal: Principal, document_id: str) -> dict[str, Any] | None: ...
    async def save_extraction(
        self, principal: Principal, record: dict[str, Any], items: list[dict[str, Any]]
    ) -> None: ...
    async def add_own(self, principal: Principal, item: dict[str, Any], maximum: int) -> str: ...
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
        settings: dict[str, Any],
    ) -> bool: ...
    async def unwatch(self, principal: Principal, assumption_id: str) -> bool: ...
    async def update_settings(
        self, principal: Principal, assumption_id: str, changes: dict[str, Any]
    ) -> bool: ...
    async def preferences(self, principal: Principal) -> dict[str, Any]: ...
    async def set_preferences(self, principal: Principal, changes: dict[str, bool]) -> None: ...
    async def watched(self, limit: int) -> list[dict[str, Any]]: ...
    async def mark_compared(
        self,
        tenant: str,
        owner: str,
        assumption_id: str,
        *,
        compared: bool,
        briefs_after: Any = None,
    ) -> None: ...
    async def admit_comparison(self, check_id: str, usd: Any) -> str | None: ...
    async def comparison_limit(self) -> dict[str, Any]: ...
    async def set_comparison_limit(
        self, principal: Principal, max_usd_month: Any, expected_version: int
    ) -> bool: ...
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


def _today() -> date:
    return datetime.now(UTC).date()


def _until(value: Any) -> date | None:
    """An optional end date: after today and at most five years ahead."""
    if value is None:
        return None
    if not isinstance(value, str) or not DATE.fullmatch(value):
        raise ProductError("INVALID_REQUEST")
    try:
        day = date.fromisoformat(value)
    except ValueError:
        raise ProductError("INVALID_REQUEST") from None
    today = _today()
    if not today < day <= today.replace(year=today.year + MAX_WATCH_YEARS):
        raise ProductError("INVALID_REQUEST")
    return day


def _published(brief: dict[str, Any]) -> datetime | None:
    try:
        return datetime.fromisoformat(str(brief["published_at"]))
    except (KeyError, ValueError):
        return None


def tracking_message(queries: list[str], cadence: str, until: date | None) -> str:
    """The only words that reach intent formation: approved phrases, timing, end."""
    text = f"{SEARCH_CADENCES[cadence]}, keep me informed about new developments on: "
    text += "; ".join(queries)
    if until is not None:
        text += f", until {until.day} {until:%B %Y}"
    return text + "."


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
        "location": location(row["locator"]) if row["locator"] else None,
        "origin": row.get("origin", "EXTRACTED"),
        "proposed_queries": row["proposed_queries"],
        "status": row["status"],
        "approved_queries": row["approved_queries"],
        "tracking_id": row["tracking_id"],
        "watched_at": _time(row["watched_at"]),
        "checks": row.get("checks", 0),
        "latest_check": check,
        "search_cadence": row.get("search_cadence"),
        "compare_cadence": row.get("compare_cadence", "IMMEDIATE"),
        "paused": row.get("paused", False),
        "watch_until": row["watch_until"].isoformat() if row.get("watch_until") else None,
        "ended": bool(row.get("watch_until") and row["watch_until"] < _today()),
        "last_compared_at": _time(row.get("last_compared_at")),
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
            "check_estimate_usd": self.check_estimate(),
            "own_limit": MAX_OWN_PER_DOCUMENT,
            "note": "Finding statements uses one paid model call under the Ask My "
            "Knowledge limit. Adding your own statement costs nothing. Nothing is "
            "watched until you confirm it.",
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
            "preferences": await self.store.preferences(principal),
            "monthly": await self._monthly(),
            "check_estimate_usd": self.check_estimate(),
        }

    async def _monthly(self) -> dict[str, Any]:
        found = await self.store.comparison_limit()
        return {
            "max_usd": float(found["max_usd_month"]),
            "used_usd": round(float(found["used_usd_month"]), 6),
        }

    def check_estimate(self) -> float | None:
        """About the most one comparison costs, for the owner before "Check now"."""
        value = check_input("x" * 400, "x" * 400, ["x" * 1000] * MAX_CHECK_FINDINGS)
        try:
            return float(
                self._reservation(
                    CHECK_INSTRUCTIONS, value, AssumptionCheck, MAX_CHECK_OUTPUT_TOKENS
                )
            )
        except _CallFailed:
            return None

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
                    "location": location(r["locator"]) if r["locator"] else None,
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
            "alert_only_challenged": (await self.store.preferences(principal))[
                "alert_only_challenged"
            ],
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
    async def add_own(
        self, principal: Principal, document_id: str, body: dict[str, Any]
    ) -> dict[str, Any]:
        """The owner's own statement, with their search words. No model call."""
        if not isinstance(document_id, str) or not DOCUMENT_ID.fullmatch(document_id):
            raise ProductError("INVALID_REQUEST")
        if not {"statement", "queries"} <= set(body) <= {"statement", "queries", "quote", "kind"}:
            raise ProductError("INVALID_REQUEST")
        statement, quote = body["statement"], body.get("quote")
        kind = body.get("kind", "ASSUMPTION")
        if not isinstance(statement, str) or kind not in KINDS:
            raise ProductError("INVALID_REQUEST")
        statement = " ".join(statement.split())
        if not 1 <= len(statement) <= MAX_STATEMENT_CHARACTERS:
            raise ProductError("INVALID_REQUEST")
        if quote is not None:
            if not isinstance(quote, str):
                raise ProductError("INVALID_REQUEST")
            quote = " ".join(quote.split()) or None
            if quote is not None and len(quote) > MAX_QUOTE_CHARACTERS:
                raise ProductError("INVALID_REQUEST")
        if not isinstance(body["queries"], list):
            raise ProductError("INVALID_REQUEST")
        try:
            queries = list(dict.fromkeys(clean_query(q) for q in body["queries"]))
        except ValueError:
            raise ProductError("INVALID_REQUEST") from None
        if not 1 <= len(queries) <= MAX_QUERIES:
            raise ProductError("INVALID_REQUEST")
        source = await self.store.source(principal, document_id)
        if source is None:
            if await self.library.repository.document(principal, document_id) is None:
                raise ProductError("NOT_FOUND")
            raise ProductError("LIBRARY_DOCUMENT_NOT_READY")
        if not source["chunks"]:
            raise ProductError("LIBRARY_DOCUMENT_NOT_READY")
        chunk = None
        if quote is not None:
            # Word for word, as for statements PIB finds (spacing may differ).
            wanted = _normal(quote)
            chunk = next((c for c in source["chunks"] if wanted in _normal(c["body"])), None)
            if chunk is None:
                raise ProductError("ASSUMPTION_QUOTE_NOT_FOUND")
        added = await self.store.add_own(
            principal,
            {
                "assumption_id": ASSUMPTION_ID + uuid4().hex,
                "document_id": document_id,
                "version": source["version"],
                "chunk_no": chunk["chunk_no"] if chunk else None,
                "kind": kind,
                "statement": statement,
                "quote": quote,
                "locator": chunk["locator"] if chunk else None,
                "queries": _queries(queries, source["title"], source["filename"]),
            },
            MAX_OWN_PER_DOCUMENT,
        )
        if added == "DUPLICATE":
            raise ProductError("ASSUMPTION_DUPLICATE")
        if added == "LIMIT":
            raise ProductError("ASSUMPTION_OWN_LIMIT")
        self._report("library.assumptions.own", document_id, {
            "quoted": quote is not None, "queries": len(queries),
        })  # fmt: skip
        return await self.document(principal, document_id)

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
        if set(body) != {"queries"}:
            raise ProductError("INVALID_REQUEST")
        row, queries = await self._approval(principal, assumption_id, body)
        return {"queries": _queries(queries, row["title"], row["filename"])}

    async def _approval(
        self, principal: Principal, assumption_id: str, body: dict[str, Any]
    ) -> tuple[dict[str, Any], list[str]]:
        _assumption_id(assumption_id)
        if "queries" not in body or not isinstance(body["queries"], list):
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
        allowed = {"queries", "search_cadence", "compare_cadence", "watch_until"}
        if not {"queries", "search_cadence"} <= set(body) <= allowed:
            raise ProductError("INVALID_REQUEST")
        cadence = body["search_cadence"]
        compare = body.get("compare_cadence", "IMMEDIATE")
        if cadence not in SEARCH_CADENCES or compare not in COMPARE_INTERVALS:
            raise ProductError("INVALID_REQUEST")
        until = _until(body.get("watch_until"))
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
            CreateTracking(message=tracking_message(queries, cadence, until)),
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
                {"search_cadence": cadence, "compare_cadence": compare, "watch_until": until},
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

    async def update_settings(
        self, principal: Principal, assumption_id: str, body: dict[str, Any]
    ) -> dict[str, Any]:
        """Comparison timing, pause and end date of one watched statement."""
        _assumption_id(assumption_id)
        if not body or not set(body) <= {"compare_cadence", "paused", "watch_until"}:
            raise ProductError("INVALID_REQUEST")
        changes: dict[str, Any] = {}
        if "compare_cadence" in body:
            if body["compare_cadence"] not in COMPARE_INTERVALS:
                raise ProductError("INVALID_REQUEST")
            changes["compare_cadence"] = body["compare_cadence"]
        if "paused" in body:
            if type(body["paused"]) is not bool:
                raise ProductError("INVALID_REQUEST")
            changes["paused"] = body["paused"]
        if "watch_until" in body:
            changes["watch_until"] = _until(body["watch_until"])
        row = await self.store.assumption(principal, assumption_id)
        if row is None:
            raise ProductError("NOT_FOUND")
        if not await self.store.update_settings(principal, assumption_id, changes):
            raise ProductError("CONFLICT")
        return await self._view(principal, row["document_id"], assumption_id)

    async def _view(
        self, principal: Principal, document_id: str, assumption_id: str
    ) -> dict[str, Any]:
        found = await self.store.assumptions(principal, document_id=document_id)
        return next(assumption_view(r) for r in found if r["assumption_id"] == assumption_id)

    async def preferences(self, principal: Principal) -> dict[str, Any]:
        return await self.store.preferences(principal)

    async def set_preferences(self, principal: Principal, body: dict[str, Any]) -> dict[str, Any]:
        if (
            not body
            or not set(body) <= {"paused_all", "alert_only_challenged"}
            or any(type(v) is not bool for v in body.values())
        ):
            raise ProductError("INVALID_REQUEST")
        await self.store.set_preferences(principal, body)
        return await self.store.preferences(principal)

    async def check_now(self, principal: Principal, assumption_id: str) -> dict[str, Any]:
        """Compare the newest brief now (the owner's request; same limits apply)."""
        _assumption_id(assumption_id)
        if self.briefs is None:
            raise ProductError("UNAVAILABLE")
        row = await self.store.assumption(principal, assumption_id)
        if row is None:
            raise ProductError("NOT_FOUND")
        if row["status"] != "WATCHED":
            raise ProductError("CONFLICT")
        if self.answers.model is None:
            return await self._checked(principal, row, "MODEL_UNAVAILABLE")
        if self._slots.locked():
            raise ProductError("LIBRARY_BUSY")
        async with self._slots:
            try:
                listed = await self.briefs.list(principal, row["tracking_id"])
            except ProductError:
                return await self._checked(principal, row, "NO_BRIEF")
            if not listed["briefs"]:
                return await self._checked(principal, row, "NO_BRIEF")
            newest = listed["briefs"][0]["brief_id"]
            tenant, owner = row["tenant_scope"], row["owner_scope"]
            if newest in await self.store.checked_briefs(tenant, owner, assumption_id):
                return await self._checked(principal, row, "ALREADY_COMPARED")
            findings = await self._findings(principal, row["tracking_id"], newest)
            if not findings:
                return await self._checked(principal, row, "NO_BRIEF")
            outcome, code = await self._check(principal, tenant, owner, row, newest, findings)
        return await self._checked(principal, row, "COMPARED" if outcome != "STOP" else code)

    async def _checked(
        self, principal: Principal, row: dict[str, Any], outcome: str | None
    ) -> dict[str, Any]:
        view = await self._view(principal, row["document_id"], row["assumption_id"])
        return {"assumption": view, "outcome": outcome or "FAILED"}

    async def _findings(
        self, principal: Principal, tracking_id: str, brief_ref: str
    ) -> list[tuple[str, str]]:
        assert self.briefs is not None
        try:
            content = (await self.briefs.read(principal, tracking_id, brief_ref))["content"]
        except ProductError:
            return []
        return [(str(f["finding_ref"]), str(f["text"])) for f in content.get("findings", [])][
            :MAX_CHECK_FINDINGS
        ]

    # ---- monthly comparison cap (Admin) ----------------------------------------
    async def limit(self) -> dict[str, Any]:
        found = await self.store.comparison_limit()
        return {
            "max_usd_month": float(found["max_usd_month"]),
            "used_usd_month": round(float(found["used_usd_month"]), 6),
            "version": found["version"],
            "updated_at": _time(found["updated_at"]),
            "updated_by": found["updated_by"],
            "check_estimate_usd": self.check_estimate(),
            "history": [
                {
                    "changed_at": _time(h["changed_at"]),
                    "changed_by": h["changed_by"],
                    "from": float(h["old_max_usd_month"]),
                    "to": float(h["new_max_usd_month"]),
                    "version": h["new_version"],
                }
                for h in found["history"]
            ],
            "note": "Assumption Watch comparisons, automatic and on request, stop for the "
            "month (UTC) at this amount. It is part of the Ask My Knowledge limit, not extra.",
        }

    async def change_limit(self, principal: Principal, body: dict[str, Any]) -> dict[str, Any]:
        if set(body) != {"max_usd_month", "expected_version"}:
            raise ProductError("INVALID_REQUEST")
        usd, version = body["max_usd_month"], body["expected_version"]
        if (
            type(version) is not int
            or type(usd) not in (int, float)
            or usd != usd
            or not 0 <= usd <= 1_000_000
        ):
            raise ProductError("INVALID_REQUEST")
        amount = Decimal(str(round(float(usd), 6)))
        answers = await self.answers.repository.answer_limit()
        if amount > Decimal(str(answers["limit"]["max_usd"])):
            raise ProductError("WATCH_LIMIT_ABOVE_ANSWERS")
        if not await self.store.set_comparison_limit(principal, amount, version):
            raise ProductError("CONFLICT")
        return await self.limit()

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
        """Checks stored for one watch, and whether the sweep must stop.

        IMMEDIATE compares every new brief, oldest first. DAILY and WEEKLY compare
        only the newest brief, at most once a day or week. After a resume only the
        newest brief published meanwhile is compared; older ones never are."""
        principal = Principal.model_validate(row["principal"])
        tenant, owner = row["tenant_scope"], row["owner_scope"]
        cadence, resume = row["compare_cadence"], row["resume_pending"]
        interval = COMPARE_INTERVALS[cadence]
        last = row["last_compared_at"]
        if not resume and interval and last and datetime.now(UTC) - last < interval:
            return 0, False
        assert self.briefs is not None
        try:
            listed = await self.briefs.list(principal, row["tracking_id"])
        except ProductError:
            return 0, False  # removed or not yet saved; nothing to check
        briefs = listed["briefs"]  # newest first
        after = row["briefs_after"]
        eligible = [b for b in briefs if after is None or (p := _published(b)) is None or p > after]
        candidates = eligible[:1] if resume or interval else list(reversed(eligible))
        checked = await self.store.checked_briefs(tenant, owner, row["assumption_id"])
        done = 0
        for brief in candidates:
            if done >= budget:
                return done, False
            brief_ref = brief["brief_id"]
            if brief_ref in checked:
                continue
            findings = await self._findings(principal, row["tracking_id"], brief_ref)
            if not findings:
                continue
            outcome, _ = await self._check(principal, tenant, owner, row, brief_ref, findings)
            if outcome == "STOP":
                return done, True
            done += 1
            if outcome == "UNKNOWN":
                return done, True
        if resume:
            times = [p for b in briefs if (p := _published(b)) is not None]
            await self.store.mark_compared(
                tenant,
                owner,
                row["assumption_id"],
                compared=False,
                briefs_after=max(times) if times else datetime.now(UTC),
            )
        return done, False

    async def _check(
        self,
        principal: Principal,
        tenant: str,
        owner: str,
        row: dict[str, Any],
        brief_ref: str,
        findings: list[tuple[str, str]],
    ) -> tuple[str, str | None]:
        """STOP (limit reached, nothing stored), UNKNOWN (stored, stop) or STORED,
        with the refusal or failure code."""
        check_id = "asc_" + uuid4().hex
        texts = [text for _, text in findings]
        value = check_input(row["statement"], row["quote"] or "", texts)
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
        except _CallFailed as failure:
            return "STOP", failure.code
        refused = await self.store.admit_comparison(check_id, reserved)
        if refused is not None:
            return "STOP", refused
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
                row["quote"] or "",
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
            if await self.store.save_check(tenant, owner, row["assumption_id"], brief_ref, record):
                await self.store.mark_compared(tenant, owner, row["assumption_id"], compared=True)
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
            return "UNKNOWN", record["failure_code"]
        return ("STOP" if exhausted else "STORED"), record["failure_code"]

    def _report(self, name: str, ref: str, attributes: dict[str, Any]) -> None:
        # Bounded facts only: never statements, quotes, findings or titles.
        self.telemetry.emit(
            TelemetryEvent(name=name, agent_run_id=ref, trace_ref=ref, attributes=attributes)
        )
