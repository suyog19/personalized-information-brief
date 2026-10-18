"""Explicit, disposable local TEST lifecycle. Never loads DEV Compose or .env files."""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import json
import os
import re
import secrets
import shutil
import socket
import subprocess
import tempfile
import time
from pathlib import Path
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
STORE = Path(tempfile.gettempdir()) / "pii-test-v1"
LABEL = "org.pii.local-test"
SERVICES = ("postgres", "placement", "scheduler", "sidecar", "runner", "gateway")
VOLUMES = ("postgres", "scheduler")
PASSWORD = "synthetic-test-only"  # Public synthetic fixture; never a DEV secret.


class Rejected(ValueError):
    """Fail closed without exposing CLI output or environment values."""


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def encode(value) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode()


def identity(owner: str, run: str, port: int) -> dict:
    if not re.fullmatch(r"[a-z][a-z0-9-]{0,13}", owner):
        raise Rejected("Use a short lowercase contributor identifier")
    if not re.fullmatch(r"[a-f0-9]{32}", run):
        raise Rejected("Invalid TEST run identity")
    if type(port) is not int or not 20000 <= port <= 59999:
        raise Rejected("TEST requires a loopback port in 20000..59999")
    project = f"pii-test-{owner}-{run}"
    return {
        "version": 1,
        "environment": "TEST",
        "owner": owner,
        "run": run,
        "project": project,
        "app_id": project + "-worker",
        "port": port,
        "dsn": f"postgresql://pii_migrator:{PASSWORD}@postgres:5432/pii_test_{run}",
        "state_dsn": f"host=postgres port=5432 user=pii_dapr password={PASSWORD} "
        f"dbname=pii_test_{run} sslmode=disable",
    }


def validate_manifest(manifest: dict) -> None:
    expected = identity(manifest["owner"], manifest["run"], manifest["port"])
    if any(manifest.get(k) != v for k, v in expected.items()):
        raise Rejected("Manifest identity, DSN, app ID or environment mismatch")
    for service, image in manifest.get("images", {}).items():
        if service not in SERVICES or not re.fullmatch(r"sha256:[a-f0-9]{64}", image):
            raise Rejected("TEST images must have immutable local image identities")


def child_environment() -> dict[str, str]:
    # Docker's own normal authentication/config may be used by its CLI. No app
    # credentials or Compose defaults are forwarded. Nothing is dumped to logs.
    allowed = {
        "PATH",
        "PATHEXT",
        "SYSTEMROOT",
        "WINDIR",
        "TEMP",
        "TMP",
        "HOME",
        "USERPROFILE",
        "APPDATA",
        "LOCALAPPDATA",
        "PROGRAMDATA",
        "COMSPEC",
        "SYSTEMDRIVE",
        "PROGRAMFILES",
        "PROGRAMFILES(X86)",
        "COMMONPROGRAMFILES",
        "USERNAME",
        "HOMEDRIVE",
        "HOMEPATH",
        "PROCESSOR_ARCHITECTURE",
    }
    return {k: v for k, v in os.environ.items() if k.upper() in allowed}


def command(*args: str, timeout: int = 60) -> str:
    result = subprocess.run(
        args,
        cwd=ROOT,
        env=child_environment(),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
    )
    if result.returncode:
        raise Rejected(f"{args[0]} {args[1]} failed (exit {result.returncode}); resources retained")
    return result.stdout


def docker(*args: str, timeout: int = 60) -> str:
    return command("docker", *args, timeout=timeout)


def inspect(kind: str, target: str) -> dict:
    return json.loads(docker(kind, "inspect", target))[0]


def inspect_context() -> str:
    current = docker("context", "show").strip()
    return json.loads(docker("context", "inspect", current))[0]["Endpoints"]["docker"]["Host"]


def verify_daemon(m: dict) -> None:
    if docker("info", "--format", "{{.ID}}").strip() != m["engine_id"]:
        raise Rejected("Docker daemon changed since TEST creation")


def labels(m: dict) -> dict[str, str]:
    return {LABEL: "v1", LABEL + ".run": m["run"], LABEL + ".project": m["project"]}


def mount_source(value: str) -> str:
    value = value.replace("\\", "/").lower()
    # Docker Desktop reports some Windows bind mounts using its VM translation.
    match = re.fullmatch(r"/run/desktop/mnt/host/([a-z])/(.+)", value)
    return match[1] + ":/" + match[2] if match else value


