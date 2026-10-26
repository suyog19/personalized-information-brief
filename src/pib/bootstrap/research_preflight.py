"""Signed, unpaid live admission checks. Bearer tokens enter only through stdin."""

import argparse
import asyncio
import json
import math
import os
import sys
from pathlib import Path
from uuid import uuid4

from pib.adapters.platform_iam.authorization import PlatformIAM
from pib.adapters.postgres.database import Database
from pib.adapters.postgres.operator_controls import PostgresOperatorProviderControls
from pib.adapters.postgres.research_execution import PostgresResearchSessions
from pib.adapters.secrets.configuration import credential_configured
from pib.application.model_catalog import supported_model
from pib.bootstrap.research import load_research_configuration
from pib.identity.models import AuthorizationRequest, Principal
from pib.persistence.research_execution import utc_now
from pib.runtime.policy import fingerprint


def formation_budget_evidence(approval_ref: str) -> dict[str, object] | None:
    """Content-free proof of the application's selected local formation allowance."""
    selected = os.environ.get("PIB_LOCAL_ACCEPTANCE_LEDGER")
    if not selected:
        return None
    try:
        path = Path(selected)
        if path.stat().st_size > 1_000_000:
            return None
        ledger = json.loads(path.read_text(encoding="utf-8-sig"))
        charged = sum(call["charged_usd"] for call in ledger["calls"])
        ceiling = ledger["max_usd"]
        if (
            ledger["approval_ref"] != approval_ref
            or not math.isfinite(charged)
            or not math.isfinite(ceiling)
            or charged < 0
            or ceiling <= 0
        ):
            return None
        return {
            "approval_ref": approval_ref,
            "selected_path_hash": fingerprint(selected),
            "max_usd": ceiling,
            "charged_or_reserved_usd": charged,
            "max_calls": ledger["max_calls"],
            "used_calls": len(ledger["calls"]),
        }
    except (OSError, ValueError, KeyError, TypeError):
        return None


async def preflight(token: str, configuration: Path) -> dict[str, object]:
    iam = PlatformIAM(os.environ["PIB_IAM_BASE_URL"], os.environ["AWS_REGION"])
    principal = await iam.authenticate(token)
    return await preflight_authenticated_principal(principal, configuration, iam)


async def preflight_authenticated_principal(
    principal: Principal, configuration: Path, iam: PlatformIAM
) -> dict[str, object]:
    """Unpaid diagnostics after caller authentication; never an authentication port.

    The stdin CLI authenticates above. A trusted operator can also supply the exact
    principal verified by an owned resource in the real OTP browser session. This
    helper grants no session, permission or execution and is not exposed as an API.
    """
    # A fresh nonexistent subject verifies deployed deny rather than assuming it
    # from a policy-source allowlist. It grants no identity or user account.
    denied = Principal(user_id=uuid4().hex)
    decisions = {}
    for name, actor, action, expected in (
        ("research_allow", principal, "pii.research.execute", True),
        ("context_allow", principal, "pii.context.read", True),
        ("research_deny", denied, "pii.research.execute", False),
        ("context_deny", denied, "pii.context.read", False),
    ):
        decision = await iam.authorize(
            AuthorizationRequest(
                principal=actor, action=action, resource_ref="research-preflight:owner"
            )
        )
        decisions[name] = {
            "passed": decision.allowed == expected,
            "policy_version": decision.policy_version,
            "reason_code": decision.reason_code,
        }
    loaded = load_research_configuration(configuration)
    database = Database(os.environ["PIB_POSTGRES_DSN"])
    sessions = PostgresResearchSessions(database)
    enabled = {
        row["provider"]: row for row in await PostgresOperatorProviderControls(database).eligible()
    }
    active = await PostgresOperatorProviderControls(database).active()
    selected_model = active["model_id"]
    selected_provider = active["provider"]
    checks = {
        "source_provider_configuration": loaded.valid(),
        "approved_program_registered": await sessions.program_ready(loaded.program),
        "model_credential_present": await credential_configured(selected_provider),
        "discovery_credential_present": "exa" not in enabled
        or not loaded.discovery_admitted()
        or await credential_configured("exa"),
        "model_configuration_matches": active["enabled"]
        and supported_model(selected_provider, selected_model)
        and selected_provider == loaded.program.model_provider
        and selected_model == loaded.program.model,
        "diagnostics_owner_enabled": os.environ.get("PIB_DEPLOYMENT_ENVIRONMENT") == "DEV"
        and principal.user_id
        in [
            item.strip()
            for item in os.environ.get("PIB_RESEARCH_WORKBENCH_DEV_OWNERS", "").split(",")
        ],
    }
    return {
        "schema_version": "research-preflight-v0.1",
        "checked_at": utc_now().isoformat(),
        "owner_hash": fingerprint(principal.model_dump(mode="json")),
        "program_ref": loaded.program.program_ref,
        "program_fingerprint": fingerprint(loaded.program.model_dump(mode="json")),
        "local_formation_budget": formation_budget_evidence(loaded.program.approval_ref),
        "checks": checks,
        "iam": decisions,
        "passed": all(checks.values())
        and all(bool(value["passed"]) for value in decisions.values()),
        "model_provider_dispatches": 0,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("configuration", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    token = sys.stdin.readline(8193).strip()
    if not token or len(token) > 8192:
        raise SystemExit("A current owner bearer session is required on stdin.")
    try:
        with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:
            proof = runner.run(preflight(token, args.configuration))
    except Exception:
        raise SystemExit(
            "Signed research preflight failed; no grant or spending was inferred."
        ) from None
    encoded = json.dumps(proof, indent=2) + "\n"
    if args.output:
        args.output.write_text(encoded, encoding="utf-8")
    print(encoded, end="")
    if not proof["passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
