"""Opt-in relaxed source-passage release: strict by default, localhost demo only."""

from collections.abc import Iterator
from datetime import UTC, datetime, timedelta

import pytest

from pib.bootstrap.research import RELAX_SOURCE_PASSAGE_ENV, configure_source_passage_release
from pib.memory.source_passages import (
    configure_relaxed_release,
    restricted_passages,
    source_passage_release_relaxed,
)
from pib.persistence.research_execution import SourcePermit
from tests.unit.test_research_review import proposal_fixture

DEMO = {
    "PIB_DEV_LAUNCHER": "1",
    "PIB_ACADEMIC_DEMO": "1",
    "PIB_DEV_AUTH": "simulated_email",
    "PIB_DEPLOYMENT_ENVIRONMENT": "DEV",
}


@pytest.fixture(autouse=True)
def strict_after_each_test(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    for name in (*DEMO, "PIB_CLOUD_LIVE", "PIB_CLOUD_WORKLOAD", "PIB_BROWSER_ORIGIN"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.delenv(RELAX_SOURCE_PASSAGE_ENV, raising=False)
    configure_relaxed_release(False)
    yield
    configure_relaxed_release(False)


def restricted() -> tuple[str, ...]:
    _, _, observations = proposal_fixture()
    permits = [
        SourcePermit(
            observation_ref=o.observation_ref,
            rights_ref="fixture",
            expires_at=datetime.now(UTC) + timedelta(days=1),
            display_excerpt=False,
            offset=0,
            source_type="text",
            truncated=False,
        )
        for o in observations
    ]
    return restricted_passages(observations, permits)


def demo(monkeypatch: pytest.MonkeyPatch, **extra: str) -> None:
    for name, value in {**DEMO, **extra}.items():
        monkeypatch.setenv(name, value)


def test_default_is_strict_even_in_the_demo(monkeypatch: pytest.MonkeyPatch) -> None:
    demo(monkeypatch)
    assert configure_source_passage_release() is False
    assert not source_passage_release_relaxed()
    assert restricted()


@pytest.mark.parametrize("value", ["", "0"])
def test_explicit_off_values_stay_strict(monkeypatch: pytest.MonkeyPatch, value: str) -> None:
    demo(monkeypatch, **{RELAX_SOURCE_PASSAGE_ENV: value})
    assert configure_source_passage_release() is False
    assert restricted()


def test_localhost_demo_opt_in_releases_no_restricted_passages(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    assert restricted()
    demo(monkeypatch, **{RELAX_SOURCE_PASSAGE_ENV: "1"})
    assert configure_source_passage_release() is True
    assert source_passage_release_relaxed()
    assert restricted() == ()


@pytest.mark.parametrize(
    "extra",
    [
        {},  # not the Academic Demo at all
        {**DEMO, "PIB_CLOUD_LIVE": "1"},
        {**DEMO, "PIB_CLOUD_WORKLOAD": "1"},
        {**DEMO, "PIB_BROWSER_ORIGIN": "https://pib-dev.example"},
        {**DEMO, "PIB_DEV_AUTH": "platform"},
    ],
)
def test_opt_in_outside_localhost_demo_is_refused_and_stays_strict(
    monkeypatch: pytest.MonkeyPatch, extra: dict[str, str]
) -> None:
    for name, value in {**extra, RELAX_SOURCE_PASSAGE_ENV: "1"}.items():
        monkeypatch.setenv(name, value)
    with pytest.raises(ValueError, match="only in the localhost Academic Demo"):
        configure_source_passage_release()
    assert not source_passage_release_relaxed()
    assert restricted()


@pytest.mark.parametrize("value", ["true", "yes", "2", " 1"])
def test_ambiguous_values_are_rejected(monkeypatch: pytest.MonkeyPatch, value: str) -> None:
    demo(monkeypatch, **{RELAX_SOURCE_PASSAGE_ENV: value})
    with pytest.raises(ValueError, match="must be 0 or 1"):
        configure_source_passage_release()
    assert not source_passage_release_relaxed()
