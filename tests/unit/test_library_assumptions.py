"""Assumption Watch control paths with scripted models; not real-model quality."""

import asyncio
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from types import SimpleNamespace

import pytest

from pib.application.library_assumptions import (
    LABEL,
    MAX_WATCHED,
    AssumptionWatch,
)
from pib.application.models import ProductError
from pib.core.errors import ControlError, ErrorCategory, PortError
from pib.identity.models import Principal
from pib.library.assumptions import (
    AssumptionCheck,
    Extraction,
    SourcePassage,
    private_terms,
    screen_query,
    verify_check,
    verify_extraction,
)
from tests.unit.test_library_answers import Model, Repository, Telemetry

OWNER = Principal(user_id="owner@example.test", tenant_id="t")
OTHER = Principal(user_id="other@example.test", tenant_id="t")
DOC = "doc_" + "a" * 32
TRK = "trk_" + "b" * 32
BRF = "brf_" + "c" * 32
NOW = datetime(2026, 11, 25, tzinfo=UTC)
TARIFF = "We assume the EU steel import tariff stays at 10 percent through 2027."
DEMAND = "Regional demand for cold-rolled steel grows about 4 percent a year."


def passages():
    return [
        SourcePassage(1, 1, 0, TARIFF, {"page_start": 1}, "page 1"),
        SourcePassage(2, 1, 1, DEMAND, {"page_start": 2}, "page 2"),
    ]


def item(statement, passage, quote, queries=("EU steel import tariff changes",)):
    return {"kind": "ASSUMPTION", "statement": statement, "passage": passage,
            "quote": quote, "queries": list(queries)}  # fmt: skip


def test_only_items_quoted_verbatim_from_their_passage_are_kept():
    extraction = Extraction.model_validate(
        {
            "items": [
                item("Tariff stays at 10%", 1, "tariff stays at 10 percent"),
                item("Demand grows 4%", 1, "demand for cold-rolled steel grows"),  # wrong passage
                item("Invented", 2, "prices double"),
                item("tariff stays at 10%", 1, "steel import tariff"),  # duplicate statement
                item(
                    "Demand grows 4%",
                    2,
                    "Regional  demand for cold-rolled steel grows",
                    ("steel demand Acme Steel Ltd",),
                ),  # fmt: skip
            ]
        }
    )
    kept, rejected = verify_extraction(extraction, passages(), {"acme"})
    assert [k.statement for k in kept] == ["Tariff stays at 10%", "Demand grows 4%"]
    assert rejected == 3
    assert kept[0].queries == [{"text": "EU steel import tariff changes", "flags": []}]
    assert set(kept[1].queries[0]["flags"]) == {"ORGANISATION", "DOCUMENT_NAME"}


def test_search_word_screen_flags_obvious_private_details():
    terms = private_terms("Acme Plan 2027", "acme_board_deck.pdf")
    assert "acme" in terms and "plan" not in terms and "deck" not in terms
    assert screen_query("EU steel import tariff changes", terms) == []
    assert "CONTACT" in screen_query("contact ceo@acme.example", terms)
    assert "LONG_NUMBER" in screen_query("account 1234 5678 90", terms)
    assert "AMOUNT" in screen_query("steel price $450 per tonne", terms)
    assert "DOCUMENT_NAME" in screen_query("Acme steel tariff", terms)


def test_search_word_screen_treats_hyphens_and_apostrophes_as_word_breaks():
    terms = private_terms("northwind-expansion-plan-2027", "northwind-expansion-plan-2027.txt")
    assert {"northwind", "expansion"} <= terms and "plan" not in terms
    assert "DOCUMENT_NAME" in screen_query("northwind steel tariff", terms)
    assert "DOCUMENT_NAME" in screen_query("Northwind's tariff exposure", terms)
    assert "DOCUMENT_NAME" in screen_query("northwind-led tariff talks", terms)
    assert screen_query("EU steel import tariff changes", terms) == []
    # A spaced title still catches a hyphenated or possessive query.
    spaced = private_terms("Acme Plan", "acme_board_deck.pdf")
    assert "DOCUMENT_NAME" in screen_query("acme-backed steel mills", spaced)
    assert "DOCUMENT_NAME" in screen_query("Acme's tariff exposure", spaced)


