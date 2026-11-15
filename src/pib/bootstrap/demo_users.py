"""Narrow local operator import of #193's exact reviewed synthetic bytes.

No HTTP endpoint, semantic learner, provider, privacy verdict or learning evidence.
The exact-byte owner approval is the privacy admission for this operation alone.
"""

import argparse
import asyncio
import json
import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import asdict
from pathlib import Path
from typing import Any

import psycopg

from pib.adapters.postgres.database import Database, owner_scope
from pib.adapters.postgres.local_restore_authority import LocalRestoreAuthority
from pib.adapters.postgres.user_knowledge import PostgresUserKnowledgeRepository
from pib.application.knowledge_capability import (
    AuthorizedKnowledgeCapability,
    KnowledgeContextRequest,
)
from pib.application.user_understanding import UserUnderstandingService
from pib.bootstrap.demo_setup import validate_serving
from pib.bootstrap.developer_auth import LocalIdentity
from pib.bootstrap.developer_runtime import validate_local_mode
from pib.demo_fixtures.users import FIXTURE_SHA256, VERSION, Profile, load_fixture
from pib.identity.models import Principal
from pib.memory.knowledge_changes import KnowledgeChange, NarrativeRef
from pib.memory.user_knowledge import KnowledgeConflict, KnowledgeDenied
from pib.runtime.policy import fingerprint

COHORTS = ("primary", "user2-off", "user2-on", "user2-maintenance")


def profiles(cohort: str = "primary") -> tuple[Profile, ...]:
    fixture = load_fixture()
    if cohort == "primary":
        return fixture.users
    if cohort not in COHORTS:
        raise ValueError("Unknown optional experiment")
    user = fixture.users[1]
    if cohort == "user2-maintenance":
        variant = fixture.experiments["interest_variant"]
        assert isinstance(variant, dict)
        user = user.model_copy(
            update={
                "statements": tuple(
                    s.model_copy(update={"prose": variant["prose"]}) if s.id == "user2-s3" else s
                    for s in user.statements
                )
            }
        )
    return (
        user.model_copy(
            update={
                "id": cohort,
                "email": cohort + "@demo.test",
                "personalization_enabled": cohort != "user2-off",
            }
        ),
    )


class TransactionDatabase(Database):
    """Reuse existing knowledge mutations inside one fixture/owner transaction."""

    def __init__(self, connection: psycopg.AsyncConnection[dict[str, Any]]) -> None:
        self.connection = connection

    @asynccontextmanager
    async def transaction(self) -> AsyncIterator[psycopg.AsyncConnection[dict[str, Any]]]:
        yield self.connection


class FixtureTaskScope:
    """Read-only consumption probe; cannot grant access to a real task or owner."""

    async def permitted(self, principal: Principal, task_ref: str) -> bool:
        return task_ref == "demo-fixture-verification:" + owner_scope(principal)


