"""Local CONNECT/TLS fixtures prove proxy support without changing DNS pinning."""

import asyncio
import json
import ssl
from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta
from pathlib import Path

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID

from pib.adapters.research_tools.http import ExaSearchAdapter, PublicSourceInspector
from pib.tools.research import InspectRequest, SearchRequest, SourceToolStatus
from tests.unit.test_research_source_tools import NOW, discovery_grant, public_dns, source_grant


def certificate(tmp_path: Path) -> tuple[Path, Path]:
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "fixture CA")])
    cert = (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(name)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(datetime.now(UTC) - timedelta(minutes=1))
        .not_valid_after(datetime.now(UTC) + timedelta(days=1))
        .add_extension(x509.BasicConstraints(ca=True, path_length=None), critical=True)
        .add_extension(
            x509.SubjectAlternativeName(
                [x509.DNSName("source.example"), x509.DNSName("api.exa.ai")]
            ),
            critical=False,
        )
        .sign(key, hashes.SHA256())
    )
    ca, pem = tmp_path / "ca.pem", tmp_path / "key.pem"
    ca.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    pem.write_bytes(
        key.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption(),
        )
    )
    return ca, pem


@asynccontextmanager
async def fixture_proxy(tmp_path):
    ca, pem = certificate(tmp_path)
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(ca, pem)
    connections, names, requests = [], [], []
    context.set_servername_callback(lambda socket, name, ctx: names.append(name))

    async def origin(reader, writer):
        try:
            header = await reader.readuntil(b"\r\n\r\n")
            lines = header.decode().split("\r\n")
            method, path, _ = lines[0].split(" ")
            headers = dict(line.lower().split(": ", 1) for line in lines[1:] if ": " in line)
            body = await reader.readexactly(int(headers.get("content-length", "0")))
            requests.append((method, path, headers, body))
            status = "200 OK"
            extra = "Content-Type: text/html\r\n"
            if path == "/robots.txt":
                content = b"User-agent: *\nAllow: /\n"
            elif path == "/search":
                extra = "Content-Type: application/json\r\n"
                content = json.dumps({"results": [], "costDollars": {"total": 0.007}}).encode()
            elif path == "/redirect":
                status, extra, content = "302 Found", "Location: https://127.0.0.1/private\r\n", b""
            else:
                content = (
                    b"<title>Fixture source</title><p>"
                    + b"Public fixture evidence. " * 30
                    + b"</p>"
                )
            writer.write(
                (
                    f"HTTP/1.1 {status}\r\n{extra}Content-Length: {len(content)}\r\n"
                    "Connection: close\r\n\r\n"
                ).encode()
                + content
            )
            await writer.drain()
        finally:
            writer.close()

    origin_server = await asyncio.start_server(origin, "127.0.0.1", 0, ssl=context)
    port = origin_server.sockets[0].getsockname()[1]

    async def copy(reader, writer):
        while chunk := await reader.read(65536):
            writer.write(chunk)
            await writer.drain()

    async def tunnel(reader, writer):
        remote_writer = None
        tasks = []
        try:
            header = await reader.readuntil(b"\r\n\r\n")
            first = header.split(b"\r\n")[0].decode()
            connections.append(first)
            assert first.startswith("CONNECT ")
            remote_reader, remote_writer = await asyncio.open_connection("127.0.0.1", port)
            writer.write(b"HTTP/1.1 200 Connection established\r\n\r\n")
            await writer.drain()
            tasks = [
                asyncio.create_task(copy(reader, remote_writer)),
                asyncio.create_task(copy(remote_reader, writer)),
            ]
            await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
        finally:
            for task in tasks:
                task.cancel()
            if tasks:
                await asyncio.gather(*tasks, return_exceptions=True)
            if remote_writer:
                remote_writer.close()
            writer.close()

    proxy_server = await asyncio.start_server(tunnel, "127.0.0.1", 0)
    proxy_port = proxy_server.sockets[0].getsockname()[1]
    try:
        yield f"http://127.0.0.1:{proxy_port}", str(ca), connections, names, requests
    finally:
        proxy_server.close()
        origin_server.close()
        await proxy_server.wait_closed()
        await origin_server.wait_closed()