def test_check_keeps_a_related_verdict_only_with_both_quotes_verbatim():
    findings = ["The EU raised the steel import tariff to 25 percent from March 2026."]
    good = AssumptionCheck.model_validate(
        {
            "verdict": "CHANGES",
            "finding": 1,
            "finding_quote": "tariff to 25 percent",
            "statement_quote": "stays at 10 percent",
            "explanation": "The rate moved.",
        }  # fmt: skip
    )
    assert verify_check(good, "Tariff stays at 10%", TARIFF, findings)["verdict"] == "CHANGES"
    invented = good.model_copy(update={"finding_quote": "tariff to 30 percent"})
    assert verify_check(invented, "Tariff stays at 10%", TARIFF, findings)["verdict"] == "UNCLEAR"
    with pytest.raises(ValueError):
        AssumptionCheck.model_validate({"verdict": "SUPPORTS", "explanation": "x"})


# ---- service ------------------------------------------------------------------
class Store:
    def __init__(self, chunks=(TARIFF, DEMAND)):
        self.chunks = [
            {"chunk_no": n, "body": text, "locator": {"page_start": n + 1}}
            for n, text in enumerate(chunks)
        ]
        self.extractions, self.rows, self.checks = [], {}, {}
        self.prefs = {"paused_all": False, "alert_only_challenged": True}
        self.repository = None  # the answer-limit fake, set by service()
        self.max_usd_month, self.month_usd, self.cap_version = Decimal(1), Decimal(0), 1

    async def source(self, principal, document_id):
        if principal != OWNER or document_id != DOC:
            return None
        return {"document_id": DOC, "title": "Acme Plan", "version": 1,
                "filename": "acme_plan.pdf", "chunks": self.chunks}  # fmt: skip

    async def save_extraction(self, principal, record, items):
        self.extractions.append(record)
        if record["outcome"] == "FAILED":
            return
        for key in [k for k, r in self.rows.items()
                    if r["status"] == "PROPOSED" and r["origin"] == "EXTRACTED"]:  # fmt: skip
            del self.rows[key]
        for i in items:
            self.rows[i["assumption_id"]] = {
                **i, "document_id": DOC, "version": 1, "status": "PROPOSED", "origin": "EXTRACTED",
                "proposed_queries": i["queries"], "approved_queries": None,
                "tracking_id": None, "principal": None, "watched_at": None,
                "title": "Acme Plan", "filename": "acme_plan.pdf",
                "tenant_scope": "t", "owner_scope": "o", "search_cadence": None,
                "compare_cadence": "IMMEDIATE", "paused": False, "watch_until": None,
                "resume_pending": False, "briefs_after": None, "last_compared_at": None,
            }  # fmt: skip

    async def add_own(self, principal, item, maximum):
        wanted = item["statement"].lower()
        if any(r["statement"].lower() == wanted for r in self.rows.values()):
            return "DUPLICATE"
        if sum(r["origin"] == "OWNER" for r in self.rows.values()) >= maximum:
            return "LIMIT"
        self.rows[item["assumption_id"]] = {
            **item, "status": "PROPOSED", "origin": "OWNER",
            "proposed_queries": item["queries"], "approved_queries": None,
            "tracking_id": None, "principal": None, "watched_at": None,
            "title": "Acme Plan", "filename": "acme_plan.pdf",
            "tenant_scope": "t", "owner_scope": "o", "search_cadence": None,
            "compare_cadence": "IMMEDIATE", "paused": False, "watch_until": None,
            "resume_pending": False, "briefs_after": None, "last_compared_at": None,
        }  # fmt: skip
        return "ADDED"

    async def latest_extraction(self, principal, document_id):
        if not self.extractions:
            return None
        return {**self.extractions[-1], "proposed": 0, "created_at": NOW}

    async def assumptions(self, principal, *, document_id=None, tracking_id=None,
                          watched_only=False):  # fmt: skip
        if principal != OWNER:
            return []
        return [
            {**r, "checks": 0, "check_verdict": None}
            for r in self.rows.values()
            if not watched_only or r["status"] == "WATCHED"
        ]

    async def assumption(self, principal, assumption_id):
        return self.rows.get(assumption_id) if principal == OWNER else None

    async def set_status(self, principal, assumption_id, status):
        row = self.rows[assumption_id]
        if row["status"] == "WATCHED":
            return False
        row["status"] = status
        return True

    async def watch(self, principal, assumption_id, queries, tracking_id, identity, maximum,
                    settings):  # fmt: skip
        row = self.rows[assumption_id]
        if row["status"] != "PROPOSED":
            return False
        row.update(status="WATCHED", approved_queries=queries, tracking_id=tracking_id,
                   principal=identity, watched_at=NOW, **settings)  # fmt: skip
        return True

    async def update_settings(self, principal, assumption_id, changes):
        row = self.rows[assumption_id]
        if row["status"] != "WATCHED":
            return False
        if "paused" in changes and row["paused"] and not changes["paused"]:
            row["resume_pending"] = True
        row.update(changes)
        return True

    async def preferences(self, principal):
        return dict(self.prefs)

    async def set_preferences(self, principal, changes):
        if self.prefs["paused_all"] and changes.get("paused_all") is False:
            for row in self.rows.values():
                if row["status"] == "WATCHED" and not row["paused"]:
                    row["resume_pending"] = True
        self.prefs.update(changes)

    async def mark_compared(self, tenant, owner, assumption_id, *, compared, briefs_after=None):
        row = self.rows[assumption_id]
        if compared:
            row["last_compared_at"] = datetime.now(UTC)
        if briefs_after is not None:
            row.update(briefs_after=briefs_after, resume_pending=False)

    async def admit_comparison(self, check_id, usd):
        if self.month_usd + usd > self.max_usd_month:
            return "WATCH_MONTHLY_LIMIT"
        if not await self.repository.admit_answer(check_id, 1, usd):
            return "ANSWER_LIMIT_REACHED"
        self.month_usd += usd
        return None

    async def comparison_limit(self):
        return {"max_usd_month": self.max_usd_month, "used_usd_month": self.month_usd,
                "version": self.cap_version, "updated_at": None, "updated_by": None,
                "history": []}  # fmt: skip

    async def set_comparison_limit(self, principal, max_usd_month, expected_version):
        if expected_version != self.cap_version:
            return False
        self.max_usd_month, self.cap_version = max_usd_month, self.cap_version + 1
        return True

    async def unwatch(self, principal, assumption_id):
        row = self.rows[assumption_id]
        if row["status"] != "WATCHED":
            return False
        row.update(status="PROPOSED", approved_queries=None, tracking_id=None, principal=None,
                   watched_at=None)  # fmt: skip
        return True

    async def watched(self, limit):
        if self.prefs["paused_all"]:
            return []
        return [
            dict(r)
            for r in self.rows.values()
            if r["status"] == "WATCHED" and not r["paused"]
            and (r["watch_until"] is None or r["watch_until"] >= datetime.now(UTC).date())
        ]  # fmt: skip

    async def checked_briefs(self, tenant, owner, assumption_id):
        return {b for a, b in self.checks if a == assumption_id}

    async def save_check(self, tenant, owner, assumption_id, brief_ref, record):
        self.checks[(assumption_id, brief_ref)] = record
        return True

    async def checks_for_brief(self, principal, tracking_id, brief_ref):
        return []

    async def freshness(self, principal):
        return {}


