"""Real isolated PostgreSQL snapshot admission/evidence guards; no model/network calls."""

import asyncio
import os
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from pib.adapters.postgres.research_content import inspection_permit
from pib.adapters.postgres.research_execution import PostgresResearchSessions
from pib.bootstrap.research import AuthorizedResearchTools, install_program
from pib.core.errors import PortError
from pib.core.snapshots import ResearchSourceBinding
from pib.persistence.research_execution import ResearchLaunch
from pib.runtime.models import StartRequest
from pib.tools.research import InspectionResult
from tests.capability_support import set_capabilities
from tests.integration.test_research_storage import setup
from tests.unit.test_research_configuration import configuration
from tests.unit.test_snapshot_tools import ROOT, request, tools

pytestmark = pytest.mark.skipif(
    not os.environ.get("PIB_TEST_POSTGRES_DSN"), reason="explicit isolated PostgreSQL required"
)


async def prepared(tmp_path):
    db, owner, _, _, record, admission, _, _, _ = await setup()
    provider, library, state = tools()
    config = configuration()
    await install_program(db, config)
    path = tmp_path / "research.json"
    path.write_text(config.model_dump_json(), encoding="utf-8")
    binding = ResearchSourceBinding(mode="SNAPSHOT", release_sha256=library.digest)
    admission = admission.model_copy(update={"source_binding": binding})
    start = StartRequest(
        agent_run_id=admission.runtime_run_ref,
        principal=owner,
        agent_definition=record.start.agent_definition,
        idempotency_key=admission.idempotency_key,
        input={
            "run_ref": admission.run_ref,
            "source_binding": binding.model_dump(mode="json"),
            "previous_run": None,
        },
        versions=record.start.versions,
        limits=config.program.limits,
    )
    launch = ResearchLaunch(admission=admission, start=start, program=config.program)
    sessions = PostgresResearchSessions(db)
    authority = AuthorizedResearchTools(
        provider, sessions, path, config, snapshot_root=ROOT, snapshot_release=library.digest
    )
    sessions.source_storage_check = authority.check_stored_source
    return db, owner, sessions, authority, launch, provider, library, state


def test_concurrent_first_commands_pin_once_and_launch_commits_atomically(tmp_path, monkeypatch):
    async def exercise():
        db, owner, sessions, _, launch, _, _, _ = await prepared(tmp_path)
        changed = launch.model_dump(mode="json")
        changed["admission"]["source_binding"]["release_sha256"] = "a" * 64
        changed["start"]["input"]["source_binding"]["release_sha256"] = "a" * 64
        competing_pin = ResearchLaunch.model_validate(changed)
        results = await asyncio.gather(
            sessions.admit(owner, launch), sessions.admit(owner, competing_pin)
        )
        assert results[0] == results[1]
        assert (await sessions.retained_record(owner, launch.admission.run_ref)).admission == (
            await PostgresResearchSessions(db).launch(owner, launch.admission.run_ref)
        ).admission
        alternate = launch.model_dump(mode="json")
        alternate["admission"].update(
            run_ref="research:" + uuid4().hex,
            runtime_run_ref="runtime:" + uuid4().hex,
            idempotency_key="different-mode",
            source_binding=ResearchSourceBinding(mode="LIVE").model_dump(mode="json"),
        )
        alternate["start"].update(
            agent_run_id=alternate["admission"]["runtime_run_ref"], idempotency_key="different-mode"
        )
        alternate["start"]["input"].update(
            run_ref=alternate["admission"]["run_ref"],
            source_binding=ResearchSourceBinding(mode="LIVE").model_dump(mode="json"),
        )
        # Unstarted/active predecessor is not permission to create another mode.
        with pytest.raises(PortError, match="RESEARCH_PREDECESSOR_DIFFERS"):
            await sessions.admit(owner, ResearchLaunch.model_validate(alternate))

        _, other_owner, other_sessions, _, other_launch, _, _, _ = await prepared(tmp_path)
        original = other_sessions.artifacts.admit_in_transaction

        async def crash_after_admission(*args):
            await original(*args)
            raise RuntimeError("Synthetic interruption before immutable launch")

        monkeypatch.setattr(other_sessions.artifacts, "admit_in_transaction", crash_after_admission)
        with pytest.raises(RuntimeError, match="Synthetic interruption"):
            await other_sessions.admit(other_owner, other_launch)
        assert await other_sessions.launch(other_owner, other_launch.admission.run_ref) is None
        async with db.transaction() as cx:
            row = await (
                await cx.execute(
                    "SELECT 1 FROM pii.research_runs WHERE run_ref=%s",
                    (other_launch.admission.run_ref,),
                )
            ).fetchone()
        assert row is None

    asyncio.run(exercise())


