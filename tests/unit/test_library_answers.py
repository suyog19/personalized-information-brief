"""Cited answers: verification rules, outcomes, cost and trace hygiene with a scripted model.

Fixtures establish control-path behaviour only, not real-model answer quality.
"""

import asyncio
from datetime import UTC, datetime
from decimal import Decimal

import httpx
import pytest

from pib.api.product_api import ProductAPI
from pib.application.library_answers import LibraryAnswers
from pib.application.models import ProductError
from pib.core.errors import ControlError, ErrorCategory, ModelExecutionEvidence, PortError
from pib.identity.models import Principal
from pib.library.answer import (
    CHECKER_VERSION,
    WRITER_VERSION,
    AnswerCheck,
    AnswerDraft,
    Passage,
    location,
    verify,
)
from pib.library.context import widen
from pib.model.content_free_trace import ContentFreeTraceSink
from pib.model.models import ModelResponse, ModelUsage
from pib.runtime.policy import fail

OWNER = Principal(user_id="owner")
DOC = "doc_" + "a" * 32
PRICING = "Customers churn when the renewal price rises above ten percent."
APPROVAL = "Discounts above twenty percent need approval from the finance director."


def passage(number, text, chunk_no=None, locator=None):
    return Passage(
        number, DOC, "Pricing", 1, number - 1 if chunk_no is None else chunk_no, text, locator or {}
    )


def draft(*sentences, status="ANSWERED", unanswered=None):
    return AnswerDraft.model_validate(
        {
            "status": status,
            "sentences": [{"text": t, "citations": c} for t, c in sentences],
            "unanswered_part": unanswered,
        }
    )


def supported(sentence, *quotes):
    return {
        "sentence": sentence,
        "verdict": "SUPPORTED",
        "reason": "NONE",
        "quotes": [{"passage": p, "quote": q} for p, q in quotes],
    }


def unsupported(sentence, reason="NOT_IN_PASSAGES"):
    return {"sentence": sentence, "verdict": "UNSUPPORTED", "reason": reason, "quotes": []}


def check(*verdicts):
    return AnswerCheck.model_validate({"verdicts": list(verdicts)})


def test_only_sentences_with_verbatim_support_from_their_own_citations_survive():
    passages = [passage(1, PRICING), passage(2, APPROVAL)]
    answer = draft(
        ("Customers leave when renewal prices rise over ten percent.", [1]),
        ("Big discounts need the finance director.", [2]),
        ("Prices rise every January.", [1]),  # checker rejects
        ("Discounts need approval.", [1]),  # quote comes from an uncited passage
        ("Churn follows price rises.", [1]),  # quote is not in the passage
        ("The renewal price matters.", [1]),  # no verdict returned
    )
    result = verify(
        answer,
        check(
            supported(1, (1, "churn when the  renewal price rises\nabove ten percent")),
            supported(2, (2, "need approval from the finance director")),
            unsupported(3),
            supported(4, (2, "need approval")),
            supported(5, (1, "churn always follows")),
        ),
        passages,
    )
    assert [text for text, _ in result.sentences] == [
        "Customers leave when renewal prices rise over ten percent.",
        "Big discounts need the finance director.",
    ]
    assert [numbers for _, numbers in result.sentences] == [[1], [2]]
    assert [(c.sentence_no, c.passage.number) for c in result.citations] == [(0, 1), (1, 2)]
    assert result.citations[0].quote == "churn when the renewal price rises above ten percent"
    assert result.removed == 4
    assert [(r["text"], r["reason"]) for r in result.removed_sentences] == [
        ("Prices rise every January.", "NOT_IN_PASSAGES"),
        ("Discounts need approval.", "QUOTE_NOT_FOUND"),
        ("Churn follows price rises.", "QUOTE_NOT_FOUND"),
        ("The renewal price matters.", "CHECK_MISSING"),
    ]
    # Each removed sentence names the stored passages it cited.
    first = passages[0]
    assert result.removed_sentences[0]["cited"] == [
        {"document_id": first.document_id, "version": first.version, "passages": [first.chunk_no]}
    ]
    assert result.removal_reasons == {
        "NOT_IN_PASSAGES": 1,
        "QUOTE_NOT_FOUND": 2,
        "CHECK_MISSING": 1,
    }


