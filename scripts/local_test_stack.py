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
import sys
import tempfile
import threading
import time
from pathlib import Path
from uuid import uuid4

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.test_stack_files import append_bounded, atomic_write, mkdir, read

ROOT = Path(__file__).resolve().parents[1]
STORE = Path(tempfile.gettempdir()) / "pii-test-v1"
LABEL = "org.pii.local-test"
SERVICES = ("postgres", "placement", "scheduler", "sidecar", "runner", "gateway")
VOLUMES = ("postgres", "scheduler")
PASSWORD = "synthetic-test-only"  # Public synthetic fixture; never a DEV secret.


class Rejected(ValueError):
    """Fail closed without exposing CLI output or environment values."""


class Incomplete(Rejected):
    """An operation stopped without a complete witness outcome."""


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
    if manifest.get("profile", "boundary-v1") not in {"boundary-v1", "cohort-v1"}:
        raise Rejected("Unknown bounded TEST profile")
    if not isinstance(manifest, dict) or not all(
        isinstance(manifest.get(k), str) for k in ("owner", "run", "state")
    ):
        raise Rejected("Missing or malformed TEST identity")
    expected = identity(manifest["owner"], manifest["run"], manifest["port"])
    if type(manifest.get("version")) is not int or any(
        manifest.get(k) != v for k, v in expected.items()
    ):
        raise Rejected("Manifest identity, DSN, app ID or environment mismatch")
    if manifest["state"] not in {"created", "starting", "booted", "ready", "disposed"}:
        raise Rejected("Invalid TEST lifecycle state")
    images = manifest.get("images")
    if not isinstance(images, dict) or not images:
        raise Rejected("Missing image receipt")
    if not {"postgres", "sidecar", "placement", "scheduler"}.issubset(images):
        raise Rejected("Incomplete base image receipt")
    if bool("runner" in images) != bool("gateway" in images):
        raise Rejected("Incomplete application image receipt")
    if not isinstance(manifest.get("engine_id"), str) or not manifest["engine_id"]:
        raise Rejected("Missing engine identity")
    fingerprint = manifest.get("fingerprint")
    if (
        not isinstance(fingerprint, dict)
        or not isinstance(fingerprint.get("files"), dict)
        or not isinstance(fingerprint.get("commit"), str)
        or not re.fullmatch(r"[a-f0-9]{40}", fingerprint["commit"])
        or type(fingerprint.get("dirty")) is not bool
    ):
        raise Rejected("Missing source identity")
    for key in ("context_sha256", "patch_sha256"):
        if not isinstance(fingerprint.get(key), str) or not re.fullmatch(
            r"[a-f0-9]{64}", fingerprint[key]
        ):
            raise Rejected("Invalid source digest")
    for name, sha in fingerprint["files"].items():
        if (
            not isinstance(name, str)
            or "\\" in name
            or name.startswith("/")
            or any(part in {"", ".", ".."} for part in name.split("/"))
            or not isinstance(sha, str)
            or not re.fullmatch(r"[a-f0-9]{64}", sha)
        ):
            raise Rejected("Invalid consumed source reference")
    if fingerprint["context_sha256"] != digest(encode(fingerprint["files"])):
        raise Rejected("Source map digest mismatch")
    for service, image in images.items():
        if (
            service not in SERVICES
            or not isinstance(image, str)
            or not re.fullmatch(r"sha256:[a-f0-9]{64}", image)
        ):
            raise Rejected("TEST images must have immutable local image identities")
    resources = manifest.get("resources")
    if not isinstance(resources, dict) or set(resources) != {"containers", "networks", "volumes"}:
        raise Rejected("Missing or malformed resource receipt")
    allowed = {"containers": SERVICES, "networks": ("default", "ingress"), "volumes": VOLUMES}
    for kind, entries in resources.items():
        if not isinstance(entries, dict) or not set(entries).issubset(allowed[kind]):
            raise Rejected("Unexpected resource receipt keys")
        for key, target in entries.items():
            if kind == "containers" and key not in images:
                raise Rejected("Missing container image receipt")
            if kind == "volumes":
                validate_volume_receipt(manifest, key, target)
            elif not isinstance(target, str) or not re.fullmatch(r"[a-f0-9]{64}", target):
                raise Rejected("Complete immutable container/network IDs required")


VOLUME_FIELDS = ("Name", "CreatedAt", "Driver", "Options", "Scope", "Mountpoint", "Status")


def volume_receipt(obj: dict) -> dict:
    return {key: obj.get(key) for key in VOLUME_FIELDS}