def test_proxy_preserves_source_ip_host_sni_robots_and_private_redirect_denial(tmp_path):
    async def run():
        async with fixture_proxy(tmp_path) as (proxy, ca, connections, names, requests):
            inspector = PublicSourceInspector(
                lambda: (source_grant(),),
                resolver=public_dns,
                clock=lambda: NOW,
                proxy_url=proxy,
                ca_bundle=ca,
            )
            result = await inspector.inspect(
                InspectRequest(url="https://source.example/article"), "fixture-read"
            )
            assert result.status == SourceToolStatus.OK, (result, connections, names, requests)
            assert connections and all(
                c == "CONNECT 93.184.216.34:443 HTTP/1.1" for c in connections
            )
            assert all(name == "source.example" for name in names)
            assert [r[1] for r in requests] == ["/robots.txt", "/article"]
            assert all(r[2]["host"] == "source.example" for r in requests)
            redirected = await inspector.inspect(
                InspectRequest(url="https://source.example/redirect"), "fixture-redirect"
            )
            assert redirected.status == SourceToolStatus.DENIED
            assert not any("127.0.0.1:443" in c for c in connections)
            before = len(connections)

            async def private_dns(host):
                return ("127.0.0.1",)

            inspector.resolver = private_dns
            denied = await inspector.inspect(
                InspectRequest(url="https://source.example/article"), "fixture-rebind"
            )
            assert denied.status == SourceToolStatus.DENIED
            assert len(connections) == before

    asyncio.run(run())


def test_exa_uses_explicit_proxy_ca_and_same_metadata_shape(tmp_path):
    async def run():
        async with fixture_proxy(tmp_path) as (proxy, ca, connections, names, requests):
            exa = ExaSearchAdapter(
                "fixture-only", discovery_grant, clock=lambda: NOW, proxy_url=proxy, ca_bundle=ca
            )
            result = await exa.search(SearchRequest(query="synthetic public news"))
            assert result.cost_usd == 0.007
            assert connections == ["CONNECT api.exa.ai:443 HTTP/1.1"]
            assert names == ["api.exa.ai"]
            assert json.loads(requests[0][3]) == {
                "query": "synthetic public news",
                "type": "auto",
                "numResults": 5,
            }

    asyncio.run(run())


def test_proxy_does_not_relax_ca_or_source_rights(tmp_path):
    async def run():
        async with fixture_proxy(tmp_path) as (proxy, ca, connections, names, requests):
            allowed = []
            inspector = PublicSourceInspector(
                lambda: tuple(allowed),
                resolver=public_dns,
                clock=lambda: NOW,
                proxy_url=proxy,
                ca_bundle=ca,
            )
            denied = await inspector.inspect(
                InspectRequest(url="https://source.example/article"), "no-rights"
            )
            assert denied.status == SourceToolStatus.DENIED and not connections
            allowed.append(source_grant())
            # The fixture certificate is not in normal roots. No insecure fallback.
            untrusted = PublicSourceInspector(
                lambda: tuple(allowed), resolver=public_dns, clock=lambda: NOW, proxy_url=proxy
            )
            failed = await untrusted.inspect(
                InspectRequest(url="https://source.example/article"), "bad-ca"
            )
            assert failed.status == SourceToolStatus.UNAVAILABLE
            assert not requests
            from pib.adapters.research_tools.http import _PinnedProxyTLSContext

            context = _PinnedProxyTLSContext("source.example", "93.184.216.34", ca)
            assert context.check_hostname and context.verify_mode == ssl.CERT_REQUIRED

    asyncio.run(run())