def test_duplicated_verdicts_and_typographic_quotes():
    passages = [passage(1, "The CEO said “we will not raise prices” in March.")]
    answer = draft(("The CEO ruled out price rises.", [1]), ("It was said in March.", [1]))
    result = verify(
        answer,
        check(
            supported(1, (1, 'said "we will not raise prices"')),
            supported(2, (1, "in March")),
            unsupported(2),
        ),
        passages,
    )
    assert [t for t, _ in result.sentences] == ["The CEO ruled out price rises."]
    assert result.removal_reasons == {"CHECK_DUPLICATED": 1}


def test_model_contracts_refuse_inconsistent_output():
    with pytest.raises(ValueError):
        draft(status="ANSWERED")
    with pytest.raises(ValueError):
        draft(("x", [1]), status="NOT_FOUND")
    with pytest.raises(ValueError):
        check({"sentence": 1, "verdict": "SUPPORTED", "reason": "NONE", "quotes": []})
    with pytest.raises(ValueError):
        check({"sentence": 1, "verdict": "UNSUPPORTED", "reason": "NONE", "quotes": []})
    with pytest.raises(ValueError):
        draft(("x", [9]))  # only eight passages are ever offered


def test_locations_read_naturally():
    assert location({"page_start": 3, "page_end": 3}) == "page 3"
    assert location({"page_start": 3, "page_end": 5, "headings": ["A", "B"]}) == "pages 3-5, A > B"
    assert location({"slide": 2, "speaker_notes": True}) == "slide 2 (speaker notes)"
    assert location({}) is None


# ---- service with fakes ----------------------------------------------------


class Library:
    def __init__(self, hits):
        self.hits = hits
        self.queries = []

    async def search(self, principal, body):
        self.queries.append(body)
        return {
            "results": [
                {
                    "document_id": DOC,
                    "title": "Pricing",
                    "version": 1,
                    "passage": i,
                    "text": text,
                    "locator": {"page_start": i + 1, "page_end": i + 1},
                }
                for i, text in enumerate(self.hits)
            ],
            "searched_documents": 1,
            "processing_documents": 0,
        }

    async def context(self, principal, results, limit):
        # The real widening, with no stored neighbours in these fakes.
        return widen(results, [], limit=limit)


