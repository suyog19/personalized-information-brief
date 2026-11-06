"""Private launcher proxy rendering and local health traffic; no remote requests."""

import copy
import json
import shutil
import subprocess
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread

import httpx
import pytest

import dev


@pytest.fixture
def private_overlay(tmp_path, monkeypatch):
    monkeypatch.setattr(dev, "STATE", tmp_path / "state")
    dev.STATE.mkdir()
    config = tmp_path / "docker"
    config.mkdir()
    monkeypatch.setenv("DOCKER_CONFIG", str(config))
    # Outer-shell aliases need not resolve in an inner container. Docker's
    # managed default has the container-reachable address and takes precedence.
    monkeypatch.setenv("HTTP_PROXY", "http://outer-shell.invalid:8080")
    monkeypatch.setenv("HTTPS_PROXY", "http://outer-shell.invalid:8080")
    (config / "config.json").write_text(
        json.dumps(
            {
                "proxies": {
                    "default": {
                        "httpProxy": "http://container-proxy.invalid:8080",
                        "httpsProxy": "http://container-proxy.invalid:8080",
                        "noProxy": "existing.internal",
                    }
                }
            }
        )
    )
    state = dict(
        project="fixture-proxy",
        owner="a" * 32,
        password="b" * 64,
        iam="synthetic",
        providers="live",
        private_cloud_live=True,
    )
    return state, config


def test_private_overlay_forwards_proxy_ca_and_local_exclusions(private_overlay):
    state, _ = private_overlay
    config = json.loads(dev.overlay(state).read_text())
    runtime = config["services"]["pii-runtime"]
    env = runtime["environment"]
    for key in ("HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy"):
        assert env[key] == "http://container-proxy.invalid:8080"
    assert env["SSL_CERT_FILE"] == env["PIB_PRIVATE_CLOUD_CA_BUNDLE"]
    assert any(v["target"] == env["SSL_CERT_FILE"] and v["read_only"] for v in runtime["volumes"])
    expected = {
        "existing.internal",
        "localhost",
        "127.0.0.1",
        "::1",
        "postgres",
        "dapr-placement",
        "dapr-scheduler",
        "pii-runtime-dapr",
        "pii-runtime",
        "web",
    }
    for service in config["services"].values():
        assert set(service["environment"]["NO_PROXY"].split(",")) == expected
        assert service["environment"]["no_proxy"] == env["NO_PROXY"]
        assert service["environment"]["no_grpc_proxy"] == env["NO_PROXY"]
    for service in ("dapr-placement", "dapr-scheduler", "pii-runtime-dapr"):
        probe = config["services"][service]["healthcheck"]["test"]
        assert probe[3:5] == ["-Y", "off"]
        assert probe[-1].startswith("http://127.0.0.1:")
    assert "ports" not in runtime  # Compose retains its API loopback binding.
    assert config["services"]["web"]["ports"] == ["127.0.0.1:5174:5173"]


@pytest.mark.parametrize("iam,providers", [("synthetic", "simulated"), ("platform", "live")])
def test_normal_modes_do_not_read_or_forward_private_proxy_settings(
    private_overlay, iam, providers
):
    state, config = private_overlay
    (config / "config.json").write_text("invalid")
    state.update(private_cloud_live=False, iam=iam, providers=providers)
    rendered = json.loads(dev.overlay(state).read_text())
    env = rendered["services"]["pii-runtime"]["environment"]
    assert not any("PROXY" in name or "proxy" in name for name in env)
    assert "healthcheck" not in rendered["services"]["pii-runtime-dapr"]


def test_shell_fallback_normalizes_case_and_preserves_exclusions(private_overlay, monkeypatch):
    _, config = private_overlay
    (config / "config.json").unlink()
    monkeypatch.delenv("HTTP_PROXY")
    monkeypatch.delenv("HTTPS_PROXY")
    monkeypatch.delenv("NO_PROXY", raising=False)
    monkeypatch.setenv("http_proxy", "http://fixture.invalid:9000")
    monkeypatch.setenv("https_proxy", "http://fixture.invalid:9001")
    monkeypatch.setenv("no_proxy", "fixture.internal")
    env = dev.private_proxy_environment()
    assert env["HTTP_PROXY"] == env["http_proxy"] == "http://fixture.invalid:9000"
    assert env["HTTPS_PROXY"] == env["https_proxy"] == "http://fixture.invalid:9001"
    assert "fixture.internal" in env["NO_PROXY"].split(",")


@pytest.mark.parametrize(
    "value",
    [
        "sensitive-invalid-json",
        '{"proxies":{"default":[]}}',
        '{"proxies":{"default":{"httpProxy":123}}}',
    ],
)
def test_bad_config_fails_without_echoing_contents(private_overlay, value):
    _, config = private_overlay
    (config / "config.json").write_text(value)
    with pytest.raises(dev.Rejected) as error:
        dev.private_proxy_environment()
    assert value not in str(error.value)


