"""Offline authorization tests for opt-in live DEV provider composition.

No real API calls, paid dispatch or provider account assertions.
"""

from datetime import UTC, datetime, timedelta

import httpx

from pib.adapters.research_tools.tavily_parallel import TavilySearchAdapter
from pib.adapters.research_tools.web_portfolio import BraveWebDiscoveryAdapter
from pib.bootstrap.research import (
    LIVE_PORTFOLIO_NAMES,
    LiveProviderPermission,
)
from pib.tools.research import DiscoveryRightsGrant
from tests.unit.test_research_configuration import configuration


def _grant() -> DiscoveryRightsGrant:
    expires = datetime.now(UTC) + timedelta(days=3)
    return DiscoveryRightsGrant(
        rights_ref="approved-test-provider",
        expires_at=expires,
        retention_until=expires,
        allow_query_submission=True,
        allow_metadata_retention=True,
        allow_metadata_display=True,
    )


def _portfolio():
    cfg = configuration()
    expires = cfg.program.expires_at + timedelta(days=1)
    grants = tuple(
        LiveProviderPermission(
            provider=name,
            approval_ref="explicit-fixture-approval",
            tariff_ref="reviewed-fixture-tariff",
            rights=DiscoveryRightsGrant(
                rights_ref=f"{name}-rights",
                expires_at=expires,
                retention_until=expires,
                allow_query_submission=True,
                allow_metadata_retention=True,
                allow_metadata_display=True,
            ),
            max_cost_usd=0.1,
            cost_per_unit_usd=0.001 if name in {
                "brave_web", "brave_news", "perplexity", "firecrawl"
            } else None,
        )
        for name in sorted(LIVE_PORTFOLIO_NAMES)
    )
    return cfg.model_copy(
        update={"discovery_mode": "LIVE_PORTFOLIO", "live_provider_permissions": grants}
    )


def test_live_portfolio_requires_exact_six_provider_grants() -> None:
    cfg = _portfolio()
    assert cfg.valid()
    assert not cfg.model_copy(
        update={"live_provider_permissions": cfg.live_provider_permissions[:-1]}
    ).valid()
    assert not cfg.model_copy(
        update={"live_provider_permissions": cfg.live_provider_permissions + (cfg.live_provider_permissions[0],)}
    ).valid()


def test_live_portfolio_rejects_expired_or_missing_metadata_rights() -> None:
    cfg = _portfolio()
    item = cfg.live_provider_permissions[0]
    denied = item.model_copy(
        update={"rights": item.rights.model_copy(update={"allow_metadata_retention": False})}
    )
    assert not cfg.model_copy(
        update={"live_provider_permissions": (denied, *cfg.live_provider_permissions[1:])}
    ).valid()


def test_live_portfolio_cannot_be_smuggled_into_exa_mode() -> None:
    cfg = _portfolio()
    assert not cfg.model_copy(update={"discovery_mode": "EXA_METADATA"}).valid()


def test_live_transport_requires_opt_in_and_is_never_an_offline_fixture() -> None:
    plain = TavilySearchAdapter(
        "synthetic-key", _grant, max_cost_usd=0.02,
        tariff_ref="synthetic-tariff", transport=None,
    )
    assert plain.capability() is None
    opted = TavilySearchAdapter(
        "synthetic-key", _grant, max_cost_usd=0.02,
        tariff_ref="synthetic-tariff", transport=None, allow_live_http=True,
    )
    assert opted.capability() is not None
    assert opted.capability().execution_kind == "LIVE_ADAPTER"
    mocked = TavilySearchAdapter(
        "synthetic-key", _grant, max_cost_usd=0.02,
        tariff_ref="synthetic-tariff", transport=httpx.MockTransport(
            lambda _: httpx.Response(200, json={})
        ), allow_live_http=True,
    )
    assert mocked.capability().execution_kind == "OFFLINE_ADAPTER"


def test_brave_live_admission_requires_current_tariff() -> None:
    missing = BraveWebDiscoveryAdapter(
        "synthetic-key", _grant, max_cost_usd=0.02, tariff_ref="reviewed",
        transport=None, allow_live_http=True,
    )
    assert missing.capability() is None
    approved = BraveWebDiscoveryAdapter(
        "synthetic-key", _grant, max_cost_usd=0.02, tariff_ref="reviewed",
        cost_per_unit_usd=0.002, transport=None, allow_live_http=True,
    )
    assert approved.capability() is not None
    assert approved.capability().execution_kind == "LIVE_ADAPTER"
