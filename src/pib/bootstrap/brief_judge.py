"""Compose the on-demand brief judge for a localhost Academic Demo only.

The judge has its own budget, `judge-ledger.json` beside the demo's model ledger,
priced at the judge model's tariff so it never shares or under-counts the research
allowance. An Admin creates and tops it up from the Quality check tab (Academic Demo
owner exception, 28 November 2026). Until then, or with simulated providers, the
judge reports itself unavailable and makes no call.
"""

import os
from pathlib import Path
from typing import Any

from pib.application.brief_judge import JUDGE_MODEL, JUDGE_PROVIDER, BriefJudge
from pib.application.model_catalog import STANDARD_TOKEN_PRICES

JUDGE_LEDGER = "judge-ledger.json"


def judge_ledger_path() -> Path | None:
    ledger = os.environ.get("PIB_LOCAL_ACCEPTANCE_LEDGER")
    return Path(ledger).with_name(JUDGE_LEDGER) if ledger else None


def compose_brief_judge(database: Any, research: Any, canonical: Any) -> BriefJudge | None:
    if research is None or research.briefs is None:
        return None
    if (
        os.environ.get("PIB_DEPLOYMENT_ENVIRONMENT") != "DEV"
        or os.environ.get("PIB_DEV_AUTH") != "simulated_email"
    ):
        return None  # Academic Demo only; no other installation gains a paid action.
    from pib.adapters.postgres.brief_judgments import PostgresBriefJudgments

    input_price, output_price = STANDARD_TOKEN_PRICES[JUDGE_PROVIDER][JUDGE_MODEL]
    live = os.environ.get("PIB_DEV_PROVIDERS") == "live"
    ledger = judge_ledger_path()
    model = budget = None
    if live and ledger is not None:
        from pib.adapters.model.fixed_provider import FixedProviderModel
        from pib.adapters.model.judge_allowance import JudgeAllowance
        from pib.adapters.model.local_acceptance_budget import LocalAcceptanceBudget

        funded = LocalAcceptanceBudget(
            FixedProviderModel(JUDGE_PROVIDER, JUDGE_MODEL), ledger, input_price, output_price
        )
        model, budget = funded, JudgeAllowance(funded)
    return BriefJudge(
        research.briefs,
        research.sessions,
        canonical,
        PostgresBriefJudgments(database),
        model,
        input_price_usd=input_price,
        output_price_usd=output_price,
        unavailable_reason=None if live else "SIMULATED",
        budget=budget,
    )