class ReviewedDemoUsers:
    def __init__(self, database: Database, root: Path, instance: str) -> None:
        validate_local_mode(dedicated=True)
        if (
            os.environ.get("PIB_ACADEMIC_DEMO") != "1"
            or os.environ.get("PIB_DEV_AUTH") != "simulated_email"
            or os.environ.get("PIB_DEV_INSTANCE") != instance
        ):
            raise KnowledgeDenied("Pinned localhost Academic Demo installation required")
        self.database, self.root, self.instance = database, root, instance
        validate_serving(root, instance)
        self.identity = LocalIdentity(instance, email_mode=True)

    def capability(self, database: Database) -> AuthorizedKnowledgeCapability:
        authority = self.root / "knowledge/authority.json"
        epoch = json.loads(authority.read_text(encoding="utf-8"))["epoch"]
        return AuthorizedKnowledgeCapability(
            UserUnderstandingService(PostgresUserKnowledgeRepository(database)),
            self.identity,
            LocalRestoreAuthority(database, epoch, authority),
            FixtureTaskScope(),
        )

    async def operate(
        self,
        profile_id: str,
        operation: str,
        *,
        cohort: str = "primary",
        expected_generation: int | None = None,
    ) -> dict[str, object]:
        # Recheck installation and exact bytes on every per-owner operation.
        validate_serving(self.root, self.instance)
        selected = next((u for u in profiles(cohort) if u.id == profile_id), None)
        if selected is None or operation not in {"seed", "verify", "reset"}:
            raise KnowledgeDenied("Only pinned reviewed synthetic profiles are admitted")
        if operation == "reset" and cohort != "primary":
            raise KnowledgeDenied("Reset is restricted to the ten primary fixture users")
        principal = self.identity.email_principal(selected.email)
        scope = PostgresUserKnowledgeRepository._scope(principal)
        async with self.database.transaction() as cx:
            if operation == "reset":
                # Runtime uses this owner retention lock before admission. Refuse
                # existing active work; never revoke/change its retained outcome
                # merely to restore demo knowledge.
                await cx.execute(
                    "SELECT pg_advisory_xact_lock(hashtextextended(%s||':retention',0))",
                    (scope[1],),
                )
                active = await (
                    await cx.execute(
                        "SELECT 1 FROM pii.runs WHERE owner_scope=%s AND "
                        "status NOT IN ('COMPLETED','FAILED','CANCELLED') LIMIT 1",
                        (scope[1],),
                    )
                ).fetchone()
                if active:
                    raise KnowledgeConflict("Fixture owner has active work; wait before resetting")
            bound = TransactionDatabase(cx)
            capability = self.capability(bound)
            await capability._authorize(principal, "pii.knowledge.manage", "knowledge:owner")
            database_identity = await (
                await cx.execute(
                    "SELECT system_identifier::text AS identity FROM pg_control_system()"
                )
            ).fetchone()
            authority = json.loads((self.root / "knowledge/authority.json").read_text())
            if not database_identity or database_identity["identity"] != authority.get(
                "postgres_system_identifier"
            ):
                raise KnowledgeDenied(
                    "Demo database identity differs; restore reconciliation required"
                )
            repo = capability.service.repository
            # Same order as commit_batch: capability settings before generation.
            from pib.adapters.postgres.capabilities import PostgresCapabilities

            await PostgresCapabilities.in_transaction(cx, fence=True)
            if operation != "verify":
                await PostgresUserKnowledgeRepository(bound)._lock_generation(cx, scope)
            else:
                await cx.execute(
                    "SELECT generation FROM pii.user_knowledge_generations "
                    "WHERE tenant_scope=%s AND owner_scope=%s FOR SHARE",
                    scope,
                )
            generation = await repo.generation(principal)
            if expected_generation is not None and generation != expected_generation:
                raise KnowledgeConflict("Stale knowledge generation")
            receipt = await (
                await cx.execute(
                    "SELECT * FROM pii.reviewed_demo_fixture_imports "
                    "WHERE tenant_scope=%s AND owner_scope=%s AND fixture_version=%s "
                    "ORDER BY incarnation DESC LIMIT 1",
                    (*scope, VERSION),
                )
            ).fetchone()
            current = await capability.list_active(principal)
            controls = await repo.controls(principal)
            state = fingerprint([asdict(controls), [asdict(n) for n in current]])
            if receipt and (
                receipt["fixture_sha256"] != FIXTURE_SHA256
                or receipt["profile_id"] != selected.id
                or receipt["provenance"] != "SYNTHETIC_FIXTURE_IMPORT"
            ):
                raise KnowledgeConflict("Synthetic import attribution differs")
            if receipt and operation != "reset":
                expected = tuple(
                    sorted(selected.narratives(receipt["incarnation"]), key=lambda n: n.id)
                )
                if (
                    generation != receipt["generation"]
                    or state != receipt["state_sha256"]
                    or controls.revision != receipt["controls_revision"]
                    or current != expected
                    or controls.learning_enabled
                    or controls.personalization_enabled != selected.personalization_enabled
                ):
                    raise KnowledgeConflict("Fixture drift; explicit safe reset required")
            elif operation == "verify":
                raise KnowledgeConflict("Fixture not seeded; cohort is incomplete")
            else:
                if receipt is None and (generation != 0 or current or controls.revision != 0):
                    raise KnowledgeConflict("Unattributed existing owner state; no overwrite")
                if receipt and operation == "reset":
                    owned = {n.id for n in selected.narratives(receipt["incarnation"])}
                    if any(n.id not in owned or n.evidence_refs for n in current):
                        raise KnowledgeConflict(
                            "Reset cannot safely identify non-fixture knowledge; preserve state "
                            "and use a fresh isolated installation for clean histories"
                        )
                incarnation = int(receipt["incarnation"]) + 1 if receipt else 1
                changes = tuple(
                    KnowledgeChange("RETIRE", (NarrativeRef(n.id, n.version),)) for n in current
                ) + tuple(
                    KnowledgeChange("CREATE", proposed=(n,))
                    for n in selected.narratives(incarnation)
                )
                # Exact reviewed bytes are the narrow import admission. This is NOT
                # accept_batch/learning, and creates no positive reviewer/privacy event.
                await repo.commit_batch(
                    principal,
                    changes=changes,
                    expected_generation=generation,
                    idempotency_key=f"{VERSION}:{selected.id}:{incarnation}",
                    explicit_authority=True,
                )
                await capability.set_controls(
                    principal,
                    learning=False,
                    personalization=selected.personalization_enabled,
                    expected_generation=await repo.generation(principal),
                    idempotency_key=f"{VERSION}:{selected.id}:{incarnation}:controls",
                )
                controls = await repo.controls(principal)
                current = await capability.list_active(principal)
                generation = await repo.generation(principal)
                await cx.execute(
                    "INSERT INTO pii.reviewed_demo_fixture_imports "
                    "(tenant_scope,owner_scope,fixture_version,fixture_sha256,profile_id,"
                    "incarnation,generation,controls_revision,state_sha256,operation,provenance) "
                    "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,'SYNTHETIC_FIXTURE_IMPORT')",
                    (
                        *scope,
                        VERSION,
                        FIXTURE_SHA256,
                        selected.id,
                        incarnation,
                        generation,
                        controls.revision,
                        fingerprint([asdict(controls), [asdict(n) for n in current]]),
                        "RESET" if operation == "reset" else "SEED",
                    ),
                )
            # A real capability read, separately gated by personalization/owner scope.
            context = await capability.retrieve(
                principal,
                KnowledgeContextRequest(
                    "demo-fixture-verification:" + owner_scope(principal),
                    "research",
                ),
            )
            if context.narratives != (current if selected.personalization_enabled else ()) or (
                context.outcome != ("AVAILABLE" if selected.personalization_enabled else "DISABLED")
            ):
                raise KnowledgeDenied("Authorized consumption verification failed")
            return {
                "email": selected.email,
                "status": "VERIFIED"
                if operation == "verify"
                else "UNCHANGED"
                if receipt and operation == "seed"
                else "RESET"
                if operation == "reset"
                else "SEEDED",
                "generation": generation,
                "statements": len(current),
                "consumption": context.outcome,
                "fixture_sha256": FIXTURE_SHA256,
            }


