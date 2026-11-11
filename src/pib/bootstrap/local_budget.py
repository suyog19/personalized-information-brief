"""Load an explicit operator continuation without changing its original allowance."""

import json
from pathlib import Path

from pib.adapters.model.local_acceptance_budget import LocalBudgetContinuation


def load_budget_continuation(
    selected: str | None, ledger_path: str | None
) -> LocalBudgetContinuation | None:
    if not selected:
        return None
    if not ledger_path:
        raise ValueError("Budget continuation requires its existing ledger")
    path, ledger = Path(selected), Path(ledger_path)
    if path.stat().st_size > 16384 or ledger.stat().st_size > 1000000:
        raise ValueError("Budget continuation exceeds the bounded configuration")
    continuation = LocalBudgetContinuation.model_validate_json(path.read_text(encoding="utf-8-sig"))
    # The adapter rechecks this proof under its dispatch lock on every call.
    continuation.retained_indices(json.loads(ledger.read_text(encoding="utf-8-sig")))
    return continuation
