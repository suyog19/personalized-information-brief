"""Signed, unpaid live admission checks. Bearer tokens enter only through stdin."""

import argparse
import asyncio
import json
import os
import sys
from pathlib import Path
from uuid import uuid4

from pib.adapters.platform_iam.authorization import PlatformIAM
from pib.adapters.postgres.database import Database
from pib.adapters.postgres.research_execution import PostgresResearchSessions
from pib.bootstrap.research import load_research_configuration
from pib.identity.models import AuthorizationRequest, Principal
from pib.persistence.research_execution import utc_now
from pib.runtime.policy import fingerprint


async def preflight(token: str, configuration: Path) -> dict[str, object]:
    iam = PlatformIAM(os.environ["PIB_IAM_BASE_URL"], os.environ["AWS_REGION"])
    principal = await iam.authenticate(token)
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
    sessions = PostgresResearchSessions(Database(os.environ["PIB_POSTGRES_DSN"]))
    checks = {
        "source_provider_configuration": loaded.valid(),
        "approved_program_registered": await sessions.program_ready(loaded.program),
        "model_credential_present": bool(os.environ.get("OPENAI_API_KEY")),
        "discovery_credential_present": bool(os.environ.get("EXA_API_KEY")),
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
