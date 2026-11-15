"""Final brief product API and current rights checks; no model calls."""

import json
from datetime import UTC, datetime, timedelta

import httpx
import pytest

from pib.api.product_api import ProductAPI
from pib.application.models import ProductError
from pib.application.services.briefs import BriefApplicationService, brief_projection
from pib.core.errors import ErrorCategory
from pib.identity.models import Principal
from pib.persistence.final_briefs import PublishedBrief
from pib.persistence.research_execution import SourcePermit
from pib.runtime.policy import fail
from tests.presentation_support import OWNER, run
from tests.unit.test_final_brief import accepted, fixture
from tests.unit.test_research_product_service import service_fixture


class Repository:
    def __init__(self, value):
        self.value = value
        self.revocations = []

    async def revoke(self, principal, brief_ref):
        assert principal == OWNER and brief_ref == self.value.brief_ref
        self.revocations.append(brief_ref)

    async def list(self, principal, identity, *, before=None):
        return (self.value,) if principal == OWNER and identity == self.value.tracking_ref else ()

    async def get(self, principal, identity, brief_ref):
        return (
            self.value
            if (await self.list(principal, identity)) and brief_ref == self.value.brief_ref
            else None
        )


class Rights:
    def __init__(self):
        self.denied = False

    async def revalidate_brief(self, brief):
        if self.denied:
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, "BRIEF_RIGHTS_REVOKED")


def product_fixture():
    research, record, tracking, _, _, _, authorization, _ = service_fixture()
    input, content = fixture()
    now = datetime.now(UTC)
    brief = PublishedBrief(
        brief_ref="brf_" + "a" * 32,
        tracking_ref=record.id,
        run_ref=input.outcome.run_ref,
        intent=input.intent,
        outcome=input.outcome,
        research_review_ref=input.research_review_ref,
        research_review_fingerprint=input.research_review_fingerprint,
        research_eligibility="SUPPORTED",
        composition=accepted(input, content),
        content=content,
        observations=input.observations,
        assessments=input.assessments,
        permits=(
            SourcePermit(
                observation_ref="source:1",
                rights_ref="fixture",
                expires_at=now + timedelta(days=1),
                display_excerpt=True,
                offset=0,
                source_type="text",
                truncated=False,
                attribution_notice="Attribution preserved",
                source_lineage=("https://example.org/study",),
                lineage_rights_refs=("fixture",),
            ),
        ),
        published_at=now,
        observed_through=input.observed_through,
        expires_at=now + timedelta(days=1),
    )
    repository, rights = Repository(brief), Rights()
    service = BriefApplicationService(tracking, repository, authorization, rights)
    research.briefs = service
    return research, service, record, tracking, repository, rights, authorization


def test_brief_projection_preserves_optional_replay_provenance():
    from pib.bootstrap.demo_snapshots import pilot_library

    _, _, record, _, repository, _, _ = product_fixture()
    brief = repository.value
    library = pilot_library()
    provenance = library.release.documents[0].provenance(library.digest)
    observation = brief.observations[0].model_copy(
        update={"snapshot": provenance, "source_url": provenance.locator}
    )
    # Pure projection test; schema/permit authority is exercised by snapshot tools
    # and the real-store journey, rather than this in-memory product fixture.
    projected = brief_projection(brief.model_copy(update={"observations": (observation,)}), record)
    assert projected["sources"][0]["snapshot"] == provenance.model_dump(mode="json")
    assert "snapshot" not in brief_projection(brief, record)["sources"][0]


def test_current_and_historical_versions_and_no_sensitive_projection():
    async def exercise():
        _, service, record, tracking, repository, _, _ = product_fixture()
        brief = await service.read(OWNER, record.id, repository.value.brief_ref)
        assert brief["current_need"]
        assert brief["content"]["findings"][0]["citation_observation_refs"] == ["source:1"]
        assert brief["sources"][0]["attribution_notice"] == "Attribution preserved"
        assert not {"composition", "assessments", "review", "usage", "canonical_ref"} & brief.keys()
        assert "supporting_excerpt" not in json.dumps(brief)
        tracking.record = record.model_copy(update={"canonical_version": 2})
        historic = await service.read(OWNER, record.id, repository.value.brief_ref)
        assert not historic["current_need"] and historic["need_version"] == 1
        assert historic["content"] == brief["content"]

    run(exercise())


