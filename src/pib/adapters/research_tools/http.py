"""Real HTTP capabilities with fail-closed rights and bounded acquisition.

Every redirect is separately admitted. DNS addresses are checked and pinned to
the connection while TLS verifies the original hostname. No content cache, proxy,
cookie jar, automatic redirects or retries are used. Runtime owns charged ambiguity.
"""

import asyncio
import hashlib
import ipaddress
import json
import math
import re
import socket
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime
from html.parser import HTMLParser
from typing import cast
from urllib.parse import parse_qsl, unquote, urljoin, urlsplit, urlunsplit
from urllib.robotparser import RobotFileParser

import httpx
from pydantic import JsonValue, ValidationError

from pib.adapters.research_tools.discovery_metadata import normalize_candidates
from pib.adapters.research_tools.html_content import ContentText
from pib.adapters.research_tools.pdf import PdfFailure, inspect_pdf
from pib.application.capabilities import CapabilityReader, CapabilitySettings, DisabledCapabilities
from pib.application.source_policy import SourcePolicyAccess
from pib.core.pdf import PdfFailureCategory
from pib.core.research import RetrievalStatus, SourceObservation
from pib.core.types import Contract
from pib.memory.research_privacy import contains_research_secret_or_payment_data
from pib.memory.technical_privacy import contains_obvious_secret_or_payment_data
from pib.tools.access_challenge import ACCESS_CHALLENGE_REASON, looks_like_access_challenge
from pib.tools.discovery import EXA_CAPABILITY, DiscoveryAdapter, DiscoveryCapability
from pib.tools.host_denials import url_host
from pib.tools.inspection_find import (
    FIND_NOT_APPLIED_TO_PDF,
    MAX_REPORTED_MATCHES,
    find_missing_reason,
    find_phrase,
    find_reason,
    find_window_start,
)
from pib.tools.models import ToolRequest, ToolResponse
from pib.tools.research import (
    RESEARCH_TOOL_VERSION,
    DiscoveryRightsGrant,
    InspectionResult,
    InspectRequest,
    OriginalNavigationLocator,
    ScopedInspectRequest,
    SearchRequest,
    SearchResult,
    SourceOperation,
    SourceOperationPermission,
    SourcePolicyAttribution,
    SourceRightsGrant,
    SourceToolStatus,
    ToolDispatchAmbiguous,
)

USER_AGENT = "PIBResearch/0.1"
MAX_BYTES = 1_000_000
Resolver = Callable[[str], Awaitable[tuple[str, ...]]]
Clock = Callable[[], datetime]


async def resolve_public_host(host: str) -> tuple[str, ...]:
    addresses = await asyncio.get_running_loop().getaddrinfo(host, 443, type=socket.SOCK_STREAM)
    return tuple(dict.fromkeys(str(address[4][0]) for address in addresses))


class SourceDenied(Exception):
    pass


class _PreWindowDenied(SourceDenied):
    def __init__(self, reason: str, *, recheckable: bool = False, host: str | None = None) -> None:
        super().__init__(reason)
        self.recheckable = recheckable
        # Set only when the host's whole robots policy refuses every page.
        self.host = host


class SourceUnavailable(Exception):
    pass


class UnsupportedSourceFormat(SourceUnavailable):
    pass


class SourceTooLarge(SourceUnavailable):
    def __init__(self, pdf: bool) -> None:
        self.pdf = pdf
        super().__init__("Source exceeds acquisition size limit")


class AccessChallenge(SourceUnavailable):
    """The site answered with a bot-challenge interstitial, not the document."""


def same_host_https_upgrade(current: str, target: str) -> str:
    """Upgrade a same-host ``http://`` redirect to ``https://`` before admission.

    Some sites redirect an HTTPS page to the plain-HTTP form of the same host (for
    example adding a trailing slash). Fetching that over HTTPS keeps the HTTPS-only rule:
    the upgraded URL still goes through ``admitted_url`` and every other check. A redirect
    to a different host is left unchanged, so a cross-host HTTP target is still denied.
    """
    before, after = urlsplit(current), urlsplit(target)
    if (
        after.scheme == "http"
        and before.scheme == "https"
        and after.hostname is not None
        and before.hostname is not None
        and after.hostname.lower() == before.hostname.lower()
        and after.port in {None, 80}
        and after.username is None
        and after.password is None
    ):
        return urlunsplit(("https", after.hostname, after.path, after.query, after.fragment))
    return target


def admitted_url(url: str) -> tuple[str, str]:
    parts = urlsplit(url)
    if (
        parts.scheme != "https"
        or not parts.hostname
        or parts.username is not None
        or parts.password is not None
        or parts.port not in {None, 443}
    ):
        raise SourceDenied("Only credential-free HTTPS on port 443 is admitted")
    host = parts.hostname.lower().rstrip(".")
    if "*" in host:
        raise SourceDenied("A concrete public hostname is required")
    if host != parts.hostname.lower() or host in {"localhost", "localhost.localdomain"}:
        raise SourceDenied("Local or noncanonical hostname denied")
    # Decode repeatedly to prevent a grant prefix being bypassed by encoded traversal.
    path = parts.path or "/"
    for _ in range(4):
        decoded = unquote(path)
        if decoded == path:
            break
        path = decoded
    if "\\" in path or any(part in {".", ".."} for part in path.split("/")):
        raise SourceDenied("Ambiguous path denied")
    secret_keys = {
        "password",
        "passwd",
        "api_key",
        "apikey",
        "access_token",
        "token",
        "secret",
        "authorization",
        "auth",
        "signature",
        "sig",
        "x-amz-signature",
        "x-amz-credential",
        "x-goog-signature",
        "x-goog-credential",
        "key",
        "credential",
        "jwt",
        "session",
    }
    # Fragments are not sent over HTTP but must not enter retained provenance either.
    query = parts.query + "&" + parts.fragment
    for _ in range(4):
        decoded = unquote(query)
        if decoded == query:
            break
        query = decoded
    if (
        any(
            key.lower().replace("-", "_") in {k.replace("-", "_") for k in secret_keys}
            for key, _ in parse_qsl(query, keep_blank_values=True)
        )
        or contains_obvious_secret_or_payment_data(query)
        or contains_obvious_secret_or_payment_data(path)
    ):
        raise SourceDenied("Credential-bearing source locator denied")
    return host, path


