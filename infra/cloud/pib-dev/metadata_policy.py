"""Read-only verification of the exact host metadata boundary before app startup."""

import shlex
import subprocess


def rules(family: str, name: str) -> list[list[str]]:
    result = subprocess.run(
        [family, "-w", "-t", "raw", "-S", name], capture_output=True, text=True, check=True
    )
    return [shlex.split(line) for line in result.stdout.splitlines() if line.startswith("-A ")]


def verify_metadata_policy(*, workload: bool) -> None:
    for family, endpoint, chain in (
        ("iptables", "169.254.169.254/32", "PIB-DEV-IMDS4"),
        ("ip6tables", "fd00:ec2::254/128", "PIB-DEV-IMDS6"),
    ):
        ingress = rules(family, "PREROUTING")
        if not ingress or ingress[0] != ["-A", "PREROUTING", "-d", endpoint, "-j", chain]:
            raise ValueError("Metadata policy is missing or shadowed")
        expected = [["-A", chain, "-j", "DROP"]]
        if workload and family == "iptables":
            expected.insert(
                0,
                [
                    "-A",
                    chain,
                    "-s",
                    "172.30.156.3/32",
                    "-d",
                    endpoint,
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
        if rules(family, chain) != expected:
            raise ValueError("Metadata policy differs from the reviewed credential mode")