class LibraryRepository:
    def __init__(self):
        self.links = {}

    async def document(self, principal, document_id):
        return None

    async def topic_links(self, principal, tracking_id):
        return {"documents": self.links.get(tracking_id, []), "collections": []}

    async def set_topic_links(self, principal, tracking_id, documents, collections):
        self.links[tracking_id] = documents
        return True


class Tracking:
    def __init__(self):
        self.messages = []

    async def create(self, principal, command):
        self.messages.append(command.message)
        return SimpleNamespace(id=TRK)


class Briefs:
    def __init__(self, briefs):
        self.briefs = dict(briefs)  # oldest first
        self.reads = []

    async def list(self, principal, identity, *, before=None):
        assert principal == OWNER and identity == TRK
        return {
            "briefs": [
                {"brief_id": b, "published_at": f"2026-11-{10 + n:02d}T09:00:00+00:00"}
                for n, b in reversed(list(enumerate(self.briefs)))
            ]
        }

    async def read(self, principal, identity, brief_ref, *, sources_only=False):
        self.reads.append(brief_ref)
        return {"content": {"findings": [{"finding_ref": "fnd_1", "text": self.briefs[brief_ref]}]}}


EXTRACTED = {
    "items": [
        item("Tariff stays at 10%", 1, "tariff stays at 10 percent"),
        item(
            "Demand grows 4%",
            2,
            "demand for cold-rolled steel grows",
            ("cold-rolled steel demand",),
        ),  # fmt: skip
    ]
}