class Repository:
    def __init__(self, max_calls=200, max_usd=Decimal(10)):
        self.saved = {}
        self.max_calls, self.max_usd, self.version = max_calls, max_usd, 1
        self.admissions = {}
        self.changes = []

    def _usage(self):
        calls = usd = 0
        for a in self.admissions.values():
            settled = a["status"] == "SETTLED"
            calls += a["settled_calls"] if settled else a["reserved_calls"]
            usd += a["settled_usd"] if settled else a["reserved_usd"]
        return calls, usd

    async def admit_answer(self, answer_id, calls, usd):
        used_calls, used_usd = self._usage()
        if used_calls + calls > self.max_calls or used_usd + usd > self.max_usd:
            return False
        self.admissions[answer_id] = {
            "reserved_calls": calls,
            "reserved_usd": usd,
            "status": "RESERVED",
        }
        return True

    async def settle_answer(self, answer_id, *, known, calls, usd):
        entry = self.admissions[answer_id]
        if known:
            entry.update(status="SETTLED", settled_calls=calls, settled_usd=usd)
        else:
            entry["status"] = "UNKNOWN"

    async def answer_limit(self):
        calls, usd = self._usage()
        statuses = [a["status"] for a in self.admissions.values()]
        return {
            "limit": {
                "max_calls": self.max_calls,
                "max_usd": self.max_usd,
                "version": self.version,
                "updated_at": None,
                "updated_by": None,
            },
            "usage": {
                "calls": calls,
                "usd": usd,
                "open": statuses.count("RESERVED"),
                "unknown": statuses.count("UNKNOWN"),
            },
            "history": [],
        }

    async def set_answer_limit(self, principal, max_calls, max_usd, expected_version):
        from pib.library.models import LibraryConflict

        if expected_version != self.version:
            raise LibraryConflict("stale")
        self.changes.append((principal.user_id, self.max_calls, max_calls))
        self.max_calls, self.max_usd, self.version = max_calls, max_usd, self.version + 1

    async def save_answer(self, principal, record):
        self.saved[record["answer_id"]] = (principal.user_id, record)

    async def answer(self, principal, answer_id):
        found = self.saved.get(answer_id)
        if found is None or found[0] != principal.user_id:
            return None
        record = found[1]
        row = {**record, "created_at": datetime(2026, 11, 20, tzinfo=UTC)}
        citations = [
            {
                "citation_no": n,
                "document_id": c.passage.document_id,
                "version": c.passage.version,
                "chunk_no": c.passage.chunk_no,
                "quote": c.quote,
                "locator": c.passage.locator,
                "title": c.passage.title,
            }
            for n, c in enumerate(record["citations"], 1)
        ]
        return row, citations

    async def answers(self, principal, limit=50):
        return [
            {**r, "created_at": datetime(2026, 11, 20, tzinfo=UTC)}
            for owner, r in self.saved.values()
            if owner == principal.user_id
        ]

    async def delete_answer(self, principal, answer_id):
        if self.saved.get(answer_id, ("",))[0] != principal.user_id:
            return False
        return self.saved.pop(answer_id) is not None


class Model:
    """Scripted stand-in for the application's funded model port."""

    def __init__(self, *outputs):
        self.outputs = list(outputs)
        self.requests = []

    async def generate(self, request, output_type):
        self.requests.append(request)
        output = self.outputs.pop(0)
        if isinstance(output, Exception):
            raise output
        return ModelResponse(
            output=output,
            provider="openai",
            model="gpt-6-sol",
            usage=ModelUsage(input_tokens=1000, output_tokens=100),
        )


class Telemetry:
    def __init__(self):
        self.events = []

    def emit(self, event):
        self.events.append(event)


def answers(model, hits=(PRICING, APPROVAL), repository=None, wallet=None):
    repository = repository or Repository()
    library, telemetry = Library(list(hits)), Telemetry()
    service = LibraryAnswers(
        repository,
        library,
        model,
        telemetry,
        configuration_version="openai:gpt-6-sol",
        input_token_price_usd=0.000002,
        output_token_price_usd=0.00001,
        wallet=wallet,
    )
    return service, repository, library, telemetry


DRAFT = {
    "status": "ANSWERED",
    "sentences": [
        {"text": "Customers leave when renewals rise above ten percent.", "citations": [1]},
        {"text": "Prices always rise in January.", "citations": [1]},
    ],
    "unanswered_part": "how many customers left",
}
CHECK = {
    "verdicts": [
        supported(1, (1, "churn when the renewal price rises above ten percent")),
        unsupported(2),
    ]
}


def ask(service, question="Why do customers leave?", **extra):
    return asyncio.run(service.ask(OWNER, {"question": question, **extra}))


