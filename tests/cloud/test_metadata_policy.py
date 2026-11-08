"""Refuse absent, shadowed, stale or broadened metadata rules before app start."""

import importlib.util
from pathlib import Path
from unittest.mock import patch

import pytest

SPEC = importlib.util.spec_from_file_location(
    "metadata_policy_test",
    Path(__file__).resolve().parents[2] / "infra/cloud/pib-dev/metadata_policy.py",
)
policy = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(policy)


def approved(family, name):
    chain = "PIB-DEV-IMDS4" if family == "iptables" else "PIB-DEV-IMDS6"
    address = "169.254.169.254/32" if family == "iptables" else "fd00:ec2::254/128"
    if name == "PREROUTING":
        return [["-A", name, "-d", address, "-j", chain]]
    rules = [["-A", chain, "-j", "DROP"]]
    if family == "iptables":
        rules.insert(
            0,
            [
                "-A",
                chain,
                "-s",
                "172.30.156.3/32",
                "-d",
                address,
                "-i",
                "br-pib-dev-edge",
                "-p",
                "tcp",
                "-m",
                "tcp",
                "--dport",
                "80",
                "-j",
                "ACCEPT",
            ],
        )
    return rules


@pytest.mark.parametrize(
    "mutation", ["missing", "shadowed", "all-sources", "all-ports", "ipv6", "extra-rule"]
)
def test_broadened_or_uninstalled_metadata_policy_refuses_start(mutation):
    def rules(family, name):
        result = approved(family, name)
        if name == "PREROUTING":
            if mutation == "missing":
                return []
            if mutation == "shadowed":
                return [["-A", name, "-j", "ACCEPT"], *result]
        elif family == "iptables":
            if mutation == "all-sources":
                result[0][3] = "0.0.0.0/0"
            elif mutation == "all-ports":
                result[0][13] = "443"
            elif mutation == "extra-rule":
                result.insert(0, ["-A", name, "-j", "ACCEPT"])
        elif mutation == "ipv6":
            result.insert(0, ["-A", name, "-j", "ACCEPT"])
        return result

    with patch.object(policy, "rules", rules), pytest.raises(ValueError):
        policy.verify_metadata_policy(workload=True)


def test_workload_mode_and_deny_mode_are_not_interchangeable():
    with patch.object(policy, "rules", approved):
        policy.verify_metadata_policy(workload=True)
        with pytest.raises(ValueError):
            policy.verify_metadata_policy(workload=False)