def service(model, briefs=None, limit=None):
    repository = Repository(**(limit or {}))
    from pib.application.library_answers import LibraryAnswers

    real = LibraryAnswers(
        repository,
        None,  # type: ignore[arg-type]
        model,
        Telemetry(),
        configuration_version="openai:gpt-6-sol",
        input_token_price_usd=0.000002,
        output_token_price_usd=0.00001,
    )
    store, tracking = Store(), Tracking()
    store.repository = repository
    library = SimpleNamespace(repository=LibraryRepository())
    watch = AssumptionWatch(store, library, real, Telemetry(), tracking=tracking,  # type: ignore[arg-type]
                            briefs=briefs)  # fmt: skip
    return watch, store, repository, tracking, library


def run(coroutine):
    return asyncio.run(coroutine)


def test_extraction_reserves_one_call_and_stores_verified_statements_only():
    model = Model(EXTRACTED)
    watch, store, repository, _, _ = service(model)
    view = run(watch.extract(OWNER, DOC))
    assert [a["statement"] for a in view["assumptions"]] == [
        "Tariff stays at 10%",
        "Demand grows 4%",
    ]
    assert view["extraction"]["passages_read"] == 2
    (admission,) = repository.admissions.values()
    assert admission["status"] == "SETTLED" and admission["settled_calls"] == 1
    assert store.extractions[-1]["cost_status"] == "KNOWN"
    # Document text reaches only the extractor, never telemetry.
    assert TARIFF in model.requests[0].input_json


def test_extraction_refuses_at_the_limit_and_without_a_model():
    watch, store, repository, _, _ = service(Model(), limit={"max_calls": 0})
    run(watch.extract(OWNER, DOC))
    assert store.extractions[-1]["failure_code"] == "ANSWER_LIMIT_REACHED"
    assert store.extractions[-1]["model_calls"] == 0
    watch, store, _, _, _ = service(None)
    run(watch.extract(OWNER, DOC))
    assert store.extractions[-1]["failure_code"] == "MODEL_UNAVAILABLE"
    with pytest.raises(ProductError) as error:
        run(watch.extract(OTHER, DOC))
    assert error.value.code == "NOT_FOUND"


def watched(model_outputs=(), briefs=None, limit=None):
    model = Model(EXTRACTED, *model_outputs)
    watch, store, repository, tracking, library = service(model, briefs, limit)
    view = run(watch.extract(OWNER, DOC))
    first = view["assumptions"][0]["id"]
    return watch, store, repository, tracking, library, model, first


def test_watch_creates_a_followed_item_from_approved_words_only_and_links_the_document():
    watch, store, _, tracking, library, _, first = watched()
    with pytest.raises(ProductError) as error:
        run(
            watch.watch(
                OWNER, first, {"queries": ["Acme steel tariff"], "search_cadence": "WEEKLY"}
            )
        )
    assert error.value.code == "ASSUMPTION_QUERY_PRIVATE" and tracking.messages == []
    view = run(
        watch.watch(
            OWNER,
            first,
            {"queries": ["EU steel import tariff changes"], "search_cadence": "WEEKLY"},
        )
    )
    assert view["status"] == "WATCHED" and view["created_tracking_id"] == TRK
    assert tracking.messages == [
        "Every week, keep me informed about new developments on: EU steel import tariff changes."
    ]
    assert TARIFF not in tracking.messages[0]
    assert library.repository.links[TRK] == [DOC]
    with pytest.raises(ProductError) as error:
        run(
            watch.watch(
                OWNER,
                first,
                {"queries": ["EU steel import tariff changes"], "search_cadence": "WEEKLY"},
            )
        )
    assert error.value.code == "CONFLICT"
    back = run(watch.unwatch(OWNER, first))
    assert back["status"] == "PROPOSED" and back["kept_tracking_id"] == TRK


def test_watch_limit_is_enforced_before_creating_a_followed_item():
    watch, store, _, tracking, _, _, first = watched()
    for n in range(MAX_WATCHED):
        store.rows[f"asm_{n:032x}"] = {**store.rows[first], "status": "WATCHED"}
    with pytest.raises(ProductError) as error:
        run(
            watch.watch(
                OWNER,
                first,
                {"queries": ["EU steel import tariff changes"], "search_cadence": "WEEKLY"},
            )
        )
    assert error.value.code == "ASSUMPTION_WATCH_LIMIT" and tracking.messages == []