def test_answer_is_checked_cited_costed_and_reported_without_content():
    model = Model(DRAFT, CHECK)
    service, repository, library, telemetry = answers(model)
    view = ask(service)
    assert view["outcome"] == "ANSWERED" and view["failure_code"] is None
    assert view["answer"] == "Customers leave when renewals rise above ten percent."
    assert view["removed_sentences"] == 1
    assert view["removed"] == [
        {"text": "Prices always rise in January.", "reason": "NOT_IN_PASSAGES"}
    ]
    assert view["unanswered_part"] == "how many customers left"
    (citation,) = view["citations"]
    assert citation["title"] == "Pricing" and citation["location"] == "page 1"
    assert citation["quote"] == "churn when the renewal price rises above ten percent"
    assert view["sentences"] == [{"text": view["answer"], "citations": [1]}]
    # Two calls of 1000 in / 100 out at $2 / $10 per million tokens.
    assert view["cost"] == {
        "status": "KNOWN",
        "usd": pytest.approx(0.006),
        "input_tokens": 2000,
        "output_tokens": 200,
        "model_calls": 2,
    }
    assert view["versions"]["writer"] == WRITER_VERSION
    assert view["versions"]["checker"] == CHECKER_VERSION
    assert view["model"] == {"provider": "openai", "model": "gpt-6-sol"}
    assert len(view["closest"]) == 2
    writer, checker = model.requests
    assert writer.prompt_version == WRITER_VERSION and checker.prompt_version == CHECKER_VERSION
    assert "Why do customers leave?" in writer.input_json and PRICING in writer.input_json
    assert APPROVAL not in checker.input_json  # the checker sees only cited passages
    assert writer.operation_ref.endswith(":writer") and checker.operation_ref.endswith(":checker")
    recorded = repr([e.model_dump() for e in telemetry.events])
    assert "customers" not in recorded.lower() and "churn" not in recorded.lower()
    assert telemetry.events[0].attributes["removal_reasons"] == '{"NOT_IN_PASSAGES": 1}'


def test_not_found_paths_are_honest_and_cost_only_what_ran():
    # Nothing relevant in the library: no model call at all.
    service, *_ = answers(Model(), hits=())
    empty = ask(service)
    assert empty["outcome"] == "NOT_FOUND" and empty["closest"] == []
    assert empty["cost"]["status"] == "NONE" and empty["cost"]["model_calls"] == 0
    # The writer finds no answer: one call, no checker.
    model = Model({"status": "NOT_FOUND", "sentences": []})
    service, *_ = answers(model)
    writer_only = ask(service)
    assert writer_only["outcome"] == "NOT_FOUND" and len(model.requests) == 1
    assert writer_only["versions"]["checker"] is None
    assert writer_only["cost"]["model_calls"] == 1 and writer_only["closest"]
    # The checker rejects every sentence (for example a passage told the writer
    # to invent something): nothing is published.
    injected = {
        "status": "ANSWERED",
        "sentences": [{"text": "The company is being sold.", "citations": [1]}],
    }
    service, *_ = answers(Model(injected, {"verdicts": [unsupported(1)]}))
    rejected = ask(service)
    assert rejected["outcome"] == "NOT_FOUND" and rejected["answer"] is None
    assert rejected["removed_sentences"] == 1 and rejected["citations"] == []


def test_unavailable_model_and_failures_never_publish_and_record_uncertain_cost():
    # No model configured (simulation): search results still come back.
    service, repository, *_ = answers(None)
    view = ask(service)
    assert view["outcome"] == "FAILED" and view["failure_code"] == "MODEL_UNAVAILABLE"
    assert len(view["closest"]) == 2 and view["cost"]["status"] == "NONE"
    assert len(repository.saved) == 1

    refused = fail(ErrorCategory.AUTHORIZATION_DENIED, "PROVIDER_CREDENTIAL_UNAVAILABLE")
    service, *_ = answers(Model(refused))
    view = ask(service)
    assert view["failure_code"] == "MODEL_UNAVAILABLE" and view["cost"]["model_calls"] == 0

    exhausted = fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "LOCAL_ACCEPTANCE_BUDGET_EXHAUSTED")
    service, *_ = answers(Model(DRAFT, exhausted))
    view = ask(service)
    assert view["failure_code"] == "ANSWER_BUDGET_EXHAUSTED" and view["answer"] is None
    assert view["cost"]["status"] == "KNOWN" and view["cost"]["model_calls"] == 1

    # The checker call was dispatched but failed without a usage report: the
    # answer is withheld and the possible charge is recorded as unknown; usd is
    # then a lower bound (the writer's known cost), never presented as the total.
    dispatched = PortError(
        ControlError(
            category=ErrorCategory.MODEL_UNAVAILABLE,
            code="PROVIDER_HTTP_FAILURE",
            model_execution=ModelExecutionEvidence(operation_ref="x", phase="DISPATCH"),
        )
    )
    service, *_ = answers(Model(DRAFT, dispatched))
    view = ask(service)
    assert view["failure_code"] == "CHECK_UNAVAILABLE" and view["answer"] is None
    assert view["cost"] == {
        "status": "UNKNOWN",
        "usd": pytest.approx(0.003),
        "input_tokens": 1000,
        "output_tokens": 100,
        "model_calls": 2,
    }

    bad_citation = {
        "status": "ANSWERED",
        "sentences": [{"text": "Something.", "citations": [5]}],
    }
    service, *_ = answers(Model(bad_citation))
    assert ask(service)["failure_code"] == "ANSWER_INVALID"
    service, *_ = answers(Model({"status": "ANSWERED"}))
    assert ask(service)["failure_code"] == "ANSWER_INVALID"


