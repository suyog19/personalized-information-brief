"""Strict EC2 role-chain configuration; no credential values are persisted here."""

import configparser
import os
from collections.abc import Mapping
from pathlib import Path

ROLE_ARN = "arn:aws:iam::533267271027:role/PiiDevWorkloadRole"
CONFIG = {
    "role_arn": ROLE_ARN,
    "credential_source": "Ec2InstanceMetadata",
    "region": "ap-south-1",
    "role_session_name": "pib-dev-runtime",
    "duration_seconds": "3600",
    "sts_regional_endpoints": "regional",
}


def validate_workload_environment(env: Mapping[str, str]) -> None:
    for name, value in env.items():
        if not value:
            continue
        if name.startswith("AWS_") and name not in {"AWS_REGION", "AWS_DEFAULT_REGION"}:
            raise ValueError("Cloud workload refuses alternate AWS credential/endpoint settings")
        if name in {
            "BOTO_CONFIG",
            "HTTP_PROXY",
            "HTTPS_PROXY",
            "ALL_PROXY",
            "http_proxy",
            "https_proxy",
            "all_proxy",
            "SSL_CERT_FILE",
            "SSL_CERT_DIR",
            "REQUESTS_CA_BUNDLE",
        }:
            raise ValueError("Cloud workload refuses alternate transport configuration")
    if env.get("AWS_REGION") != "ap-south-1" or env.get("AWS_DEFAULT_REGION") != "ap-south-1":
        raise ValueError("Cloud workload requires the reviewed region")


def validate_workload_configuration(home: Path | None = None) -> None:
    validate_workload_environment(os.environ)
    home = home or Path.home()
    path = home / ".aws/config"
    if path.is_symlink() or not path.is_file() or path.stat().st_size > 2048:
        raise ValueError("Cloud workload requires the mounted role-only SDK configuration")
    if any(
        p.exists() or p.is_symlink()
        for p in (home / ".aws/credentials", home / ".boto", Path("/etc/boto.cfg"))
    ):
        raise ValueError("Cloud workload refuses alternate credential files")
    parser = configparser.ConfigParser(interpolation=None)
    try:
        parser.read_string(path.read_text())
        if (
            parser.defaults()
            or parser.sections() != ["default"]
            or dict(parser["default"]) != CONFIG
        ):
            raise ValueError("Cloud workload SDK configuration differs from reviewed role chain")
    except (configparser.Error, UnicodeError, OSError):
        raise ValueError("Cloud workload SDK configuration is invalid") from None
