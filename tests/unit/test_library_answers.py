"""Cited answers: verification rules, outcomes, cost and trace hygiene with a scripted model.

Fixtures establish control-path behaviour only, not real-model answer quality.
"""

import asyncio
from datetime import UTC, datetime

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


class Repository:
    def __init__(self):
        self.saved = {}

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


def answers(model, hits=(PRICING, APPROVAL)):
    repository, library, telemetry = Repository(), Library(list(hits)), Telemetry()
    service = LibraryAnswers(
        repository,
        library,
        model,
        telemetry,
        configuration_version="openai:gpt-6-sol",
        input_token_price_usd=0.000002,
        output_token_price_usd=0.00001,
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
