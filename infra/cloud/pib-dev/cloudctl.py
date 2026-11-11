"""Linux host operator for pib-dev. No AWS API calls; never stops EC2.

Requires the reviewed image tag, exact filesystem UUID and retained identity.
Failure never resets partial provisioning. Commands share an OS installation lock.
"""

import argparse
import fcntl
import hashlib
import json
import os
import stat
import subprocess
import sys
import tempfile
from contextlib import contextmanager
from pathlib import Path

from metadata_policy import verify_metadata_policy
from preflight import preflight

HERE = Path(__file__).resolve().parent


def execute(command: list[str], *, env: dict[str, str] | None = None) -> str:
    if command[0] == "docker":
        settings = os.environ if env is None else env
        if settings.get("DOCKER_HOST") or settings.get("DOCKER_CONTEXT"):
            raise ValueError("Cloud operations require the local Docker daemon")
        command = ["docker", "--host", "unix:///var/run/docker.sock", *command[1:]]
    result = subprocess.run(command, env=env, capture_output=True, text=True, check=False)
    if result.returncode:
        # Docker/SQL errors can contain credentials; retain privately, never print.
        raise ValueError(f"Operator subprocess failed ({command[0]}); inspect private service logs")
    return result.stdout


@contextmanager
def locked(root: Path, filesystem_uuid: str):
    if root.is_symlink() or not root.is_absolute() or not os.path.ismount(root):
        raise ValueError("Expected an existing dedicated encrypted filesystem mount")
    actual = execute(["findmnt", "--noheadings", "--output", "UUID", "--mountpoint", str(root)])
    if not filesystem_uuid or actual.strip() != filesystem_uuid:
        raise ValueError("Filesystem UUID mismatch; no state adopted")
    # Outside backup state; never replaced by restore/reset. Root operator only.
    lock = Path("/run/lock/pib-dev.lock")
    fd = os.open(lock, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield
    finally:
        os.close(fd)


def environment(root: Path, installation: str, tag: str) -> dict[str, str]:
    path = root / "deployment.env"
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or stat.S_IMODE(info.st_mode) != 0o600:
        raise ValueError("Protected deployment.env required")
    values = dict(line.split("=", 1) for line in path.read_text().splitlines())
    required = {f"PIB_DEV_{name}_PASSWORD" for name in ("POSTGRES", "APP", "DAPR")}
    if (
        set(values) != required
        or any(
            len(value) != 64 or any(c not in "0123456789abcdef" for c in value)
            for value in values.values()
        )
        or len(set(values.values())) != 3
    ):
        raise ValueError("Three independent generated database credentials required")
    # Do not inherit user AWS/provider/env-file settings into the cloud composition.
    result = {
        "PATH": os.environ["PATH"],
        "HOME": os.environ.get("HOME", "/root"),
        **values,
        "PIB_DEV_DATA_ROOT": str(root),
        "PIB_DEV_INSTALLATION_ID": installation,
        "PIB_DEV_IMAGE_TAG": tag,
    }
    witness = source_policy_mount(root)
    if witness is not None:
        result["PIB_SOURCE_POLICY_WITNESS_HOST"] = str(witness)
    return result


def source_policy_mount(root: Path) -> Path | None:
    witness = os.environ.get("PIB_SOURCE_POLICY_WITNESS_HOST")
    if not witness:
        return None
    selected = Path(witness)
    if (
        not selected.is_absolute()
        or selected.is_symlink()
        or selected.resolve(strict=True) != selected
        or selected == root
        or root in selected.parents
        or any(c in witness for c in (",", "\n", "\r"))
    ):
        raise ValueError("Independent source witness must be outside restored application state")
    return selected


def compose(*args: str, env: dict[str, str], overlay: str | None = None) -> str:
    command = [
        "docker",
        "compose",
        "--project-name",
        "pib-dev",
        "--profile",
        "release-candidate",
        "-f",
        str(HERE / "compose.runtime.yaml"),
        "-f",
        str(HERE / "compose.edge.yaml"),
        "-f",
        str(HERE / "compose.private.yaml"),
    ]
    if env.get("PIB_DEV_WORKLOAD") == "1":
        command.extend(["-f", str(HERE / "compose.workload.yaml")])
    if env.get("PIB_DEV_PRIVATE_AUTH") == "1":
        command.extend(["-f", str(HERE / "compose.authenticated-private.yaml")])
    if env.get("PIB_DEV_LIVE") == "1":
        command.extend(["-f", str(HERE / "compose.live.yaml")])
        if env.get("PIB_SOURCE_POLICY_WITNESS_HOST"):
            command.extend(["-f", str(HERE / "compose.source-policy.yaml")])
    if env.get("PIB_DEV_PUBLIC") == "1":
        command.extend(["-f", str(HERE / "compose.public.yaml")])
    if overlay:
        command.extend(["-f", overlay])
    return execute([*command, *args], env=env)


def stopped(env: dict[str, str]) -> None:
    identities = compose("ps", "--all", "--quiet", env=env).split()
    states = json.loads(execute(["docker", "inspect", *identities])) if identities else []
    if any(item["State"]["Status"] not in {"exited", "created"} for item in states):
        raise ValueError("All pib-dev containers must already be stopped")


def verify_workload_model(env: dict[str, str]) -> None:
    options = json.loads(
        execute(["docker", "info", "--format", "{{json .SecurityOptions}}"], env=env)
    )
    if any("rootless" in option for option in options):
        raise ValueError("Metadata confinement requires the reviewed rootful Docker daemon")
    model = json.loads(compose("config", "--format", "json", env=env))
    edge = model["networks"]["pib-dev-edge"]
    if edge.get("driver_opts", {}).get(
        "com.docker.network.bridge.name"
    ) != "br-pib-dev-edge" or not model["networks"]["pib-dev-internal"].get("internal"):
        raise ValueError("Workload network confinement changed")
    for name, service in model["services"].items():
        if (
            service.get("privileged")
            or service.get("network_mode")
            or service.get("pid")
            or service.get("ipc")
            or service.get("devices")
            or service.get("device_cgroup_rules")
            or not {"NET_RAW", "NET_ADMIN"} <= set(service.get("cap_drop", []))
            or service.get("cap_add")
        ):
            raise ValueError("Workload container capabilities changed")
        networks = service.get("networks", {})
        if set(networks) - {"pib-dev-edge", "pib-dev-internal"}:
            raise ValueError("Unreviewed workload network")
        address = (networks.get("pib-dev-edge") or {}).get("ipv4_address")
        if (address == "172.30.156.3") != (name == "pib-runtime"):
            raise ValueError("Backend metadata address binding changed")
        for port in service.get("ports", []):
            expected = {"consumer-edge": (443, "18443"), "operator-edge": (8080, "18080")}.get(name)
            expected_host = "127.0.0.1"
            if name == "consumer-edge" and env.get("PIB_DEV_PUBLIC") == "1":
                expected, expected_host = (443, "443"), "0.0.0.0"
            if (
                not expected
                or (port["target"], str(port["published"])) != expected
                or port.get("host_ip") != expected_host
            ):
                raise ValueError("Private workload port confinement changed")
        configs = [m for m in service.get("volumes", []) if ".aws" in m["target"]]
        for mount in service.get("volumes", []):
            source = Path(mount["source"])
            if (
                source.is_socket()
                or source.resolve()
                in {
                    Path("/"),
                    Path("/run"),
                    Path("/var/run"),
                    Path("/proc"),
                    Path("/sys"),
                    Path("/var/lib/docker"),
                }
                or source.name == "docker.sock"
                or Path(mount["target"]).name == "docker.sock"
            ):
                raise ValueError("Host authority socket/filesystem mount refused")
        if name == "pib-runtime":
            if (
                len(configs) != 1
                or configs[0]["target"] != "/home/pii/.aws/config"
                or not configs[0].get("read_only")
                or Path(configs[0]["source"]).resolve() != HERE / "workload-sdk.config"
            ):
                raise ValueError("Backend role-only configuration binding changed")
        elif configs:
            raise ValueError("Only the backend may receive SDK configuration")


def state_command(args, command: str) -> None:
    cmd = [
        "docker",
        "run",
        "--rm",
        "--network",
        "none",
        "--user",
        "0:0",
        "--mount",
        f"type=bind,src={args.root},dst=/state",
        "--entrypoint",
        "python",
    ]
    extra = []
    if command == "prepare":
        extra = ["--installation", args.installation]
    else:
        if not args.archive or not args.key:
            raise ValueError("Archive and independent backup key required")
        if args.archive.parent.resolve().is_relative_to(
            args.root.resolve()
        ) or args.key.resolve().is_relative_to(args.root.resolve()):
            raise ValueError("Backup destination/key must be outside installation")
        cmd += [
            "--mount",
            f"type=bind,src={args.archive.parent},dst=/backup",
            "--mount",
            f"type=bind,src={args.key},dst=/backup-key,readonly",
        ]
        extra = ["--archive", "/backup/" + args.archive.name, "--key", "/backup-key"]
    execute(
        [
            *cmd,
            "pib-dev-runtime:" + args.tag,
            "-m",
            "pib.bootstrap.cloud_state",
            command,
            "--root",
            "/state",
            *extra,
        ]
    )


def release_identity(
    tag: str,
    filesystem_uuid: str,
    *,
    workload: bool = False,
    private_auth: bool = False,
    live: bool = False,
    public: bool = False,
) -> dict:
    names = [
        "runtime",
        "consumer-edge",
        "admin-edge",
        "dapr-placement",
        "dapr-scheduler",
        "dapr-sidecar",
    ]
    references = ["pib-dev-" + name + ":" + tag for name in names]
    images = json.loads(execute(["docker", "image", "inspect", *references]))
    if len(images) != len(names) or any(
        image.get("Os") != "linux" or image.get("Architecture") != "amd64" for image in images
    ):
        raise ValueError("Complete Linux AMD64 image inventory required")
    result = {
        "source_tag": tag,
        "filesystem_uuid": filesystem_uuid,
        "configuration": {
            name: hashlib.sha256((HERE / name).read_bytes()).hexdigest()
            for name in (
                "compose.runtime.yaml",
                "compose.edge.yaml",
                "compose.private.yaml",
                "Caddyfile.private-consumer",
                "Caddyfile.private-admin",
                "deny-container-metadata.sh",
                "metadata_policy.py",
            )
        },
        "images": dict(zip(names, [image["Id"] for image in images], strict=True)),
        "migrations": {
            path.name: hashlib.sha256(path.read_bytes()).hexdigest()
            for path in sorted((HERE.parents[2] / "migrations").glob("*.sql"))
        },
    }
    if workload:
        result["credential_mode"] = "backend-workload"
        result["configuration"].update(
            {
                name: hashlib.sha256((HERE / name).read_bytes()).hexdigest()
                for name in (
                    "compose.workload.yaml",
                    "workload-sdk.config",
                    "deny-container-metadata.sh",
                    "metadata_policy.py",
                )
            }
        )
    if private_auth:
        if not workload:
            raise ValueError("Private authentication requires the workload release")
        result["private_auth"] = True
        result["configuration"].update(
            {
                name: hashlib.sha256((HERE / name).read_bytes()).hexdigest()
                for name in (
                    "compose.authenticated-private.yaml",
                    "Caddyfile.authenticated-private-consumer",
                    "Caddyfile.admin",
                )
            }
        )
    if live:
        if not workload or not private_auth:
            raise ValueError("Cloud live requires private authenticated workload mode")
        result["execution_mode"] = "governed-live-v0.1"
        result["configuration"]["compose.live.yaml"] = hashlib.sha256(
            (HERE / "compose.live.yaml").read_bytes()
        ).hexdigest()
        result["configuration"]["compose.source-policy.yaml"] = hashlib.sha256(
            (HERE / "compose.source-policy.yaml").read_bytes()
        ).hexdigest()
    if public:
        if not live:
            raise ValueError("Public exposure requires the accepted live release")
        result["public_consumer"] = True
        result["configuration"].update(
            {
                name: hashlib.sha256((HERE / name).read_bytes()).hexdigest()
                for name in ("compose.public.yaml", "Caddyfile.consumer")
            }
        )
    return result


def live_authority_digest(root: Path, tag: str, *, fresh: bool = False) -> str:
    """Run the same funding validator offline as the unprivileged backend UID."""
    command = [
        "docker",
        "run",
        "--rm",
        "--network",
        "none",
        "--read-only",
        "--cap-drop",
        "ALL",
        "--security-opt",
        "no-new-privileges:true",
        "--user",
        "10001:10001",
        "--mount",
        f"type=bind,src={root / 'research'},dst=/research-configuration,readonly",
        "--mount",
        f"type=bind,src={root / 'acceptance'},dst=/acceptance,readonly",
        "--entrypoint",
        "python",
        "pib-dev-runtime:" + tag,
        "-m",
        "pib.bootstrap.cloud_live",
    ]
    selected = source_policy_mount(root)
    if selected is not None:
        command[2:2] = ["--mount", f"type=bind,src={selected},dst=/source-policy-witness,readonly"]
        command.extend(["--source-policy-witness", "/source-policy-witness"])
    if fresh:
        if {p.name for p in (root / "research").iterdir()} != {
            "cloud-live-authority.json",
            "research.json",
        } or {p.name for p in (root / "acceptance").iterdir()} != {"model-ledger.json"}:
            raise ValueError("Fresh live handoff refuses existing financial/execution files")
        command.append("--fresh")
    digest = execute(command).strip()
    if len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest):
        raise ValueError("Live funding validation did not return its exact authority digest")
    return digest


