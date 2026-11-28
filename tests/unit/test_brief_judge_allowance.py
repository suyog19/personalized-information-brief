"""The judge's own budget: the real ledger wrapper with a scripted provider."""

import json
from pathlib import Path
from typing import Any

import pytest

from pib.adapters.model.judge_allowance import JudgeAllowance
from pib.adapters.model.local_acceptance_budget import LocalAcceptanceBudget
from pib.application.brief_judge import BriefJudge
from pib.application.models import ProductError
from pib.bootstrap import brief_judge as composition
from pib.model.models import ModelResponse, ModelUsage
from tests.presentation_support import OWNER, run
from tests.unit.test_brief_judge_core import assessment
from tests.unit.test_brief_judge_service import BRIEF, TRACKING, Briefs, Intents, Runs, Store

OPUS = (0.000004, 0.00002)
ADMIN = OWNER.model_copy(update={"roles": tuple({*OWNER.roles, "ADMIN"})})
USER = OWNER.model_copy(update={"roles": tuple(r for r in OWNER.roles if r != "ADMIN")})


class Provider:
    def __init__(self, output: dict[str, Any] | None = None) -> None:
        self.calls = 0
        self.output = output or {}

    async def generate(self, request: Any, output_type: Any) -> ModelResponse:
        self.calls += 1
        return ModelResponse(
            output=self.output,
            provider="anthropic",
            model="claude-opus-5-5",
            usage=ModelUsage(input_tokens=12_000, output_tokens=3_000, cost_usd=0.108),
        )


def funded(tmp_path: Path, provider: Provider) -> tuple[BriefJudge, JudgeAllowance]:
    ledger = LocalAcceptanceBudget(provider, tmp_path / "judge-ledger.json", *OPUS)
    budget = JudgeAllowance(ledger)
    judge = BriefJudge(
        Briefs(), Runs(), Intents(), Store(), ledger,
        input_price_usd=OPUS[0], output_price_usd=OPUS[1], budget=budget,
    )  # fmt: skip
    return judge, budget


def output() -> dict[str, Any]:
    judge = BriefJudge(
        Briefs(),
        Runs(),
        Intents(),
        Store(),
        None,
        input_price_usd=OPUS[0],
        output_price_usd=OPUS[1],
    )

    async def case() -> dict[str, Any]:
        return (await judge._case(OWNER, TRACKING, BRIEF))[1]

    return assessment(run(case())).model_dump(mode="json")


def test_first_top_up_creates_the_budget_and_checks_draw_on_it(tmp_path: Path) -> None:
    provider = Provider(output())
    judge, _ = funded(tmp_path, provider)
    before = run(judge.overview(ADMIN, TRACKING, BRIEF))
    assert before["unavailable_reason"] == "NOT_ENABLED" and before["budget"] is None
    assert before["can_add_budget"] is True
    added = run(judge.add_budget(ADMIN, 5))
    assert (added["max_usd"], added["remaining_usd"], len(added["increases"])) == (5, 5, 1)
    ready = run(judge.overview(ADMIN, TRACKING, BRIEF))
    assert ready["available"] and ready["budget"]["checks_left"] >= 10
    view = run(judge.run(ADMIN, TRACKING, BRIEF))
    assert view["status"] == "COMPLETED" and provider.calls == 1
    ledger = json.loads((tmp_path / "judge-ledger.json").read_text())
    assert ledger["calls"][0]["charged_usd"] == pytest.approx(0.108)
    assert ledger["input_token_price_ceiling_usd"] == OPUS[0]
    after = run(judge.overview(ADMIN, TRACKING, BRIEF))["budget"]
    assert after["spent_usd"] == pytest.approx(0.108) and after["remaining_usd"] == pytest.approx(
        4.892
    )


def test_top_ups_add_up_are_recorded_and_bounded(tmp_path: Path) -> None:
    judge, budget = funded(tmp_path, Provider())
    run(judge.add_budget(ADMIN, 20))
    status = run(judge.add_budget(ADMIN, 15))
    assert status["max_usd"] == 35 and [i["usd"] for i in status["increases"]] == [20, 15]
    assert json.loads((tmp_path / "judge-ledger.json").read_text())["max_calls"] == 420
    for bad in (0.5, 25, float("nan")):
        with pytest.raises(ProductError, match="INVALID_REQUEST"):
            run(judge.add_budget(ADMIN, bad))
    for _ in range(3):
        run(judge.add_budget(ADMIN, 20))
    with pytest.raises(ProductError, match="JUDGE_ALLOWANCE_LIMIT"):
        run(judge.add_budget(ADMIN, 20))
    assert run(budget.status())["max_usd"] == 95


def test_low_budget_refuses_before_any_call_and_only_admins_add(tmp_path: Path) -> None:
    provider = Provider(output())
    judge, _ = funded(tmp_path, provider)
    with pytest.raises(ProductError, match="NOT_FOUND"):
        run(judge.add_budget(USER, 5))
    assert run(judge.overview(USER, TRACKING, BRIEF))["can_add_budget"] is False
    run(judge.add_budget(ADMIN, 1))
    ledger_path = tmp_path / "judge-ledger.json"
    ledger = json.loads(ledger_path.read_text())
    ledger["max_usd"] = 0.05  # Simulate a nearly spent budget.
    ledger_path.write_text(json.dumps(ledger))
    view = run(judge.overview(ADMIN, TRACKING, BRIEF))
    assert view["unavailable_reason"] == "ALLOWANCE_LOW" and view["budget"]["checks_left"] == 0
    with pytest.raises(ProductError, match="JUDGE_ALLOWANCE_LOW"):
        run(judge.run(ADMIN, TRACKING, BRIEF))
    assert provider.calls == 0


def test_composition_is_demo_only_and_simulation_never_offers_budget(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    research = type("R", (), {"briefs": Briefs(), "sessions": Runs()})()
    monkeypatch.setenv("PIB_DEPLOYMENT_ENVIRONMENT", "DEV")
    monkeypatch.setenv("PIB_DEV_AUTH", "platform")
    assert composition.compose_brief_judge(object(), research, Intents()) is None
    monkeypatch.setenv("PIB_DEV_AUTH", "simulated_email")
    monkeypatch.setenv("PIB_DEV_PROVIDERS", "simulated")
    judge = composition.compose_brief_judge(object(), research, Intents())
    assert judge is not None and judge.unavailable_reason == "SIMULATED" and judge.budget is None
    monkeypatch.setenv("PIB_DEV_PROVIDERS", "live")
    monkeypatch.setenv("PIB_LOCAL_ACCEPTANCE_LEDGER", str(tmp_path / "model-ledger.json"))
    judge = composition.compose_brief_judge(object(), research, Intents())
    assert judge is not None and judge.available and judge.budget is not None
    assert judge.budget.path == tmp_path / "judge-ledger.json"
