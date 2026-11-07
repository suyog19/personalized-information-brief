"""Fail-closed cloud DEV entrypoint for the existing bounded developer composition.

Default startup is unfunded. Explicit live mode validates the retained partition;
existing financial controls admit calls. Never provisions storage or grants IAM.
The reviewed #143 BrowserSession must be integrated before launch.
"""

import importlib
import os
from collections.abc import Mapping

EXPECTED = {
    "PIB_DEPLOYMENT_ENVIRONMENT": "DEV",
    "PIB_DEV_LAUNCHER": "1",
    "PIB_DEV_AUTH": "platform",
    "PIB_DEV_PROVIDERS": "simulated",
    "PIB_IAM_BASE_URL": "https://api-dev.suyogjoshi.com",
    "PIB_BROWSER_ORIGIN": "https://pib-dev.suyogjoshi.com",
    "PIB_SECRET_BACKEND": "encrypted_file",
    "AWS_REGION": "ap-south-1",
}

FORBIDDEN_CREDENTIAL_ENV = (
    "AWS_ACCESS_KEY_ID",
    "AWS_SECRET_ACCESS_KEY",
    "AWS_SESSION_TOKEN",
    "AWS_PROFILE",
    "AWS_SHARED_CREDENTIALS_FILE",
    "AWS_CONFIG_FILE",
    "AWS_WEB_IDENTITY_TOKEN_FILE",
)

FORBIDDEN_FUNDED_MODE_ENV = (
    "PIB_LOCAL_ACCEPTANCE_LEDGER",
    "PIB_LOCAL_CONVERSATION_CONFIG",
    "PIB_LOCAL_FEEDBACK_CONFIG",
    "PIB_RESEARCH_CONFIGURATION",
    "PIB_LOCAL_BUDGET_CONTINUATION",
)


def validate_cloud_environment(env: Mapping[str, str]) -> None:
    """Reject mismatched environment/authority and accidental funded execution.

    Bootstrap checks supplement, never replace, IAM/owner/source/finance gates.
    """
    live = env.get("PIB_CLOUD_LIVE") == "1"
    if env.get("PIB_CLOUD_LIVE") not in {None, "", "1"}:
        raise ValueError("Cloud DEV live mode must be explicit")
    if live and env.get("PIB_CLOUD_WORKLOAD") != "1":
        raise ValueError("Cloud live requires the reviewed workload credential path")
    expected_settings = {**EXPECTED, "PIB_DEV_PROVIDERS": "live"} if live else EXPECTED
    for name, expected in expected_settings.items():
        if env.get(name) != expected:
            raise ValueError(f"Cloud DEV requires the reviewed {name} setting")
    if not env.get("PIB_DEV_INSTANCE", "").strip():
        raise ValueError("Cloud DEV requires retained installation identity")
    if env.get("AWS_EC2_METADATA_DISABLED", "").lower() == "true":
        raise ValueError("Cloud DEV requires refreshable EC2 instance credentials")
    for name in FORBIDDEN_CREDENTIAL_ENV:
        if env.get(name):
            raise ValueError(f"Cloud DEV refuses injected {name}")
    for name in FORBIDDEN_FUNDED_MODE_ENV:
        permitted = {
            "PIB_LOCAL_ACCEPTANCE_LEDGER": "/acceptance/model-ledger.json",
            "PIB_RESEARCH_CONFIGURATION": "/research-configuration/research.json",
        }
        if live and name in permitted and env.get(name) == permitted[name]:
            continue
        if env.get(name):
            raise ValueError(f"Cloud DEV forbids unreviewed {name}")
        if live and name in permitted:
            raise ValueError("Cloud live requires exact retained financial configuration")
    if env.get("PIB_CLOUD_WORKLOAD") not in {None, "", "1"}:
        raise ValueError("Cloud DEV workload mode must be explicit")
    if env.get("PIB_CLOUD_WORKLOAD") == "1":
        from pib.adapters.platform_iam.workload_credentials import validate_workload_environment

        validate_workload_environment(env)


def require_browser_bridge() -> None:
    """Main currently lacks #143; do not start as a silently open bearer ingress."""
    try:
        browser = importlib.import_module("pib.api.browser_session")
        if not callable(getattr(browser, "BrowserSession", None)):
            raise ValueError("Missing reviewed BrowserSession integration")
    except (ImportError, AttributeError) as error:
        raise ValueError("Cloud DEV requires the approved #143 BrowserSession") from error


def main() -> None:
    try:
        validate_cloud_environment(os.environ)
        require_browser_bridge()
        if os.environ.get("PIB_CLOUD_WORKLOAD") == "1":
            from pib.adapters.platform_iam.workload_credentials import (
                validate_workload_configuration,
            )

            validate_workload_configuration()
        if os.environ.get("PIB_CLOUD_LIVE") == "1":
            from pib.bootstrap.cloud_live import validate_live_files

            validate_live_files()
    except (ValueError, OSError, KeyError, TypeError) as error:
        raise SystemExit(str(error)) from None
    from pib.bootstrap.developer_runtime import main as developer_main

    developer_main()


if __name__ == "__main__":
    main()
