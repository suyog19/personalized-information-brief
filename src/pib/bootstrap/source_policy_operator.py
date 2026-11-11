"""Explicit source-policy coordinator. Never calls a model or source provider."""

import argparse
import asyncio
import getpass
import json
import os
from pathlib import Path

from pydantic import Field

from pib.adapters.platform_iam.authorization import PlatformIAM
from pib.adapters.postgres.database import Database
from pib.adapters.postgres.restore_fence import PostgresRestoreFence
from pib.adapters.postgres.source_policy import PostgresSourcePolicies
from pib.adapters.source_policy_witness import FileSourcePolicyWitness
from pib.application.source_policy import SourcePolicyService
from pib.bootstrap.cloud_live import protected_file
from pib.bootstrap.research import load_research_configuration
from pib.core.types import Contract
from pib.tools.source_policy import SourcePolicy


class OperatorCommand(Contract):
    kind: str
    expected_epoch: int = Field(default=0, ge=0, strict=True)
    idempotency_key: str = Field(min_length=1, max_length=128)
    reason: str = Field(min_length=1, max_length=1000)
    policy: SourcePolicy | None = None
    revoke: tuple[str, ...] = Field(default=(), max_length=100)
    restriction_change: bool = False
    approval_ref: str = Field(default="", max_length=512)


async def execute(configuration_path: Path, directory: Path, command_path: Path) -> None:
    # Config authority is operator-protected, not supplied by a model or Admin POST body.
    protected_file(configuration_path, 131072)
    config = load_research_configuration(configuration_path)
    if config.source_policy is None:
        raise ValueError("Explicit reviewed source-policy enrollment configuration required")
    command = OperatorCommand.model_validate_json(protected_file(command_path, 131072))
    iam = PlatformIAM(os.environ["PIB_IAM_BASE_URL"], os.environ["AWS_REGION"])
    principal = await iam.authenticate(getpass.getpass("Your Platform DEV session: "))
    db = Database(os.environ["PIB_POSTGRES_DSN"])
    restore = os.environ.get("PIB_SOURCE_POLICY_RESTORE_EPOCH", "")
    witness = FileSourcePolicyWitness(directory, config.source_policy)
    service = SourcePolicyService(
        PostgresSourcePolicies(db),
        witness,
        config.source_policy,
        recovery_check=PostgresRestoreFence(db, restore).verify if restore else None,
    )
    service.authorize(principal)
    if command.kind == "INITIALIZE":
        if not await service.repository.programme_matches(service.authority):
            raise ValueError("Original programme not available")
        witness.initialize()
        print(json.dumps({"status": "LEGACY_UNENROLLED"}))
    elif command.kind == "STAGE" and command.policy is not None:
        print(json.dumps({"staged_digest": await service.stage(principal, command.policy)}))
    elif command.kind == "RECONCILE":
        await service.reconcile(principal)
        print(json.dumps({"status": "CONTROL_RECONCILED", "financial_records_changed": False}))
    elif command.kind in {"ENROLL", "ACTIVATE", "REVOKE"}:
        from typing import Literal, cast

        result = await service.change(
            principal,
            kind=cast(Literal["ENROLL", "ACTIVATE", "REVOKE"], command.kind),
            expected_epoch=command.expected_epoch,
            idempotency_key=command.idempotency_key,
            reason=command.reason,
            approval_ref=command.approval_ref,
            policy=command.policy,
            revoke=command.revoke,
            restriction_change=command.restriction_change,
        )
        print(
            json.dumps({"transition_id": result.state.transition_id, "epoch": result.state.epoch})
        )
    else:
        raise ValueError("Invalid source-policy command")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--configuration", required=True, type=Path)
    parser.add_argument("--witness-directory", required=True, type=Path)
    parser.add_argument("--command", required=True, type=Path)
    args = parser.parse_args()
    asyncio.run(execute(args.configuration, args.witness_directory, args.command))


if __name__ == "__main__":
    main()