def test_health_http_stays_on_loopback_with_proxy_configured(private_overlay, monkeypatch):
    state, config = private_overlay
    requests = []

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            requests.append((self.server.server_port, self.path))
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b'{"healthy":true}')

        def log_message(self, *args):
            pass

    target = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    proxy = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    for server in (target, proxy):
        Thread(target=server.serve_forever, daemon=True).start()
    try:
        uri = f"http://127.0.0.1:{proxy.server_port}"
        (config / "config.json").write_text(
            json.dumps({"proxies": {"default": {"httpProxy": uri, "httpsProxy": uri}}})
        )
        runtime = json.loads(dev.overlay(state).read_text())["services"]["pii-runtime"]
        env = runtime["environment"]
        for name, value in env.items():
            if name == "SSL_CERT_FILE":
                # This host-side fixture uses the source of the rendered CA bind.
                value = next(v["source"] for v in runtime["volumes"] if v["target"] == value)
            monkeypatch.setenv(name, value)
        response = httpx.get(f"http://127.0.0.1:{target.server_port}/healthz", timeout=2)
        assert response.json() == {"healthy": True}
        assert requests == [(target.server_port, "/healthz")]
    finally:
        for server in (target, proxy):
            server.shutdown()
            server.server_close()


@pytest.mark.skipif(not shutil.which("docker"), reason="Docker Compose config CLI required")
def test_actual_compose_render_keeps_runtime_proxy_and_loopback(private_overlay):
    state, _ = private_overlay
    overlay = dev.overlay(state)
    result = subprocess.run(
        [
            "docker",
            "compose",
            "-f",
            "compose.yaml",
            "-f",
            "compose.credentials.yaml",
            "-f",
            str(overlay),
            "config",
            "--no-env-resolution",
            "--format",
            "json",
        ],
        cwd=dev.ROOT,
        env=dev.environment(state),
        capture_output=True,
        text=True,
    )
    # Config output can contain credentials. Keep failure output content-free.
    assert result.returncode == 0, "Disposable Compose rendering failed"
    config = json.loads(result.stdout)
    runtime = config["services"]["pii-runtime"]
    assert runtime["environment"]["HTTPS_PROXY"] == "http://container-proxy.invalid:8080"
    assert runtime["environment"]["PIB_PRIVATE_CLOUD_CA_BUNDLE"] == "/cloud-dev/ca-bundle.pem"
    assert {p["host_ip"] for p in runtime["ports"]} == {"127.0.0.1"}
    assert {p["host_ip"] for p in config["services"]["web"]["ports"]} == {"127.0.0.1"}


def test_compose_serialization_preserves_raw_values_and_intended_templates(private_overlay):
    _, config = private_overlay
    literal = "http://synthetic:pa$PROXY_REVIEW_SUFFIX@proxy.invalid:8080"
    (config / "config.json").write_text(
        json.dumps({"proxies": {"default": {"httpProxy": literal}}})
    )
    raw = dev.private_proxy_environment()
    source = {
        "services": {
            "runtime": {
                "environment": {**raw, "INTENDED_TEMPLATE": "${PIB_LOCAL_POSTGRES_PASSWORD}"}
            }
        }
    }
    original = copy.deepcopy(source)
    serialized = json.loads(dev.compose_overlay_json(source, private_cloud=True))
    assert source == original
    assert raw["HTTP_PROXY"] == dev.private_proxy_environment()["HTTP_PROXY"] == literal
    env = serialized["services"]["runtime"]["environment"]
    assert env["HTTP_PROXY"] == literal.replace("$", "$$")
    assert env["INTENDED_TEMPLATE"] == "${PIB_LOCAL_POSTGRES_PASSWORD}"
    assert json.loads(dev.compose_overlay_json(source, private_cloud=False)) == original


@pytest.mark.skipif(not shutil.which("docker"), reason="Docker Compose config CLI required")
@pytest.mark.parametrize(
    "token", ["$PROXY_REVIEW_SUFFIX", "${PROXY_REVIEW_SUFFIX}", "$$PROXY_REVIEW_SUFFIX"]
)
@pytest.mark.parametrize("defined", [True, False])
def test_actual_compose_render_preserves_literal_proxy_dollars(
    private_overlay, monkeypatch, token, defined
):
    state, config = private_overlay
    if defined:
        monkeypatch.setenv("PROXY_REVIEW_SUFFIX", "EXPANDED")
    else:
        monkeypatch.delenv("PROXY_REVIEW_SUFFIX", raising=False)
    literal = "http://synthetic:pa" + token + "@proxy.invalid:8080"
    exclusion = "literal" + token + ".invalid"
    (config / "config.json").write_text(
        json.dumps(
            {
                "proxies": {
                    "default": {"httpProxy": literal, "httpsProxy": literal, "noProxy": exclusion}
                }
            }
        )
    )
    raw = dev.private_proxy_environment()
    overlay = dev.overlay(state)
    serialized = overlay.read_text()
    assert dev.overlay(state).read_text() == serialized
    assert dev.private_proxy_environment() == raw
    result = subprocess.run(
        [
            "docker",
            "compose",
            "-f",
            "compose.yaml",
            "-f",
            "compose.credentials.yaml",
            "-f",
            str(overlay),
            "config",
            "--no-env-resolution",
            "--format",
            "json",
        ],
        cwd=dev.ROOT,
        env=dev.environment(state),
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, "Synthetic Compose rendering failed"
    rendered = json.loads(result.stdout)
    runtime = rendered["services"]["pii-runtime"]["environment"]
    # Compose v2 config.go runConfig/escapeDollarSign re-escapes dollars when
    # emitting canonical JSON. Decode that output layer, not the raw input.
    # Interpolation stays enabled: an expanded/unset variable cannot pass.
    for name in ("HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy"):
        actual = runtime[name].replace("$$", "$")
        assert actual == literal, "Compose changed a synthetic literal proxy value"
    for service in rendered["services"].values():
        for name in ("NO_PROXY", "no_proxy", "no_grpc_proxy"):
            actual = service["environment"][name].replace("$$", "$")
            assert actual == raw[name], "Compose changed synthetic literal exclusions"