@pytest.mark.parametrize(
    "body",
    [
        {},
        {"queries": ["EU steel tariff"]},
        {"queries": [], "search_cadence": "WEEKLY"},
        {"queries": ["a" * 101], "search_cadence": "WEEKLY"},
        {"queries": ["x", "y", "z", "w"], "search_cadence": "WEEKLY"},
        {"queries": "tariff", "search_cadence": "WEEKLY"},
        {"queries": ["tariff"], "search_cadence": "WEEKLY", "extra": 1},
        {"queries": ["tariff"], "search_cadence": "HOURLY"},
        {"queries": ["tariff"], "search_cadence": "WEEKLY", "compare_cadence": "MONTHLY"},
        {"queries": ["tariff"], "search_cadence": "WEEKLY", "watch_until": "2020-01-01"},
        {"queries": ["tariff"], "search_cadence": "WEEKLY", "watch_until": "2099-01-01"},
        {"queries": ["tariff"], "search_cadence": "WEEKLY", "watch_until": "next year"},
    ],
)
def test_invalid_search_words_are_refused(body):
    watch, *_, first = watched()
    with pytest.raises(ProductError) as error:
        run(watch.watch(OWNER, first, body))
    assert error.value.code == "INVALID_REQUEST"


CHANGES = {"verdict": "CHANGES", "finding": 1, "finding_quote": "tariff to 25 percent",
           "statement_quote": "stays at 10 percent", "explanation": "The rate moved."}  # fmt: skip


def test_background_check_runs_once_per_brief_and_records_the_verdict():
    briefs = Briefs({BRF: "The EU raised the steel import tariff to 25 percent in 2026."})
    watch, store, repository, _, _, model, first = watched([CHANGES], briefs)
    run(
        watch.watch(
            OWNER,
            first,
            {"queries": ["EU steel import tariff changes"], "search_cadence": "WEEKLY"},
        )
    )
    assert run(watch.sweep()) == 1
    record = store.checks[(first, BRF)]
    assert record["verdict"] == "CHANGES" and record["finding_ref"] == "fnd_1"
    assert record["cost_status"] == "KNOWN"
    assert run(watch.sweep()) == 0  # never twice for the same brief
    assert len(model.requests) == 2
    assert LABEL.startswith("PIB's automatic check")


def test_background_check_stops_at_the_limit_and_on_uncertain_charges():
    briefs = Briefs({BRF: "The EU raised the steel import tariff to 25 percent in 2026."})
    watch, store, repository, _, _, model, first = watched([], briefs, {"max_calls": 1})
    run(
        watch.watch(
            OWNER,
            first,
            {"queries": ["EU steel import tariff changes"], "search_cadence": "WEEKLY"},
        )
    )
    assert run(watch.sweep()) == 0 and store.checks == {}  # limit reached: nothing stored
    timeout = PortError(ControlError(category=ErrorCategory.TIMEOUT, code="TIMEOUT"))
    briefs2 = Briefs({BRF: "The EU raised the steel import tariff to 25 percent in 2026.",
                      "brf_" + "d" * 32: "Another brief."})  # fmt: skip
    watch, store, repository, _, _, model, first = watched([timeout], briefs2)
    run(
        watch.watch(
            OWNER,
            first,
            {"queries": ["EU steel import tariff changes"], "search_cadence": "WEEKLY"},
        )
    )
    assert run(watch.sweep()) == 1
    (record,) = store.checks.values()
    assert record["verdict"] == "FAILED" and record["cost_status"] == "UNKNOWN"
    # An uncertain charge stops all later automatic checks.
    assert run(watch.sweep()) == 0 and len(store.checks) == 1


def test_brief_view_and_overview_label_the_check_as_pibs_own():
    watch, *_ = watched()
    view = run(watch.brief_checks(OWNER, TRK, BRF))
    assert view["label"] == LABEL and view["checks"] == []


