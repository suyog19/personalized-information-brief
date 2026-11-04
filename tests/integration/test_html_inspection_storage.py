"""Versioned extraction survives retained source storage without rewriting old evidence."""

import os

import pytest

from pib.adapters.postgres.capabilities import PostgresCapabilities
from pib.adapters.postgres.research_content import inspection_permit
from pib.adapters.postgres.research_execution import PostgresResearchSessions
from tests.integration.test_global_source_storage_postgres import fixture
from tests.integration.test_research_storage import run
from tests.unit.test_inspection_feedback import request
from tests.unit.test_inspection_metadata_authority import menu
from tests.unit.test_public_source_acquisition import prepared

pytestmark = pytest.mark.skipif(
    not os.environ.get("PIB_TEST_POSTGRES_DSN"), reason="isolated PostgreSQL required"
)


def test_versioned_html_permit_and_observation_survive_session_reload():
    async def exercise():
        values, sessions, launch, _, old_result, old_permit = await fixture()
        db, owner = values[:2]
        await sessions.store_source(
            owner, launch.admission.run_ref, old_result.observation, old_permit
        )
        inspector, _, _, _ = prepared(handler=menu)
        inspector.capabilities = PostgresCapabilities(db)
        result = await inspector.inspect(
            request(
                url="https://unlisted.example/doc", section="Results", extraction_version="v0.2"
            ),
            "html:retained",
        )
        permit = inspection_permit(result)
        assert permit.extraction_version == "v0.2"
        await sessions.store_source(owner, launch.admission.run_ref, result.observation, permit)
        restored = PostgresResearchSessions(db)
        permits = await restored.permits(owner, launch.admission.run_ref)
        sources = await restored.observations(owner, launch.admission.run_ref)
        assert old_permit in permits and permit in permits
        assert old_result.observation in sources and result.observation in sources
        assert "extraction_version" not in old_permit.model_dump(mode="json")

    run(exercise())
