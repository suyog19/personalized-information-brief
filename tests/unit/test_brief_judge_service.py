"""Brief judge service with a scripted model: control paths only, no provider call."""

import asyncio
from decimal import Decimal
from types import SimpleNamespace
from typing import Any

import pytest

from pib.application import brief_judge
from pib.application.brief_judge import BriefJudge
from pib.application.models import ProductError
from pib.core.errors import ErrorCategory
from pib.judge import core
from pib.model.binding import current_binding
from pib.model.models import ModelResponse, ModelUsage
from pib.runtime.policy import fail
from tests.presentation_support import OWNER, run
from tests.unit.test_brief_judge_core import assessment

TRACKING = "trk_" + "1" * 32
BRIEF = "brf_" + "2" * 32


class Briefs:
    async def evaluation_record(self, principal: Any, identity: str, brief_ref: str) -> dict:
        if (identity, brief_ref) != (TRACKING, BRIEF):
            raise ProductError("NOT_FOUND")
        return {
            "brief_id": brief_ref,
            "run_ref": "res_" + "3" * 32,
            "intent": {"canonical_ref": "intent:x", "canonical_version": 2},
            "conversation_id": "conversation:x",
            "published_at": "2026-11-22T05:10:00Z",
            "content": {
                "title": "T",
                "findings": [
                    {"finding_ref": "f1", "text": "A.", "citation_observation_refs": ["obs_1"]}
                ],
            },
            "observations": [
                {
                    "observation_ref": "obs_1",
                    "source_url": "https://docs.example.org/a",
                    "source_title": "A",
                    "retrieved_at": "2026-11-22T05:00:00Z",
                    # Like a real published snapshot: the brief keeps no page text.
                    "excerpt": None,
                }
            ],
        }


class Runs:
    """The run's retained observations hold the page text while their permit lasts."""

    def __init__(self, text: str | None = "Retained text.") -> None:
        self.text = text

    async def events(self, principal: Any, run_ref: str) -> tuple:
        return ({"kind": "research.inspect", "data": {"status": "OK"}},)

    async def observations(self, principal: Any, run_ref: str) -> tuple:
        if self.text is None:
            return ()
        return (SimpleNamespace(observation_ref="obs_1", excerpt=self.text),)


class Intents:
    async def get_version(self, principal: Any, conversation: str, version: int) -> Any:
        payload = SimpleNamespace(model_dump=lambda mode: {"goal": {"text": "Compare A and B"}})
        return SimpleNamespace(canonical_ref="intent:x", semantic_payload=payload)


class Store:
    def __init__(self) -> None:
        self.rows: dict[str, dict] = {}
        self.abandon_after: list[int | None] = []

    async def admit(
        self, principal: Any, record: dict, *, abandon_after_seconds: int | None = None
    ) -> bool:
        self.abandon_after.append(abandon_after_seconds)
        if any(
            r["status"] == "RUNNING" and r["brief_ref"] == record["brief_ref"]
            for r in self.rows.values()
        ):
            return False
        self.rows[record["judgment_id"]] = record | {
            "status": "RUNNING",
            "failure_code": None,
            "assessment": None,
            "validation_errors": [],
            "cost_status": "NONE",
            "cost_usd": None,
            "started_at": "2026-11-28T09:00:00Z",
            "completed_at": None,
        }
        return True

    async def complete(self, principal: Any, judgment_id: str, result: dict) -> None:
        assert self.rows[judgment_id]["status"] == "RUNNING"
        self.rows[judgment_id] |= result | {"completed_at": "2026-11-28T09:01:00Z"}

    async def list(self, principal: Any, tracking: str, brief: str, limit: int = 20) -> list:
        return [r for r in reversed(list(self.rows.values())) if r["brief_ref"] == brief][:limit]


