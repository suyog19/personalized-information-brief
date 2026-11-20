"""Durable source-policy identities; operator transactions never update programme money."""

from psycopg.types.json import Jsonb

from pib.adapters.postgres.database import Database
from pib.tools.source_policy import (
    GrantVersion,
    PolicyConflict,
    PolicyState,
    PolicyTransition,
    PolicyUnavailable,
    SourcePolicy,
    SourcePolicyAuthority,
)


class PostgresSourcePolicies:
    def __init__(self, database: Database) -> None:
        self.database = database

    async def programme_matches(self, authority: SourcePolicyAuthority) -> bool:
        async with self.database.transaction() as cx:
            row = await (
                await cx.execute(
                    "SELECT fingerprint,body->>'source_policy_ref' AS baseline "
                    "FROM pii.research_programs WHERE program_ref=%s",
                    (authority.programme_ref,),
                )
            ).fetchone()
        return bool(
            row
            and row["fingerprint"] == authority.programme_fingerprint
            and row["baseline"] == authority.baseline_digest
        )

    async def stage(self, policy: SourcePolicy) -> None:
        policy = SourcePolicy.model_validate_json(policy.model_dump_json())
        async with self.database.transaction() as cx:
            await cx.execute("SELECT pg_advisory_xact_lock(710165)")
            for rule in policy.rules:
                version = rule.version
                row = await (
                    await cx.execute(
                        "SELECT digest FROM pii.source_grant_versions "
                        "WHERE rights_ref=%s OR (grant_id=%s AND revision=%s)",
                        (version.grant.rights_ref, version.grant_id, version.revision),
                    )
                ).fetchall()
                if row:
                    if any(r["digest"] != version.digest for r in row):
                        raise PolicyConflict(
                            "Grant version/reference already has different content"
                        )
                else:
                    await cx.execute(
                        "INSERT INTO pii.source_grant_versions VALUES(%s,%s,%s,%s,%s)",
                        (
                            version.grant.rights_ref,
                            version.grant_id,
                            version.revision,
                            version.digest,
                            Jsonb(version.model_dump(mode="json")),
                        ),
                    )
            prior = await (
                await cx.execute(
                    "SELECT digest FROM pii.source_policy_revisions WHERE policy_id=%s AND "
                    "revision=%s",
                    (policy.policy_id, policy.revision),
                )
            ).fetchone()
            if prior and prior["digest"] != policy.digest:
                raise PolicyConflict("Policy revision already has different content")
            if not prior:
                await cx.execute(
                    "INSERT INTO pii.source_policy_revisions VALUES(%s,%s,%s,%s)",
                    (
                        policy.policy_id,
                        policy.revision,
                        policy.digest,
                        Jsonb(policy.model_dump(mode="json")),
                    ),
                )

    async def staged(self, policy_id: str, revision: int) -> SourcePolicy | None:
        async with self.database.transaction() as cx:
            row = await (
                await cx.execute(
                    "SELECT digest,body FROM pii.source_policy_revisions "
                    "WHERE policy_id=%s AND revision=%s",
                    (policy_id, revision),
                )
            ).fetchone()
        if row is None:
            return None
        policy = SourcePolicy.model_validate(row["body"])
        if (policy.policy_id, policy.revision) != (policy_id, revision) or (
            policy.digest != row["digest"]
        ):
            raise PolicyUnavailable("Staged policy corrupted")
        return policy

    async def current(self, programme_ref: str) -> PolicyState | None:
        async with self.database.transaction() as cx:
            row = await (
                await cx.execute(
                    "SELECT digest,body FROM pii.source_policy_bindings WHERE program_ref=%s",
                    (programme_ref,),
                )
            ).fetchone()
            if row is None:
                return None
            state = PolicyState.model_validate(row["body"])
            revoked = await (
                await cx.execute(
                    "SELECT rights_ref FROM pii.source_policy_revocations "
                    "WHERE program_ref=%s ORDER BY rights_ref",
                    (programme_ref,),
                )
            ).fetchall()
        if (
            state.digest != row["digest"]
            or tuple(sorted(r["rights_ref"] for r in revoked)) != state.revoked
        ):
            raise PolicyUnavailable("Policy binding/revocations corrupted")
        return state

    async def transition(self, transition_id: str) -> PolicyTransition | None:
        async with self.database.transaction() as cx:
            row = await (
                await cx.execute(
                    "SELECT body,digest FROM pii.source_policy_transitions WHERE transition_id=%s",
                    (transition_id,),
                )
            ).fetchone()
        if row is None:
            return None
        result = PolicyTransition.model_validate(row["body"])
        if result.digest != row["digest"]:
            raise PolicyUnavailable("Policy transition corrupted")
        return result

    async def archived(self, rights_ref: str) -> GrantVersion | None:
        async with self.database.transaction() as cx:
            row = await (
                await cx.execute(
                    "SELECT digest,body FROM pii.source_grant_versions WHERE rights_ref=%s",
                    (rights_ref,),
                )
            ).fetchone()
        if row is None:
            return None
        version = GrantVersion.model_validate(row["body"])
        if version.digest != row["digest"]:
            raise PolicyUnavailable("Grant archive corrupted")
        return version

    async def command(self, command_key: str) -> PolicyTransition | None:
        async with self.database.transaction() as cx:
            row = await (
                await cx.execute(
                    "SELECT transition_id FROM pii.source_policy_transitions WHERE command_key=%s",
                    (command_key,),
                )
            ).fetchone()
        return await self.transition(row["transition_id"]) if row else None

    async def commit(self, transition: PolicyTransition) -> None:
        transition = PolicyTransition.model_validate_json(transition.model_dump_json())
        state = transition.state
        async with self.database.transaction() as cx:
            await cx.execute("SELECT pg_advisory_xact_lock(710165)")
            programme = await (
                await cx.execute(
                    "SELECT fingerprint FROM pii.research_programs WHERE program_ref=%s FOR SHARE",
                    (state.authority.programme_ref,),
                )
            ).fetchone()
            if not programme or programme["fingerprint"] != state.authority.programme_fingerprint:
                raise PolicyUnavailable("Original programme differs")
            prior = await (
                await cx.execute(
                    "SELECT digest FROM pii.source_policy_transitions WHERE transition_id=%s",
                    (state.transition_id,),
                )
            ).fetchone()
            if prior:
                if prior["digest"] != transition.digest:
                    raise PolicyConflict("Transition identity collision")
                return
            staged = await (
                await cx.execute(
                    "SELECT digest,body FROM pii.source_policy_revisions "
                    "WHERE policy_id=%s AND revision=%s",
                    (state.policy.policy_id, state.policy.revision),
                )
            ).fetchone()
            if (
                staged is None
                or staged["digest"] != state.policy.digest
                or SourcePolicy.model_validate(staged["body"]) != state.policy
            ):
                raise PolicyConflict("Commit requires the exact staged policy revision")
            old = await (
                await cx.execute(
                    "SELECT epoch,digest FROM pii.source_policy_bindings WHERE program_ref="
                    "%s FOR UPDATE",
                    (state.authority.programme_ref,),
                )
            ).fetchone()
            if (old["digest"] if old else None) != transition.previous_digest or (
                old["epoch"] if old else 0
            ) + 1 != state.epoch:
                raise PolicyConflict("Source-policy compare-and-swap failed")
            await cx.execute(
                "INSERT INTO pii.source_policy_transitions VALUES(%s,%s,%s,%s,%s,%s)",
                (
                    state.transition_id,
                    state.authority.programme_ref,
                    state.epoch,
                    transition.digest,
                    Jsonb(transition.model_dump(mode="json")),
                    transition.command_key,
                ),
            )
            for ref in state.revoked:
                await cx.execute(
                    "INSERT INTO pii.source_policy_revocations VALUES(%s,%s,%s) "
                    "ON CONFLICT DO NOTHING",
                    (state.authority.programme_ref, ref, state.transition_id),
                )
            await cx.execute(
                "INSERT INTO pii.source_policy_bindings VALUES(%s,%s,%s,%s) "
                "ON CONFLICT(program_ref) DO UPDATE SET epoch=EXCLUDED.epoch, "
                "digest=EXCLUDED.digest,body=EXCLUDED.body",
                (
                    state.authority.programme_ref,
                    state.epoch,
                    state.digest,
                    Jsonb(state.model_dump(mode="json")),
                ),
            )