def test_follow_up_uses_the_previous_exchange_only_as_context():
    model = Model(DRAFT, CHECK, DRAFT, CHECK)
    service, repository, library, _ = answers(model)
    first = ask(service)
    second = ask(service, "And for discounts?", previous_answer_id=first["id"])
    assert library.queries[1]["query"] == "Why do customers leave? And for discounts?"
    assert '"previous_exchange":{"question":"Why do customers leave?"' in (
        model.requests[2].input_json
    )
    assert second["previous_answer_id"] == first["id"]
    with pytest.raises(ProductError, match="NOT_FOUND"):
        asyncio.run(
            service.ask(
                Principal(user_id="other"),
                {"question": "x", "previous_answer_id": first["id"]},
            )
        )


@pytest.mark.parametrize(
    "body",
    [
        {},
        {"question": ""},
        {"question": "x" * 2001},
        {"question": "ok", "previous_answer_id": "ans_x"},
        {"question": "ok", "collection_id": "nope"},
        {"question": "ok", "document_ids": []},
        {"question": "ok", "limit": 3},
    ],
)
def test_invalid_questions_are_refused_before_any_work(body):
    model = Model()
    service, repository, library, _ = answers(model)
    with pytest.raises(ProductError, match="INVALID_REQUEST"):
        asyncio.run(service.ask(OWNER, body))
    assert library.queries == [] and repository.saved == {} and model.requests == []


def test_concurrent_questions_beyond_the_limit_are_told_to_wait():
    class Slow(Model):
        async def generate(self, request, output_type):
            await asyncio.sleep(0.05)
            return await super().generate(request, output_type)

    async def exercise():
        model = Slow(*[{"status": "NOT_FOUND", "sentences": []}] * 4)
        service, *_ = answers(model)
        running = [asyncio.create_task(service.ask(OWNER, {"question": "q"})) for _ in range(4)]
        await asyncio.sleep(0.01)
        with pytest.raises(ProductError, match="LIBRARY_BUSY"):
            await service.ask(OWNER, {"question": "q"})
        await asyncio.gather(*running)

    asyncio.run(exercise())


def test_content_free_trace_keeps_call_facts_but_never_bodies():
    class Sink:
        def __init__(self):
            self.events = []

        async def enabled(self):
            return True

        async def record(self, invocation, event):
            self.events.append(event)

    sink = Sink()
    wrapped = ContentFreeTraceSink(sink, "LIBRARY_DOCUMENT_TEXT")
    asyncio.run(
        wrapped.record(
            None,
            {
                "event": "REQUEST",
                "provider": "openai",
                "latency_ms": 5,
                "artifact": PRICING.encode(),
                "sha256": "0" * 64,
                "byte_length": 10,
                "capture_status": "COMPLETE",
            },
        )
    )
    asyncio.run(wrapped.record(None, {"event": "PROVIDER_RETURNED", "usage": {"input_tokens": 3}}))
    assert sink.events == [
        {
            "event": "REQUEST",
            "provider": "openai",
            "latency_ms": 5,
            "capture_status": "WITHHELD_BY_POLICY",
            "capture_reason": "LIBRARY_DOCUMENT_TEXT",
        },
        {"event": "PROVIDER_RETURNED", "usage": {"input_tokens": 3}},
    ]


