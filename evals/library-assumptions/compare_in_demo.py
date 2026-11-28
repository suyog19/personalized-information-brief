"""Runs Assumption Watch comparisons inside the running demo's runtime container.

PAID. Published briefs need real research, so this measures the comparison step on
made-up brief findings instead. It uses the demo's own funded model stack (the same
operator-selected provider, local acceptance ledger and dispatch lock as the running
server), the Library answer limit and the Assumption Watch monthly cap, through the
unchanged `AssumptionWatch._check`. Verdicts are captured, not stored: no check row
is written for a brief that does not exist. Admissions and their settled cost are
recorded as usual, so the spend appears in the Library usage.

Input on stdin (JSON): {"email", "max_usd", "cases": [{"id", "statement", "quote",
"assumption_id", "findings", "expected"}]}. Output on stdout: one JSON report.
Started by live_check.py; never run by hand without the owner's cost approval.
"""

import asyncio
import json
import os
import sys
from decimal import Decimal
from pathlib import Path
from typing import Any

from pib.adapters.model.provider_control import DatabaseControlledModel
from pib.adapters.postgres.database import Database
from pib.adapters.postgres.library_assumptions import PostgresAssumptions
from pib.adapters.postgres.operator_controls import PostgresOperatorProviderControls
from pib.adapters.postgres.pool import PoolSettings
from pib.adapters.postgres.telemetry import PostgresTelemetry
from pib.application.library_assumptions import AssumptionWatch
from pib.application.model_catalog import MODELS_BY_PROVIDER
from pib.bootstrap.developer_auth import LocalIdentity
from pib.bootstrap.execution_trace import execution_trace_service
from pib.bootstrap.library import compose_library

WORST_CASE_USD = 0.05  # one comparison's upper bound with the current model


class Capturing(PostgresAssumptions):
    """Admits and limits as usual, but keeps verdicts in memory instead of storing them."""

    def __init__(self, database: Database) -> None:
        super().__init__(database)
        self.records: list[dict[str, Any]] = []

    async def save_check(self, tenant, owner, assumption_id, brief_ref, record):  # type: ignore[no-untyped-def]
        self.records.append(dict(record))
        return False  # nothing stored, so nothing marked compared


def funded_model(database: Database) -> Any:
    """The demo server's model stack (see runtime_server.main, live demo branch)."""
    from pib.adapters.model.local_acceptance_budget import LocalAcceptanceBudget
    from pib.bootstrap.local_budget import load_budget_continuation
    from pib.bootstrap.model_selection import demo_model_selection_scope
    from pib.bootstrap.research import load_research_configuration

    budget_path = os.environ["PIB_LOCAL_ACCEPTANCE_LEDGER"]
    research_path = os.environ["PIB_RESEARCH_CONFIGURATION"]
    if os.environ.get("PIB_DEV_PROVIDERS") != "live" or os.environ.get(
        "PIB_LOCAL_CONVERSATION_CONFIG"
    ):
        raise SystemExit("expected the live Academic Demo configuration")
    capacity = load_research_configuration(
        Path(research_path)
    ).effective_limits.output_capacity_policy
    provider = DatabaseControlledModel(
        PostgresOperatorProviderControls(database),
        expected_provider="openai" if demo_model_selection_scope() else None,
        expected_model=None,
        standard_pricing=True,
        disable_cache_writes=True,
        timeout_seconds=180,
    )
    return LocalAcceptanceBudget(
        provider,
        Path(budget_path),
        float(os.environ["PIB_INPUT_TOKEN_PRICE_USD"]),
        float(os.environ["PIB_OUTPUT_TOKEN_PRICE_USD"]),
        continuation=load_budget_continuation(
            os.environ.get("PIB_LOCAL_BUDGET_CONTINUATION"), budget_path
        ),
        output_capacity_policy=capacity,
        lock_timeout_seconds=float(os.environ.get("PIB_MODEL_LOCK_TIMEOUT_SECONDS", "300")),
    )


async def run(request: dict[str, Any]) -> dict[str, Any]:
    database = Database(
        os.environ["PIB_POSTGRES_DSN"], pool_settings=PoolSettings.from_environment()
    )
    selection = await PostgresOperatorProviderControls(database).active()
    telemetry = PostgresTelemetry(database.dsn)
    library, _, answers = compose_library(
        database,
        telemetry,
        model=funded_model(database),
        configuration_version=selection["provider"]
        + ":"
        + (selection["model_id"] or MODELS_BY_PROVIDER[selection["provider"]][0]),
        input_token_price_usd=float(os.environ["PIB_INPUT_TOKEN_PRICE_USD"]),
        output_token_price_usd=float(os.environ["PIB_OUTPUT_TOKEN_PRICE_USD"]),
        trace_service=execution_trace_service(database),
    )
    assert library is not None and answers is not None
    store = Capturing(database)
    watch = AssumptionWatch(store, library, answers, telemetry)
    principal = LocalIdentity(os.environ["PIB_DEV_INSTANCE"], email_mode=True).email_principal(
        request["email"]
    )
    spent, rows, stopped = Decimal(0), [], None
    for case in request["cases"]:
        if float(spent) + WORST_CASE_USD > request["max_usd"]:
            stopped = f"cap: ${float(spent):.4f} spent here, next comparison could exceed the rest"
            break
        if (await answers.repository.answer_limit())["usage"]["unknown"]:
            stopped = "uncertain Library charge; stopped"
            break
        row = {
            "assumption_id": case["assumption_id"],
            "statement": case["statement"],
            "quote": case["quote"],
        }
        findings = [(f"fnd_eval_{n}", text) for n, text in enumerate(case["findings"], 1)]
        before = len(store.records)
        outcome, code = await watch._check(
            principal, "eval", "eval", row, "brf_eval_" + case["id"], findings
        )
        record = store.records[before] if len(store.records) > before else {}
        spent += record.get("cost_usd") or Decimal(0)
        rows.append(
            {
                "id": case["id"],
                "statement": case["statement"],
                "expected": case["expected"],
                "verdict": record.get("verdict"),
                "correct": record.get("verdict") in case["expected"],
                "outcome": outcome,
                "failure_code": code,
                "finding_quote": record.get("finding_quote"),
                "statement_quote": record.get("statement_quote"),
                "explanation": record.get("explanation"),
                "model": record.get("model_id"),
                "cost_status": record.get("cost_status"),
                "cost_usd": float(record["cost_usd"]) if record.get("cost_usd") else None,
            }
        )
        if outcome in ("STOP", "UNKNOWN"):
            stopped = f"{outcome}: {code}"
            break
    return {"spent_usd": float(spent), "stopped": stopped, "comparisons": rows}


if __name__ == "__main__":
    with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:
        report = runner.run(run(json.load(sys.stdin)))
    print(json.dumps(report, ensure_ascii=False))
