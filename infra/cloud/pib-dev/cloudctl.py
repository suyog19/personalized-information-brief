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
import tempfile
from contextlib import contextmanager
from pathlib import Path

from preflight import preflight

HERE = Path(__file__).resolve().parent


def execute(command: list[str], *, env: dict[str, str] | None = None) -> str:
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
    return {
        "PATH": os.environ["PATH"],
        "HOME": os.environ.get("HOME", "/root"),
        **values,
        "PIB_DEV_DATA_ROOT": str(root),
        "PIB_DEV_INSTALLATION_ID": installation,
        "PIB_DEV_IMAGE_TAG": tag,
    }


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
    if overlay:
        command.extend(["-f", overlay])
    return execute([*command, *args], env=env)


def stopped(env: dict[str, str]) -> None:
    identities = compose("ps", "--all", "--quiet", env=env).split()
    states = json.loads(execute(["docker", "inspect", *identities])) if identities else []
    if any(item["State"]["Status"] not in {"exited", "created"} for item in states):
        raise ValueError("All pib-dev containers must already be stopped")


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


def release_identity(tag: str, filesystem_uuid: str) -> dict:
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
    return {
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
            )
        },
        "images": dict(zip(names, [image["Id"] for image in images], strict=True)),
        "migrations": {
            path.name: hashlib.sha256(path.read_bytes()).hexdigest()
            for path in sorted((HERE.parents[2] / "migrations").glob("*.sql"))
        },
    }


def verify_release(root: Path, tag: str, filesystem_uuid: str) -> None:
    retained = json.loads((root / "release.json").read_text())
    if retained != release_identity(tag, filesystem_uuid):
        raise ValueError("Image/schema/source mismatch; upgrades require a reviewed rollout")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "command",
        choices=("initialize", "preflight", "start", "safe-stop-empty", "backup", "restore"),
    )
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--filesystem-uuid", required=True)
    parser.add_argument("--installation", required=True)
    parser.add_argument("--tag", required=True)
    parser.add_argument("--archive", type=Path)
    parser.add_argument("--key", type=Path)
    args = parser.parse_args()
    with locked(args.root, args.filesystem_uuid):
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
            release = release_identity(args.tag, args.filesystem_uuid)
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
                verify_release(args.root, args.tag, args.filesystem_uuid)
                compose("up", "-d", "--wait", env=env)
        print("pib-dev operator command completed; no AWS API called")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError):
        raise SystemExit(
            "pib-dev operator BLOCKED; preserve partial state; inspect prerequisites"
        ) from None