def test_routes_are_owner_scoped_and_the_brief_note_checks_the_followed_item():
    import httpx

    from pib.api.product_api import ProductAPI

    class Authority:
        async def authenticate(self, token):
            return OWNER if token == "owner" else OTHER

    class Owned:
        async def owned(self, principal, identity):
            if principal != OWNER or identity != TRK:
                raise ProductError("NOT_FOUND")

    async def exercise():
        watch, store, *_ = service(Model(EXTRACTED))
        api = ProductAPI(
            Owned(),  # type: ignore[arg-type]
            Authority(),  # type: ignore[arg-type]
            library=SimpleNamespace(),  # type: ignore[arg-type]
            library_assumptions=watch,
        )
        owner, other = {"Authorization": "Bearer owner"}, {"Authorization": "Bearer other"}
        base = f"/api/v1/library/documents/{DOC}/assumptions"
        transport = httpx.ASGITransport(app=api)
        async with httpx.AsyncClient(transport=transport, base_url="http://t") as http:
            assert (await http.get(base)).status_code == 401
            assert (await http.post(base, headers=other, json={})).status_code == 404
            found = await http.post(base, headers=owner, json={})
            assert found.status_code == 200, found.text
            first = found.json()["assumptions"][0]["id"]
            screened = await http.post(
                f"/api/v1/library/assumptions/{first}/screen",
                headers=owner,
                json={"queries": ["Acme steel"]},
            )
            assert screened.json()["queries"][0]["flags"] == ["DOCUMENT_NAME"]
            refused = await http.post(
                f"/api/v1/library/assumptions/{first}/watch",
                headers=owner,
                json={"queries": ["Acme steel"], "search_cadence": "DAILY"},
            )
            assert refused.status_code == 422
            assert refused.json()["error"]["code"] == "ASSUMPTION_QUERY_PRIVATE"
            assert (await http.get("/api/v1/library/watch", headers=owner)).json()["watched"] == 0
            mine = {"statement": "Diesel stays cheap", "queries": ["EU diesel prices"],
                    "quote": "not in the document"}  # fmt: skip
            missing = await http.post(base + "/own", headers=owner, json=mine)
            assert missing.status_code == 422
            assert missing.json()["error"]["code"] == "ASSUMPTION_QUOTE_NOT_FOUND"
            del mine["quote"]
            assert (await http.post(base + "/own", headers=other, json=mine)).status_code == 404
            added = await http.post(base + "/own", headers=owner, json=mine)
            assert added.status_code == 200, added.text
            assert any(a["origin"] == "OWNER" for a in added.json()["assumptions"])
            assert (await http.get(base + "/own", headers=owner)).status_code == 404
            brief = f"/api/v1/tracking/{TRK}/briefs/{BRF}/assumptions"
            assert (await http.get(brief, headers=other)).status_code == 404
            assert (await http.get(brief, headers=owner)).json()["label"] == LABEL

    asyncio.run(exercise())


TWO = {
    "brf_" + "1" * 32: "An older brief: the EU kept the steel import tariff unchanged.",
    BRF: "The EU raised the steel import tariff to 25 percent in 2026.",
}
WORDS = ["EU steel import tariff changes"]


def test_search_timing_and_end_date_are_part_of_the_followed_item_words():
    watch, store, _, tracking, _, _, first = watched()
    until = (datetime.now(UTC).date() + timedelta(days=400)).isoformat()
    body = {"queries": WORDS, "search_cadence": "MONTHLY", "compare_cadence": "WEEKLY",
            "watch_until": until}  # fmt: skip
    view = run(watch.watch(OWNER, first, body))
    day = datetime.fromisoformat(until)
    assert tracking.messages == [
        "Every month, keep me informed about new developments on: EU steel import tariff "
        f"changes, until {day.day} {day:%B %Y}."
    ]
    assert view["search_cadence"] == "MONTHLY" and view["compare_cadence"] == "WEEKLY"
    assert view["watch_until"] == until and not view["ended"]


def test_daily_or_weekly_comparison_uses_only_the_newest_brief_once_per_period():
    briefs = Briefs(TWO)
    watch, store, _, _, _, model, first = watched([CHANGES], briefs)
    run(watch.watch(OWNER, first, {"queries": WORDS, "search_cadence": "WEEKLY",
                                   "compare_cadence": "WEEKLY"}))  # fmt: skip
    assert run(watch.sweep()) == 1
    assert list(store.checks) == [(first, BRF)]  # the older brief is never compared
    briefs.briefs["brf_" + "3" * 32] = "A newer brief."
    assert run(watch.sweep()) == 0  # not again within the week
    store.rows[first]["last_compared_at"] = datetime.now(UTC) - timedelta(days=8)
    model.outputs.append({"verdict": "UNRELATED", "explanation": "Different subject."})
    assert run(watch.sweep()) == 1 and (first, "brf_" + "3" * 32) in store.checks


