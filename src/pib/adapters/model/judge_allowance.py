"""The brief judge's own budget, a ledger beside the demo's model ledger.

Academic Demo exception (owner decision, 28 November 2026): on the owner's own
localhost demo, an Admin may create and top up this budget from the UI. Each top-up
is appended as a dated entry; recorded charges are never reset. Changes happen under
the same dispatch lock and atomic write as the ledger's own reservations, so a top-up
can never race a check in progress. Amounts are bounded per top-up and in total.
"""

import json
import math
from datetime import UTC, datetime
from typing import Any

from pib.adapters.model.local_acceptance_budget import LocalAcceptanceBudget, conversation_spend
from pib.application.models import ProductError

CALLS_PER_USD = 12
MIN_TOP_UP_USD = 1
MAX_TOP_UP_USD = 20
MAX_TOTAL_USD = 100
APPROVAL_REF = "academic-demo-v1:brief-judge-ui-v1"


class JudgeAllowance:
    def __init__(self, budget: LocalAcceptanceBudget) -> None:
        self.budget = budget
        self.path = budget.path

    def _status(self, ledger: dict[str, Any]) -> dict[str, Any]:
        spent = conversation_spend(ledger)
        maximum = float(ledger["max_usd"])
        return {
            "max_usd": round(maximum, 4),
            "spent_usd": round(spent, 4),
            "remaining_usd": round(max(0.0, maximum - spent), 4),
            "max_total_usd": MAX_TOTAL_USD,
            "top_up_range_usd": [MIN_TOP_UP_USD, MAX_TOP_UP_USD],
            "increases": list(ledger.get("allowance_increases", ())),
        }

    async def status(self) -> dict[str, Any] | None:
        if not self.path.exists():
            return None
        return self._status(json.loads(self.path.read_text(encoding="utf-8-sig")))

    async def add(self, usd: float) -> dict[str, Any]:
        if not (math.isfinite(usd) and MIN_TOP_UP_USD <= usd <= MAX_TOP_UP_USD):
            raise ProductError("INVALID_REQUEST")
        async with self.budget._lock:
            if self.path.exists():
                ledger = json.loads(self.path.read_text(encoding="utf-8-sig"))
            else:
                ledger = {
                    "approval_ref": APPROVAL_REF,
                    "max_usd": 0,
                    "max_calls": 0,
                    "single_attempt_per_operation": True,
                    "calls": [],
                    "input_token_price_ceiling_usd": self.budget.input_price,
                    "output_token_price_ceiling_usd": self.budget.output_price,
                    "allowance_increases": [],
                }
            if float(ledger["max_usd"]) + usd > MAX_TOTAL_USD:
                raise ProductError("JUDGE_ALLOWANCE_LIMIT")
            ledger["max_usd"] = round(float(ledger["max_usd"]) + usd, 6)
            ledger["max_calls"] = int(ledger["max_calls"]) + max(1, int(usd * CALLS_PER_USD))
            ledger.setdefault("allowance_increases", []).append(
                {"at": datetime.now(UTC).isoformat(), "usd": usd}
            )
            self.budget._save(ledger)
        return self._status(ledger)
