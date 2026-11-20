"""Explicit container-only local entrypoint. Shared/production startup never selects it."""

import ipaddress
import os
import sys

from pydantic import BaseModel

from pib.core.errors import ErrorCategory
from pib.model.execution import execution_failure
from pib.model.models import ModelRequest, ModelResponse
from pib.runtime.policy import fail


def validate_local_mode(*, dedicated: bool) -> None:
    cloud_origin = os.environ.get("PIB_ACADEMIC_CLOUD_ORIGIN")
    cloud_proxy = os.environ.get("PIB_ACADEMIC_CLOUD_PROXY")
    requested = any(
        os.environ.get(name)
        for name in ("PIB_DEV_LAUNCHER", "PIB_DEV_AUTH", "PIB_DEV_PROVIDERS", "PIB_DEV_INSTANCE")
    )
    if requested and (
        not dedicated
        or os.environ.get("PIB_DEV_LAUNCHER") != "1"
        or os.environ.get("PIB_DEPLOYMENT_ENVIRONMENT") != "DEV"
    ):
        raise ValueError("Developer modes require the dedicated local DEV entrypoint")
    if dedicated and (
        not requested
        or os.environ.get("PIB_DEV_AUTH") not in {"synthetic", "platform", "simulated_email"}
        or os.environ.get("PIB_DEV_PROVIDERS") not in {"simulated", "live"}
    ):
        raise ValueError("Explicit local IAM and provider modes required")
    if os.environ.get("PIB_DEV_AUTH") == "simulated_email" and (
        os.environ.get("PIB_ACADEMIC_DEMO") != "1"
        or os.environ.get("PIB_CLOUD_LIVE")
        or os.environ.get("PIB_CLOUD_WORKLOAD")
        or os.environ.get("PIB_BROWSER_ORIGIN")
    ):
        raise ValueError("Simulated email requires the isolated academic demo launcher")
    if cloud_origin or cloud_proxy:
        from pib.bootstrap.developer_auth import academic_cloud_host

        if (
            not dedicated
            or os.environ.get("PIB_DEV_AUTH") != "simulated_email"
            or not cloud_origin
            or not cloud_proxy
        ):
            raise ValueError("Cloud origin and proxy require the dedicated Academic Demo")
        academic_cloud_host(cloud_origin)
        proxy = ipaddress.IPv4Address(cloud_proxy)
        if not proxy.is_private or proxy.is_loopback or proxy.is_link_local or proxy.is_unspecified:
            raise ValueError("Academic Cloud Demo requires one private non-loopback proxy IP")


class UnavailableLocalModel:
    async def generate(self, request: ModelRequest, output_type: type[BaseModel]) -> ModelResponse:
        raise execution_failure(
            fail(ErrorCategory.INVALID_OPERATION, "SIMULATED_MODEL_CAPABILITY_UNAVAILABLE"),
            request,
            "BEFORE_DISPATCH",
        )


class PlatformRequiredLocalModel:
    async def generate(self, request: ModelRequest, output_type: type[BaseModel]) -> ModelResponse:
        raise execution_failure(
            fail(ErrorCategory.AUTHORIZATION_DENIED, "LIVE_EXECUTION_REQUIRES_PLATFORM_DEV_IAM"),
            request,
            "BEFORE_DISPATCH",
        )


def main() -> None:
    from pib.bootstrap.developer_secrets import main as verify_secrets
    from pib.bootstrap.runtime_server import main as serve

    validate_local_mode(dedicated=True)
    if os.environ.get("PIB_DEV_AUTH") == "simulated_email":
        from pathlib import Path

        from pib.bootstrap.demo_setup import validate_serving

        validate_serving(Path(os.environ["PIB_DEMO_DIRECTORY"]), os.environ["PIB_DEV_INSTANCE"])
    verify_secrets()  # Also fail closed on Docker-managed restarts that bypass the launcher.
    sys.argv = ["pib-local-developer", "--local", "--host", "0.0.0.0", "--port", "8000"]
    serve(local_developer=True)


if __name__ == "__main__":
    main()