def discovery_url_allowed(url: str) -> bool:
    """Pure locator screening; DNS, robots and source permission remain separate."""
    try:
        host, _ = admitted_url(url)
    except (SourceDenied, ValueError):
        return False
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        return True  # DNS resolution and all acquisition checks remain mandatory.
    return address.is_global


class _VisibleText(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self.sections: list[tuple[str, int]] = []
        self.ignored = 0
        self.heading: list[str] | None = None
        self.title: list[str] = []
        self.in_title = False
        self.length = 0
        self.links: list[tuple[str, str | None]] = []
        self.anchor_href: str | None = None
        self.anchor_text: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in {"script", "style", "noscript", "template"}:
            self.ignored += 1
        if not self.ignored:
            if tag in {"p", "div", "br", "li", "tr", "h1", "h2", "h3", "h4"}:
                self.parts.append("\n")
                self.length += 1
            if tag in {"h1", "h2", "h3", "h4", "h5", "h6"}:
                self.heading = []
            if tag == "title":
                self.in_title = True
            if tag == "a":
                self.anchor_href = dict(attrs).get("href")
                self.anchor_text = []

    def handle_endtag(self, tag: str) -> None:
        if tag in {"script", "style", "noscript", "template"}:
            self.ignored = max(0, self.ignored - 1)
        if tag == "title":
            self.in_title = False
        if tag == "a" and self.anchor_href is not None:
            if len(self.links) < 300:
                self.links.append(
                    (self.anchor_href, "".join(self.anchor_text).strip()[:500] or None)
                )
            self.anchor_href = None
            self.anchor_text = []
        if tag in {"h1", "h2", "h3", "h4", "h5", "h6"} and self.heading is not None:
            heading = "".join(self.heading).strip()[:200]
            if heading and len(self.sections) < 50:
                self.sections.append((heading, self.length - len("".join(self.heading))))
            self.heading = None

    def handle_data(self, data: str) -> None:
        if self.ignored:
            return
        text = " ".join(data.split())
        if not text:
            return
        if self.in_title:
            self.title.append(text)
            return
        self.parts.append(text + " ")
        self.length += len(text) + 1
        if self.heading is not None:
            self.heading.append(text + " ")
        if self.anchor_href is not None:
            self.anchor_text.append(text + " ")


class _SourceAccess(Contract):
    permissions: tuple[SourceOperationPermission, ...]
    grant: SourceRightsGrant | None
    retention_until: datetime

    @property
    def rights_ref(self) -> str:
        return next(p.authorization_ref for p in self.permissions if p.operation == "store")


class PublicSourceInspector:
    def __init__(
        self,
        grants: Callable[[], tuple[SourceRightsGrant, ...]],
        *,
        transport: httpx.AsyncBaseTransport | None = None,
        resolver: Resolver = resolve_public_host,
        clock: Clock = lambda: datetime.now(UTC),
        timeout_seconds: float = 20,
        capabilities: CapabilityReader | None = None,
        source_policy: SourcePolicyAccess | None = None,
        retention_until: Callable[[], datetime | None] = lambda: None,
    ) -> None:
        self.capabilities = capabilities or DisabledCapabilities()
        self.source_policy = source_policy
        self.retention_until = retention_until
        self.grants = grants
        self.transport = transport
        self.resolver = resolver
        self.clock = clock
        self.timeout_seconds = min(max(timeout_seconds, 1), 60)

    def matching_grants(self, url: str) -> tuple[SourceRightsGrant, ...]:
        host, path = admitted_url(url)
        matching = []
        state = self.source_policy.state() if self.source_policy else None
        grants = tuple(r.version.grant for r in state.policy.rules) if state else self.grants()
        for grant in grants:
            prefix = grant.path_prefix.rstrip("/")
            matches = (
                path == grant.path_prefix
                if grant.path_exact
                else not prefix or path == prefix or path.startswith(prefix + "/")
            )
            if host == grant.host.lower() and matches:
                matching.append(grant)
        return tuple(matching)

    def _check_restrictions(
        self, grants: tuple[SourceRightsGrant, ...], fields: tuple[str, ...]
    ) -> None:
        state = self.source_policy.state() if self.source_policy else None
        restrictive = (
            {r.version.grant.rights_ref for r in state.policy.rules if r.restrictions}
            if state
            else None
        )
        for grant in grants:
            if restrictive is not None and grant.rights_ref not in restrictive:
                continue
            if any(not getattr(grant, field) for field in fields):
                raise SourceDenied("Explicit source restriction denies this operation")

    def _current_grants(
        self, grants: tuple[SourceRightsGrant, ...]
    ) -> tuple[SourceRightsGrant, ...]:
        now = self.clock()
        return tuple(g for g in grants if g.expires_at > now and g.retention_until > now)

    def _positive(self, grants: tuple[SourceRightsGrant, ...]) -> tuple[SourceRightsGrant, ...]:
        state = self.source_policy.state() if self.source_policy else None
        if state is None:
            return grants
        refs = {r.version.grant.rights_ref for r in state.policy.rules if r.positive}
        return tuple(
            g for g in grants if g.rights_ref in refs and g.rights_ref not in state.revoked
        )

    @staticmethod
    def _documented(grant: SourceRightsGrant) -> bool:
        documented = bool(grant.attribution_notice and grant.attribution_notice.strip())
        if grant.acquisition_origin == "INDEPENDENT_ORIGINAL":
            documented = documented and grant.license_url is not None
            if grant.license_url is not None:
                admitted_url(str(grant.license_url))
        return documented

    async def operation_permission(
        self, url: str, operation: SourceOperation
    ) -> SourceOperationPermission:
        """Read current availability for this operation; never manufacture a licence.

        Legacy Source Rights has no separate inspect bit: its fetch permission
        covers original inspection. Retention and display remain separate checks.
        Explicit matching restrictions win; expiry still bounds source authority.
        """
        admitted_url(url)  # URL safety precedes any settings read.
        settings = await self.capabilities.current()  # Errors grant no permission.
        if self.source_policy is not None:
            with self.source_policy.service.witness.guard():
                return self._operation_permission(url, operation, settings)
        return self._operation_permission(url, operation, settings)

    def _operation_permission(
        self, url: str, operation: SourceOperation, settings: CapabilitySettings
    ) -> SourceOperationPermission:
        # Read one coherent authority after the asynchronous settings lookup.
        # The local guard ends before any provider/DNS/source network operation.
        matching = self.matching_grants(url)
        state = self.source_policy.state() if self.source_policy else None
        attribution = (
            SourcePolicyAttribution(
                policy_id=state.policy.policy_id,
                revision=state.policy.revision,
                epoch=state.epoch,
                digest=state.policy.digest,
            )
            if state
            else None
        )
        source_field = "allow_retain" if operation == "store" else "allow_fetch"
        global_field = {
            "fetch": "allow_fetch_all_public",
            "inspect": "allow_inspect_all_public",
            "store": "allow_store_all_public",
        }[operation]
        self._check_restrictions(matching, (source_field,))
        matching = tuple(g for g in self._positive(matching) if getattr(g, source_field))
        current = self._current_grants(matching)
        for grant in current:
            if self._documented(grant) and getattr(grant, source_field):
                return SourceOperationPermission(
                    source_url=url,
                    operation=operation,
                    basis="SOURCE_RIGHTS",
                    authorization_ref=grant.rights_ref,
                    source_policy=attribution,
                )
        if len(current) != len(matching):
            # An expired positive grant is not a permanent prohibition against a
            # genuine documented replacement returned above. An undocumented
            # entry plus Admin flags cannot upgrade that expired authority.
            raise SourceDenied("Source rights expired for this source path")
        if getattr(settings, global_field):
            return SourceOperationPermission(
                source_url=url,
                operation=operation,
                basis="ADMIN_PUBLIC",
                authorization_ref=f"admin-public:v0.1:{settings.version}:{operation}",
                admin_settings_version=settings.version,
                source_policy=attribution,
            )
        raise SourceDenied("No current " + operation + " permission for this source path")

    def grant_for(self, url: str, *, display: bool = True) -> SourceRightsGrant:
        matching = self.matching_grants(url)
        # The same explicit-denial precedence applies to fresh operations,
        # Runtime replay and retained evidence. Admin availability never upgrades
        # historical source-rights evidence or removes its display obligations.
        self._check_restrictions(
            matching,
            ("allow_fetch", "allow_retain", "allow_display")
            if display
            else ("allow_fetch", "allow_retain"),
        )
        for grant in self._current_grants(self._positive(matching)):
            if (
                self._documented(grant)
                and grant.allow_fetch
                and grant.allow_retain
                and (not display or grant.allow_display)
            ):
                return grant
        raise SourceDenied("No current fetch, retention and display grant for this source path")

    async def access_for(self, url: str) -> _SourceAccess:
        """Admission for bounded durable inspection, separate from website licensing."""
        operations: tuple[SourceOperation, ...] = ("fetch", "inspect", "store")
        permissions = tuple([await self.operation_permission(url, op) for op in operations])
        try:
            grant = self.grant_for(url, display=False)
        except SourceDenied:
            grant = None
        store = next(p for p in permissions if p.operation == "store")
        if store.basis == "SOURCE_RIGHTS":
            original = next(
                g for g in self.matching_grants(url) if g.rights_ref == store.authorization_ref
            )
            deadline = min(original.expires_at, original.retention_until)
        else:
            bound = self.retention_until()
            if bound is None or bound <= self.clock():
                raise SourceDenied("Bounded internal retention deadline required")
            deadline = bound
        if grant is not None:
            deadline = min(deadline, grant.expires_at, grant.retention_until)
        return _SourceAccess(permissions=permissions, grant=grant, retention_until=deadline)

    def retained_permission(
        self,
        url: str,
        rights_ref: str,
        *,
        display: bool,
        permissions: tuple[SourceOperationPermission, ...] = (),
    ) -> None:
        state = self.source_policy.state() if self.source_policy else None
        if state and rights_ref in state.revoked:
            raise SourceDenied("Original source authority explicitly revoked")
        stores = [
            p
            for p in permissions
            if p.operation == "store"
            and str(p.source_url) == str(httpx.URL(url))
            and p.authorization_ref == rights_ref
            and p.basis == "ADMIN_PUBLIC"
        ]
        if stores:
            if len(stores) != 1 or display:
                raise SourceDenied("Global retention grants no passage-display permission")
            permit = stores[0]
            if (
                permit.admin_settings_version is None
                or permit.authorization_ref
                != f"admin-public:v0.1:{permit.admin_settings_version}:store"
            ):
                raise SourceDenied("Invalid original Admin retention attribution")
            matching = self.matching_grants(url)
            self._check_restrictions(matching, ("allow_fetch", "allow_retain"))
            positive = self._positive(matching)
            if len(self._current_grants(positive)) != len(positive):
                raise SourceDenied("Original source authority expired")
            return  # Current OFF does not revoke already admitted retained evidence.
        if state and self.source_policy is not None:
            self._check_restrictions(
                self.matching_grants(url),
                ("allow_fetch", "allow_retain", "allow_display")
                if display
                else ("allow_fetch", "allow_retain"),
            )
            original = self.source_policy.archived(rights_ref).grant
            fields = (
                ("allow_fetch", "allow_retain", "allow_display")
                if display
                else ("allow_fetch", "allow_retain")
            )
            # Match the original scope, not a later URL/grant replacement.
            host, path = admitted_url(url)
            prefix = original.path_prefix.rstrip("/")
            matches = (
                path == original.path_prefix
                if original.path_exact
                else (not prefix or path == prefix or path.startswith(prefix + "/"))
            )
            if (
                host != original.host.lower()
                or not matches
                or not self._current_grants((original,))
                or not self._documented(original)
                or any(not getattr(original, field) for field in fields)
            ):
                raise SourceDenied("Original source authority unavailable for retained use")
            return
        if self.grant_for(url, display=display).rights_ref != rights_ref:
            raise SourceDenied("Original source authority replaced or revoked")

    def display_allowed(self, url: str) -> bool:
        try:
            self.grant_for(url)
            return True
        except SourceDenied:
            return False

    def check_quotation_restrictions(self, urls: tuple[str, ...]) -> None:
        if not urls:
            raise SourceDenied("Quotation requires admitted source lineage")
        for url in urls:
            admitted_url(url)
            self._check_restrictions(self.matching_grants(url), ("allow_display",))

    async def _get(
        self, client: httpx.AsyncClient, url: str, *, robots: bool = False
    ) -> tuple[int, httpx.Headers, bytes]:
        host, _ = admitted_url(url)
        if not robots:
            await self.operation_permission(url, "fetch")
        addresses = await self.resolver(host)
        if not addresses or any(not ipaddress.ip_address(ip).is_global for ip in addresses):
            raise SourceDenied("DNS includes a non-public address")
        if not robots:
            await self.operation_permission(url, "fetch")
        pinned = httpx.URL(url).copy_with(host=addresses[0], fragment=None)
        client.cookies.clear()
        async with client.stream(
            "GET",
            pinned,
            headers={"Host": host, "User-Agent": USER_AGENT},
            extensions={"sni_hostname": host},
        ) as response:
            if "set-cookie" in response.headers:
                client.cookies.clear()
            if response.headers.get("content-encoding", "identity") not in {"identity", ""}:
                raise SourceUnavailable("Compressed content is not admitted")
            if int(response.headers.get("content-length", "0")) > MAX_BYTES:
                raise SourceTooLarge(
                    response.headers.get("content-type", "").split(";")[0].strip().lower()
                    == "application/pdf"
                )
            chunks = bytearray()
            async for chunk in response.aiter_bytes():
                chunks.extend(chunk)
                if len(chunks) > MAX_BYTES:
                    raise SourceTooLarge(
                        response.headers.get("content-type", "").split(";")[0].strip().lower()
                        == "application/pdf"
                    )
            if not robots:
                await self.operation_permission(url, "fetch")
            return response.status_code, response.headers, bytes(chunks)

    async def _robots(self, client: httpx.AsyncClient, url: str) -> None:
        parts = urlsplit(url)
        robots_url = f"https://{parts.netloc}/robots.txt"
        status, headers, body = await self._get(client, robots_url, robots=True)
        if status == 404:
            return
        if status != 200:
            recheckable = status in {502, 503, 504} and "retry-after" not in headers
            raise _PreWindowDenied(
                "Robots policy unavailable or redirected; fail closed",
                recheckable=recheckable,
                # A transient gateway failure keeps its own bounded recheck instead.
                host=None if recheckable else url_host(url),
            )
        parser = RobotFileParser()
        parser.parse(body.decode("utf-8", errors="replace").splitlines())
        if not parser.can_fetch(USER_AGENT, url):
            raise _PreWindowDenied("Robots policy denies acquisition")
        # Without a persisted host scheduler, fail closed on explicit pacing policy.
        if parser.crawl_delay(USER_AGENT) or parser.request_rate(USER_AGENT):
            raise _PreWindowDenied(
                "Robots pacing requires an admitted host scheduler", host=url_host(url)
            )

    async def inspect(self, request: InspectRequest, operation_ref: str) -> InspectionResult:
        try:
            async with asyncio.timeout(self.timeout_seconds):
                return await self._inspect(request, operation_ref)
        except (SourceDenied, ValueError) as exc:
            denial_scope = None
            denied_host = None
            if isinstance(request, ScopedInspectRequest) and isinstance(exc, _PreWindowDenied):
                denial_scope = "ROBOTS_UNAVAILABLE" if exc.recheckable else "PRE_WINDOW"
                if request.host_denial_version == "v0.1":
                    denied_host = exc.host or None
            return InspectionResult(
                denied_host=denied_host,
                status=SourceToolStatus.DENIED,
                reason=str(exc)[:500],
                failure_category="DENIED" if request.feedback_version else None,
                denial_scope=denial_scope,
            )
        except UnsupportedSourceFormat:
            return InspectionResult(
                status=SourceToolStatus.UNAVAILABLE,
                reason="Original-source acquisition unavailable; no evidence admitted",
                failure_category="UNSUPPORTED_FORMAT" if request.feedback_version else None,
            )
        except PdfFailure as exc:
            category = cast(PdfFailureCategory, str(exc))
            return InspectionResult(
                status=SourceToolStatus.UNAVAILABLE,
                reason=f"PDF inspection unavailable ({category}); no evidence admitted",
                failure_category=category,
            )
        except SourceTooLarge as exc:
            return InspectionResult(
                status=SourceToolStatus.UNAVAILABLE,
                reason=(
                    "Source exceeds acquisition size limit; no evidence admitted"
                    if request.pdf_version
                    else "Original-source acquisition unavailable; no evidence admitted"
                ),
                failure_category="PDF_LIMIT"
                if request.pdf_version and exc.pdf
                else "UNAVAILABLE"
                if request.feedback_version
                else None,
            )
        except AccessChallenge:
            return InspectionResult(
                status=SourceToolStatus.UNAVAILABLE,
                reason=ACCESS_CHALLENGE_REASON,
                failure_category="UNAVAILABLE" if request.feedback_version else None,
            )
        except (httpx.TransportError, OSError, TimeoutError):
            return InspectionResult(
                status=SourceToolStatus.UNAVAILABLE,
                reason="Original-source acquisition unavailable; no evidence admitted",
                failure_category="TRANSPORT_UNAVAILABLE" if request.feedback_version else None,
            )
        except (SourceUnavailable, httpx.HTTPError):
            return InspectionResult(
                status=SourceToolStatus.UNAVAILABLE,
                reason="Original-source acquisition unavailable; no evidence admitted",
                failure_category="UNAVAILABLE" if request.feedback_version else None,
            )

    async def _inspect(self, request: InspectRequest, operation_ref: str) -> InspectionResult:
        original = str(request.url)
        url = original
        lineage_grants: list[_SourceAccess] = []
        lineage_urls: list[str] = []
        async with httpx.AsyncClient(
            transport=self.transport,
            verify=True,
            trust_env=False,
            follow_redirects=False,
            timeout=self.timeout_seconds,
            headers={"Accept-Encoding": "identity"},
        ) as client:
            for _ in range(6):
                try:
                    lineage_grants.append(await self.access_for(url))
                    await self._robots(client, url)
                    status, headers, body = await self._get(client, url)
                except _PreWindowDenied:
                    raise
                except SourceDenied as exc:
                    raise _PreWindowDenied(str(exc)) from None
                lineage_urls.append(url)
                if status in {301, 302, 303, 307, 308}:
                    location = headers.get("location")
                    if not location:
                        raise SourceUnavailable("Redirect has no location")
                    url = same_host_https_upgrade(url, urljoin(url, location))
                    continue
                if status != 200:
                    raise SourceUnavailable("Source returned a non-success status")
                break
            else:
                raise SourceDenied("Redirect limit exceeded")
        # Recheck live rights after network access, before releasing any passage.
        access = await self.access_for(url)
        grant = access.grant
        for prior_url, prior in zip(lineage_urls, lineage_grants, strict=True):
            current_access = await self.access_for(prior_url)
            if (
                current_access.rights_ref != prior.rights_ref
                or current_access.grant != prior.grant
                or current_access.retention_until < prior.retention_until
            ):
                raise SourceDenied("Source lineage grant revoked during acquisition")
        source_type = headers.get("content-type", "").split(";")[0].strip().lower()
        sections: list[tuple[str, int]] = []
        links: list[tuple[str, str | None]] = []
        title: str | None = None
        extraction_version = None
        pdf = None
        pdf_excerpt = None
        if source_type in {"text/html", "application/xhtml+xml"}:
            html = body.decode("utf-8", errors="replace")
            if request.extraction_version == "v0.2":
                content = ContentText()
                content.feed(html)
                text, sections, links = content.extract()
                title = " ".join(content.title)[:1000] or None
                extraction_version = "v0.2"
            else:
                parser = _VisibleText()
                parser.feed(html)
                text = "".join(parser.parts)
                sections = parser.sections
                links = parser.links
                title = " ".join(parser.title)[:1000] or None
        elif source_type in {"text/plain", "text/markdown"}:
            text = body.decode("utf-8", errors="replace")
        elif source_type == "application/pdf" and request.pdf_version == "v0.1":
            pdf_excerpt, pdf = await inspect_pdf(
                body, request.section, request.offset, request.max_characters
            )
            text = ""  # Only the inspected bounded page window leaves the child.
            extraction_version = "pdf-text-v0.1"
            title = f"PDF page {pdf.page_number} of {pdf.page_count} (text layer)"
            sections = [(f"Page {pdf.page_number}", 0)]
            if pdf.page_number < pdf.page_count:
                sections.append((f"Page {pdf.page_number + 1}", 0))
            # Parsing yields control: revalidate before releasing source-derived content.
            for prior_url, prior in zip(lineage_urls, lineage_grants, strict=True):
                current = await self.access_for(prior_url)
                if (
                    current.rights_ref != prior.rights_ref
                    or current.grant != prior.grant
                    or current.retention_until < prior.retention_until
                ):
                    raise SourceDenied("Source lineage grant revoked during acquisition")
        else:
            raise UnsupportedSourceFormat("Unsupported source type; no passage admitted")
        # The whole extracted page, not only the window, decides: an interstitial is short.
        if (
            isinstance(request, ScopedInspectRequest)
            and request.challenge_version == "v0.1"
            and pdf is None
            and looks_like_access_challenge(text, title)
        ):
            raise AccessChallenge("Automated-access challenge page")
        offset = request.offset
        if request.section and pdf is None:
            match = next((pos for name, pos in sections if name == request.section), None)
            if match is None:
                # Failed menus are retained source content, not observations. Legacy
                # opt-ins without a dependency envelope must not release new menus.
                menu = (
                    tuple(
                        name
                        for name, _ in sections[:50]
                        if not contains_research_secret_or_payment_data(name)
                    )
                    if request.feedback_version == "v0.2"
                    else ()
                )
                failed = InspectionResult(
                    extraction_version=extraction_version,
                    status=SourceToolStatus.UNAVAILABLE,
                    reason="Requested section unavailable",
                    failure_category="SECTION_UNAVAILABLE" if request.feedback_version else None,
                    sections=menu,
                    **(
                        {
                            "metadata_version": "v0.1",
                            "display_excerpt": all(
                                self.display_allowed(item) for item in lineage_urls
                            ),
                            "original_url": original,
                            "final_url": url,
                            "source_lineage": tuple(lineage_urls),
                            "lineage_rights_refs": tuple(
                                item.rights_ref for item in lineage_grants
                            ),
                            "rights_ref": access.rights_ref,
                            "retention_until": min(item.retention_until for item in lineage_grants),
                            "operation_permissions": tuple(
                                p for item in lineage_grants for p in item.permissions
                            ),
                        }
                        if menu
                        else {}
                    ),
                )
                if failed.metadata_version:
                    while failed.sections and len(failed.model_dump_json().encode()) > 60000:
                        failed = failed.model_copy(
                            update={
                                "sections": failed.sections[:-1],
                                "sections_omitted": failed.sections_omitted + 1,
                            }
                        )
                    if not failed.sections:
                        return InspectionResult(
                            extraction_version=extraction_version,
                            status=SourceToolStatus.UNAVAILABLE,
                            reason="Requested section unavailable",
                            failure_category="SECTION_UNAVAILABLE",
                            sections_omitted=len(menu),
                        )
                return failed
            offset += match
        found_reason = None
        if isinstance(request, ScopedInspectRequest) and request.find_version == "v0.1":
            assert request.find is not None
            # Echo the agent's phrase only when it is safe to retain in timelines.
            shown = (
                None
                if contains_obvious_secret_or_payment_data(request.find)
                or contains_research_secret_or_payment_data(request.find)
                else request.find
            )
            if pdf is not None:
                found_reason = FIND_NOT_APPLIED_TO_PDF
            else:
                matches = find_phrase(text, request.find, offset, MAX_REPORTED_MATCHES + 1)
                if not matches:
                    return InspectionResult(
                        extraction_version=extraction_version,
                        status=SourceToolStatus.UNAVAILABLE,
                        reason=find_missing_reason(shown, offset, len(text)),
                        # A locator the agent chose was absent, like a missing section.
                        failure_category="SECTION_UNAVAILABLE",
                    )
                window_start = find_window_start(offset, matches[0])
                window_end = window_start + request.max_characters
                found_reason = find_reason(
                    shown, matches[0], tuple(p for p in matches[1:] if p >= window_end)
                )
                offset = window_start
        excerpt = (
            pdf_excerpt
            if pdf_excerpt is not None
            else text[offset : offset + request.max_characters]
        )
        if not excerpt.strip():
            raise SourceUnavailable("Selected passage is empty or beyond source end")
        if contains_obvious_secret_or_payment_data(excerpt + " " + (title or "")):
            raise SourceDenied("Original-source passage privacy gate denied")
        digest = hashlib.sha256(excerpt.encode("utf-8")).hexdigest()
        observation = SourceObservation(
            observation_ref="obs_"
            + hashlib.sha256(
                (
                    operation_ref
                    + url
                    + str(offset)
                    + digest
                    + (f":pdf:{pdf.document_sha256}:{pdf.page_number}" if pdf else "")
                ).encode()
            ).hexdigest()[:32],
            source_url=url,
            retrieved_at=self.clock(),
            retrieval_status=RetrievalStatus.RETRIEVED,
            tool_operation_ref=operation_ref,
            content_sha256=digest,
            excerpt=excerpt,
            source_title=title,
            source_origin_ref=access.rights_ref,
            pdf=pdf,
        )
        navigation: list[OriginalNavigationLocator] = []
        seen = {str(httpx.URL(url).copy_with(fragment=None))}
        for href, label in links:
            if len(navigation) >= 20:
                break
            try:
                resolved = urljoin(url, href)
                admitted_url(resolved)
                target = str(httpx.URL(resolved).copy_with(fragment=None))
                if target in seen or contains_obvious_secret_or_payment_data(label or ""):
                    continue
                target_grant = await self.access_for(target)
                seen.add(target)
                navigation.append(
                    OriginalNavigationLocator(
                        url=target,
                        label=label,
                        discovered_from=url,
                        inspection_observation_ref=observation.observation_ref,
                        retrieved_at=observation.retrieved_at,
                        target_rights_ref=target_grant.rights_ref,
                        acquisition_origin=grant.acquisition_origin
                        if grant
                        else "INDEPENDENT_ORIGINAL",
                    )
                )
            except (SourceDenied, ValueError):
                continue
        result = InspectionResult(
            pdf=pdf,
            extraction_version=extraction_version,
            status=SourceToolStatus.OK,
            reason=found_reason or "Authorized original-source passage inspected",
            display_excerpt=all(self.display_allowed(item) for item in lineage_urls),
            observation=observation,
            original_url=original,
            final_url=url,
            source_lineage=tuple(lineage_urls),
            lineage_rights_refs=tuple(item.rights_ref for item in lineage_grants),
            text_offset=offset,
            total_characters=pdf.page_characters if pdf else len(text),
            sections=tuple(name for name, _ in sections[:50]),
            source_type=source_type,
            truncated=offset > 0
            or offset + len(excerpt) < (pdf.page_characters if pdf else len(text)),
            rights_ref=access.rights_ref,
            retention_until=min(item.retention_until for item in lineage_grants),
            attribution_notice=grant.attribution_notice if grant else f"Original source: {url}",
            license_url=grant.license_url if grant else None,
            source_mapping_url=grant.source_mapping_url if grant else None,
            operation_permissions=tuple(p for item in lineage_grants for p in item.permissions)
            if any(
                p.basis == "ADMIN_PUBLIC" or p.source_policy is not None
                for item in lineage_grants
                for p in item.permissions
            )
            else (),
            acquisition_origin=grant.acquisition_origin if grant else "INDEPENDENT_ORIGINAL",
            nav_candidates=tuple(navigation),
        )
        # Navigation is optional locator metadata; it cannot crowd out the
        # authorized passage or licence notice in the bounded tool envelope.
        while result.nav_candidates and len(result.model_dump_json().encode("utf-8")) > 60000:
            result = result.model_copy(update={"nav_candidates": result.nav_candidates[:-1]})
        return result


_SITE_HOST = re.compile(r"^(?=.{1,253}$)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}$")
_SITE_SCHEME = re.compile(r"^[a-z][a-z0-9+.-]*://", re.IGNORECASE)
_SITE_TOKEN = re.compile(r'"[^"]*"|\S+')
_SITE_OPERATOR = re.compile(r"(-?)site:(\S+)", re.IGNORECASE)
EXA_MAX_DOMAIN_FILTERS = 10


def _site_filter(operand: str) -> str | None:
    """Return ``host[/path]`` for a site: operand, or None if it names no valid host.

    Only a leading scheme is removed, so a URL inside a query parameter cannot change
    the host. Query strings and fragments are dropped; a path prefix is kept because
    Exa filters accept ``example.com/docs`` entries.
    """
    target = _SITE_SCHEME.sub("", operand.strip("\"'"), count=1)
    target = re.split(r"[?#]", target, maxsplit=1)[0]
    host, slash, path = target.partition("/")
    host = host.rstrip(".").lower()
    if not _SITE_HOST.fullmatch(host):
        return None
    return host + slash + path if path else host


def exa_search_body(query: str, max_results: int) -> dict[str, JsonValue]:
    """Build the Exa /search body, translating web-search site: operators.

    Exa does not interpret Google-style ``site:`` / ``-site:`` operators; it treats
    them as literal query text, which can suppress every result. Unquoted operators
    naming a valid host (optionally with a path prefix) become ``includeDomains`` /
    ``excludeDomains`` and are removed from the query; both filters may be sent and
    exclusions are honoured. A query without such operators is forwarded verbatim,
    and the remaining text otherwise keeps its original spacing. The recorded tool
    query remains the original.
    """
    include: list[str] = []
    exclude: list[str] = []
    removed: list[tuple[int, int]] = []
    for token in _SITE_TOKEN.finditer(query):
        operator = _SITE_OPERATOR.fullmatch(token.group())
        if operator is None:
            continue
        value = _site_filter(operator.group(2))
        if value is None:
            continue
        target = exclude if operator.group(1) else include
        if value not in target:
            target.append(value)
        removed.append(token.span())
    if not removed:
        return {"query": query, "type": "auto", "numResults": max_results}
    parts: list[str] = []
    cursor = 0
    for begin, finish in removed:
        parts.append(query[cursor:begin])
        cursor = finish
        while cursor < len(query) and query[cursor].isspace():
            cursor += 1
    parts.append(query[cursor:])
    text = "".join(parts).strip() or " ".join(include) or query
    body: dict[str, JsonValue] = {"query": text, "type": "auto", "numResults": max_results}
    if include:
        body["includeDomains"] = list(include[:EXA_MAX_DOMAIN_FILTERS])
    if exclude:
        body["excludeDomains"] = list(exclude[:EXA_MAX_DOMAIN_FILTERS])
    return body


class ExaSearchAdapter:
    """Discovery only: no snippets, highlights, text, summaries or provider agents."""

    def __init__(
        self,
        api_key: str | None,
        grant: Callable[[], DiscoveryRightsGrant | None],
        *,
        transport: httpx.AsyncBaseTransport | None = None,
        clock: Clock = lambda: datetime.now(UTC),
        max_cost_usd: float = 0.007,
    ) -> None:
        self.api_key = api_key
        self.grant = grant
        self.transport = transport
        self.clock = clock
        self.max_cost_usd = max_cost_usd

    def _grant(self) -> DiscoveryRightsGrant | None:
        grant = self.grant()
        now = self.clock()
        if grant and (
            grant.expires_at > now
            and grant.retention_until > now
            and grant.allow_query_submission
            and grant.allow_metadata_retention
            and grant.allow_metadata_display
        ):
            return grant
        return None

    def capability(self) -> DiscoveryCapability | None:
        grant = self._grant()
        if not self.api_key or grant is None:
            return None
        return DiscoveryCapability(
            capability_ref=EXA_CAPABILITY,
            provider_ref="exa",
            tool_name="research.search",
            argument_contract="metadata-query-v0.1",
            description="General public-web metadata discovery using Exa auto search; "
            "ranked original URL candidates only, no contents or provider synthesis.",
            max_results=10,
            max_cost_usd=self.max_cost_usd,
            rights_ref=grant.rights_ref,
            execution_kind="LIVE_ADAPTER",
        )

    async def discover(self, arguments: dict[str, JsonValue]) -> ToolResponse:
        try:
            request = SearchRequest.model_validate(arguments)
        except ValidationError:
            return self._result(SourceToolStatus.INVALID, "Invalid bounded discovery arguments")
        return await self.search(request)

    async def revalidate_discovery(self, result: SearchResult) -> None:
        if result.status == SourceToolStatus.OK:
            grant = self._grant()
            if (
                not self.api_key
                or not grant
                or grant.rights_ref != result.rights_ref
                or result.retention_until is None
                or result.retention_until <= self.clock()
            ):
                raise SourceDenied("Cached discovery rights expired or revoked")

    async def search(self, request: SearchRequest) -> ToolResponse:
        if contains_obvious_secret_or_payment_data(request.query):
            return self._result(SourceToolStatus.DENIED, "Discovery query privacy gate denied")
        grant = self._grant()
        if not grant:
            return self._result(
                SourceToolStatus.DENIED, "No current query, retention and display grant"
            )
        if not self.api_key:
            return self._result(SourceToolStatus.UNAVAILABLE, "Discovery credential unavailable")
        # Dispatch exceptions intentionally escape: Runtime must fence uncertain charge.
        async with httpx.AsyncClient(
            transport=self.transport,
            trust_env=False,
            follow_redirects=False,
            timeout=20,
        ) as client:
            try:
                async with client.stream(
                    "POST",
                    "https://api.exa.ai/search",
                    headers={"x-api-key": self.api_key},
                    json=exa_search_body(request.query, request.max_results),
                ) as response:
                    data = bytearray()
                    async for chunk in response.aiter_bytes():
                        data.extend(chunk)
                        if len(data) > MAX_BYTES:
                            raise ToolDispatchAmbiguous("Discovery response exceeds bound")
                    if response.status_code != 200:
                        raise ToolDispatchAmbiguous(
                            "Discovery dispatch failed; charge requires reconciliation"
                        )
            except httpx.HTTPError as exc:
                raise ToolDispatchAmbiguous("Discovery dispatch ambiguous; do not retry") from exc
        try:
            payload = json.loads(data)
            cost = payload["costDollars"]["total"]
            if isinstance(cost, bool) or not isinstance(cost, (float, int)) or cost < 0:
                raise ValueError("invalid cost")
            if not math.isfinite(cost):
                raise ValueError("invalid cost")
            if cost > self.max_cost_usd:
                # The reported charge is known even though publication/continuation
                # must stop. Runtime records this actual exposure and freezes the
                # programme; an ambiguous exception would lose the tariff breach.
                return self._result(
                    SourceToolStatus.UNAVAILABLE,
                    "Provider reported tariff overrun; no discovery metadata released",
                    cost=cost,
                )
        except (KeyError, TypeError, ValueError, ValidationError) as exc:
            raise ToolDispatchAmbiguous("Malformed discovery usage; reconcile charge") from exc
        try:
            batch = normalize_candidates(
                payload.get("results"),
                max_results=request.max_results,
                url_allowed=discovery_url_allowed,
                date_keys=("publishedDate",),
            )
            if self._grant() != grant:
                return self._result(
                    SourceToolStatus.DENIED, "Discovery rights revoked during dispatch", cost=cost
                )
            result = SearchResult(
                status=batch.status,
                reason=batch.reason,
                candidates=batch.candidates,
                rights_ref=grant.rights_ref,
                retention_until=min(grant.retention_until, grant.expires_at),
            )
            response_ref = payload.get("requestId")
            if response_ref is not None and not isinstance(response_ref, str):
                raise ValueError("Malformed provider response identity")
            if contains_research_secret_or_payment_data({"provider_response_ref": response_ref}):
                raise ValueError("provider identifier privacy denied")
            return ToolResponse(
                content=result.model_dump(mode="json"),
                cost_usd=cost,
                provider_response_ref=response_ref,
            )
        except (KeyError, TypeError, ValueError, ValidationError):
            return self._result(
                SourceToolStatus.UNAVAILABLE,
                "Completed discovery; malformed metadata withheld",
                cost=cost,
            )

    @staticmethod
    def _result(status: SourceToolStatus, reason: str, cost: float = 0) -> ToolResponse:
        return ToolResponse(
            content=SearchResult(status=status, reason=reason).model_dump(mode="json"),
            cost_usd=cost,
        )


class ResearchToolProvider:
    def __init__(
        self,
        search: ExaSearchAdapter,
        inspection: PublicSourceInspector,
        *,
        additional_discovery: tuple[DiscoveryAdapter, ...] = (),
    ) -> None:
        self.search = search
        self.inspection = inspection
        self.discovery: dict[str, DiscoveryAdapter] = {"research.search": search}
        capability_refs = {EXA_CAPABILITY}
        for adapter in additional_discovery:
            capability = adapter.capability()
            if capability is None:
                raise ValueError("additional discovery must be admitted at registration")
            if (
                capability.tool_name in self.discovery
                or capability.tool_name == "research.inspect"
                or capability.capability_ref in capability_refs
            ):
                raise ValueError("duplicate discovery registration")
            self.discovery[capability.tool_name] = adapter
            capability_refs.add(capability.capability_ref)

    def discovery_catalog(self) -> tuple[DiscoveryCapability, ...]:
        return tuple(
            capability
            for adapter in self.discovery.values()
            if (capability := adapter.capability()) is not None
        )

    async def execute(self, request: ToolRequest) -> ToolResponse:
        if request.tool_version != RESEARCH_TOOL_VERSION:
            return ExaSearchAdapter._result(SourceToolStatus.INVALID, "Unsupported tool version")
        if request.tool_name in self.discovery:
            adapter = self.discovery[request.tool_name]
            capability = adapter.capability()
            if capability is None or capability.tool_version != request.tool_version:
                return ExaSearchAdapter._result(
                    SourceToolStatus.DENIED, "Discovery operation no longer admitted"
                )
            response = await adapter.discover(request.arguments)
            try:
                result_search = SearchResult.model_validate(response.content)
            except ValidationError:
                return ExaSearchAdapter._result(
                    SourceToolStatus.UNAVAILABLE,
                    "Completed discovery; invalid metadata withheld",
                    cost=response.cost_usd,
                )
            admitted = []
            for candidate in result_search.candidates:
                try:
                    grant = await self.inspection.access_for(str(candidate.url))
                    admitted.append(
                        candidate.model_copy(
                            update={
                                "source_rights_eligible": True,
                                "admission_reason": (
                                    "Operation admitted; DNS and robots remain unchecked"
                                ),
                                "source_rights_ref": grant.rights_ref,
                                "source_rights_expires_at": grant.retention_until,
                            }
                        )
                    )
                except (SourceDenied, ValueError):
                    admitted.append(candidate)
            result_search = result_search.model_copy(update={"candidates": tuple(admitted)})
            return ToolResponse(
                content=result_search.model_dump(mode="json"),
                cost_usd=response.cost_usd,
                provider_response_ref=response.provider_response_ref,
            )
        if request.tool_name == "research.inspect":
            try:
                request_type = (
                    ScopedInspectRequest
                    if "denial_scope_version" in request.arguments
                    else InspectRequest
                )
                inspection_request = request_type.model_validate(request.arguments)
            except ValidationError:
                return ExaSearchAdapter._result(
                    SourceToolStatus.INVALID, "Invalid inspection request"
                )
            result = await self.inspection.inspect(inspection_request, request.operation_ref)
            return ToolResponse(content=result.model_dump(mode="json"), cost_usd=0)
        return ExaSearchAdapter._result(SourceToolStatus.INVALID, "Unknown research capability")

    async def revalidate(self, request: ToolRequest, response: ToolResponse) -> None:
        """Recheck rights on every Runtime replay; expired content must never be released."""
        if request.tool_name in self.discovery:
            result = SearchResult.model_validate(response.content)
            await self.discovery[request.tool_name].revalidate_discovery(result)
            if result.status == SourceToolStatus.OK:
                for candidate in result.candidates:
                    if candidate.source_rights_eligible:
                        current = await self.inspection.access_for(str(candidate.url))
                        if current.rights_ref != candidate.source_rights_ref:
                            raise SourceDenied("Cached candidate source rights revoked")
        elif request.tool_name == "research.inspect":
            result_inspect = InspectionResult.model_validate(response.content)
            if result_inspect.status == SourceToolStatus.OK or result_inspect.metadata_version:
                if (
                    not result_inspect.source_lineage
                    or len(result_inspect.source_lineage) != len(result_inspect.lineage_rights_refs)
                    or result_inspect.retention_until is None
                    or result_inspect.retention_until <= self.inspection.clock()
                ):
                    raise SourceDenied("Cached source lineage or retention invalid")
                async with asyncio.timeout(self.inspection.timeout_seconds):
                    async with httpx.AsyncClient(
                        transport=self.inspection.transport,
                        verify=True,
                        trust_env=False,
                        follow_redirects=False,
                        timeout=self.inspection.timeout_seconds,
                        headers={"Accept-Encoding": "identity"},
                    ) as client:
                        for url, rights_ref in zip(
                            result_inspect.source_lineage,
                            result_inspect.lineage_rights_refs,
                            strict=True,
                        ):
                            self.inspection.retained_permission(
                                str(url),
                                rights_ref,
                                display=result_inspect.display_excerpt,
                                permissions=result_inspect.operation_permissions,
                            )
                            await self.inspection.access_for(str(url))
                            await self.inspection._robots(client, str(url))
                            await self.inspection.access_for(str(url))
                for url, rights_ref in zip(
                    result_inspect.source_lineage, result_inspect.lineage_rights_refs, strict=True
                ):
                    self.inspection.retained_permission(
                        str(url),
                        rights_ref,
                        display=result_inspect.display_excerpt,
                        permissions=result_inspect.operation_permissions,
                    )
                    await self.inspection.access_for(str(url))
                for locator in result_inspect.nav_candidates:
                    if (
                        result_inspect.observation is None
                        or locator.inspection_observation_ref
                        != result_inspect.observation.observation_ref
                        or locator.discovered_from != result_inspect.final_url
                        or locator.retrieved_at != result_inspect.observation.retrieved_at
                        or (await self.inspection.access_for(str(locator.url))).rights_ref
                        != locator.target_rights_ref
                    ):
                        raise SourceDenied("Cached navigation provenance or authority invalid")

        else:
            raise SourceDenied("Cached discovery capability is no longer registered")

    async def revalidate_observation(
        self,
        observation: SourceObservation,
        *,
        display: bool = True,
        permissions: tuple[SourceOperationPermission, ...] = (),
    ) -> None:
        """Rights recheck for retained evidence before model or owner-view release.

        Full redirect lineage/retention is held by InspectionResult and must also
        remain fenced by the caller's persisted source permit. This method checks
        the observed final URL and its exact source-origin rights reference.
        """
        self.inspection.retained_permission(
            str(observation.source_url),
            observation.source_origin_ref or "",
            display=display,
            permissions=permissions,
        )

    def check_source_lineage(
        self,
        urls: tuple[str, ...],
        refs: tuple[str, ...],
        *,
        display: bool = True,
        permissions: tuple[SourceOperationPermission, ...] = (),
    ) -> None:
        """Pure grant check for retained content release; no source refetch on UI polls."""
        if not urls or len(urls) != len(refs) or len(urls) > 6:
            raise SourceDenied("Retained source lineage invalid")
        for url, rights_ref in zip(urls, refs, strict=True):
            self.inspection.retained_permission(
                url, rights_ref, display=display, permissions=permissions
            )


def create_research_tool_provider(
    *,
    api_key: str | None = None,
    discovery_grant: Callable[[], DiscoveryRightsGrant | None] = lambda: None,
    source_grants: Callable[[], tuple[SourceRightsGrant, ...]] = lambda: (),
    additional_discovery: tuple[DiscoveryAdapter, ...] = (),
    capabilities: CapabilityReader | None = None,
    retention_until: Callable[[], datetime | None] = lambda: None,
) -> ResearchToolProvider:
    """Composition-root factory. Grants must remain live/revocable server configuration."""
    return ResearchToolProvider(
        ExaSearchAdapter(api_key, discovery_grant),
        PublicSourceInspector(
            source_grants, capabilities=capabilities, retention_until=retention_until
        ),
        additional_discovery=additional_discovery,
    )
