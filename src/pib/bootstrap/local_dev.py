"""Container commands and unpaid diagnostics; production adapters only."""

import argparse
import asyncio
import json
import os
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx
from botocore.session import Session  # type: ignore[import-untyped]

from pib.adapters.platform_iam.authorization import PlatformIAM
from pib.adapters.postgres.database import Database
from pib.adapters.postgres.operator_controls import PostgresOperatorProviderControls
from pib.adapters.secrets.configuration import credential_configured
from pib.application.model_catalog import supported_model
from pib.bootstrap.durable_runtime import deployed_versions
from pib.bootstrap.local_knowledge_configuration import load_local_knowledge_configuration
from pib.core.errors import PortError
from pib.identity.models import AuthorizationRequest
from pib.runtime.policy import fingerprint


async def versions() -> dict[str, Any]:
    selected = await PostgresOperatorProviderControls(
        Database(os.environ["PIB_POSTGRES_DSN"])
    ).active()
    return deployed_versions(
        selected["provider"],
        selected["model_id"] or "unselected",
        configuration=fingerprint(
            {
                "input_token_price_usd": float(os.environ["PIB_INPUT_TOKEN_PRICE_USD"]),
                "output_token_price_usd": float(os.environ["PIB_OUTPUT_TOKEN_PRICE_USD"]),
            }
        ),
    ).model_dump(mode="json")


async def infrastructure_health(
    database: Database, *, migrations_directory: Path = Path("/app/migrations")
) -> dict[str, bool]:
    expected = [
        int(path.name.split("_", 1)[0]) for path in sorted(migrations_directory.glob("*.sql"))
    ]
    async with database.transaction() as connection:
        cursor = await connection.execute(
            "SELECT version FROM pii.schema_migrations ORDER BY version"
        )
        migrated = (
            bool(expected) and [row["version"] for row in await cursor.fetchall()] == expected
        )
    async with httpx.AsyncClient(timeout=3) as client:
        response = await client.get(
            os.environ.get("PIB_DAPR_HTTP_URL", "http://127.0.0.1:3500") + "/v1.0/healthz/outbound"
        )
        response.raise_for_status()
    return {"postgres": True, "migrations": migrated, "dapr_sidecar": True}


async def diagnostics(token: str) -> bool:
    checks = await infrastructure_health(Database(os.environ["PIB_POSTGRES_DSN"]))
    async with httpx.AsyncClient(timeout=5) as client:
        response = await client.get("http://127.0.0.1:8000/healthz")
        response.raise_for_status()
        checks.update(response.json())
    identity = await asyncio.to_thread(
        lambda: Session().create_client("sts", region_name="ap-south-1").get_caller_identity()
    )
    checks["aws_workload_identity"] = identity["Account"] == "533267271027" and identity[
        "Arn"
    ].startswith("arn:aws:sts::533267271027:assumed-role/PiiDevWorkloadRole/")
    expiration = datetime.fromisoformat(
        os.environ["PIB_AWS_CREDENTIAL_EXPIRATION"].replace("Z", "+00:00")
    )
    checks["aws_credentials_unexpired"] = expiration > datetime.now(UTC)
    iam = PlatformIAM(os.environ["PIB_IAM_BASE_URL"], os.environ["AWS_REGION"])
    principal = await iam.authenticate(token)
    decision = await iam.authorize(
        AuthorizationRequest(
            principal=principal, action="pii.runtime.start", resource_ref="local-dev:readiness"
        )
    )
    checks["platform_dev_iam"] = decision.allowed
    knowledge = await load_local_knowledge_configuration(
        Database(os.environ["PIB_POSTGRES_DSN"])
    ).readiness()
    checks.update(knowledge)
    management = await iam.authorize(
        AuthorizationRequest(
            principal=principal, action="pii.knowledge.manage", resource_ref="knowledge:owner"
        )
    )
    checks["knowledge_management_authorized"] = management.allowed
    checks["onboarding_usable"] = (
        checks["knowledge_configured"] and checks["restore_reconciled"] and management.allowed
    )
    model_configuration = await PostgresOperatorProviderControls(
        Database(os.environ["PIB_POSTGRES_DSN"])
    ).active()
    checks["model_credential_configured"] = not model_configuration["enabled"] or (
        await credential_configured(model_configuration["provider"])
    )
    checks["model_configuration"] = (
        (
            not model_configuration["enabled"]
            or supported_model(model_configuration["provider"], model_configuration["model_id"])
        )
        and float(os.environ["PIB_INPUT_TOKEN_PRICE_USD"]) > 0
        and float(os.environ["PIB_OUTPUT_TOKEN_PRICE_USD"]) > 0
        and os.environ["PIB_IAM_BASE_URL"] == "https://api-dev.suyogjoshi.com"
    )
    print(json.dumps(checks, sort_keys=True))
    return all(checks.values())


async def knowledge_preflight() -> bool:
    checks = {"backend_reachable": False}
    try:
        async with httpx.AsyncClient(timeout=5) as client:
            response = await client.get("http://127.0.0.1:8000/healthz")
            response.raise_for_status()
            checks["backend_reachable"] = all(response.json().values())
    except httpx.HTTPError:
        pass
    checks.update(
        await load_local_knowledge_configuration(
            Database(os.environ["PIB_POSTGRES_DSN"])
        ).readiness()
    )
    print(json.dumps({**checks, "onboarding_authorization": "requires_authenticated_readiness"}))
    return all(checks.values())