def validate_volume_receipt(m: dict, key: str, target) -> None:
    if not isinstance(target, dict) or set(target) != set(VOLUME_FIELDS):
        raise Rejected("Complete volume creation/backing receipt required")
    if (
        target["Name"] != m["project"] + "-" + key
        or not isinstance(target["CreatedAt"], str)
        or not re.fullmatch(
            r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d+)?(?:Z|[+-]\d\d:\d\d)", target["CreatedAt"]
        )
        or target["Driver"] != "local"
        or target["Scope"] != "local"
        or target["Options"] not in (None, {})
        or target["Status"] not in (None, {})
        or not isinstance(target["Mountpoint"], str)
        or not re.fullmatch(r"/var/lib/docker/volumes/[^/]+/_data", target["Mountpoint"])
        or target["Mountpoint"].split("/")[-2] != target["Name"]
    ):
        raise Rejected("Unsupported or incompatible volume backing identity")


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
    return bounded_command(args, child_environment(), timeout)


def bounded_command(args, environment, timeout, limit=1_000_000, allow_failure=False) -> str:
    process = subprocess.Popen(
        args,
        cwd=ROOT,
        env=environment,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    output = bytearray()
    exceeded = threading.Event()

    def drain(stream, retain):
        count = 0
        while chunk := stream.read(8192):
            count += len(chunk)
            if count > limit:
                exceeded.set()
                process.kill()
                break
            if retain:
                output.extend(chunk)
        stream.close()

    threads = [
        threading.Thread(target=drain, args=(process.stdout, True), daemon=True),
        threading.Thread(target=drain, args=(process.stderr, False), daemon=True),
    ]
    for thread in threads:
        thread.start()
    try:
        process.wait(timeout=timeout)
    except BaseException:
        process.kill()
        process.wait(timeout=10)
        raise
    finally:
        for thread in threads:
            thread.join(timeout=2)
    if exceeded.is_set() or any(thread.is_alive() for thread in threads):
        raise Incomplete("Command output bound exceeded; resources retained")
    if process.returncode and not allow_failure:
        raise Rejected("TEST command failed; resources retained")
    return output.decode("utf-8", errors="replace")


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
    value = value.replace("\\", "/")
    # Docker Desktop reports some Windows bind mounts using its VM translation.
    match = re.fullmatch(r"/run/desktop/mnt/host/([a-zA-Z])/(.+)", value)
    if match:
        return (match[1] + ":/" + match[2]).lower()
    return value.lower() if re.match(r"^[A-Za-z]:/", value) else value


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
                    mount_source(str((STORE / m["project"] / n).absolute()))
                    for n in ("manifest.json", "components", "init.sql", "evidence")
                }
                if mount_source(mount["Source"]) not in allowed:
                    raise Rejected("Foreign bind mount or Docker socket attached")


def owned_path(path: Path) -> tuple[Path, dict]:
    path = path.absolute()
    m = json.loads(read(path))
    validate_manifest(m)
    expected = STORE / m["project"] / "manifest.json"
    if path != expected or path.resolve() != expected:
        raise Rejected("Manifest must remain in its independently owned directory")
    for ancestor in (path.parent, STORE):
        if ancestor.is_symlink() or ancestor.resolve() != ancestor:
            raise Rejected("Redirected TEST directory")
    validate_store(STORE)
    validate_private(path.parent)
    validate_evidence(path.parent / "evidence")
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
    atomic_write(directory / "manifest.json", json.dumps(manifest, indent=2).encode())


def validate_private(directory: Path) -> None:
    from scripts.test_stack_files import parent

    with parent(directory / "placeholder"):
        info = directory.stat()
        if os.name != "nt" and (info.st_uid != os.getuid() or info.st_mode & 0o077):
            raise Rejected("TEST operator directory is not private")


def validate_store(directory: Path) -> None:
    if os.name != "nt":
        info = directory.stat()
        if info.st_uid != os.getuid() or info.st_mode & 0o022:
            raise Rejected("TEST store permits foreign directory replacement")


def validate_acl(path: Path) -> None:
    acl = command("getfacl", "-cpn", str(path))
    expected_users = {str(os.getuid()), "10001"}
    for line in acl.splitlines():
        fields = line.split("#", 1)[0].strip().removeprefix("default:").split(":")
        if len(fields) != 3:
            continue
        kind, owner, rights = fields
        if (kind in {"group", "other"} and rights != "---") or (
            kind == "user" and owner and owner not in expected_users
        ):
            raise Rejected("Evidence ACL grants foreign access")


