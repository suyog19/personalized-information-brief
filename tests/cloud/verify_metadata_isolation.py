"""Nested Docker, no outer network/socket/credentials. Never install on EC2.

Run with /policy (cloud source), /tests, /input/probe-image.tar and a rendered
workload Compose model /input/compose.json mounted read-only. No AWS endpoint is
contacted: both metadata addresses belong solely to this TEST network namespace.
"""

import http.server
import json
import os
import socket
import subprocess
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, "/policy")
import cloudctl
from metadata_policy import verify_metadata_policy


def run(*command):
    return subprocess.check_output(command, text=True, stderr=subprocess.PIPE).strip()


class Metadata(http.server.BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_PUT(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"synthetic-imdsv2-token")

    def do_GET(self):
        assert self.headers.get("X-aws-ec2-metadata-token") == "synthetic-imdsv2-token"
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"synthetic-metadata-witness")


def main():
    log = Path("/tmp/dockerd.log").open("w")

    def daemon():
        process = subprocess.Popen(
            [
                "dockerd-entrypoint.sh",
                "dockerd",
                "--host=unix:///var/run/docker.sock",
                "--data-root=/tmp/test-docker",
                "--pidfile=/tmp/test-docker.pid",
            ],
            stdout=log,
            stderr=subprocess.STDOUT,
        )
        for _ in range(120):
            if subprocess.run(["docker", "info"], capture_output=True).returncode == 0:
                return process
            time.sleep(0.5)
        raise RuntimeError("Nested TEST daemon did not start")

    process = daemon()
    run("docker", "load", "-i", "/input/probe-image.tar")
    run("ip", "addr", "add", "169.254.169.254/32", "dev", "lo")
    run("ip", "-6", "addr", "add", "fd00:ec2::254/128", "dev", "lo")
    for address, family in (
        ("169.254.169.254", socket.AF_INET),
        ("fd00:ec2::254", socket.AF_INET6),
    ):
        server_type = type("Server", (http.server.ThreadingHTTPServer,), {"address_family": family})
        server = server_type((address, 80), Metadata)
        threading.Thread(target=server.serve_forever, daemon=True).start()
    model = json.loads(Path("/input/compose.json").read_text(encoding="utf-8-sig"))
    # Validate the host launch guard against the real rendered workload model.
    # Translate only this TEST host's source-file location; no credentials added.
    for mount in model["services"]["pib-runtime"]["volumes"]:
        if mount["target"] == "/home/pii/.aws/config":
            mount["source"] = "/policy/workload-sdk.config"
    cloudctl.compose = lambda *args, **kwargs: json.dumps(model)
    cloudctl.verify_workload_model(dict(os.environ))
    model["services"]["consumer-edge"]["cap_add"] = ["NET_RAW"]
    try:
        cloudctl.verify_workload_model(dict(os.environ))
    except ValueError:
        pass
    else:
        raise AssertionError("Broadened container capabilities accepted")
    del model["services"]["consumer-edge"]["cap_add"]
    for field, value in (
        ("network_mode", "service:pib-runtime"),
        ("pid", "host"),
        ("cap_add", ["SYS_ADMIN"]),
        ("devices", ["/dev/net/tun"]),
    ):
        model["services"]["consumer-edge"][field] = value
        try:
            cloudctl.verify_workload_model(dict(os.environ))
        except ValueError:
            pass
        else:
            raise AssertionError("Host/shared namespace authority accepted")
        del model["services"]["consumer-edge"][field]
    assert (
        model["networks"]["pib-dev-edge"]["driver_opts"]["com.docker.network.bridge.name"]
        == "br-pib-dev-edge"
    )
    run(
        "docker",
        "network",
        "create",
        "--subnet",
        "172.30.156.0/28",
        "--ip-range",
        "172.30.156.8/29",
        "--ipv6",
        "--subnet",
        "fd42:156::/64",
        "--opt",
        "com.docker.network.bridge.name=br-pib-dev-edge",
        "pib-dev-edge",
    )
    run("docker", "network", "create", "--internal", "pib-dev-internal")
    # An arbitrary bridge name is also denied (not just docker*/br* names).
    run(
        "docker",
        "network",
        "create",
        "--opt",
        "com.docker.network.bridge.name=other-test",
        "adversarial",
    )
    names = list(model["services"])
    for name, service in model["services"].items():
        assert {"NET_RAW", "NET_ADMIN"} <= set(service["cap_drop"])
        assert not service.get("privileged") and service.get("network_mode") != "host"
        networks = service["networks"]
        first = "pib-dev-edge" if "pib-dev-edge" in networks else "pib-dev-internal"
        arguments = []
        static = (
            networks[first].get("ipv4_address")
            if isinstance(networks, dict) and networks[first]
            else None
        )
        if static:
            arguments = ["--ip", static]
        run(
            "docker",
            "run",
            "-d",
            "--name",
            name,
            "--restart",
            "unless-stopped",
            "--network",
            first,
            *arguments,
            "--cap-drop",
            "NET_RAW",
            "--cap-drop",
            "NET_ADMIN",
            "--user",
            "10001:10001" if name == "pib-runtime" else "0:0",
            "--entrypoint",
            "python",
            "pib-dev-runtime:integration",
            "-c",
            "import time; time.sleep(3600)",
        )
        for network in networks:
            if network != first:
                run("docker", "network", "connect", network, name)
    run(
        "docker",
        "run",
        "-d",
        "--name",
        "adversarial",
        "--restart",
        "unless-stopped",
        "--network",
        "adversarial",
        "--cap-drop",
        "NET_RAW",
        "--cap-drop",
        "NET_ADMIN",
        "--entrypoint",
        "python",
        "pib-dev-runtime:integration",
        "-c",
        "import time; time.sleep(3600)",
    )
    names.append("adversarial")
    probe = """import urllib.request,sys,socket
address=sys.argv[1]
url='http://'+('['+address+']' if ':' in address else address)
opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
try:
 token=opener.open(urllib.request.Request(url+'/latest/api/token',method='PUT',headers={'X-aws-ec2-metadata-token-ttl-seconds':'60'}),timeout=0.5).read()
 body=opener.open(urllib.request.Request(url+'/latest/meta-data/instance-id',headers={'X-aws-ec2-metadata-token':token.decode()}),timeout=0.5).read()
 assert body==b'synthetic-metadata-witness'
 print('REACHABLE')
except OSError: print('DENIED')
"""

    def witness(mode):
        run("sh", "/policy/deny-container-metadata.sh", mode)
        verify_metadata_policy(workload=mode == "workload")
        for name in names:
            for address in ("169.254.169.254", "fd00:ec2::254"):
                result = run("docker", "exec", name, "python", "-c", probe, address)
                expected = (
                    "REACHABLE"
                    if mode == "workload" and name == "pib-runtime" and ":" not in address
                    else "DENIED"
                )
                assert result == expected, (mode, name, address, result)
        print(f"PASS: {mode}; exact backend allow, all peers/IPv6 denied", flush=True)

    witness("deny")
    witness("workload")
    witness("workload")
    spoof = """import socket
caps=int(next(l.split()[1] for l in open('/proc/self/status') if l.startswith('CapEff:')),16)
assert not caps & ((1<<12)|(1<<13))
try: socket.socket(socket.AF_INET,socket.SOCK_RAW,socket.IPPROTO_TCP)
except PermissionError: pass
else: raise AssertionError('raw source spoof permitted')
s=socket.socket(); s.settimeout(0.5); s.setsockopt(socket.SOL_IP,15,1)
try:
 s.bind(('172.30.156.3',0)); s.connect(('169.254.169.254',80))
 s.sendall(b'PUT /latest/api/token HTTP/1.0\\r\\n\\r\\n'); data=s.recv(1024)
except OSError: data=b''
assert not data, 'nonbackend source spoof obtained metadata'
"""
    run("docker", "exec", "consumer-edge", "python", "-c", spoof)
    witness("deny")  # Actively remove stale allow after an approved rollback.
    witness("workload")
    process.terminate()
    process.wait(timeout=30)
    process = daemon()
    verify_metadata_policy(workload=True)
    witness("workload")
    # Failed update keeps the transition drop in front of the old workload allow.
    failed = Path("/tmp/failure-bin")
    failed.mkdir()
    (failed / "ip6tables").write_text("#!/bin/sh\nexit 42\n")
    (failed / "ip6tables").chmod(0o755)
    result = subprocess.run(
        ["sh", "/policy/deny-container-metadata.sh", "workload"],
        env={**os.environ, "PATH": str(failed) + ":" + os.environ["PATH"]},
        capture_output=True,
    )
    assert result.returncode != 0
    assert (
        run("docker", "exec", "pib-runtime", "python", "-c", probe, "169.254.169.254") == "DENIED"
    )
    witness("deny")
    print("PASS: source spoof refused, restart retained, failed update closed", flush=True)
    # A poisoned privileged lock must neither truncate its target nor change policy.
    critical = Path("/tmp/lock-symlink-witness")
    critical.write_text("retained")
    lock = Path("/run/pib-dev-metadata/policy.lock")
    lock.unlink()
    lock.symlink_to(critical)
    refused = subprocess.run(
        ["sh", "/policy/deny-container-metadata.sh", "workload"], capture_output=True
    )
    assert refused.returncode != 0 and critical.read_text() == "retained"
    verify_metadata_policy(workload=False)
    print("PASS: poisoned privileged lock refused without truncation", flush=True)


if __name__ == "__main__":
    main()