def owner_check(m: dict, resource: dict, kind: str, service: str = "") -> None:
    actual = (
        resource.get("Config", {}).get("Labels", {})
        if kind == "container"
        else resource.get("Labels", {})
    )
    if any(actual.get(k) != v for k, v in labels(m).items()):
        raise Rejected("Resource ownership mismatch")
    name = resource.get("Name", "").lstrip("/")
    expected = m["project"] + ("-" + service if service else "")
    if name != expected:
        raise Rejected("Resource name mismatch")
    if kind == "container":
        if actual.get("com.docker.compose.service") != service:
            raise Rejected("Service identity mismatch")
        networks = {m["project"]}
        if service == "gateway":
            networks.add(m["project"] + "-ingress")
        if set(resource["NetworkSettings"]["Networks"]) != networks:
            raise Rejected("Unexpected network attachment")
        ports = resource.get("HostConfig", {}).get("PortBindings") or {}
        expected_ports = {"8000/tcp": [{"HostIp": "127.0.0.1", "HostPort": str(m["port"])}]}
        if ports != (expected_ports if service == "gateway" else {}):
            raise Rejected("Foreign or unexpected host port binding")
        for mount in resource.get("Mounts", []):
            if mount["Type"] == "volume" and mount["Name"] not in {
                m["project"] + "-" + v for v in VOLUMES
            }:
                raise Rejected("Foreign volume attached")
            if mount["Type"] == "bind":
                allowed = {
                    str((STORE / m["project"] / n).resolve()).replace("\\", "/").lower()
                    for n in ("manifest.json", "components", "init.sql", "evidence")
                }
                if mount_source(mount["Source"]) not in allowed:
                    raise Rejected("Foreign bind mount or Docker socket attached")


def owned_path(path: Path) -> tuple[Path, dict]:
    path = path.absolute()
    m = json.loads(path.read_text(encoding="utf-8"))
    validate_manifest(m)
    expected = STORE / m["project"] / "manifest.json"
    if path != expected or path.resolve() != expected:
        raise Rejected("Manifest must remain in its independently owned directory")
    for ancestor in (path.parent, STORE):
        if ancestor.is_symlink() or ancestor.resolve() != ancestor:
            raise Rejected("Redirected TEST directory")
    return path.parent, m


@contextlib.contextmanager
def locked(directory: Path):
    path = directory / "operator.lock"
    # Close before unlinking: Windows cannot unlink an open file.
    path.open("x").close()
    try:
        yield
    finally:
        path.unlink()