def test_pause_stops_comparisons_and_resume_compares_only_the_newest_missed_brief():
    briefs = Briefs({"brf_" + "1" * 32: "An older brief: the EU kept the tariff."})
    watch, store, _, _, _, model, first = watched([CHANGES], briefs)
    run(watch.watch(OWNER, first, {"queries": WORDS, "search_cadence": "DAILY"}))
    paused = run(watch.update_settings(OWNER, first, {"paused": True}))
    assert paused["paused"] and run(watch.sweep()) == 0
    briefs.briefs[BRF] = TWO[BRF]
    run(watch.update_settings(OWNER, first, {"paused": False}))
    assert run(watch.sweep()) == 1
    assert list(store.checks) == [(first, BRF)]  # the brief before it is skipped for good
    assert not store.rows[first]["resume_pending"] and store.rows[first]["briefs_after"]
    assert run(watch.sweep()) == 0
    # Every brief published after the resume is compared again (comparison: right away).
    briefs.briefs["brf_" + "4" * 32] = "Newest."
    store.rows[first]["briefs_after"] = datetime(2026, 11, 11, 9, tzinfo=UTC)
    model.outputs.append({"verdict": "UNRELATED", "explanation": "Different subject."})
    assert run(watch.sweep()) == 1


def test_pause_all_and_ended_watches_are_not_compared():
    briefs = Briefs({BRF: TWO[BRF]})
    watch, store, _, _, _, model, first = watched([CHANGES], briefs)
    run(watch.watch(OWNER, first, {"queries": WORDS, "search_cadence": "DAILY"}))
    assert run(watch.set_preferences(OWNER, {"paused_all": True}))["paused_all"]
    assert run(watch.sweep()) == 0
    run(watch.set_preferences(OWNER, {"paused_all": False}))
    store.rows[first]["watch_until"] = datetime.now(UTC).date() - timedelta(days=1)
    assert run(watch.sweep()) == 0 and model.requests[1:] == []
    with pytest.raises(ProductError):
        run(watch.set_preferences(OWNER, {"paused_all": "yes"}))
    with pytest.raises(ProductError):
        run(watch.update_settings(OWNER, first, {"compare_cadence": "HOURLY"}))


def test_monthly_cap_stops_comparisons_and_check_now_reports_it():
    briefs = Briefs({BRF: TWO[BRF]})
    watch, store, repository, _, _, model, first = watched([CHANGES], briefs)
    run(watch.watch(OWNER, first, {"queries": WORDS, "search_cadence": "DAILY"}))
    store.max_usd_month = Decimal("0.0001")
    assert run(watch.sweep()) == 0 and store.checks == {}
    result = run(watch.check_now(OWNER, first))
    assert result["outcome"] == "WATCH_MONTHLY_LIMIT" and len(model.requests) == 1


def test_check_now_compares_the_newest_brief_once_and_states_its_cost_first():
    briefs = Briefs(TWO)
    watch, store, _, _, _, model, first = watched([CHANGES], briefs)
    run(watch.watch(OWNER, first, {"queries": WORDS, "search_cadence": "DAILY"}))
    assert 0 < run(watch.watch_list(OWNER))["check_estimate_usd"] < 0.1
    assert run(watch.check_now(OWNER, first))["outcome"] == "COMPARED"
    assert list(store.checks) == [(first, BRF)]
    assert run(watch.check_now(OWNER, first))["outcome"] == "ALREADY_COMPARED"
    assert len(model.requests) == 2


def test_admin_monthly_cap_cannot_exceed_the_answer_limit():
    watch, store, *_ = watched()
    view = run(watch.change_limit(OWNER, {"max_usd_month": 2.5, "expected_version": 1}))
    assert view["max_usd_month"] == 2.5 and view["version"] == 2
    with pytest.raises(ProductError) as error:
        run(watch.change_limit(OWNER, {"max_usd_month": 50, "expected_version": 2}))
    assert error.value.code == "WATCH_LIMIT_ABOVE_ANSWERS"
    with pytest.raises(ProductError) as error:
        run(watch.change_limit(OWNER, {"max_usd_month": 1, "expected_version": 1}))
    assert error.value.code == "CONFLICT"