@pytest.mark.parametrize("purpose", ["fulfilment", "research"])
def test_monitoring_launch_does_not_consume_manual_source_predecessor(tmp_path, purpose):
    async def exercise():
        db, owner, sessions, _, manual, _, _, _ = await prepared(tmp_path)
        await set_capabilities(db, enable_recurring_monitoring=True)
        background = manual.model_dump(mode="json")
        background["admission"].update(
            run_ref="research:" + uuid4().hex,
            runtime_run_ref="runtime:" + uuid4().hex,
            idempotency_key="research:" + uuid4().hex,
            source_binding=None,
        )
        background["start"].update(
            agent_run_id=background["admission"]["runtime_run_ref"],
            idempotency_key=background["admission"]["idempotency_key"],
            input={
                "run_ref": background["admission"]["run_ref"],
                "purpose": purpose,
                "execution_key": "scheduled:" + uuid4().hex,
            },
        )
        await sessions.admit(owner, ResearchLaunch.model_validate(background))
        assert (
            await sessions.latest(owner, manual.admission.tracking_ref, on_demand_only=True) is None
        )
        assert await sessions.admit(owner, manual) == manual
        assert (
            await sessions.latest(owner, manual.admission.tracking_ref, on_demand_only=True)
            == manual
        )

    asyncio.run(exercise())


def test_real_commit_between_reader_transactions_and_retained_rights(tmp_path, monkeypatch):
    async def exercise():
        db, owner, sessions, authority, launch, provider, library, state = await prepared(tmp_path)
        await sessions.admit(owner, launch)
        locator = library.release.documents[0].provenance(library.digest).locator
        result = InspectionResult.model_validate(
            (await provider.execute(request("research.inspect", {"url": locator}))).content
        )
        permit = inspection_permit(result)
        writer = PostgresResearchSessions(db)
        writer.source_storage_check = authority.check_stored_source
        original = sessions.permits
        committed = False

        async def interleaved(principal, run_ref):
            nonlocal committed
            captured = await original(principal, run_ref)
            if not committed:
                committed = True
                await writer.store_source(owner, run_ref, result.observation, permit)
            return captured

        monkeypatch.setattr(sessions, "permits", interleaved)
        await authority.revalidate_evidence(owner, launch.admission.run_ref)
        assert committed
        await authority.revalidate_evidence(owner, launch.admission.run_ref)
        assert await sessions.observations(owner, launch.admission.run_ref) == (result.observation,)
        assert (await sessions.permits(owner, launch.admission.run_ref))[
            0
        ].snapshot == result.snapshot
        # Owner ID alone is insufficient: tenant scope is part of the key.
        foreign = owner.model_copy(update={"tenant_id": "another-tenant"})
        assert await writer.launch(foreign, launch.admission.run_ref) is None
        with pytest.raises(PortError):
            await writer.observations(foreign, launch.admission.run_ref)
        real_clock = provider.inspection.clock
        provider.inspection.clock = lambda: datetime.now(UTC) + timedelta(days=2)
        with pytest.raises(PortError, match="RESEARCH_SOURCE_RIGHTS_REVOKED"):
            await authority.revalidate_evidence(owner, launch.admission.run_ref)
        provider.inspection.clock = real_clock
        state["rights"] = ()
        with pytest.raises(PortError, match="RESEARCH_SOURCE_RIGHTS_REVOKED"):
            await authority.revalidate_evidence(owner, launch.admission.run_ref)
        # Refusal never erases retained evidence or fabricates replacement.
        assert await sessions.observations(owner, launch.admission.run_ref) == (result.observation,)

    asyncio.run(exercise())