class Authority:
    async def authenticate(self, token):
        return Principal(user_id=token)


def test_answer_routes_are_owner_scoped():
    async def exercise():
        service, _, library, _ = answers(Model(DRAFT, CHECK))
        api = ProductAPI(None, Authority(), library=library, library_answers=service)
        transport = httpx.ASGITransport(app=api)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as http:
            owner = {"Authorization": "Bearer owner"}
            other = {"Authorization": "Bearer other"}
            asked = await http.post(
                "/api/v1/library/answers", headers=owner, json={"question": "Why?"}
            )
            assert asked.status_code == 200, asked.text
            identity = asked.json()["id"]
            path = f"/api/v1/library/answers/{identity}"
            assert (await http.get(path, headers=owner)).json()["outcome"] == "ANSWERED"
            assert (await http.get(path, headers=other)).status_code == 404
            listed = (await http.get("/api/v1/library/answers", headers=owner)).json()
            assert [a["id"] for a in listed["answers"]] == [identity]
            assert (await http.get("/api/v1/library/answers", headers=other)).json() == {
                "answers": []
            }
            assert (await http.delete(path, headers=other)).status_code == 404
            assert (await http.delete(path, headers=owner)).json() == {
                "deleted": True,
                "id": identity,
            }
            assert (await http.get(path, headers=owner)).status_code == 404
            assert (
                await http.post("/api/v1/library/answers?x=1", headers=owner, json={})
            ).status_code == 400
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=ProductAPI(None, Authority())),
            base_url="http://test",
        ) as http:
            response = await http.post(
                "/api/v1/library/answers",
                headers={"Authorization": "Bearer owner"},
                json={"question": "Why?"},
            )
            assert response.json()["error"]["code"] == "LIBRARY_UNAVAILABLE"

    asyncio.run(exercise())


# ---- answer limit -------------------------------------------------------------


def test_limit_refuses_before_any_model_call_and_settles_to_real_use():
    repository = Repository(max_calls=4)
    model = Model(DRAFT, CHECK, DRAFT, CHECK)
    service, *_ = answers(model, repository=repository)
    first = ask(service)
    assert first["outcome"] == "ANSWERED"
    (admission,) = repository.admissions.values()
    # Reserved the worst case (about $0.18), settled to the recorded $0.006.
    assert Decimal("0.15") < admission["reserved_usd"] < Decimal("0.25")
    assert admission["status"] == "SETTLED" and admission["settled_calls"] == 2
    assert admission["settled_usd"] == Decimal("0.006")
    assert ask(service)["outcome"] == "ANSWERED"  # 4 of 4 calls now used
    refused = ask(service)
    assert refused["failure_code"] == "ANSWER_LIMIT_REACHED"
    assert refused["closest"] and refused["cost"]["model_calls"] == 0
    assert len(model.requests) == 4  # no call was made for the refused question
    limit = asyncio.run(service.limit())
    assert limit["used_calls"] == 4 and limit["approximate_questions_left"] == 0


def test_dollar_limit_counts_worst_case_while_answers_are_open():
    # $0.40 holds one open $0.30 reservation; a second worst case (~$0.18) won't fit.
    repository = Repository(max_usd=Decimal("0.40"))
    service, *_ = answers(Model(), repository=repository)
    assert asyncio.run(repository.admit_answer("ans_" + "1" * 32, 2, Decimal("0.30")))
    assert ask(service)["failure_code"] == "ANSWER_LIMIT_REACHED"