async def run(command: str, cohort: str) -> int:
    service = ReviewedDemoUsers(
        Database(os.environ["PIB_POSTGRES_DSN"]),
        Path(os.environ["PIB_DEMO_DIRECTORY"]),
        os.environ["PIB_DEV_INSTANCE"],
    )
    results: list[dict[str, object]] = []
    for profile in profiles(cohort):
        try:
            results.append(await service.operate(profile.id, command, cohort=cohort))
        except Exception as error:
            # Do not expose driver/configuration/credential details.
            reason = (
                str(error)
                if isinstance(error, (KnowledgeConflict, KnowledgeDenied, ValueError))
                else type(error).__name__
            )
            results.append({"email": profile.email, "status": "FAILED", "reason": reason})
            print(json.dumps({"status": "PARTIAL", "results": results}))
            return 1
    print(json.dumps({"status": "PASS", "results": results}))
    return 0


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("seed", "verify", "reset"))
    parser.add_argument("--seed", action="store_true")
    parser.add_argument("--cohort", choices=COHORTS, default="primary")
    args = parser.parse_args()
    if args.seed != (args.command == "reset"):
        parser.error("Only reset requires --seed")
    try:
        raise SystemExit(asyncio.run(run(args.command, args.cohort)))
    except (KnowledgeDenied, KnowledgeConflict, ValueError, OSError, KeyError) as error:
        parser.exit(1, f"REFUSED: {type(error).__name__}: {error}\n")


if __name__ == "__main__":
    main()