def verify_release(
    root: Path,
    tag: str,
    filesystem_uuid: str,
    *,
    workload: bool = False,
    private_auth: bool = False,
    live: bool = False,
    public: bool = False,
) -> None:
    retained = json.loads((root / "release.json").read_text())
    current = (
        release_identity(tag, filesystem_uuid, workload=True, private_auth=private_auth)
        if workload
        else release_identity(tag, filesystem_uuid)
    )
    if live:
        current = release_identity(
            tag,
            filesystem_uuid,
            workload=workload,
            private_auth=private_auth,
            live=True,
            **({"public": True} if public else {}),
        )
        current["live_authority_sha256"] = live_authority_digest(root, tag)
    if retained != current:
        raise ValueError("Image/schema/source mismatch; upgrades require a reviewed rollout")


def promote_empty_release(args, env: dict[str, str]) -> None:
    """Explicit empty-only, same-schema handoff. Never used by ordinary start."""
    if not args.previous_source or not args.previous_tag:
        raise ValueError("Exact prior source and approved target release required")
    if any(
        len(tag) != 40 or any(c not in "0123456789abcdef" for c in tag)
        for tag in (args.tag, args.previous_tag)
    ):
        raise ValueError("Exact source commit digests required")
    previous = json.loads((args.root / "release.json").read_text())
    target = release_identity(
        args.tag, args.filesystem_uuid, workload=args.workload, private_auth=args.private_auth
    )
    live = getattr(args, "live", False)
    if live:
        target = release_identity(
            args.tag,
            args.filesystem_uuid,
            workload=args.workload,
            private_auth=args.private_auth,
            live=True,
            **({"public": True} if getattr(args, "public", False) else {}),
        )
        target["live_authority_sha256"] = live_authority_digest(args.root, args.tag, fresh=True)
    if target == previous:
        raise ValueError("Target source/mode is already retained; no handoff required")
    if (
        previous["source_tag"] != args.previous_tag
        or previous["filesystem_uuid"] != args.filesystem_uuid
    ):
        raise ValueError("Prior installation revision mismatch")
    if previous["migrations"] != target["migrations"]:
        raise ValueError("Empty handoff cannot change migrations")
    for name in (
        "compose.runtime.yaml",
        "compose.edge.yaml",
        "compose.private.yaml",
        "Caddyfile.private-consumer",
        "Caddyfile.private-admin",
    ):
        if previous["configuration"][name] != target["configuration"][name]:
            raise ValueError("Empty credential handoff cannot change base services or ingress")
    source = args.previous_source.resolve(strict=True) / "infra/cloud/pib-dev"
    for name, digest in previous["configuration"].items():
        if (
            Path(name).name != name
            or hashlib.sha256((source / name).read_bytes()).hexdigest() != digest
        ):
            raise ValueError("Prior reviewed configuration is unavailable or changed")
    names = ["pib-dev-" + name + ":" + args.previous_tag for name in previous["images"]]
    images = json.loads(execute(["docker", "image", "inspect", *names]))
    if [i["Id"] for i in images] != list(previous["images"].values()):
        raise ValueError("Retained prior images differ")
    preflight(args.root, args.installation)
    stopped(env)
    if not live and any(any((args.root / name).iterdir()) for name in ("acceptance", "research")):
        raise ValueError("Empty handoff refuses execution or financial configuration")
    # Inspect the retained database without migrations or any worker/ingress.
    try:
        compose("up", "-d", "--wait", "--no-deps", "postgres", env=env)
        sql = (
            "SELECT (SELECT count(*) FROM pii.runs)+"
            "(SELECT count(*) FROM pii.tracking)+"
            "(SELECT count(*) FROM pii.research_programs)+"
            "(SELECT count(*) FROM pii.research_budget_operations)+"
            "(SELECT count(*) FROM pii.provider_administration WHERE enabled OR budget_usd<>0)+"
            "(SELECT count(*) FROM pii.operator_provider_controls WHERE enabled OR "
            "automatic_paid_execution OR aggregate_budget_usd<>0 "
            "OR reserved_usd<>0 OR spent_usd<>0)+"
            "(SELECT count(*) FROM pii.admin_capabilities WHERE enable_recurring_monitoring)"
        )
        count = compose(
            "exec",
            "-T",
            "postgres",
            "psql",
            "-U",
            "pii_migrator",
            "-d",
            "pii_dev",
            "-Atc",
            sql,
            env=env,
        )
        if count.strip() != "0":
            raise ValueError("Empty handoff refuses populated, funded or recurring state")
    finally:
        compose("stop", "--timeout", "60", "postgres", env=env)
    stopped(env)
    history = args.root / "release-history"
    history.mkdir(mode=0o700, exist_ok=True)
    if history.is_symlink():
        raise ValueError("Unsafe release history")
    prior_digest = hashlib.sha256(json.dumps(previous, sort_keys=True).encode()).hexdigest()
    with (history / (args.previous_tag + "-" + prior_digest + ".json")).open("x") as record:
        json.dump(previous, record)
        record.flush()
        os.fsync(record.fileno())
    descriptor = os.open(history, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)
    path = args.root / ("release.next-" + args.tag + ".json")
    with path.open("x") as record:
        json.dump(target, record)
        record.flush()
        os.fsync(record.fileno())
    os.replace(path, args.root / "release.json")
    descriptor = os.open(args.root, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "command",
        choices=(
            "initialize",
            "preflight",
            "start",
            "safe-stop-empty",
            "backup",
            "restore",
            "promote-empty",
            "admit-live",
            "prepare-populated",
            "accept-populated",
            "rollback-populated",
        ),
    )
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--filesystem-uuid", required=True)
    parser.add_argument("--installation", required=True)
    parser.add_argument("--tag", required=True)
    parser.add_argument("--archive", type=Path)
    parser.add_argument("--key", type=Path)
    parser.add_argument("--previous-source", type=Path)
    parser.add_argument("--previous-tag")
    parser.add_argument("--source-manifest", type=Path)
    parser.add_argument("--source-manifest-sha256")
    parser.add_argument(
        "--acceptance-ref", help="Recorded owner acceptance for reopening admission"
    )
    parser.add_argument("--drain-seconds", type=int, default=120)
    parser.add_argument(
        "--private-auth",
        action="store_true",
        help="Separately approved private authenticated smoke; requires Platform acceptance",
    )
    parser.add_argument(
        "--workload", action="store_true", help="Separately approved backend role-chain release"
    )
    parser.add_argument("--live", action="store_true", help="Explicit governed USD50 cloud mode")
    parser.add_argument(
        "--public", action="store_true", help="Separately approved public Consumer HTTPS"
    )
    args = parser.parse_args()
    if not 1 <= args.drain_seconds <= 600:
        raise ValueError("Bounded drain window required")
    if args.public and not args.live:
        raise ValueError(
            "Public Consumer requires explicit live mode and separate DNS/TLS approval"
        )
    if args.live and (not args.workload or not args.private_auth or args.command == "initialize"):
        raise ValueError(
            "Live activation requires an existing private authenticated workload release"
        )
    if args.command == "admit-live" and not args.live:
        raise ValueError("Financial programme admission requires explicit live mode")
    if args.private_auth and not args.workload:
        raise ValueError("Private authentication requires explicit workload mode")
    with locked(args.root, args.filesystem_uuid):
        if args.command in {"initialize", "start", "promote-empty"}:
            verify_metadata_policy(workload=args.workload)
        identities = execute(
            ["docker", "ps", "-aq", "--filter", "label=com.docker.compose.project=pib-dev"]
        ).split()
        containers = json.loads(execute(["docker", "inspect", *identities])) if identities else []
        for container in containers:
            for mount in container["Mounts"]:
                if mount["Destination"] == "/var/lib/postgresql/data" and (
                    mount["Type"] != "bind" or Path(mount["Source"]) != args.root / "postgres"
                ):
                    raise ValueError("Existing project belongs to a different installation root")
        if args.command == "restore":
            # Refuse any existing project, including stopped containers with mounts.
            if execute(
                ["docker", "ps", "-aq", "--filter", "label=com.docker.compose.project=pib-dev"]
            ).strip():
                raise ValueError("Restore requires a separate host with no pib-dev containers")
            state_command(args, "restore")
            print("Restored into quarantine; no worker or application started")
            return
        if args.command == "initialize":
            if execute(
                ["docker", "ps", "-aq", "--filter", "label=com.docker.compose.project=pib-dev"]
            ).strip():
                raise ValueError("Existing project cannot be initialized/adopted")
            state_command(args, "prepare")
        env = environment(args.root, args.installation, args.tag)
        if args.workload:
            env["PIB_DEV_WORKLOAD"] = "1"
        if args.private_auth:
            env["PIB_DEV_PRIVATE_AUTH"] = "1"
        if args.live:
            env["PIB_DEV_LIVE"] = "1"
        if args.public:
            env["PIB_DEV_PUBLIC"] = "1"
        if args.command in {"prepare-populated", "accept-populated", "rollback-populated"}:
            from populated_handoff import run as populated_handoff

            populated_handoff(sys.modules[__name__], args, env)
            return
        if args.workload and args.command in {"initialize", "start", "promote-empty"}:
            verify_workload_model(env)
        if args.command == "promote-empty":
            promote_empty_release(args, env)
            print("Empty release staged, all services stopped; no keys or migrations changed")
            return
        if args.command == "admit-live":
            preflight(args.root, args.installation)
            verify_release(
                args.root,
                args.tag,
                args.filesystem_uuid,
                workload=True,
                private_auth=True,
                live=True,
                **({"public": True} if args.public else {}),
            )
            stopped(env)
            live_authority_digest(args.root, args.tag, fresh=True)
            try:
                compose("up", "-d", "--wait", "--no-deps", "postgres", env=env)
                count = compose(
                    "exec",
                    "-T",
                    "postgres",
                    "psql",
                    "-U",
                    "pii_migrator",
                    "-d",
                    "pii_dev",
                    "-Atc",
                    "SELECT (SELECT count(*) FROM pii.research_programs)+"
                    "(SELECT count(*) FROM pii.runs)+(SELECT count(*) FROM pii.tracking)+"
                    "(SELECT count(*) FROM pii.research_budget_operations)",
                    env=env,
                )
                if count.strip() != "0":
                    raise ValueError("Initial funding refuses existing programmes, runs or records")
                compose(
                    "run",
                    "--rm",
                    "--no-deps",
                    "--volume",
                    f"{args.root / 'research'}:/research-configuration:ro",
                    "--entrypoint",
                    "python",
                    "migrate",
                    "-m",
                    "pib.bootstrap.research",
                    "/research-configuration/research.json",
                    env=env,
                )
            finally:
                compose("stop", "--timeout", "60", "postgres", env=env)
            print("Exact cloud programme admitted once; no external operation dispatched")
            return
        if args.command == "initialize":
            # Explicit first-install exceptions; never used on restart.
            override = {
                "services": {
                    "postgres": {"entrypoint": ["docker-entrypoint.sh"], "command": ["postgres"]},
                    "dapr-scheduler": {
                        "command": [
                            "exec ./scheduler --port 50007 --healthz-port 8080 "
                            "--etcd-data-dir /data --override-broadcast-host-port "
                            "dapr-scheduler:50007"
                        ]
                    },
                }
            }
            with tempfile.NamedTemporaryFile(mode="w", suffix=".json") as temporary:
                json.dump(override, temporary)
                temporary.flush()
                compose(
                    "up",
                    "-d",
                    "--wait",
                    "postgres",
                    "dapr-scheduler",
                    env=env,
                    overlay=temporary.name,
                )
            compose("run", "--rm", "migrate", env=env)
            compose(
                "run",
                "--rm",
                "--no-deps",
                "--user",
                "0:0",
                "--volume",
                str(args.root / "knowledge-authority") + ":/local-knowledge",
                "--entrypoint",
                "python",
                "migrate",
                "-m",
                "pib.bootstrap.local_knowledge_setup",
                "initialize",
                env=env,
            )
            compose("stop", "--timeout", "60", "postgres", "dapr-scheduler", env=env)
            (args.root / "dapr-scheduler/.pib-scheduler-initialized").write_text(args.installation)
            release = (
                release_identity(
                    args.tag, args.filesystem_uuid, workload=True, private_auth=args.private_auth
                )
                if args.workload
                else release_identity(args.tag, args.filesystem_uuid)
            )
            (args.root / "release.json").write_text(json.dumps(release))
        if args.command == "backup":
            stopped(env)
            preflight(args.root, args.installation)
            state_command(args, "backup")
        elif args.command == "safe-stop-empty":
            preflight(args.root, args.installation)
            # This bounded control refuses any populated installation. No universal
            # drain authority or paid-operation reconciliation is invented here.
            compose("stop", "--timeout", "30", "consumer-edge", "operator-edge", env=env)
            sql = (
                "SELECT (SELECT count(*) FROM pii.runs)+"
                "(SELECT count(*) FROM pii.tracking)+"
                "(SELECT count(*) FROM pii.research_programs)+"
                "(SELECT count(*) FROM pii.research_budget_operations)"
            )
            count = compose(
                "exec",
                "-T",
                "postgres",
                "psql",
                "-U",
                "pii_migrator",
                "-d",
                "pii_dev",
                "-Atc",
                sql,
                env=env,
            )
            if count.strip() != "0" or any(
                any((args.root / name).iterdir()) for name in ("acceptance", "research")
            ):
                raise ValueError(
                    "Populated/financial state: safe stop refused; ingress remains stopped"
                )
            compose("stop", "--timeout", "60", "pib-runtime", env=env)
            compose("stop", "--timeout", "60", env=env)
        else:
            preflight(args.root, args.installation)
            compose("run", "--rm", "--no-deps", "secret-check", env=env)
            if args.command == "start":
                verify_release(
                    args.root,
                    args.tag,
                    args.filesystem_uuid,
                    workload=args.workload,
                    private_auth=args.private_auth,
                    **({"live": True} if args.live else {}),
                    **({"public": True} if args.public else {}),
                )
                compose("up", "-d", "--wait", env=env)
        print("pib-dev operator command completed; no AWS API called")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, subprocess.SubprocessError):
        raise SystemExit(
            "pib-dev operator BLOCKED; preserve partial state; inspect prerequisites"
        ) from None