@pytest.mark.parametrize(
    "gate", ["owner", "tenant", "removal", "rights", "authorization", "expiry"]
)
def test_read_fences(gate):
    async def exercise():
        _, service, record, tracking, repository, rights, authorization = product_fixture()
        principal = OWNER
        if gate == "owner":
            principal = Principal(user_id="foreign")
        if gate == "tenant":
            principal = Principal(user_id=OWNER.user_id, tenant_id="foreign")
        if gate == "removal":
            tracking.record = None
        if gate == "rights":
            rights.denied = True
        if gate == "authorization":
            authorization.denied.add("pii.context.read")
        if gate == "expiry":
            repository.value = repository.value.model_copy(
                update={"expires_at": datetime.now(UTC) - timedelta(seconds=1)}
            )
        with pytest.raises(ProductError, match="NOT_FOUND"):
            await service.read(principal, record.id, repository.value.brief_ref)

    run(exercise())


def test_api_authenticated_list_detail_and_source_contracts():
    async def exercise():
        research, _, record, _, repository, _, _ = product_fixture()

        class Authentication:
            async def authenticate(self, token):
                if token != "valid":
                    raise fail(ErrorCategory.AUTHORIZATION_DENIED, "denied")
                return OWNER

        api = ProductAPI(None, Authentication(), research=research)
        path = f"/api/v1/tracking/{record.id}/briefs"
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=api), base_url="http://test"
        ) as client:
            assert (await client.get(path)).status_code == 401
            headers = {"Authorization": "Bearer valid"}
            listed = await client.get(path, headers=headers)
            assert listed.status_code == 200 and len(listed.json()["briefs"]) == 1
            ref = repository.value.brief_ref
            detail = await client.get(path + "/" + ref, headers=headers)
            assert detail.status_code == 200 and detail.json()["brief_id"] == ref
            sources = await client.get(path + "/" + ref + "/sources", headers=headers)
            assert set(sources.json()) == {"brief_id", "sources"}
            assert "excerpt" not in sources.text and "fidelity" not in detail.text
            assert (await client.post(path, headers=headers, json={})).status_code == 400
            assert (await client.get(path + "?before=foreign", headers=headers)).status_code == 400
            assert (
                await client.get(path + "?before=x&before=y", headers=headers)
            ).status_code == 400
            assert (await client.get(path + "/brf_" + "b" * 32, headers=headers)).status_code == 404

    run(exercise())


def test_diagnostic_history_is_not_in_ordinary_research_projection():
    async def exercise():
        research, _, record, _, _, _, _ = product_fixture()
        ordinary = await research.current(OWNER, record.id)
        assert "brief_history" not in ordinary
        diagnostic = await research.current(OWNER, record.id, diagnostics=True)
        assert diagnostic["brief_history"][0]["run_ref"] == "research:1"
        assert diagnostic["brief_history"][0]["composition"]["disposition"] == "PUBLISHED"

    run(exercise())


@pytest.mark.parametrize(
    "code,revoked", [("BRIEF_CONFIGURATION_UNAVAILABLE", False), ("BRIEF_RIGHTS_REVOKED", True)]
)
def test_temporary_rights_outage_does_not_install_permanent_revocation(code, revoked):
    async def exercise():
        _, service, record, _, repository, _, _ = product_fixture()

        class UnavailableRights:
            async def revalidate_brief(self, brief):
                raise fail(ErrorCategory.AUTHORIZATION_DENIED, code)

        service.rights = UnavailableRights()
        with pytest.raises(ProductError, match="NOT_FOUND"):
            await service.read(OWNER, record.id, repository.value.brief_ref)
        assert bool(repository.revocations) == revoked

    run(exercise())