async def migrate_database(
    database: Database, *, migrations_directory: Path = Path("/app/migrations")
) -> None:
    """Actual Docker DEV migration sequence, including final application grants."""
    await database.migrate_all(migrations_directory)
    async with database.transaction() as connection:
        await connection.execute("GRANT USAGE ON SCHEMA pii TO pii_app")
        await connection.execute(
            "GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA pii TO pii_app"
        )
        # This application login must not self-certify a restore.
        await connection.execute(
            "REVOKE INSERT, UPDATE, DELETE ON pii.knowledge_restore_gate FROM pii_app"
        )
        # Programme ceilings and protected UAT release are operator authority.
        await connection.execute(
            "REVOKE INSERT, UPDATE, DELETE ON pii.research_programs FROM pii_app"
        )
        await connection.execute("GRANT UPDATE(lock_revision) ON pii.research_programs TO pii_app")
        await connection.execute(
            "REVOKE INSERT, UPDATE, DELETE ON pii.research_uat_releases FROM pii_app"
        )
        # Local app hosts the authenticated retention worker. Grant
        # only the narrow purge entrypoints, never role membership.
        await connection.execute(
            "GRANT EXECUTE ON FUNCTION pii.purge_expired_evidence(text,text) TO pii_app"
        )
        await connection.execute(
            "GRANT EXECUTE ON FUNCTION pii.purge_research_artifacts(text,text) TO pii_app"
        )
        await connection.execute("GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA pii TO pii_app")
        await connection.execute("REVOKE UPDATE,DELETE ON pii.fulfilment_plans FROM pii_app")
        await connection.execute("REVOKE ALL ON pii.provider_credential_audit FROM pii_app, PUBLIC")
        await connection.execute("GRANT SELECT,INSERT ON pii.provider_credential_audit TO pii_app")
        # Reapply the frozen privilege policy after broad grants, in this same
        # transaction. Migration-only revokes would be undone on every restart.
        await connection.execute(
            (migrations_directory / "0043_provider_administration_privileges.sql").read_text(
                encoding="utf-8"
            )
        )
        await connection.execute(
            (migrations_directory / "0046_admin_capability_privileges.sql").read_text(
                encoding="utf-8"
            )
        )
        advanced_privileges = migrations_directory / "0049_advanced_capability_privileges.sql"
        if advanced_privileges.exists():
            await connection.execute(advanced_privileges.read_text(encoding="utf-8"))
        review_privileges = migrations_directory / "0065_demo_review_continuation_privileges.sql"
        if review_privileges.exists():
            await connection.execute(review_privileges.read_text(encoding="utf-8"))
        llm_privileges = migrations_directory / "0051_active_llm_privileges.sql"
        if llm_privileges.exists():
            await connection.execute(llm_privileges.read_text(encoding="utf-8"))
        trace_privileges = migrations_directory / "0053_llm_trace_privileges.sql"
        if trace_privileges.exists():
            await connection.execute(trace_privileges.read_text(encoding="utf-8"))
        fidelity_privileges = migrations_directory / "0056_dev_trace_privileges.sql"
        if fidelity_privileges.exists():
            await connection.execute(fidelity_privileges.read_text(encoding="utf-8"))
        source_privileges = migrations_directory / "0061_source_policy_privileges.sql"
        if source_privileges.exists():
            await connection.execute(source_privileges.read_text(encoding="utf-8"))
        library_privileges = migrations_directory / "0071_library_limit_privileges.sql"
        if library_privileges.exists():
            await connection.execute(library_privileges.read_text(encoding="utf-8"))
        judgment_privileges = migrations_directory / "0079_brief_judgment_privileges.sql"
        if judgment_privileges.exists():
            await connection.execute(judgment_privileges.read_text(encoding="utf-8"))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "command",
        choices=("migrate", "runtime", "health", "readiness", "versions", "knowledge-preflight"),
    )
    args = parser.parse_args()
    try:
        if args.command == "migrate":
            asyncio.run(migrate_database(Database(os.environ["PIB_POSTGRES_DSN"])))
            print("PII packaged migrations applied; application DML grants ready.")
        elif args.command == "runtime":
            from pib.bootstrap.runtime_server import main as serve

            sys.argv = ["pib-runtime", "--local", "--host", "0.0.0.0", "--port", "8000"]
            serve()
        elif args.command == "versions":
            print(json.dumps(asyncio.run(versions())))
        elif args.command == "knowledge-preflight":
            if not asyncio.run(knowledge_preflight()):
                raise SystemExit(1)
        elif args.command == "health":
            response = httpx.get("http://127.0.0.1:8000/healthz", timeout=5)
            response.raise_for_status()
            if not all(response.json().values()):
                raise ValueError("unhealthy")
        else:
            token = sys.stdin.readline(8193).strip()
            if not token or len(token) > 8192:
                raise ValueError("bearer session required on stdin")
            if not asyncio.run(diagnostics(token)):
                raise ValueError("readiness failed")
    except (PortError, ValueError, KeyError, httpx.HTTPError):
        print(
            "Local DEV check failed (configuration, authentication or infrastructure).",
            file=sys.stderr,
        )
        raise SystemExit(1) from None


if __name__ == "__main__":
    main()
