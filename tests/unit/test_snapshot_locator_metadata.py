"""Pinned titles are useful locators, never evidence or a free acquisition action."""

import asyncio
from datetime import timedelta

import pytest

from pib.application.research_capabilities import component_versions, research_capability_snapshot
from pib.bootstrap.research import AuthorizedResearchTools
from pib.core.errors import PortError
from pib.runtime.policy import fingerprint
from tests.unit.test_research_configuration import configuration
from tests.unit.test_research_product_service import service_fixture
from tests.unit.test_snapshot_tools import tools


@pytest.mark.parametrize(
    "change", ["valid", "denied", "expired", "metadata", "foreign", "original"]
)
def test_only_exact_current_eligible_metadata_is_projected_without_content(change, monkeypatch):
    provider, library, current = tools()
    inspector = provider.snapshot_inspector
    metadata = provider.snapshot_metadata
    document = library.release.documents[0]
    url = document.provenance(library.digest).locator
    if change == "denied":
        current["rights"] = ()
    elif change == "expired":
        inspector.clock = lambda: document.expires_at + timedelta(seconds=1)
    elif change == "metadata":
        metadata.grant = lambda: None
    elif change == "foreign":
        url = url.replace(library.digest, "0" * 64)
    elif change == "original":
        url = str(document.original_url or "https://example.org/unbound")

    def no_content(*args):
        raise AssertionError("Title projection must not read source content")

    monkeypatch.setattr(library, "text", no_content)
    description = metadata.locator_description(url)
    if change == "valid":
        assert document.title in description
        assert "not evidence" in description
    else:
        assert description is None


@pytest.mark.parametrize("title", ["x" * 501, "api_key=private", "4111 1111 1111 1111"])
def test_unsafe_or_oversized_metadata_is_not_clipped_or_disclosed(title, monkeypatch):
    provider, library, _ = tools()
    document = library.release.documents[0]
    monkeypatch.setattr(
        provider.snapshot_inspector,
        "document",
        lambda url: document.model_copy(update={"title": title}),
    )
    assert (
        provider.snapshot_metadata.locator_description(document.provenance(library.digest).locator)
        is None
    )


def test_initial_and_replay_projection_share_exact_titles_and_legacy_is_unchanged(tmp_path):
    provider, library, current = tools()
    config = configuration()
    program = config.program.model_copy(
        update={
            "source_policy_ref": fingerprint([g.model_dump(mode="json") for g in current["rights"]])
        }
    )
    config = config.model_copy(update={"program": program, "source_rights": current["rights"]})
    path = tmp_path / "config.json"
    path.write_text(config.model_dump_json())
    titled = AuthorizedResearchTools(
        provider,
        None,
        path,
        config,
        snapshot_release=library.digest,
        snapshot_locator_metadata=True,
    )
    legacy = AuthorizedResearchTools(provider, None, path, config, snapshot_release=library.digest)
    scopes = titled.access_scopes()
    assert len(scopes) == len(library.release.documents)
    assert titled.catalog()[1][0].description == scopes[0].description
    assert "not evidence" in scopes[0].description
    keys = tuple(fingerprint(s.scope_ref) for s in scopes)
    replay = titled.replay_scopes(keys, provider.snapshot_inspector.clock())
    assert fingerprint([s.model_dump(mode="json") for s in replay]) == fingerprint(
        [s.model_dump(mode="json") for s in scopes]
    )
    assert all(
        s.description == "Exact local replay locator; not live original retrieval."
        for s in legacy.access_scopes()
    )
    assert "not evidence" not in legacy.catalog()[1][0].description
    # Revocation cannot leave a title visible merely because the original scope survives.
    current["rights"] = ()
    assert all("Local replay title" not in s.description for s in titled.access_scopes())


def test_optional_pin_is_strict_snapshot_only_and_never_retroactive():
    _, launch, *_ = service_fixture()
    snapshot = research_capability_snapshot()
    start = launch.start.model_copy(
        update={
            "input": {
                **launch.start.input,
                "research_capabilities": snapshot,
                "source_binding": {"mode": "SNAPSHOT", "release_sha256": "a" * 64},
            }
        }
    )
    assert component_versions(start)["snapshot-locator-metadata"] == "v0.1"
    live = start.model_copy(update={"input": {**start.input, "source_binding": {"mode": "LIVE"}}})
    assert "snapshot-locator-metadata" not in component_versions(live)
    legacy = research_capability_snapshot(snapshot_locator_metadata=False)
    assert "snapshot-locator-metadata" not in component_versions(
        start.model_copy(
            update={
                "input": {
                    **start.input,
                    "research_capabilities": legacy,
                }
            }
        )
    )
    snapshot["versions"]["snapshot-locator-metadata"] = "unknown"
    with pytest.raises(PortError):
        component_versions(start)


def test_for_run_uses_the_admitted_release_and_metadata_pin(tmp_path):
    from pib.core.snapshots import ResearchSourceBinding

    provider, library, current = tools()
    config = configuration()
    config = config.model_copy(
        update={
            "program": config.program.model_copy(
                update={
                    "source_policy_ref": fingerprint(
                        [g.model_dump(mode="json") for g in current["rights"]]
                    )
                }
            ),
            "source_rights": current["rights"],
        }
    )
    path = tmp_path / "config.json"
    path.write_text(config.model_dump_json())
    original = AuthorizedResearchTools(provider, None, path, config, snapshot_root=library.root)
    from tests.unit.test_research_product_service import OWNER

    service, record, _, _, sessions, *_ = service_fixture()
    service.demo_source_root = library.root
    service.research_capabilities = research_capability_snapshot()
    asyncio.run(service.start(OWNER, record.id, record.edit_token, source_mode="SNAPSHOT"))
    launch = sessions.value
    assert launch.admission.source_binding == ResearchSourceBinding(
        mode="SNAPSHOT", release_sha256=library.digest
    )
    selected = original.for_run(launch)
    assert selected.snapshot_release == library.digest and selected.snapshot_locator_metadata
    assert "not evidence" in selected.access_scopes()[0].description
    legacy = launch.model_copy(
        update={
            "start": launch.start.model_copy(
                update={
                    "input": {
                        **launch.start.input,
                        "research_capabilities": research_capability_snapshot(
                            snapshot_locator_metadata=False
                        ),
                    }
                }
            )
        }
    )
    assert not original.for_run(legacy).snapshot_locator_metadata