class Model:
    def __init__(self, outcome: Any) -> None:
        self.outcome, self.requests = outcome, []

    async def generate(self, request: Any, output_type: Any) -> ModelResponse:
        self.requests.append((request, current_binding()))
        if isinstance(self.outcome, Exception):
            raise self.outcome
        return ModelResponse(
            output=self.outcome,
            provider="anthropic",
            model="claude-opus-5-5",
            usage=ModelUsage(input_tokens=10_000, output_tokens=2_000, cost_usd=0.08),
        )


def judge(model: Any, store: Store | None = None) -> BriefJudge:
    return BriefJudge(
        Briefs(),
        Runs(),
        Intents(),
        store or Store(),
        model,
        input_price_usd=0.000004,
        output_price_usd=0.00002,
    )


def valid_output() -> dict:
    service = judge(None)

    async def case() -> dict:
        return (await service._case(OWNER, TRACKING, BRIEF))[1]

    return assessment(run(case())).model_dump(mode="json")


def test_overview_estimates_without_calling_the_model() -> None:
    model = Model(valid_output())
    view = run(judge(model).overview(OWNER, TRACKING, BRIEF))
    assert view["available"] and view["judgments"] == [] and model.requests == []
    assert Decimal(view["estimate"]["max_usd"]) > Decimal(view["estimate"]["typical_usd"]) > 0
    assert (view["findings"], view["sources"], view["rubric_version"]) == (
        1,
        1,
        core.RUBRIC_VERSION,
    )


def test_run_binds_the_judge_tariff_validates_and_records_known_cost() -> None:
    model, store = Model(valid_output()), Store()
    view = run(judge(model, store).run(OWNER, TRACKING, BRIEF))
    request, binding = model.requests[0]
    assert (binding.provider, binding.model, binding.input_price_usd) == (
        "anthropic",
        "claude-opus-5-5",
        0.000004,
    )
    assert (
        '"excerpt":"Retained text."' in request.input_json and "verdict" not in request.input_json
    )
    assert (
        view["status"] == "COMPLETED"
        and view["cost_status"] == "KNOWN"
        and view["cost_usd"] == "0.0800"
    )
    assert view["assessment"]["dimensions"]["overall_usefulness"]["score"] == "5"
    history = run(judge(model, store).overview(OWNER, TRACKING, BRIEF))["judgments"]
    assert [j["id"] for j in history] == [view["id"]]


def test_rule_breaking_answer_is_kept_as_invalid_never_repaired() -> None:
    output = valid_output()
    output["dimensions"]["intent_coverage"]["score"] = "2"  # no defect or evidence
    view = run(judge(Model(output)).run(OWNER, TRACKING, BRIEF))
    assert view["status"] == "INVALID" and any(
        "needs a defect" in e for e in view["validation_errors"]
    )
    assert view["assessment"]["dimensions"]["intent_coverage"]["score"] == "2"


@pytest.mark.parametrize(
    ("error", "code", "cost_status"),
    [
        (
            fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "LOCAL_BUDGET"),
            "JUDGE_ALLOWANCE_EXHAUSTED",
            "NONE",
        ),
        (
            fail(ErrorCategory.AUTHORIZATION_DENIED, "PROVIDER_CREDENTIAL_UNAVAILABLE"),
            "JUDGE_UNAVAILABLE",
            "NONE",
        ),
        (fail(ErrorCategory.TIMEOUT, "PROVIDER_TIMEOUT"), "JUDGE_TIMEOUT", "UNKNOWN"),
    ],
)
def test_failures_are_recorded_with_honest_cost(
    error: Exception, code: str, cost_status: str
) -> None:
    view = run(judge(Model(error)).run(OWNER, TRACKING, BRIEF))
    assert (view["status"], view["failure_code"], view["cost_status"]) == (
        "FAILED",
        code,
        cost_status,
    )


