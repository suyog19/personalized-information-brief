"""Real botocore provider/refresh/signing paths, synthetic IMDS/STS only."""

import asyncio
import os
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from pathlib import Path

import botocore.credentials
import httpx
import pytest
from botocore.exceptions import ClientError
from botocore.session import Session
from botocore.stub import Stubber
from botocore.utils import InstanceMetadataFetcher

from pib.adapters.platform_iam import authorization
from pib.adapters.platform_iam import workload_credentials as workload
from pib.core.errors import PortError
from pib.identity.models import AuthorizationRequest, Principal

REQUEST = AuthorizationRequest(
    principal=Principal(user_id="synthetic-test"),
    action="pii.runtime.start",
    resource_ref="synthetic:empty",
)


@pytest.fixture
def home(monkeypatch, tmp_path):
    monkeypatch.setattr(
        os,
        "environ",
        {
            "AWS_REGION": "ap-south-1",
            "AWS_DEFAULT_REGION": "ap-south-1",
            "PIB_CLOUD_WORKLOAD": "1",
        },
    )
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: tmp_path))
    (tmp_path / ".aws").mkdir()
    path = tmp_path / ".aws/config"
    path.write_text("[default]\n" + "\n".join(f"{k} = {v}" for k, v in workload.CONFIG.items()))
    return tmp_path


@pytest.mark.parametrize(
    "name",
    [
        "AWS_ACCESS_KEY_ID",
        "AWS_SECURITY_TOKEN",
        "AWS_DEFAULT_PROFILE",
        "AWS_PROFILE",
        "AWS_CREDENTIAL_FILE",
        "AWS_CONFIG_FILE",
        "AWS_SHARED_CREDENTIALS_FILE",
        "BOTO_CONFIG",
        "AWS_WEB_IDENTITY_TOKEN_FILE",
        "AWS_ROLE_ARN",
        "AWS_CONTAINER_CREDENTIALS_FULL_URI",
        "AWS_CONTAINER_AUTHORIZATION_TOKEN",
        "AWS_EC2_METADATA_SERVICE_ENDPOINT",
        "AWS_ENDPOINT_URL",
        "AWS_ENDPOINT_URL_STS",
        "AWS_CA_BUNDLE",
        "HTTPS_PROXY",
        "SSL_CERT_FILE",
        "AWS_EC2_METADATA_DISABLED",
    ],
)
def test_alternate_provider_or_endpoint_is_refused(home, monkeypatch, name):
    monkeypatch.setitem(os.environ, name, "synthetic-untrusted-setting")
    with pytest.raises(ValueError):
        workload.validate_workload_configuration()


@pytest.mark.parametrize(
    "mutation", ["missing", "role", "process", "profile", "credentials", "source"]
)
def test_missing_or_changed_configuration_fails_closed(home, mutation):
    path = home / ".aws/config"
    if mutation == "missing":
        path.unlink()
    elif mutation == "credentials":
        (home / ".aws/credentials").write_text("[default]\n")
    else:
        content = path.read_text()
        if mutation == "role":
            content = content.replace("PiiDevWorkloadRole", "OtherRole")
        elif mutation == "source":
            content = content.replace("Ec2InstanceMetadata", "Environment")
        elif mutation == "process":
            content += "\ncredential_process = never-run-this\n"
        else:
            content += "\n[profile other]\nregion = ap-south-1\n"
        path.write_text(content)
    with pytest.raises(ValueError):
        workload.validate_workload_configuration()


def test_sdk_role_chain_reuses_then_refreshes_both_sources_and_fails_closed(home, monkeypatch):
    clock = [datetime.now(UTC)]
    monkeypatch.setattr(botocore.credentials, "_local_now", lambda: clock[0])
    imds_calls = []

    def metadata(self):
        imds_calls.append(True)
        return {
            "role_name": "synthetic-instance-role",
            "access_key": f"ASIA{len(imds_calls):016d}",
            "secret_key": "s" * 40,
            "token": "synthetic-instance-token",
            "expiry_time": (clock[0] + timedelta(hours=1)).isoformat(),
        }

    monkeypatch.setattr(InstanceMetadataFetcher, "retrieve_iam_role_credentials", metadata)
    sdk = Session()
    sdk.set_config_variable("config_file", str(home / ".aws/config"))
    sdk.set_config_variable("credentials_file", str(home / "absent"))
    client = sdk.create_client("sts", aws_access_key_id="synthetic", aws_secret_access_key="s" * 40)
    stub = Stubber(client)
    arguments = {
        "RoleArn": workload.ROLE_ARN,
        "RoleSessionName": "pib-dev-runtime",
        "DurationSeconds": 3600,
    }
    for number in (1, 2):
        stub.add_response(
            "assume_role",
            {
                "Credentials": {
                    "AccessKeyId": f"ASIA{number + 10:016d}",
                    "SecretAccessKey": "w" * 40,
                    "SessionToken": f"synthetic-workload-token-{number}",
                    "Expiration": clock[0] + timedelta(hours=number),
                }
            },
            arguments,
        )
    stub.add_client_error(
        "assume_role", service_error_code="AccessDenied", expected_params=arguments
    )
    stub.activate()
    creations = []

    def sts(service, **kwargs):
        assert service == "sts"
        creations.append(kwargs)
        return client

    monkeypatch.setattr(sdk, "create_client", sts)
    sessions = []
    monkeypatch.setattr(authorization, "Session", lambda: sessions.append(True) or sdk)
    adapter = authorization.PlatformIAM("https://api-dev.suyogjoshi.com", "ap-south-1")
    first = adapter._signed(REQUEST)[1]
    # The source credential class binds its default clock at definition time.
    # Give both real SDK credential objects the same controlled TEST clock.
    adapter._credentials._refresh_using.__self__._source_credentials._time_fetcher = lambda: clock[
        0
    ]
    assert "ASIA0000000000000011/" in first["Authorization"]
    with ThreadPoolExecutor(max_workers=8) as executor:
        results = list(executor.map(lambda _: adapter._signed(REQUEST), range(16)))
    assert len(sessions) == 1 and len(creations) == 1 and len(imds_calls) == 1
    assert all("ASIA0000000000000011/" in headers["Authorization"] for _, headers in results)
    assert adapter._credentials.method == "assume-role"
    assert sdk.get_default_client_config().retries["total_max_attempts"] == 2
    clock[0] += timedelta(hours=1, seconds=1)
    second = adapter._signed(REQUEST)[1]
    assert "ASIA0000000000000012/" in second["Authorization"]
    assert len(creations) == 2 and len(imds_calls) == 2
    assert creations[0]["aws_access_key_id"] != creations[1]["aws_access_key_id"]
    clock[0] += timedelta(hours=1, seconds=1)
    with pytest.raises(ClientError):
        adapter._signed(REQUEST)
    stub.assert_no_pending_responses()


