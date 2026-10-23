"""Authority-read terminal proof for an explicitly approved local disposition.

No provider dispatch, cancellation, charge settlement or ledger writes occur here.
The stopped writer must be shut down; the accountant additionally owns its lease.
"""

import hashlib
import json
from dataclasses import dataclass, field
from typing import Any

from pib.adapters.postgres.database import Database, owner_scope
from pib.identity.models import AuthorizationRequest, Principal
from pib.identity.ports import AuthorizationPort
from pib.persistence.research_execution import ResearchProgram, utc_now
from pib.runtime.policy import fingerprint

_ISSUER = object()


@dataclass(frozen=True)
class TerminalStudyProof:
    opening_sha256: str
    activities: tuple[str, ...]
    evidence_fingerprint: str
    checked_at: str
    owner_scope: str
    programme_ref: str
    _issuer: object = field(default=None, repr=False, compare=False)
    successor_programme_ref: str | None = None
    successor_programme_fingerprint: str | None = None
    successor_expires_at: str | None = None

    def authentic_for(self, owner: Principal, programme_ref: str) -> bool:
        return (
            self._issuer is _ISSUER
            and self.owner_scope == owner_scope(owner)
            and self.programme_ref == programme_ref
        )


async def prove_terminal_study(
    database: Database,
    authorization: AuthorizationPort,
    owner: Principal,
    programme_ref: str,
    original: bytes,
    component_receipt: dict[str, Any],
    successor_programme: ResearchProgram | None = None,
) -> TerminalStudyProof:
    """Only supports failed pre-handoff application work plus original component study.

    Original component execution has no application run. Its stopped receipt must
    match the first archived two-call prefix. Any child/feedback/STARTED operation
    requires separate reconciliation; this bounded mechanism cannot dispose it.
    """
    ledger = json.loads(original)
    refs = tuple(sorted(ledger["conversation_activities"]))
    frozen = json.loads(ledger["conversation_continuation"]["frozen_ledger_json"])
    while frozen.get("conversation_continuation"):
        frozen = json.loads(frozen["conversation_continuation"]["frozen_ledger_json"])
    if (
        component_receipt.get("status") != "STOPPED"
        or component_receipt.get("study_ref") != programme_ref
        or component_receipt.get("calls") != len(frozen["calls"])
        or component_receipt.get("unresolved_reserved_usd") != 0
        or component_receipt.get("settled_usd") != sum(c["charged_usd"] for c in frozen["calls"])
        or len(frozen["conversation_activities"]) != 1
    ):
        raise ValueError("original component terminal receipt differs")
    scope = owner_scope(owner)
    successor_fingerprint = None
    async with database.transaction() as cx:
        if successor_programme is not None:
            program_row = await (
                await cx.execute(
                    "SELECT body FROM pii.research_programs WHERE program_ref=%s", (programme_ref,)
                )
            ).fetchone()
            if program_row is None:
                raise ValueError("predecessor programme unavailable")
            prior_programme = ResearchProgram.model_validate(program_row["body"])
            if (
                successor_programme.program_ref == programme_ref
                or successor_programme.expires_at <= max(utc_now(), prior_programme.expires_at)
                or successor_programme.model_dump(exclude={"program_ref", "expires_at"})
                != prior_programme.model_dump(exclude={"program_ref", "expires_at"})
            ):
                raise ValueError("successor programme changes approved scope")
            successor_fingerprint = fingerprint(successor_programme.model_dump(mode="json"))
        rows = await (
            await cx.execute(
                "SELECT e.turn_ref,e.run_ref,e.state,e.request,r.status AS runtime_status "
                "FROM pii.conversation_executions e LEFT JOIN pii.runs r "
                "ON r.owner_scope=e.owner_scope AND r.run_id=e.run_ref "
                "WHERE e.owner_scope=%s AND e.turn_ref=ANY(%s) FOR UPDATE OF e",
                (scope, list(refs)),
            )
        ).fetchall()
        if {r["turn_ref"] for r in rows} != set(refs) - set(
            frozen["conversation_activities"]
        ) or any(r["state"] != "FAILED" or r["runtime_status"] != "FAILED" for r in rows):
            raise ValueError("study has missing or nonterminal application work")
        for row in rows:
            resource = row["request"]["input"]["tracking_ref"]
            for action in ("pii.context.read", "pii.research.execute"):
                decision = await authorization.authorize(
                    AuthorizationRequest(principal=owner, action=action, resource_ref=resource)
                )
                if not decision.allowed:
                    raise ValueError("terminal accounting authorization unavailable")
        for table in ("focused_research_bindings", "conversation_feedback_bindings"):
            count_row = await (
                await cx.execute(
                    f"SELECT count(*) AS n FROM pii.{table} "
                    "WHERE owner_scope=%s AND turn_ref=ANY(%s)",
                    (scope, list(refs)),
                )
            ).fetchone()
            if count_row is None or count_row["n"]:
                raise ValueError("child or feedback work requires separate reconciliation")
        for table in ("research_launches", "research_budget_operations"):
            count_row = await (
                await cx.execute(
                    f"SELECT count(*) AS n FROM pii.{table} "
                    "WHERE owner_scope=%s AND program_ref=%s",
                    (scope, programme_ref),
                )
            ).fetchone()
            if count_row is None or count_row["n"]:
                raise ValueError("programme research liabilities require separate reconciliation")
        ops = await (
            await cx.execute(
                "SELECT operation_ref,record FROM pii.operations WHERE run_id=ANY(%s)",
                ([r["run_ref"] for r in rows],),
            )
        ).fetchall()
        # This narrow privacy-stopped case has no semantic Runtime operations.
        # Reject even terminal operations rather than infer unsettled liabilities.
        if ops:
            raise ValueError("Runtime operations require separate reconciliation")
    evidence = {
        "version": "conversation-terminal-evidence-v0.1",
        "owner": owner.model_dump(mode="json"),
        "programme_ref": programme_ref,
        "successor_programme_fingerprint": successor_fingerprint,
        "executions": [
            {k: r[k] for k in ("turn_ref", "run_ref", "state", "runtime_status")} for r in rows
        ],
        "component_receipt": component_receipt,
        "no_operations_children_feedback": True,
    }
    return TerminalStudyProof(
        hashlib.sha256(original).hexdigest(),
        refs,
        fingerprint(evidence),
        utc_now().isoformat(),
        scope,
        programme_ref,
        _ISSUER,
        successor_programme.program_ref if successor_programme else None,
        successor_fingerprint,
        successor_programme.expires_at.isoformat() if successor_programme else None,
    )
