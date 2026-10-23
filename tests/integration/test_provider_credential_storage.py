"""Actual encrypted filesystem + PostgreSQL audit/grants; isolated TEST only."""

import asyncio
import os
from pathlib import Path
from uuid import uuid4

import pytest
from psycopg.conninfo import make_conninfo
from pydantic import SecretStr

from pib.adapters.postgres.credential_audit import PostgresCredentialAudit
from pib.adapters.postgres.database import Database
from pib.adapters.postgres.operator_controls import PostgresOperatorProviderControls
from pib.adapters.secrets.encrypted_file import EncryptedFileSecretStore
from pib.application.models import ProductError
from pib.application.provider_credentials import (
    CredentialMutation,
    CredentialUpdate,
    ProviderCredentials,
)
from pib.bootstrap.local_dev import migrate_database
from pib.bootstrap.provision_secrets import provision
from pib.core.errors import PortError
from pib.identity.models import Principal

DSN = os.environ.get("PIB_TEST_POSTGRES_DSN")
pytestmark = pytest.mark.skipif(
    not DSN or os.name != "posix", reason="isolated Linux PostgreSQL TEST required"
)
SYNTHETIC = "synthetic-secret-integration-DO-NOT-USE"


def test_storage_audit_permissions_restart_and_partial_failure(tmp_path):
    async def scenario():
        admin = Principal(user_id="synthetic-credential-" + uuid4().hex, roles=("ADMIN",))
        migrator = Database(DSN)
        await migrate_database(migrator, migrations_directory=Path("migrations"))
        app = Database(make_conninfo(DSN, user="pii_app"))
        data, key = tmp_path / "data", tmp_path / "key"
        data.mkdir()
        key.mkdir()
        provision(data, key, uid=os.geteuid())
        store = EncryptedFileSecretStore(data, key / "master.key")
        audit = PostgresCredentialAudit(app)
        service = ProviderCredentials(store, audit)
        before = await PostgresOperatorProviderControls(app).current("openai")
        first = await service.mutate(
            admin,
            "openai",
            CredentialUpdate(expected_revision="0", credential=SecretStr(SYNTHETIC)),
        )
        assert first["status"] == "configured"
        restarted = ProviderCredentials(EncryptedFileSecretStore(data, key / "master.key"), audit)
        assert await restarted.status(admin, "openai") == first
        assert await PostgresOperatorProviderControls(app).current("openai") == before
        with pytest.raises(ProductError):
            await service.mutate(
                Principal(user_id="user"),
                "openai",
                CredentialMutation(expected_revision=first["revision"]),
            )
        async with app.transaction() as cx:
            rows = await (
                await cx.execute("SELECT * FROM pii.provider_credential_audit")
            ).fetchall()
            assert SYNTHETIC not in str(rows)
            assert {r["phase"] for r in rows} == {"requested", "completed"}
            for privilege in ("UPDATE", "DELETE", "TRUNCATE", "TRIGGER"):
                assert not (
                    await (
                        await cx.execute(
                            "SELECT has_table_privilege(current_user,"
                            "'pii.provider_credential_audit',%s) AS ok",
                            (privilege,),
                        )
                    ).fetchone()
                )["ok"]
        with pytest.raises(PortError):
            async with app.transaction() as cx:
                await cx.execute("DELETE FROM pii.provider_credential_audit")
        # Inject a completion audit failure; requested witness must survive, new key may be live.
        async with migrator.transaction() as cx:
            await cx.execute(
                "CREATE FUNCTION pii.credential_test_fail() RETURNS trigger LANGUAGE plpgsql "
                "AS $$ BEGIN IF NEW.phase='completed' THEN RAISE EXCEPTION 'synthetic'; "
                "END IF; RETURN NEW; END $$"
            )
            await cx.execute(
                "CREATE TRIGGER credential_test_fail BEFORE INSERT "
                "ON pii.provider_credential_audit "
                "FOR EACH ROW EXECUTE FUNCTION pii.credential_test_fail()"
            )
        try:
            with pytest.raises(ProductError, match="CREDENTIAL_CHANGE_UNCONFIRMED"):
                await service.mutate(
                    admin,
                    "openai",
                    CredentialUpdate(
                        expected_revision=first["revision"],
                        credential=SecretStr("synthetic-replaced"),
                    ),
                )
            current = await service.status(admin, "openai")
            assert current["revision"] != first["revision"]
            async with app.transaction() as cx:
                assert (
                    await (
                        await cx.execute(
                            "SELECT count(*) AS n FROM pii.provider_credential_audit "
                            "WHERE phase='requested' AND actor=%s",
                            (admin.user_id,),
                        )
                    ).fetchone()
                )["n"] == 2
        finally:
            async with migrator.transaction() as cx:
                await cx.execute(
                    "DROP TRIGGER credential_test_fail ON pii.provider_credential_audit"
                )
                await cx.execute("DROP FUNCTION pii.credential_test_fail()")
        removed = await service.mutate(
            admin, "openai", CredentialMutation(expected_revision=current["revision"])
        )
        assert removed["status"] == "not_configured"
        await app.close()
        await migrator.close()

    asyncio.run(scenario())