def test_concurrent_first_use_initializes_sdk_once(home, monkeypatch):
    from botocore.credentials import Credentials

    credential = Credentials("synthetic", "s" * 40, method="assume-role")
    calls = []

    class SDK:
        def set_default_client_config(self, config):
            pass

        def get_credentials(self):
            calls.append(True)
            return credential

    monkeypatch.setattr(authorization, "Session", SDK)
    adapter = authorization.PlatformIAM("https://api-dev.suyogjoshi.com", "ap-south-1")
    with ThreadPoolExecutor(max_workers=8) as executor:
        list(executor.map(lambda _: adapter._signed(REQUEST), range(32)))
    assert len(calls) == 1


@pytest.mark.parametrize("method", ["iam-role", "env", "shared-credentials-file", None])
def test_sdk_cannot_fall_back_to_instance_or_static_credentials(home, monkeypatch, method):
    from botocore.credentials import Credentials

    class SDK:
        def set_default_client_config(self, config):
            pass

        def get_credentials(self):
            return Credentials("synthetic", "s" * 40, method=method) if method else None

    monkeypatch.setattr(authorization, "Session", SDK)
    with pytest.raises(PortError):
        authorization.PlatformIAM("https://api-dev.suyogjoshi.com", "ap-south-1")._signed(REQUEST)


def test_failed_sts_refresh_is_sanitized_and_never_dispatches_authorization(home, monkeypatch):
    from botocore.credentials import Credentials

    class FailedCredentials(Credentials):
        def get_frozen_credentials(self):
            raise ClientError(
                {"Error": {"Code": "AccessDenied", "Message": "private-test-sentinel"}},
                "AssumeRole",
            )

    class SDK:
        def set_default_client_config(self, config):
            pass

        def get_credentials(self):
            return FailedCredentials("synthetic", "s" * 40, method="assume-role")

    monkeypatch.setattr(authorization, "Session", SDK)
    adapter = authorization.PlatformIAM("https://api-dev.suyogjoshi.com", "ap-south-1")
    original = httpx.AsyncClient

    def unexpected(request):
        raise AssertionError("Failed credentials must never dispatch authority HTTP")

    monkeypatch.setattr(
        httpx,
        "AsyncClient",
        lambda **kwargs: original(transport=httpx.MockTransport(unexpected), **kwargs),
    )
    with pytest.raises(PortError) as failure:
        asyncio.run(adapter.authorize(REQUEST))
    assert failure.value.error.code == "PLATFORM_AUTHORIZATION_UNAVAILABLE"
    assert "private-test-sentinel" not in str(failure.value)


def test_real_signing_retains_uncached_authority_allow_and_deny(home, monkeypatch):
    from botocore.credentials import Credentials

    class SDK:
        def set_default_client_config(self, config):
            pass

        def get_credentials(self):
            return Credentials(
                "ASIA0000000000000011", "s" * 40, "synthetic-token", method="assume-role"
            )

    monkeypatch.setattr(authorization, "Session", SDK)
    calls = []

    def authority(request):
        assert request.url.path == "/internal/authorization/pii-v0.1"
        assert "ASIA0000000000000011/" in request.headers["authorization"]
        calls.append(True)
        return httpx.Response(
            200 if len(calls) == 1 else 403,
            json={
                "allowed": len(calls) == 1,
                "policy_version": "pii-authorization-v0.1",
                "reason_code": "SYNTHETIC_CONTROL",
            },
        )

    original = httpx.AsyncClient
    monkeypatch.setattr(
        httpx,
        "AsyncClient",
        lambda **kwargs: original(transport=httpx.MockTransport(authority), **kwargs),
    )
    adapter = authorization.PlatformIAM("https://api-dev.suyogjoshi.com", "ap-south-1")
    assert asyncio.run(adapter.authorize(REQUEST)).allowed
    assert not asyncio.run(adapter.authorize(REQUEST)).allowed
    assert len(calls) == 2
