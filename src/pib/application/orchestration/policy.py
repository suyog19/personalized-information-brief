from typing import Literal

from pib.runtime.models import RunSnapshot, RunStatus


def product_state(snapshot: RunSnapshot) -> Literal["working", "needs_input", "saved", "error"]:
    if snapshot.status == RunStatus.WAITING_FOR_USER:
        return "needs_input"
    if snapshot.status == RunStatus.COMPLETED:
        # A semantic inability can complete a run without a canonical result.
        return "saved" if snapshot.result_ref else "error"
    if snapshot.status in (RunStatus.FAILED, RunStatus.CANCELLED):
        return "error"
    return "working"
