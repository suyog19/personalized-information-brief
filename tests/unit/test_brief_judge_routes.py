"""Brief judge routes, explicit allowance amendment and launcher gate (control paths)."""

import asyncio
from pathlib import Path
from typing import Any

import httpx

from pib.api.product_api import ProductAPI
from pib.application.models import ProductError
from tests.presentation_support import OWNER
from tests.unit.test_brief_judge_service import (
    BRIEF,
    TRACKING,
    Model,
    Store,
    judge,
    valid_output,
)

OTHER = OWNER.model_copy(update={"user_id": OWNER.user_id + "-other"})
PATH = f"/api/v1/tracking/{TRACKING}/briefs/{BRIEF}/judgments"


class Authority:
    async def authenticate(self, token: str) -> Any:
        return OWNER if token == "owner" else OTHER


class Owned:
    async def owned(self, principal: Any, identity: str) -> None:
        if principal != OWNER or identity != TRACKING:
            raise ProductError("NOT_FOUND")


def api(service: Any) -> ProductAPI:
    return ProductAPI(Owned(), Authority(), brief_judge=service)  # type: ignore[arg-type]


def test_routes_are_owner_scoped_and_expose_the_capability() -> None:
    owner, other = {"Authorization": "Bearer owner"}, {"Authorization": "Bearer other"}
    model = Model(valid_output())

    async def exercise() -> None:
        transport = httpx.ASGITransport(app=api(judge(model, Store())))
        async with httpx.AsyncClient(transport=transport, base_url="http://t") as http:
            caps = await http.get("/api/v1/capabilities", headers=owner)
            assert caps.json()["brief_judge"] is True
            assert (await http.get(PATH)).status_code == 401
            assert (await http.get(PATH, headers=other)).status_code == 404
            assert (await http.post(PATH, headers=other, json={})).status_code == 404
            overview = await http.get(PATH, headers=owner)
            assert overview.status_code == 200 and overview.json()["judgments"] == []
            assert model.requests == []  # Reading the tab never calls the model.
            assert (await http.post(PATH, headers=owner, json={"x": 1})).status_code == 400
            assert (await http.post(PATH, headers=owner, content=b"{}")).status_code == 400
            done = await http.post(PATH, headers=owner, json={})
            assert done.status_code == 200, done.text
            assert done.json()["status"] == "COMPLETED" and len(model.requests) == 1
            history = (await http.get(PATH, headers=owner)).json()["judgments"]
            assert [j["id"] for j in history] == [done.json()["id"]]
            assert (await http.delete(PATH, headers=owner)).status_code == 404

    asyncio.run(exercise())


def test_without_the_service_the_route_and_capability_are_absent() -> None:
    async def exercise() -> None:
        transport = httpx.ASGITransport(app=api(None))
        headers = {"Authorization": "Bearer owner"}
        async with httpx.AsyncClient(transport=transport, base_url="http://t") as http:
            assert (
                "brief_judge"
                not in (await http.get("/api/v1/capabilities", headers=headers)).json()
            )
            assert (await http.get(PATH, headers=headers)).status_code == 404

    asyncio.run(exercise())


def test_unavailable_judge_reports_a_clear_error() -> None:
    async def exercise() -> None:
        transport = httpx.ASGITransport(app=api(judge(None)))
        headers = {"Authorization": "Bearer owner"}
        async with httpx.AsyncClient(transport=transport, base_url="http://t") as http:
            view = (await http.get(PATH, headers=headers)).json()
            assert view["available"] is False and view["unavailable_reason"] == "NOT_ENABLED"
            refused = await http.post(PATH, headers=headers, json={})
            assert refused.status_code == 503
            assert refused.json()["error"]["code"] == "JUDGE_UNAVAILABLE"

    asyncio.run(exercise())


def test_budget_route_is_admin_only_and_validated(tmp_path: Path) -> None:
    from pib.adapters.model.judge_allowance import JudgeAllowance
    from pib.adapters.model.local_acceptance_budget import LocalAcceptanceBudget
    from pib.application.brief_judge import BriefJudge
    from tests.unit.test_brief_judge_service import Briefs, Intents, Runs

    ledger = LocalAcceptanceBudget(Model({}), tmp_path / "judge-ledger.json", 0.000004, 0.00002)
    service = BriefJudge(
        Briefs(), Runs(), Intents(), Store(), ledger,
        input_price_usd=0.000004, output_price_usd=0.00002, budget=JudgeAllowance(ledger),
    )  # fmt: skip
    admin = OWNER.model_copy(update={"roles": tuple({*OWNER.roles, "ADMIN"})})

    class Roles:
        async def authenticate(self, token: str) -> Any:
            return admin if token == "admin" else OWNER.model_copy(update={"roles": ("USER",)})

    async def exercise() -> None:
        app = ProductAPI(Owned(), Roles(), brief_judge=service)  # type: ignore[arg-type]
        transport = httpx.ASGITransport(app=app)
        budget = "/api/v1/brief-judge/budget"
        async with httpx.AsyncClient(transport=transport, base_url="http://t") as http:
            user = {"Authorization": "Bearer user"}
            boss = {"Authorization": "Bearer admin"}
            assert (await http.post(budget, headers=user, json={"usd": 5})).status_code == 404
            for bad in ({}, {"usd": "5"}, {"usd": True}, {"usd": 5, "x": 1}, {"usd": 0.5}):
                assert (await http.post(budget, headers=boss, json=bad)).status_code == 400
            added = await http.post(budget, headers=boss, json={"usd": 5})
            assert added.status_code == 200 and added.json()["max_usd"] == 5
            assert (await http.get(budget, headers=boss)).status_code == 404

    asyncio.run(exercise())