def validate_evidence(directory: Path) -> None:
    from scripts.test_stack_files import parent

    with parent(directory / "placeholder"):
        if os.name != "nt":
            validate_acl(directory)
            if directory.stat().st_uid != os.getuid() or directory.stat().st_mode & 0o007:
                raise Rejected("Evidence directory ownership/permissions mismatch")
        for child in directory.iterdir():
            # No nested artifact directories are used by the restricted reporters.
            from scripts.test_stack_files import checked

            checked(child.lstat())
            if os.name != "nt" and child.stat().st_mode & 0o007:
                raise Rejected("Evidence file grants foreign access")
            if os.name != "nt" and child.stat().st_uid not in {os.getuid(), 10001}:
                raise Rejected("Foreign evidence file owner")
            if os.name != "nt":
                validate_acl(child)


def prepare_directory(directory: Path) -> None:
    mkdir(directory.parent, exist_ok=True)
    validate_store(directory.parent)
    mkdir(directory)
    if os.name == "nt":
        sid = command("whoami", "/user", "/fo", "csv", "/nh").strip().split(",")[-1].strip('"')
        if not re.fullmatch(r"S-1-[0-9-]+", sid):
            raise Rejected("Cannot determine operator SID")
        command(
            "icacls",
            str(directory),
            "/inheritance:r",
            "/grant:r",
            f"*{sid}:(OI)(CI)F",
            "*S-1-5-18:(OI)(CI)F",
        )
    validate_private(directory)
    evidence = directory / "evidence"
    evidence.mkdir(mode=0o700)
    if os.name != "nt":
        command(
            "setfacl",
            "-m",
            f"u:10001:rwx,g::---,o::---,d:u::rwx,"
            f"d:u:{os.getuid()}:rwx,d:u:10001:rwx,d:g::---,d:m::rwx,d:o::---",
            str(evidence),
        )
    validate_evidence(evidence)


def source_context(directory: Path) -> dict:
    context = directory / "context"
    context.mkdir()
    paths = []
    for folder in ("src", "migrations", "pib-app/dist", "infra/dapr/components"):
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
            "pib-app/local-test-stack.config.ts",
            "pib-app/local-stack-tests/boundary.spec.ts",
            "pib-app/package-lock.json",
            "scripts/local_test_stack.py",
            "scripts/test_stack_probe.py",
            "scripts/test_stack_diagnostics.py",
            "scripts/test_stack_gateway.py",
            "scripts/test_stack_files.py",
            "pib-app/local-stack-tests/safe-reporter.cjs",
            "tests/__init__.py",
            "tests/runtime/support.py",
            "tests/local_stack/__init__.py",
            "tests/local_stack/test_boundary.py",
            "tests/local_stack/test_two_user_pilot.py",
            "tests/local_stack/personas-v1.json",
            "scripts/quality/pytest_receipt.py",
            "tests/phase7_support.py",
            "tests/runtime/integrated_research_support.py",
            "tests/conversation_stack_support.py",
            "tests/local_cohort/__init__.py",
            "tests/local_cohort/support.py",
            "tests/local_cohort/personas-v1.json",
            "tests/local_cohort/source-world-v1.json",
            "tests/local_cohort/test_journeys.py",
            "tests/local_cohort/test_restart.py",
            "pib-app/local-stack-tests/cohort.spec.ts",
            "tests/unit/test_local_test_stack.py",
            "tests/unit/test_local_test_stack_review.py",
            "tests/unit/test_postgres_pool.py",
            "tests/integration/test_postgres_pool.py",
            "tests/integration/test_postgres_tracking.py",
            "tests/integration/test_postgres_runtime.py",
            "tests/runtime/test_product_workflow.py",
            "tests/runtime/test_dapr_runtime.py",
            "scripts/test_stack_pool_metrics.py",
            "scripts/test_stack_pool_measure.py",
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