def save(directory: Path, manifest: dict) -> None:
    (directory / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")


def source_context(directory: Path) -> dict:
    context = directory / "context"
    context.mkdir()
    paths = []
    for folder in ("src", "migrations", "web/dist", "infra/dapr/components"):
        paths.extend(
            p
            for p in (ROOT / folder).rglob("*")
            if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc"
        )
    paths.extend(
        ROOT / p
        for p in (
            "pyproject.toml",
            "requirements-runtime.lock",
            "requirements-test.lock",
            "infra/test/Dockerfile",
            "infra/test/init.sql",
            "compose.test.yaml",
            "web/local-test-stack.config.ts",
            "web/local-stack-tests/boundary.spec.ts",
            "web/package-lock.json",
            "scripts/local_test_stack.py",
            "scripts/test_stack_probe.py",
            "scripts/test_stack_diagnostics.py",
            "scripts/test_stack_gateway.py",
            "tests/__init__.py",
            "tests/runtime/support.py",
            "tests/local_stack/__init__.py",
            "tests/local_stack/test_boundary.py",
        )
    )
    files = {}
    for path in sorted(set(paths)):
        if path.is_symlink() or not path.resolve().is_relative_to(ROOT):
            raise Rejected("Source context cannot contain redirected files")
        relative = path.relative_to(ROOT)
        target = context / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        data = path.read_bytes()
        target.write_bytes(data)
        files[relative.as_posix()] = digest(data)
    fingerprint = {
        "version": 1,
        "commit": command("git", "rev-parse", "HEAD").strip(),
        "dirty": bool(command("git", "status", "--porcelain")),
        "patch_sha256": digest(command("git", "diff", "--binary", "HEAD").encode()),
        "files": files,
        "context_sha256": digest(encode(files)),
    }
    (context / "fingerprint.json").write_text(json.dumps(fingerprint, indent=2))
    return fingerprint


def render(directory: Path, m: dict) -> None:
    context = directory / "context"
    template = json.loads((context / "compose.test.yaml").read_text())
    values = {
        "PROJECT": m["project"],
        "RUN": m["run"],
        "APP_ID": m["app_id"],
        "PORT": str(m["port"]),
        "DATABASE": "pii_test_" + m["run"],
        "STATE_DSN": m["state_dsn"],
        "DIRECTORY": directory.as_posix(),
        **{name.upper() + "_IMAGE": value for name, value in m["images"].items()},
    }

    def replace(v):
        if isinstance(v, dict):
            return {k: replace(x) for k, x in v.items()}
        if isinstance(v, list):
            return [replace(x) for x in v]
        if isinstance(v, str):
            return re.sub(r"\$\{([A-Z_]+)\}", lambda match: values[match[1]], v)
        return v

    data = encode(replace(template))
    (directory / "compose.json").write_bytes(data)
    m["compose_sha256"] = digest(data)
    components = directory / "components"
    components.mkdir()
    for source in (context / "infra/dapr/components").glob("*.yaml"):
        text = source.read_text().replace("pii-runtime", m["app_id"])
        (components / source.name).write_text(text)
    shutil.copyfile(context / "infra/test/init.sql", directory / "init.sql")
    # No external .env discovery, including a preexisting unrelated local .env.
    (directory / "empty.env").write_text("")


def create(owner: str, port: int | None) -> Path:
    if port is None:
        for _ in range(32):
            with socket.socket() as sock:
                candidate = 20000 + secrets.randbelow(40000)
                try:
                    if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
                        sock.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
                    sock.bind(("127.0.0.1", candidate))
                except OSError:
                    continue
                port = candidate
                break
        if port is None:
            raise Rejected("No admissible TEST port available")
    m = identity(owner, uuid4().hex, port)
    with socket.socket() as sock:
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        sock.bind(("127.0.0.1", port))
    context = inspect_context()
    if not context.startswith(("npipe://", "unix://")):
        raise Rejected("Only a local Docker daemon is supported")
    m["engine_id"] = docker("info", "--format", "{{.ID}}").strip()
    directory = STORE / m["project"]
    directory.mkdir(parents=True, exist_ok=False)
    (directory / "evidence").mkdir(mode=0o777)
    os.chmod(directory / "evidence", 0o777)
    m["images"] = {}
    for service, tag in {
        "postgres": "postgres:17.6-alpine",
        "sidecar": "pii-dapr-sidecar:local-dev",
        "placement": "pii-dapr-placement:local-dev",
        "scheduler": "pii-dapr-scheduler:local-dev",
    }.items():
        m["images"][service] = inspect("image", tag)["Id"]
    m["fingerprint"] = source_context(directory)
    m["state"] = "created"
    save(directory, m)
    return directory / "manifest.json"


def capture(directory: Path, m: dict) -> None:
    found = {"containers": {}, "volumes": {}, "networks": {}}
    for service in SERVICES:
        name = m["project"] + "-" + service
        result = docker("container", "ls", "-aq", "--filter", "name=^/" + name + "$").strip()
        if result:
            obj = inspect("container", result)
            owner_check(m, obj, "container", service)
            found["containers"][service] = obj["Id"]
    for volume in VOLUMES:
        name = m["project"] + "-" + volume
        if docker("volume", "ls", "-q", "--filter", "name=^" + name + "$").strip():
            obj = inspect("volume", name)
            owner_check(m, obj, "volume", volume)
            found["volumes"][volume] = name
    for network, suffix in (("default", ""), ("ingress", "ingress")):
        name = m["project"] + ("-" + suffix if suffix else "")
        if docker("network", "ls", "-q", "--filter", "name=^" + name + "$").strip():
            obj = inspect("network", name)
            owner_check(m, obj, "network", suffix)
            found["networks"][network] = obj["Id"]
    # Receipt recovery may discover previously unrecorded partial setup, but must
    # never silently adopt a replacement for an already recorded immutable ID.
    for kind, resources in m.get("resources", {}).items():
        for name, target in resources.items():
            if found[kind].get(name) != target:
                raise Rejected("Recorded TEST resource was removed or replaced")
    m["resources"] = found
    save(directory, m)


def validate_resources(m: dict) -> None:
    for service, target in m.get("resources", {}).get("containers", {}).items():
        obj = inspect("container", target)
        owner_check(m, obj, "container", service)
        if obj["Image"] != m["images"][service]:
            raise Rejected("Container image mismatch")
    for service, target in m.get("resources", {}).get("volumes", {}).items():
        owner_check(m, inspect("volume", target), "volume", service)
    for network, target in m.get("resources", {}).get("networks", {}).items():
        obj = inspect("network", target)
        owner_check(m, obj, "network", "ingress" if network == "ingress" else "")
        allowed = set(m["resources"]["containers"].values())
        if not set(obj.get("Containers", {})).issubset(allowed):
            raise Rejected("Unowned endpoint on TEST network")


def verify_runtime(directory: Path, m: dict) -> None:
    target = m["resources"]["containers"]["runner"]
    script = (
        "import pib,pathlib,hashlib,json; root=pathlib.Path(pib.__file__).parent; "
        "print(json.dumps({'src/'+p.relative_to(root.parent).as_posix():"
        "hashlib.sha256(p.read_bytes()).hexdigest() for p in root.rglob('*.py')}))"
    )
    actual = json.loads(docker("exec", target, "python", "-B", "-c", script))
    expected = {
        name: value
        for name, value in m["fingerprint"]["files"].items()
        if name.startswith("src/") and name.endswith(".py")
    }
    if actual != expected:
        raise Rejected("Installed runtime source differs from the recorded TEST context")
    (directory / "evidence/installed-source.json").write_text(
        json.dumps(
            {
                "python_files": len(actual),
                "sha256": digest(encode(actual)),
                "matches_context": True,
            },
            indent=2,
        )
    )


def up(directory: Path, m: dict) -> None:
    if m["state"] != "created":
        raise Rejected("A run may boot only once; create a fresh run instead")
    expected = m["fingerprint"]["files"]
    context = directory / "context"
    actual = {
        p.relative_to(context).as_posix(): digest(p.read_bytes())
        for p in context.rglob("*")
        if p.is_file() and p.name != "fingerprint.json"
    }
    if actual != expected:
        raise Rejected("Source context changed after fingerprinting")
    # Refuse every preexisting expected name, even if it has no TEST labels.
    if docker("network", "ls", "-q", "--filter", "name=^" + m["project"] + "$").strip():
        raise Rejected("TEST network name is already occupied")
    for volume in VOLUMES:
        if docker(
            "volume", "ls", "-q", "--filter", "name=^" + m["project"] + "-" + volume + "$"
        ).strip():
            raise Rejected("TEST volume name is already occupied")
    for service in SERVICES:
        if docker(
            "container", "ls", "-aq", "--filter", "name=^/" + m["project"] + "-" + service + "$"
        ).strip():
            raise Rejected("TEST container name is already occupied")
    # Claim the attempt before Docker mutations; interruption never permits reuse.
    m["state"] = "starting"
    save(directory, m)
    if docker("ps", "-aq", "--filter", "label=" + LABEL + ".project=" + m["project"]).strip():
        raise Rejected("TEST resources already exist")
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", m["port"]))
    image = m["project"] + ":v1"
    docker(
        "build",
        "--label",
        LABEL + "=v1",
        "--label",
        LABEL + ".run=" + m["run"],
        "-t",
        image,
        "-f",
        str(directory / "context/infra/test/Dockerfile"),
        str(directory / "context"),
        timeout=600,
    )
    built = inspect("image", image)
    m["images"]["runner"] = built["Id"]
    m["images"]["gateway"] = built["Id"]
    render(directory, m)
    save(directory, m)
    try:
        docker(
            "compose",
            "--project-name",
            m["project"],
            "--env-file",
            str(directory / "empty.env"),
            "-f",
            str(directory / "compose.json"),
            "up",
            "-d",
            "--wait",
            "--wait-timeout",
            "120",
            timeout=150,
        )
        m["state"] = "booted"
    finally:
        capture(directory, m)
    validate_resources(m)
    verify_runtime(directory, m)
    m["state"] = "ready"
    save(directory, m)


def run(directory: Path, m: dict) -> None:
    if m["state"] != "ready" or m.get("tested"):
        raise Rejected("Run only once on a ready fresh TEST stack")
    validate_resources(m)
    m["tested"] = True
    save(directory, m)
    target = m["resources"]["containers"]["runner"]
    try:
        docker(
            "exec",
            target,
            "python",
            "-m",
            "pytest",
            "tests/local_stack",
            "-q",
            "-p",
            "scripts.test_stack_diagnostics",
            "-p",
            "no:cacheprovider",
            "--junitxml=/evidence/junit.xml",
            "--basetemp=/tmp/pytest",
            timeout=120,
        )
        m["test_result"] = "passed"
    except Rejected:
        m["test_result"] = "failed"
        raise
    finally:
        save(directory, m)


def browser(directory: Path, m: dict) -> None:
    if m["state"] != "ready" or m.get("browser_tested"):
        raise Rejected("Browser witness requires an unused ready TEST endpoint")
    validate_resources(m)
    for name in (
        "web/local-test-stack.config.ts",
        "web/local-stack-tests/boundary.spec.ts",
        "web/package-lock.json",
    ):
        if digest((ROOT / name).read_bytes()) != m["fingerprint"]["files"][name]:
            raise Rejected("Browser source changed after TEST creation")
    m["browser_tested"] = True
    save(directory, m)
    environment = child_environment()
    environment.update(PII_TEST_URL=f"http://127.0.0.1:{m['port']}", PII_TEST_PROJECT=m["project"])
    result = subprocess.run(
        [
            "node",
            "web/node_modules/@playwright/test/cli.js",
            "test",
            "--config=web/local-test-stack.config.ts",
            "--reporter=json",
            "--output=" + str(directory / "evidence/browser"),
        ],
        cwd=ROOT,
        env=environment,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=120,
    )
    if len(result.stdout.encode()) > 1_000_000:
        raise Rejected("Browser evidence exceeded its bound")
    (directory / "evidence/browser.json").write_text(result.stdout, encoding="utf-8")
    m["browser_result"] = "passed" if result.returncode == 0 else "failed"
    save(directory, m)
    if result.returncode:
        raise Rejected("Browser witness failed; resources retained")


def fault(directory: Path, m: dict, service: str, action: str) -> None:
    if service not in {"postgres", "sidecar", "runner"} or action not in {"stop", "start", "kill"}:
        raise Rejected("Unsupported owned fault target/action")
    validate_resources(m)
    target = m["resources"]["containers"][service]
    if action == "kill":
        docker("kill", "--signal", "KILL", target)
    else:
        docker(action, target)
    with (directory / "evidence/faults.jsonl").open("a") as out:
        out.write(
            json.dumps({"service": service, "action": action, "monotonic_ns": time.monotonic_ns()})
            + "\n"
        )


def cleanup(directory: Path, m: dict, discard: bool) -> None:
    if not discard:
        raise Rejected("Cleanup requires explicit --discard-state; retain failed evidence first")
    if not m.get("resources"):
        raise Rejected("No resource receipt; inspect interrupted setup before recovery")
    validate_resources(m)  # Validate ALL targets before the first mutation.
    receipt = directory / "evidence/disposal-receipt.json"
    if not receipt.exists():
        receipt.write_text(
            json.dumps({"resources": m["resources"], "images": m["images"]}, indent=2)
        )
    for service in reversed(SERVICES):
        target = m["resources"]["containers"].get(service)
        if target:
            docker("stop", "--time", "15", target)
            docker("rm", target)
            del m["resources"]["containers"][service]
            save(directory, m)
    for key, target in list(m["resources"]["networks"].items()):
        docker("network", "rm", target)
        del m["resources"]["networks"][key]
        save(directory, m)
    for key, target in list(m["resources"]["volumes"].items()):
        docker("volume", "rm", target)
        del m["resources"]["volumes"][key]
        save(directory, m)
    m["state"] = "disposed"
    save(directory, m)  # Evidence and image/build cache deliberately remain.


def retain(directory: Path, m: dict) -> None:
    # Recover receipts after an interrupted setup without restarting any service
    # or promoting the failed/interrupted run to a passing verification result.
    capture(directory, m)
    validate_resources(m)
    report = {
        "project": m["project"],
        "state": m["state"],
        "resources": m["resources"],
        "images": m["images"],
        "context_sha256": m["fingerprint"]["context_sha256"],
    }
    (directory / "evidence/retained.json").write_text(json.dumps(report, indent=2))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "action", choices=("create", "up", "run", "browser", "status", "retain", "fault", "cleanup")
    )
    parser.add_argument("--owner")
    parser.add_argument("--port", type=int)
    parser.add_argument("--manifest", type=Path)
    parser.add_argument("--service", default="runner")
    parser.add_argument("--fault-action", default="stop")
    parser.add_argument("--discard-state", action="store_true")
    args = parser.parse_args()
    if args.action == "create":
        print(create(args.owner or "", args.port))
        return
    if args.manifest is None:
        parser.error("--manifest is required")
    directory, manifest = owned_path(args.manifest)
    with locked(directory):
        directory, manifest = owned_path(args.manifest)
        verify_daemon(manifest)
        if args.action == "up":
            up(directory, manifest)
        elif args.action == "run":
            run(directory, manifest)
        elif args.action == "browser":
            browser(directory, manifest)
        elif args.action == "fault":
            fault(directory, manifest, args.service, args.fault_action)
        elif args.action == "cleanup":
            cleanup(directory, manifest, args.discard_state)
        elif args.action == "retain":
            retain(directory, manifest)
        else:
            validate_resources(manifest)
            print(json.dumps({"project": manifest["project"], "state": manifest["state"]}))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, TypeError, OSError, subprocess.TimeoutExpired, KeyError) as error:
        raise SystemExit(
            type(error).__name__ + ": TEST operation stopped; resources/evidence retained"
        ) from None
