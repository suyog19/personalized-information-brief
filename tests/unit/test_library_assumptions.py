"""Assumption Watch control paths with scripted models; not real-model quality."""

import asyncio
from datetime import UTC, datetime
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

    async def source(self, principal, document_id):
        if principal != OWNER or document_id != DOC:
            return None
        return {"document_id": DOC, "title": "Acme Plan", "version": 1,
                "filename": "acme_plan.pdf", "chunks": self.chunks}  # fmt: skip

    async def save_extraction(self, principal, record, items):
        self.extractions.append(record)
        if record["outcome"] == "FAILED":
            return
        for key in [k for k, r in self.rows.items() if r["status"] == "PROPOSED"]:
            del self.rows[key]
        for i in items:
            self.rows[i["assumption_id"]] = {
                **i, "document_id": DOC, "version": 1, "status": "PROPOSED",
                "proposed_queries": i["queries"], "approved_queries": None,
                "tracking_id": None, "principal": None, "watched_at": None,
                "title": "Acme Plan", "filename": "acme_plan.pdf",
            }  # fmt: skip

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

    async def watch(self, principal, assumption_id, queries, tracking_id, identity, maximum):
        row = self.rows[assumption_id]
        if row["status"] != "PROPOSED":
            return False
        row.update(status="WATCHED", approved_queries=queries, tracking_id=tracking_id,
                   principal=identity, watched_at=NOW)  # fmt: skip
        return True

    async def unwatch(self, principal, assumption_id):
        row = self.rows[assumption_id]
        if row["status"] != "WATCHED":
            return False
        row.update(status="PROPOSED", approved_queries=None, tracking_id=None, principal=None,
                   watched_at=None)  # fmt: skip
        return True

    async def watched(self, limit):
        return [
            {**r, "tenant_scope": "t", "owner_scope": "o"}
            for r in self.rows.values()
            if r["status"] == "WATCHED"
        ]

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
        self.briefs = briefs
        self.reads = []

    async def list(self, principal, identity, *, before=None):
        assert principal == OWNER and identity == TRK
        return {"briefs": [{"brief_id": b} for b in reversed(self.briefs)]}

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
        run(watch.watch(OWNER, first, {"queries": ["Acme steel tariff"]}))
    assert error.value.code == "ASSUMPTION_QUERY_PRIVATE" and tracking.messages == []
    view = run(watch.watch(OWNER, first, {"queries": ["EU steel import tariff changes"]}))
    assert view["status"] == "WATCHED" and view["created_tracking_id"] == TRK
    assert tracking.messages == [
        "Keep me informed about new developments on: EU steel import tariff changes."
    ]
    assert TARIFF not in tracking.messages[0]
    assert library.repository.links[TRK] == [DOC]
    with pytest.raises(ProductError) as error:
        run(watch.watch(OWNER, first, {"queries": ["EU steel import tariff changes"]}))
    assert error.value.code == "CONFLICT"
    back = run(watch.unwatch(OWNER, first))
    assert back["status"] == "PROPOSED" and back["kept_tracking_id"] == TRK


def test_watch_limit_is_enforced_before_creating_a_followed_item():
    watch, store, _, tracking, _, _, first = watched()
    for n in range(MAX_WATCHED):
        store.rows[f"asm_{n:032x}"] = {**store.rows[first], "status": "WATCHED"}
    with pytest.raises(ProductError) as error:
        run(watch.watch(OWNER, first, {"queries": ["EU steel import tariff changes"]}))
    assert error.value.code == "ASSUMPTION_WATCH_LIMIT" and tracking.messages == []


@pytest.mark.parametrize(
    "body",
    [
        {},
        {"queries": []},
        {"queries": ["a" * 101]},
        {"queries": ["x", "y", "z", "w"]},
        {"queries": "tariff"},
        {"queries": ["tariff"], "extra": 1},
    ],  # fmt: skip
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
    run(watch.watch(OWNER, first, {"queries": ["EU steel import tariff changes"]}))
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
    run(watch.watch(OWNER, first, {"queries": ["EU steel import tariff changes"]}))
    assert run(watch.sweep()) == 0 and store.checks == {}  # limit reached: nothing stored
    timeout = PortError(ControlError(category=ErrorCategory.TIMEOUT, code="TIMEOUT"))
    briefs2 = Briefs({BRF: "The EU raised the steel import tariff to 25 percent in 2026.",
                      "brf_" + "d" * 32: "Another brief."})  # fmt: skip
    watch, store, repository, _, _, model, first = watched([timeout], briefs2)
    run(watch.watch(OWNER, first, {"queries": ["EU steel import tariff changes"]}))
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
                json={"queries": ["Acme steel"]},
            )
            assert refused.status_code == 422
            assert refused.json()["error"]["code"] == "ASSUMPTION_QUERY_PRIVATE"
            assert (await http.get("/api/v1/library/watch", headers=owner)).json()["watched"] == 0
            brief = f"/api/v1/tracking/{TRK}/briefs/{BRF}/assumptions"
            assert (await http.get(brief, headers=other)).status_code == 404
            assert (await http.get(brief, headers=owner)).json()["label"] == LABEL

    asyncio.run(exercise())