def test_brief_view_says_whether_supporting_results_are_shown():
    watch, *_ = watched()
    assert run(watch.brief_checks(OWNER, TRK, BRF))["alert_only_challenged"] is True


# ---- the owner's own statements --------------------------------------------------
OWN = {"statement": "Diesel stays near 1.60 euros a litre", "queries": ["EU diesel price outlook"]}


def own(watch, body=None, who=OWNER):
    return run(watch.add_own(who, DOC, {**OWN, **(body or {})}))


def test_own_statement_makes_no_model_call_and_is_watched_like_any_other():
    model = Model({**CHANGES, "statement_quote": "1.60 euros"})
    briefs = Briefs({BRF: "The EU raised the steel import tariff to 25 percent in 2026."})
    watch, store, repository, tracking, _ = service(model, briefs)
    view = own(watch)
    (mine,) = view["assumptions"]
    assert mine["origin"] == "OWNER" and mine["quote"] is None and mine["location"] is None
    assert mine["proposed_queries"] == [{"text": "EU diesel price outlook", "flags": []}]
    assert model.requests == [] and repository.admissions == {}
    watched_view = run(watch.watch(OWNER, mine["id"], {
        "queries": ["EU diesel price outlook"], "search_cadence": "MONTHLY"}))  # fmt: skip
    assert watched_view["status"] == "WATCHED"
    assert "Diesel" not in tracking.messages[0]  # only the approved words
    assert run(watch.sweep()) == 1
    # Without a quote the comparison receives the statement alone.
    assert "statement_source" not in model.requests[0].input_json


def test_own_quote_must_occur_in_the_document_and_gives_its_location():
    watch, _, _, _, _ = service(Model())
    view = own(watch, {"statement": "The tariff stays at 10%", "kind": "CLAIM",
                       "quote": "  steel import tariff   stays at 10 percent "})  # fmt: skip
    (mine,) = view["assumptions"]
    assert mine["quote"] == "steel import tariff stays at 10 percent"
    assert mine["location"] == "page 1" and mine["kind"] == "CLAIM"
    with pytest.raises(ProductError) as error:
        own(watch, {"statement": "Another", "quote": "tariff stays at 12 percent"})
    assert error.value.code == "ASSUMPTION_QUOTE_NOT_FOUND"
    with pytest.raises(ProductError) as error:
        own(watch, {"statement": "the tariff stays at 10%"})
    assert error.value.code == "ASSUMPTION_DUPLICATE"


def test_own_statements_survive_finding_statements_again_and_flag_private_words():
    watch, _, _, _, _ = service(Model(EXTRACTED, EXTRACTED))
    own(watch, {"queries": ["Acme diesel costs"]})
    view = run(watch.extract(OWNER, DOC))
    view = run(watch.extract(OWNER, DOC))
    origins = sorted(a["origin"] for a in view["assumptions"])
    assert origins == ["EXTRACTED", "EXTRACTED", "OWNER"]
    mine = next(a for a in view["assumptions"] if a["origin"] == "OWNER")
    assert mine["proposed_queries"][0]["flags"]  # the document's name is flagged


@pytest.mark.parametrize(
    "body",
    [
        {"statement": ""},
        {"statement": "x" * 401},
        {"queries": []},
        {"queries": ["a", "b c", "d e", "f g"]},
        {"kind": "OPINION"},
        {"quote": 5},
        {"quote": "x" * 301},
        {"extra": True},
    ],
)
def test_invalid_own_statements_are_refused(body):
    watch, _, _, _, _ = service(Model())
    with pytest.raises(ProductError) as error:
        own(watch, body)
    assert error.value.code == "INVALID_REQUEST"


def test_own_statements_are_owner_scoped_and_limited_per_document():
    watch, _, _, _, _ = service(Model())
    with pytest.raises(ProductError) as error:
        own(watch, who=OTHER)
    assert error.value.code == "NOT_FOUND"
    from pib.application.library_assumptions import MAX_OWN_PER_DOCUMENT

    for n in range(MAX_OWN_PER_DOCUMENT):
        own(watch, {"statement": f"Statement {n}"})
    with pytest.raises(ProductError) as error:
        own(watch, {"statement": "One too many"})
    assert error.value.code == "ASSUMPTION_OWN_LIMIT"
