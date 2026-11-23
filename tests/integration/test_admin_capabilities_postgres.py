"""Run only against an explicitly supplied disposable test database."""

import asyncio
import os
from pathlib import Path

import pytest

from pib.adapters.postgres.capabilities import PostgresCapabilities
from pib.adapters.postgres.database import Database
from pib.application.capabilities import FLAGS, CapabilityPatch
from pib.application.models import ProductError
from pib.core.errors import PortError
from pib.identity.models import Principal

DSN = os.environ.get("PIB_TEST_POSTGRES_DSN")
pytestmark = pytest.mark.skipif(not DSN, reason="PIB_TEST_POSTGRES_DSN required")
ADMIN = Principal(user_id="synthetic-admin", roles=("ADMIN",))


def test_persistence_conflict_immutable_audit_and_atomic_rollback():
    async def scenario():
        db = Database(DSN)
        await db.migrate_all(Path("migrations"))
        controls = PostgresCapabilities(db)
        initial = await controls.current()
        if initial.version == 0:
            assert all(not getattr(initial, flag) for flag in FLAGS)
        with pytest.raises(ProductError, match="NOT_FOUND"):
            await controls.read(Principal(user_id="synthetic-user"))
        with pytest.raises(ProductError, match="NOT_FOUND"):
            await controls.update(
                Principal(user_id="synthetic-user"),
                CapabilityPatch(expected_version=initial.version, enable_brief_composition=True),
            )
        results = await asyncio.gather(
            *(
                controls.update(
                    ADMIN,
                    CapabilityPatch(
                        expected_version=initial.version, enable_brief_composition=value
                    ),
                )
                for value in (True, False)
            ),
            return_exceptions=True,
        )
        assert sum(isinstance(result, ProductError) for result in results) == 1
        current = await controls.current()
        assert current.version == initial.version + 1
        assert await PostgresCapabilities(Database(DSN)).current() == current
        assert current.enable_recurring_monitoring == initial.enable_recurring_monitoring
        async with db.transaction() as cx:
            audit = await (
                await cx.execute(
                    "SELECT * FROM pii.admin_capability_audit WHERE version=%s",
                    (current.version,),
                )
            ).fetchone()
            assert audit["previous_settings"] == initial.model_dump()
            assert audit["next_settings"] == current.model_dump()
        with pytest.raises(PortError):
            async with db.transaction() as cx:
                await cx.execute("DELETE FROM pii.admin_capability_audit")
        async with db.transaction() as cx:
            await cx.execute(
                "CREATE FUNCTION pii.fail_capability_audit() RETURNS trigger "
                "LANGUAGE plpgsql AS $$ BEGIN RAISE EXCEPTION 'test'; END $$"
            )
            await cx.execute(
                "CREATE TRIGGER fail_capability_audit BEFORE INSERT ON "
                "pii.admin_capability_audit FOR EACH ROW "
                "EXECUTE FUNCTION pii.fail_capability_audit()"
            )
        try:
            with pytest.raises(PortError):
                await controls.update(
                    ADMIN,
                    CapabilityPatch(
                        expected_version=current.version, enable_recurring_monitoring=True
                    ),
                )
            assert await controls.current() == current
        finally:
            async with db.transaction() as cx:
                await cx.execute("DROP TRIGGER fail_capability_audit ON pii.admin_capability_audit")
                await cx.execute("DROP FUNCTION pii.fail_capability_audit()")

    with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:
        runner.run(scenario())


def test_authenticated_api_strict_patch_conflict_and_current_role_denial():
    import httpx

    from pib.adapters.postgres.operator_controls import PostgresOperatorProviderControls
    from pib.api.product_api import ProductAPI
    from tests.provider_admin_server import SyntheticAuthentication

    async def scenario():
        db = Database(DSN)
        await db.migrate_all(Path("migrations"))
        api = ProductAPI(
            None,
            SyntheticAuthentication(),
            administration=PostgresOperatorProviderControls(db),
            capabilities=PostgresCapabilities(db),
        )
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=api), base_url="http://test"
        ) as client:
            path = "/api/v1/admin/capabilities"
            assert (await client.get(path)).status_code == 401
            assert (
                await client.get(
                    path,
                    headers={
                        "Authorization": "Bearer synthetic-user",
                        "X-Roles": "ADMIN",
                    },
                )
            ).status_code == 404
            headers = {"Authorization": "Bearer synthetic-admin"}
            response = await client.get(path, headers=headers)
            assert response.status_code == 200
            assert response.headers["cache-control"] == "private, no-store"
            before = response.json()
            assert "continue_after_review_rejection" not in before
            assert (
                await client.patch(
                    path,
                    headers=headers,
                    json={
                        "expected_version": before["version"],
                        "continue_after_review_rejection": True,
                    },
                )
            ).status_code == 404
            for invalid in (None, "true", 1):
                assert (
                    await client.patch(
                        path,
                        headers=headers,
                        json={
                            "expected_version": before["version"],
                            "allow_fetch_all_public": invalid,
                        },
                    )
                ).status_code == 400
            assert (
                await client.patch(
                    path,
                    headers=headers,
                    json={
                        "expected_version": before["version"],
                        "roles": ["ADMIN"],
                    },
                )
            ).status_code == 400
            patch = {"expected_version": before["version"], "allow_fetch_all_public": True}
            updated = await client.patch(path, headers=headers, json=patch)
            assert updated.status_code == 200 and updated.json()["allow_fetch_all_public"] is True
            assert (
                updated.json()["enable_recurring_monitoring"]
                == before["enable_recurring_monitoring"]
            )
            assert (await client.patch(path, headers=headers, json=patch)).status_code == 409
            assert (
                await client.patch(
                    path, headers={"Authorization": "Bearer expired-session"}, json=patch
                )
            ).status_code == 401
            api.academic_source_selection = True
            api.research = object()
            demo = (await client.get(path, headers=headers)).json()
            assert demo["continue_after_review_rejection"] is False
            enabled = await client.patch(
                path,
                headers=headers,
                json={"expected_version": demo["version"], "continue_after_review_rejection": True},
            )
            assert enabled.status_code == 200
            assert enabled.json()["continue_after_review_rejection"] is True

    with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:
        runner.run(scenario())


def test_bootstrap_capability_privileges_with_real_application_login():
    from psycopg.conninfo import make_conninfo

    from pib.bootstrap.local_dev import migrate_database

    async def scenario():
        await migrate_database(Database(DSN), migrations_directory=Path("migrations"))
        app = Database(make_conninfo(DSN, user="pii_app"))
        controls = PostgresCapabilities(app)
        value = await controls.read(ADMIN)
        changed = await controls.update(
            ADMIN,
            CapabilityPatch(
                expected_version=value.version,
                enable_brief_composition=False,
                continue_after_review_rejection=False,
            ),
        )
        assert changed.version == value.version + 1
        for query in (
            "UPDATE pii.admin_capabilities SET singleton=false",
            "DELETE FROM pii.admin_capabilities",
            "DELETE FROM pii.admin_capability_audit",
            "TRUNCATE pii.admin_capability_audit",
        ):
            with pytest.raises(PortError):
                async with app.transaction() as cx:
                    await cx.execute(query)
        await migrate_database(Database(DSN), migrations_directory=Path("migrations"))
        assert await controls.current() == changed

    with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:
        runner.run(scenario())