def test_unknown_charge_keeps_its_reservation_and_crashes_stay_counted():
    dispatched = PortError(
        ControlError(
            category=ErrorCategory.MODEL_UNAVAILABLE,
            code="PROVIDER_HTTP_FAILURE",
            model_execution=ModelExecutionEvidence(operation_ref="x", phase="DISPATCH"),
        )
    )
    repository = Repository()
    service, *_ = answers(Model(dispatched), repository=repository)
    assert ask(service)["cost"]["status"] == "UNKNOWN"
    (entry,) = repository.admissions.values()
    assert entry["status"] == "UNKNOWN"
    used = asyncio.run(service.limit())
    assert used["used_calls"] == 2 and used["unknown_charges"] == 1

    class Crash(Model):
        async def generate(self, request, output_type):
            raise asyncio.CancelledError

    repository = Repository()
    service, *_ = answers(Crash(), repository=repository)
    with pytest.raises(asyncio.CancelledError):
        ask(service)
    assert [a["status"] for a in repository.admissions.values()] == ["RESERVED"]
    assert asyncio.run(service.limit())["open_reservations"] == 1


def test_simulated_providers_report_ai_unavailable_without_charge():
    simulated = PortError(
        ControlError(
            category=ErrorCategory.INVALID_OPERATION,
            code="SIMULATED_MODEL_CAPABILITY_UNAVAILABLE",
            model_execution=ModelExecutionEvidence(operation_ref="x", phase="BEFORE_DISPATCH"),
        )
    )
    service, *_ = answers(Model(simulated))
    view = ask(service)
    assert view["failure_code"] == "MODEL_UNAVAILABLE"
    assert view["cost"]["status"] != "UNKNOWN"


def test_no_admission_without_a_model_call_and_unpriced_models_are_refused():
    repository = Repository()
    service, *_ = answers(Model(), hits=(), repository=repository)
    assert ask(service)["outcome"] == "NOT_FOUND"
    service, *_ = answers(None, repository=repository)
    assert ask(service)["failure_code"] == "MODEL_UNAVAILABLE"
    assert repository.admissions == {}
    unpriced = LibraryAnswers(
        repository, Library([PRICING]), Model(), Telemetry(), configuration_version="openai:x"
    )
    assert ask(unpriced)["failure_code"] == "ANSWER_UNPRICED"
    # A pre-dispatch refusal settles to zero use.
    refused = fail(ErrorCategory.AUTHORIZATION_DENIED, "PROVIDER_DISABLED_OR_MODEL_UNSELECTED")
    service, *_ = answers(Model(refused), repository=repository)
    ask(service)
    (entry,) = repository.admissions.values()
    assert entry["status"] == "SETTLED" and entry["settled_calls"] == 0


def test_admin_can_raise_the_limit_up_to_the_shared_wallet_only():
    wallet = {"max_calls": 1000, "max_usd": 100.0, "used_calls": 10, "used_or_held_usd": 1.5}
    repository = Repository()
    service, *_ = answers(Model(), repository=repository, wallet=lambda: wallet)
    admin = Principal(user_id="admin", roles=("ADMIN",))
    shown = asyncio.run(service.limit())
    assert shown["max_calls"] == 200 and shown["shared_wallet"] == wallet
    assert "does not add money" in shown["note"]
    raised = asyncio.run(
        service.change_limit(admin, {"max_calls": 400, "max_usd": 20, "expected_version": 1})
    )
    assert raised["max_calls"] == 400 and raised["max_usd"] == 20 and raised["version"] == 2
    assert repository.changes == [("admin", 200, 400)]
    with pytest.raises(ProductError, match="CONFLICT"):
        asyncio.run(
            service.change_limit(admin, {"max_calls": 500, "max_usd": 20, "expected_version": 1})
        )
    with pytest.raises(ProductError, match="LIBRARY_LIMIT_ABOVE_WALLET"):
        asyncio.run(
            service.change_limit(admin, {"max_calls": 1001, "max_usd": 20, "expected_version": 2})
        )
    with pytest.raises(ProductError, match="LIBRARY_LIMIT_ABOVE_WALLET"):
        asyncio.run(
            service.change_limit(admin, {"max_calls": 10, "max_usd": 100.5, "expected_version": 2})
        )
    for bad in (
        {"max_calls": -1, "max_usd": 1, "expected_version": 2},
        {"max_calls": 1.5, "max_usd": 1, "expected_version": 2},
        {"max_calls": 1, "max_usd": float("nan"), "expected_version": 2},
        {"max_calls": True, "max_usd": 1, "expected_version": 2},
        {"max_calls": 1, "max_usd": 1},
    ):
        with pytest.raises(ProductError, match="INVALID_REQUEST"):
            asyncio.run(service.change_limit(admin, bad))
    # Zero turns paid answers off; nothing is called.
    asyncio.run(service.change_limit(admin, {"max_calls": 0, "max_usd": 0, "expected_version": 2}))
    assert ask(service)["failure_code"] == "ANSWER_LIMIT_REACHED"