def test_unavailable_busy_and_foreign_briefs_are_refused() -> None:
    with pytest.raises(ProductError, match="JUDGE_UNAVAILABLE"):
        run(judge(None).run(OWNER, TRACKING, BRIEF))
    store = Store()
    run(store.admit(OWNER, {"judgment_id": "bjg_x", "brief_ref": BRIEF}))
    with pytest.raises(ProductError, match="JUDGE_BUSY"):
        run(judge(Model(valid_output()), store).run(OWNER, TRACKING, BRIEF))
    with pytest.raises(ProductError, match="NOT_FOUND"):
        run(judge(Model(valid_output())).run(OWNER, TRACKING, "brf_" + "9" * 32))


def test_page_text_comes_from_retained_run_observations_not_the_brief_snapshot() -> None:
    model = Model(valid_output())
    run(judge(model).run(OWNER, TRACKING, BRIEF))
    assert '"excerpt":"Retained text."' in model.requests[0][0].input_json
    view = run(judge(model).overview(OWNER, TRACKING, BRIEF))
    assert (view["sources"], view["sources_with_text"]) == (1, 1)


def test_missing_page_text_is_reported_before_any_check() -> None:
    service = BriefJudge(
        Briefs(), Runs(text=None), Intents(), Store(), Model(valid_output()),
        input_price_usd=0.000004, output_price_usd=0.00002,
    )  # fmt: skip
    view = run(service.overview(OWNER, TRACKING, BRIEF))
    assert (view["sources"], view["sources_with_text"]) == (1, 0)


class Hanging:
    """A provider call that never answers until its task is cancelled."""

    def __init__(self) -> None:
        self.started = asyncio.Event()

    async def generate(self, request: Any, output_type: Any) -> ModelResponse:
        self.started.set()
        await asyncio.Event().wait()
        raise AssertionError("unreachable")


def only_row(store: Store) -> dict:
    (row,) = store.rows.values()
    return row


def test_cancelled_check_is_settled_so_the_brief_can_be_checked_again() -> None:
    model, store = Hanging(), Store()
    service = judge(model, store)

    async def scenario() -> None:
        task = asyncio.create_task(service.run(OWNER, TRACKING, BRIEF))
        await model.started.wait()
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task

    run(scenario())
    row = only_row(store)
    # Whether the call reached the provider is unknown, so its cost is never zero.
    assert (row["status"], row["failure_code"], row["cost_status"], row["cost_usd"]) == (
        "FAILED",
        "JUDGE_INTERRUPTED",
        "UNKNOWN",
        None,
    )
    assert run(judge(Model(valid_output()), store).run(OWNER, TRACKING, BRIEF))["status"] == (
        "COMPLETED"
    )


def test_unexpected_error_is_settled_and_still_raised() -> None:
    store = Store()
    with pytest.raises(RuntimeError, match="bug"):
        run(judge(Model(RuntimeError("bug")), store).run(OWNER, TRACKING, BRIEF))
    row = only_row(store)
    assert (row["status"], row["failure_code"], row["cost_status"]) == (
        "FAILED",
        "JUDGE_INTERRUPTED",
        "UNKNOWN",
    )


def test_waiting_for_a_judge_slot_is_bounded_and_records_no_cost(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(brief_judge, "QUEUE_TIMEOUT_SECONDS", 0.01)
    model = Model(valid_output())
    service = judge(model)

    async def scenario() -> dict:
        for _ in range(2):  # Both of the process's slots are taken.
            await service._in_flight.acquire()
        return await service.run(OWNER, TRACKING, BRIEF)

    view = run(scenario())
    assert (view["status"], view["failure_code"], view["cost_status"]) == (
        "FAILED",
        "JUDGE_QUEUE_TIMEOUT",
        "NONE",
    )
    assert model.requests == []


def test_admission_reclaims_only_rows_older_than_any_live_check() -> None:
    store = Store()
    run(judge(Model(valid_output()), store).run(OWNER, TRACKING, BRIEF))
    assert store.abandon_after == [brief_judge.ABANDONED_AFTER_SECONDS]
    assert brief_judge.ABANDONED_AFTER_SECONDS > (
        brief_judge.QUEUE_TIMEOUT_SECONDS + brief_judge.JUDGE_TIMEOUT_SECONDS
    )