def create(owner: str, port: int | None, profile: str = "boundary-v1") -> Path:
    if profile not in {"boundary-v1", "cohort-v1"}:
        raise Rejected("Unknown bounded TEST profile")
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
    m["profile"] = profile
    with socket.socket() as sock:
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        sock.bind(("127.0.0.1", port))
    context = inspect_context()
    if not context.startswith(("npipe://", "unix://")):
        raise Rejected("Only a local Docker daemon is supported")
    m["engine_id"] = docker("info", "--format", "{{.ID}}").strip()
    directory = STORE / m["project"]
    prepare_directory(directory)
    m["resources"] = {"containers": {}, "networks": {}, "volumes": {}}
    m["images"] = {}
    for service, tag in {
        "postgres": "pii-postgres:local-dev",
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
    validate_manifest(m)
    found = {"containers": {}, "volumes": {}, "networks": {}}
    for service in SERVICES:
        name = m["project"] + "-" + service
        result = docker(
            "container", "ls", "-aq", "--no-trunc", "--filter", "name=^/" + name + "$"
        ).strip()
        if result:
            obj = inspect("container", result)
            if obj["Id"] != result:
                raise Rejected("Container discovery identity mismatch")
            owner_check(m, obj, "container", service)
            found["containers"][service] = obj["Id"]
    for volume in VOLUMES:
        name = m["project"] + "-" + volume
        if docker("volume", "ls", "-q", "--filter", "name=^" + name + "$").strip():
            obj = inspect("volume", name)
            owner_check(m, obj, "volume", volume)
            found["volumes"][volume] = volume_receipt(obj)
            validate_volume_receipt(m, volume, found["volumes"][volume])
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
    validate_manifest(m)
    save(directory, m)


def validate_resources(m: dict) -> None:
    validate_manifest(m)
    for service, target in m.get("resources", {}).get("containers", {}).items():
        obj = inspect("container", target)
        owner_check(m, obj, "container", service)
        if obj["Id"] != target:
            raise Rejected("Inspected container ID differs from receipt")
        if obj["Image"] != m["images"][service]:
            raise Rejected("Container image mismatch")
    for service, target in m.get("resources", {}).get("volumes", {}).items():
        obj = inspect("volume", target["Name"])
        owner_check(m, obj, "volume", service)
        if volume_receipt(obj) != target:
            raise Rejected("Volume creation/backing identity changed")
    for network, target in m.get("resources", {}).get("networks", {}).items():
        obj = inspect("network", target)
        owner_check(m, obj, "network", "ingress" if network == "ingress" else "")
        if obj["Id"] != target:
            raise Rejected("Inspected network ID differs from receipt")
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
    atomic_write(
        directory / "evidence/installed-source.json",
        json.dumps(
            {
                "python_files": len(actual),
                "sha256": digest(encode(actual)),
                "matches_context": True,
            },
            indent=2,
        ).encode(),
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
    for suffix in ("", "-ingress"):
        if docker(
            "network", "ls", "-q", "--filter", "name=^" + m["project"] + suffix + "$"
        ).strip():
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


def run(directory: Path, m: dict, after_restart: bool = False) -> None:
    if after_restart and (m.get("profile") != "cohort-v1" or m.get("test_result") != "passed"):
        raise Rejected("Restart check requires completed cohort")
    key = "restart_" if after_restart else ""
    if m["state"] != "ready" or m.get(key + "tested"):
        raise Rejected("Run only once on a ready fresh TEST stack")
    validate_resources(m)
    if after_restart:
        faults = [
            json.loads(line)
            for line in read(directory / "evidence/faults.jsonl").decode().splitlines()
        ]
        if [f["action"] for f in faults if f["service"] == "runner"] != ["stop", "start"]:
            raise Rejected("Restart check requires owned runner stop/start receipts")
    m[key + "tested"] = True
    m[key + "test_result"] = "UNKNOWN"
    save(directory, m)
    target = m["resources"]["containers"]["runner"]
    suite = (
        "tests/local_cohort/test_restart.py"
        if after_restart
        else "tests/local_cohort/test_journeys.py"
        if m.get("profile") == "cohort-v1"
        else "tests/local_stack"
    )
    prefix = "restart-" if after_restart else "qe-"
    try:
        docker(
            "exec",
            "-e",
            "PII_QE_PHASES=/evidence/" + prefix + "phases.json",
            target,
            "python",
            "-m",
            "pytest",
            suite,
            "-q",
            "-p",
            "scripts.test_stack_diagnostics",
            "-p",
            "scripts.quality.pytest_receipt",
            "--junitxml=/evidence/" + prefix + "junit.xml",
            "-o",
            "junit_family=xunit2",
            "-p",
            "no:cacheprovider",
            "--basetemp=/tmp/pytest",
            timeout=420 if m.get("profile") == "cohort-v1" else 120,
        )
        m[key + "test_result"] = "passed"
    except subprocess.TimeoutExpired:
        m[key + "test_result"] = "TIMEOUT"
        raise
    except Incomplete:
        raise  # Pre-invocation UNKNOWN remains authoritative.
    except Rejected:
        m[key + "test_result"] = "failed"
        raise
    finally:
        save(directory, m)


def browser(directory: Path, m: dict) -> None:
    if m["state"] != "ready" or m.get("browser_tested"):
        raise Rejected("Browser witness requires an unused ready TEST endpoint")
    validate_resources(m)
    for name in (
        "pib-app/local-test-stack.config.ts",
        "pib-app/local-stack-tests/cohort.spec.ts"
        if m.get("profile") == "cohort-v1"
        else "pib-app/local-stack-tests/boundary.spec.ts",
        "pib-app/package-lock.json",
        "pib-app/local-stack-tests/safe-reporter.cjs",
    ):
        if digest((ROOT / name).read_bytes()) != m["fingerprint"]["files"][name]:
            raise Rejected("Browser source changed after TEST creation")
    m["browser_tested"] = True
    m["browser_result"] = "UNKNOWN"
    save(directory, m)
    environment = child_environment()
    environment.update(
        PII_TEST_URL=f"http://127.0.0.1:{m['port']}",
        PII_TEST_PROJECT=m["project"],
        PII_TEST_COHORT="1" if m.get("profile") == "cohort-v1" else "0",
        PII_TEST_COHORT_SNAPSHOT=str(directory / "evidence/cohort.json"),
        PII_TEST_BROWSER="chromium"
        if os.name != "nt" and m.get("profile") == "cohort-v1"
        else "chrome",
        PLAYWRIGHT_NO_COPY_PROMPT="1",
    )
    try:
        result = bounded_command(
            [
                "node",
                "pib-app/node_modules/@playwright/test/cli.js",
                "test",
                "cohort.spec.ts" if m.get("profile") == "cohort-v1" else "boundary.spec.ts",
                "--config=pib-app/local-test-stack.config.ts",
                "--reporter=./pib-app/local-stack-tests/safe-reporter.cjs",
                "--output=" + str(directory / "browser-output"),
            ],
            environment,
            timeout=120,
            limit=4096,
            allow_failure=True,
        )
        summary = json.loads(result)
        if (
            set(summary) != {"status", "duration_ms", "passed", "failed", "skipped"}
            or summary["status"] not in {"passed", "failed", "timedout", "interrupted"}
            or any(
                type(summary[k]) not in {int, float} or not 0 <= summary[k] <= 1_000_000
                for k in ("duration_ms", "passed", "failed", "skipped")
            )
        ):
            raise Rejected("Malformed browser summary")
        atomic_write(directory / "evidence/browser.json", encode(summary), limit=4096)
        m["browser_result"] = {"timedout": "TIMEOUT", "interrupted": "UNKNOWN"}.get(
            summary["status"], summary["status"]
        )
        if summary["status"] != "passed":
            raise Rejected("Browser witness failed; resources retained")
    except subprocess.TimeoutExpired:
        m["browser_result"] = "TIMEOUT"
        raise
    finally:
        save(directory, m)


def fault(directory: Path, m: dict, service: str, action: str) -> None:
    if service not in {"postgres", "sidecar", "runner"} or action not in {"stop", "start", "kill"}:
        raise Rejected("Unsupported owned fault target/action")
    validate_resources(m)
    target = m["resources"]["containers"][service]
    if action == "kill":
        docker("kill", "--signal", "KILL", target)
    else:
        docker(action, target)
    append_bounded(
        directory / "evidence/faults.jsonl",
        encode({"service": service, "action": action, "monotonic_ns": time.monotonic_ns()}) + b"\n",
        512_000,
    )


def cleanup(directory: Path, m: dict, discard: bool) -> None:
    if not discard:
        raise Rejected("Cleanup requires explicit --discard-state; retain failed evidence first")
    if not m.get("resources"):
        raise Rejected("No resource receipt; inspect interrupted setup before recovery")
    validate_resources(m)  # Validate ALL targets before the first mutation.
    receipt = directory / "evidence/disposal-receipt.json"
    if not receipt.exists():
        atomic_write(receipt, encode({"resources": m["resources"], "images": m["images"]}))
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
        docker("volume", "rm", target["Name"])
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
    atomic_write(directory / "evidence/retained.json", encode(report))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "action",
        choices=(
            "create",
            "up",
            "run",
            "cohort-check",
            "browser",
            "status",
            "retain",
            "fault",
            "cleanup",
        ),
    )
    parser.add_argument("--owner")
    parser.add_argument("--port", type=int)
    parser.add_argument("--profile", choices=("boundary-v1", "cohort-v1"), default="boundary-v1")
    parser.add_argument("--manifest", type=Path)
    parser.add_argument("--service", default="runner")
    parser.add_argument("--fault-action", default="stop")
    parser.add_argument("--discard-state", action="store_true")
    args = parser.parse_args()
    if args.action == "create":
        print(create(args.owner or "", args.port, args.profile))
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
        elif args.action == "cohort-check":
            run(directory, manifest, after_restart=True)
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