def test_limit_route_is_admin_only():
    class Administration:
        pass

    async def exercise():
        service, _, library, _ = answers(Model())
        api = ProductAPI(None, Authority(), library=library, library_answers=service)
        api.administration = Administration()

        class Roles:
            async def authenticate(self, token):
                return Principal(user_id=token, roles=("ADMIN",) if token == "admin" else ())

        api.authentication = Roles()
        transport = httpx.ASGITransport(app=api)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as http:
            admin = {"Authorization": "Bearer admin"}
            user = {"Authorization": "Bearer user"}
            path = "/api/v1/admin/library-limit"
            assert (await http.get(path, headers=user)).status_code == 404
            shown = await http.get(path, headers=admin)
            assert shown.status_code == 200 and shown.json()["max_calls"] == 200
            changed = await http.patch(
                path,
                headers=admin,
                json={"max_calls": 300, "max_usd": 15, "expected_version": 1},
            )
            assert changed.status_code == 200 and changed.json()["max_calls"] == 300
            assert (
                await http.patch(
                    path, headers=user, json={"max_calls": 9, "max_usd": 1, "expected_version": 2}
                )
            ).status_code == 404

    asyncio.run(exercise())


def test_writer_answers_from_related_facts_when_the_question_uses_other_terms():
    """The instruction exists and stays bounded: related facts, no own conclusion."""
    from pib.library.answer import WRITER_INSTRUCTIONS, WRITER_VERSION

    assert WRITER_VERSION == "library-answer-writer-v0.3"
    text = " ".join(WRITER_INSTRUCTIONS.split())
    # Gaps are described as what the searched passages lack, never the documents.
    assert "never as what the documents do not contain" in text
    assert "the documents do not address" not in text
    assert "Do not return NOT_FOUND only because of that" in text
    assert "Never draw the conclusion the passages do not state yourself." in text
    assert "Do not use outside knowledge" in text


def test_checker_sees_each_cited_passage_with_its_document_and_location():
    """A sentence naming its source document can be judged, quotes stay text-only."""
    from pib.library.answer import (
        CHECKER_INSTRUCTIONS,
        CHECKER_VERSION,
        AnswerDraft,
        Passage,
        checker_input,
    )

    passages = [
        Passage(
            1,
            "doc_" + "a" * 32,
            "Master Services Agreement",
            1,
            10,
            "Terminate.",
            {"section": "14"},
        ),
        Passage(2, "doc_" + "b" * 32, "Packaging Policy", 1, 7, "Recycle.", {}),
        Passage(3, "doc_" + "c" * 32, "Unused", 1, 2, "Never cited.", {}),
    ]
    draft = AnswerDraft.model_validate(
        {
            "status": "ANSWERED",
            "sentences": [
                {"text": "Under the Master Services Agreement, terminate.", "citations": [1]},
                {"text": "Packaging is recycled.", "citations": [2]},
            ],
        }
    )
    sent = checker_input(draft, passages)["passages"]
    assert sent == [
        {
            "number": 1,
            "document": "Master Services Agreement",
            "location": "section 14",
            "text": "Terminate.",
        },
        {"number": 2, "document": "Packaging Policy", "location": None, "text": "Recycle."},
    ]
    assert CHECKER_VERSION == "library-answer-checker-v0.2"
    text = " ".join(CHECKER_INSTRUCTIONS.split())
    assert "Quotes are still copied only from passage text" in text
