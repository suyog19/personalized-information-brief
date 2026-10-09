"""Pinned public-IP HTTPS fetch with bounded redirects/download and text extraction."""

import asyncio
import hashlib
import http.client
import ipaddress
import socket
import ssl
import time
from datetime import UTC, datetime
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit, urlunsplit

from pib.memory.technical_privacy import contains_obvious_secret_or_payment_data
from pib.tools.models import ToolRequest, ToolResponse
from pib.tools.public_research import TOOL_VERSION, InspectSource, rejected

MAX_BYTES = 262144
MAX_REDIRECTS = 3


def public_address(value: str) -> bool:
    address = ipaddress.ip_address(value)
    return (
        address.is_global
        and not address.is_multicast
        and not address.is_reserved
        and not (
            isinstance(address, ipaddress.IPv6Address)
            and (
                address.ipv4_mapped is not None
                or address.sixtofour is not None
                or address.teredo is not None
            )
        )
    )


def safe_url(value: str) -> str:
    if len(value) > 2048 or any(ord(c) < 33 or ord(c) == 127 for c in value) or "\\" in value:
        raise ValueError("unsafe URL")
    parsed = urlsplit(value)
    host = parsed.hostname
    if (
        parsed.scheme != "https"
        or not host
        or parsed.username is not None
        or parsed.password is not None
        or parsed.port not in (None, 443)
        or parsed.fragment
    ):
        raise ValueError("public HTTPS required")
    host = host.encode("idna").decode("ascii").lower()
    if "%" in host or ":" in host:
        # IPv6 literals are deliberately unsupported; resolved IPv6 is allowed.
        raise ValueError("unsupported URL host")
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        if (
            "." not in host
            or host.endswith((".localhost", ".local", ".internal"))
            or host.endswith(".")
        ):
            raise ValueError("public host required") from None
    else:
        if not public_address(str(address)):
            raise ValueError("private address")
    if contains_obvious_secret_or_payment_data(value):
        raise ValueError("sensitive URL")
    return urlunsplit(("https", host, parsed.path or "/", parsed.query, ""))


def resolve_public(host: str) -> str:
    addresses = {str(row[4][0]) for row in socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)}
    if not addresses or any(not public_address(value) for value in addresses):
        raise ValueError("unsafe DNS answer")
    return sorted(addresses)[0]


class PinnedHTTPS(http.client.HTTPSConnection):
    def __init__(self, host: str, address: str, timeout: float) -> None:
        self.tls_context = ssl.create_default_context()
        super().__init__(host, timeout=timeout, context=self.tls_context)
        self.address = address

    def connect(self) -> None:
        # Connect to the validated numeric IP, retain hostname for TLS/SNI and Host.
        raw = socket.create_connection((self.address, 443), self.timeout)
        try:
            self.sock = self.tls_context.wrap_socket(raw, server_hostname=self.host)
        except BaseException:
            raw.close()
            raise


class VisibleText(HTMLParser):
    def __init__(self, limit: int) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self.hidden = 0
        self.length, self.limit = 0, limit

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in {"script", "style", "noscript", "template"}:
            self.hidden += 1

    def handle_endtag(self, tag: str) -> None:
        if tag in {"script", "style", "noscript", "template"}:
            self.hidden = max(0, self.hidden - 1)

    def handle_data(self, data: str) -> None:
        if not self.hidden and self.length < self.limit:
            text = " ".join(data.split())[: self.limit - self.length]
            if text:
                self.parts.append(text)
                self.length += len(text) + 1


class PublicSourceInspector:
    async def execute(self, request: ToolRequest) -> ToolResponse:
        try:
            if request.tool_name != "inspect_source" or request.tool_version != TOOL_VERSION:
                return rejected()
            arguments = InspectSource.model_validate(request.arguments)
        except ValueError:
            return rejected()
        try:
            safe_url(arguments.url)
        except ValueError:
            return rejected("UNSAFE_URL")
        # Thread has its own absolute deadline; timeout/cancellation does not leave
        # an unbounded downloader behind. No credentials/cookies/proxy environment.
        return await asyncio.to_thread(self.inspect, arguments)

    def inspect(self, arguments: InspectSource) -> ToolResponse:
        url = arguments.url
        deadline = time.monotonic() + 15
        try:
            for hop in range(MAX_REDIRECTS + 1):
                url = safe_url(url)
                parsed = urlsplit(url)
                assert parsed.hostname is not None
                address = resolve_public(parsed.hostname)
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    return rejected("SOURCE_UNAVAILABLE")
                connection = PinnedHTTPS(parsed.hostname, address, min(5, remaining))
                try:
                    connection.request(
                        "GET",
                        urlunsplit(("", "", parsed.path, parsed.query, "")),
                        headers={
                            "Accept": "text/html,text/plain",
                            "Accept-Encoding": "identity",
                            "User-Agent": "PIB-PublicResearch/0.1",
                        },
                    )
                    response = connection.getresponse()
                    if response.status in {301, 302, 303, 307, 308}:
                        location = response.getheader("Location")
                        if not location or hop == MAX_REDIRECTS:
                            return rejected("SOURCE_UNAVAILABLE")
                        url = urljoin(url, location)
                        continue
                    if response.status != 200:
                        return rejected("SOURCE_UNAVAILABLE")
                    media = (response.getheader("Content-Type") or "").split(";", 1)[0].lower()
                    if (
                        media not in {"text/html", "text/plain"}
                        or response.getheader("Content-Encoding", "identity") != "identity"
                    ):
                        return rejected("UNSUPPORTED_CONTENT")
                    size = response.getheader("Content-Length")
                    if size and int(size) > MAX_BYTES:
                        return rejected("RESPONSE_TOO_LARGE")
                    body = bytearray()
                    while True:
                        remaining = deadline - time.monotonic()
                        if remaining <= 0:
                            return rejected("SOURCE_UNAVAILABLE")
                        if connection.sock:
                            connection.sock.settimeout(min(5, remaining))
                        chunk = response.read1(min(16384, MAX_BYTES + 1 - len(body)))
                        body.extend(chunk)
                        if len(body) > MAX_BYTES:
                            return rejected("RESPONSE_TOO_LARGE")
                        if not chunk:
                            break
                finally:
                    connection.close()
                decoded = body.decode("utf-8", errors="replace")
                parser = VisibleText(arguments.max_characters)
                if media == "text/html":
                    parser.feed(decoded)
                    text = "\n".join(parser.parts)[: arguments.max_characters]
                else:
                    text = decoded[: arguments.max_characters]
                text = "".join(c for c in text if c in "\n\t" or (ord(c) >= 32 and ord(c) != 127))
                if not text.strip():
                    return rejected("SOURCE_UNAVAILABLE")
                return ToolResponse(
                    cost_usd=0,
                    content={
                        "source_url": url,
                        "text": text,
                        "retrieved_at": datetime.now(UTC).isoformat(),
                        "content_sha256": hashlib.sha256(body).hexdigest(),
                        "truncated": len(decoded) > arguments.max_characters,
                        "untrusted": True,
                        "media_type": media,
                    },
                )
        except ValueError:
            return rejected("UNSAFE_URL")
        except (OSError, http.client.HTTPException):
            return rejected("SOURCE_UNAVAILABLE")
        return rejected("SOURCE_UNAVAILABLE")
