"""Product recovery choices, never execution or financial authority."""

from pib.application.models import FormationRecovery
from pib.runtime.models import RunSnapshot
from pib.runtime.policy import fingerprint


def formation_recovery(snapshot: RunSnapshot) -> tuple[FormationRecovery, str]:
    recovery = FormationRecovery(
        phase="working",
        reason="in_progress",
        run_id=snapshot.agent_run_id,
        revision=snapshot.revision,
        actions=("refresh",),
    )
    message = "I'm understanding your request before saving it."
    if snapshot.status == "WAITING_FOR_USER":
        return recovery.model_copy(update={"phase": "awaiting_input", "actions": ("answer",)}), (
            "I need one more detail before saving your request."
        )
    if snapshot.status not in {"FAILED", "CANCELLED", "COMPLETED"}:
        if snapshot.dependency_wait:
            message = "I'm waiting for access to become available. You can refresh this request."
        return recovery, message
    recovery = recovery.model_copy(
        update={
            "phase": "interrupted",
            "reason": "interrupted",
            "diagnostic_ref": "formation-"
            + fingerprint([snapshot.agent_run_id, snapshot.revision])[:16],
        }
    )
    message = (
        "I couldn't finish saving this request. Refresh to check its retained state. "
        "If it stays interrupted, contact the demo operator with the reference below."
    )
    if snapshot.status == "CANCELLED":
        message = "This request was cancelled. Automatic work has stopped."
        recovery = recovery.model_copy(update={"reason": "cancelled"})
    elif snapshot.status == "COMPLETED" and not snapshot.result_ref:
        message = "I couldn't finish saving this request. You can edit the retained request."
        recovery = recovery.model_copy(
            update={
                "reason": "needs_revision",
                "actions": ("refresh", "edit_request"),
            }
        )
    elif snapshot.error:
        error = snapshot.error
        if (
            error.code == "SIMULATED_MODEL_CAPABILITY_UNAVAILABLE"
            and error.model_execution is not None
            and error.model_execution.phase == "BEFORE_DISPATCH"
        ):
            message = (
                "AI execution is unavailable with simulated providers. Contact the demo operator."
            )
            recovery = recovery.model_copy(update={"reason": "capability_unavailable"})
        elif error.category == "AUTHORIZATION_DENIED":
            message = "Access is unavailable. Sign in again with an authorized account."
            recovery = recovery.model_copy(
                update={
                    "reason": "access_required",
                    "actions": ("refresh", "reauthenticate"),
                }
            )
        elif error.diagnostics or error.category in {"TIMEOUT", "PERSISTENCE_UNAVAILABLE"}:
            http_fail = error.diagnostics.http_failure if error.diagnostics else None
            if http_fail and getattr(http_fail, "error_code", None) == "credit_balance_exhausted":
                message = (
                    "The selected LLM provider reported insufficient quota / exhausted "
                    "credit balance (HTTP 429). Switch providers or update your API key "
                    "in Administration, then edit or retry your request."
                )
            else:
                message = (
                    "The LLM provider could not complete this request (check your API key, "
                    "model or quota in Administration). "
                    "You can update Administration and edit the retained request below."
                )
            recovery = recovery.model_copy(
                update={
                    "reason": "reconciliation_required",
                    "actions": ("refresh", "edit_request") if http_fail else ("refresh",),
                }
            )
        elif error.category == "RESOURCE_LIMIT_REACHED":
            message = "This request reached an execution limit. Automatic work has stopped."
            recovery = recovery.model_copy(update={"reason": "limit_reached"})
        elif error.category == "CONCURRENCY_CONFLICT":
            message = "This request changed elsewhere. Refresh to see the latest state."
            recovery = recovery.model_copy(update={"reason": "changed"})
        elif error.category == "VERSION_INCOMPATIBLE":
            message = (
                "This request needs a compatible application version. Contact the demo operator."
            )
            recovery = recovery.model_copy(update={"reason": "version_required"})
        elif error.category == "MODEL_UNAVAILABLE":
            message = (
                "AI is unavailable. Check access with the demo operator, then refresh this request."
            )
            recovery = recovery.model_copy(update={"reason": "service_unavailable"})
    return recovery, message
