"""Small, standard-library launcher for a private, disposable local PIB installation."""

import argparse
import hashlib
import ipaddress
import json
import math
import os
import re
import secrets
import shutil
import subprocess
import sys
from contextlib import ExitStack, contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parent
STATE = ROOT / "local-dev-private" / "launcher"
LABEL = "com.pib.local-launcher"
RESOURCES = ("postgres-data", "scheduler-data", "provider-credentials", "provider-key")


class Rejected(RuntimeError):
    pass


@contextmanager
def installation_lock():
    """Stable inode: reset must never remove this file or its private directory."""
    STATE.mkdir(parents=True, exist_ok=True)
    STATE.chmod(0o700)
    descriptor = os.open(STATE / "operation.lock", os.O_CREAT | os.O_RDWR, 0o600)
    with os.fdopen(descriptor, "r+b", buffering=0) as handle:
        if os.name == "nt":
            import msvcrt

            # Lock a byte beyond EOF; do not mutate the file before acquiring it.
            def acquire():
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)

            def release():
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl

            def acquire():
                fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)

            def release():
                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)

        try:
            acquire()
        except OSError as error:
            raise Rejected(
                "Installation is busy: another launcher operation holds operation.lock. "
                "Wait for it to finish, then retry; do not delete the lock file."
            ) from error
        try:
            yield
        finally:
            release()


def docker(*args: str, capture: bool = False, env: dict[str, str] | None = None) -> str:
    try:
        result = subprocess.run(
            ["docker", *args],
            cwd=ROOT,
            env=env,
            text=True,
            stdout=subprocess.PIPE if capture else None,
            stderr=subprocess.PIPE if capture else None,
            check=False,
        )
    except OSError as error:
        raise Rejected(
            "Cannot run Docker. Install Docker with Compose and start its Linux engine."
        ) from error
    if result.returncode:
        # Captured config/inspect output can contain passwords; never echo it.
        raise Rejected(
            f"Docker {args[0]} failed. Check Docker; use 'python dev.py logs' for startup errors."
        )
    return result.stdout or ""


def parser() -> argparse.ArgumentParser:
    result = argparse.ArgumentParser(description=__doc__)
    commands = result.add_subparsers(dest="command", required=True)
    up = commands.add_parser("up", help="Start PIB; build images only when missing")
    builds = up.add_mutually_exclusive_group()
    builds.add_argument("--build", action="store_true")
    builds.add_argument("--clean-build", action="store_true")
    up.add_argument("--platform-iam", action="store_true")
    providers = up.add_mutually_exclusive_group()
    providers.add_argument("--live-providers", action="store_true")
    providers.add_argument("--providers", choices=("live", "simulated"))
    up.add_argument("--demo", action="store_true", help="Academic localhost demo with email login")
    up.add_argument("--academic-cloud-origin", help="Dedicated Cloud Dev HTTPS origin")
    up.add_argument("--cloud-mount-uuid", help="Filesystem UUID for the dedicated cloud checkout")
    up.add_argument(
        "--demo-india-quotation-pilot",
        action="store_true",
        help="Enable the India short-quotation policy for a new private localhost demo",
    )
    up.add_argument(
        "--demo-snapshot-library",
        choices=("pilot-v1", "t0-v1", "t0-v2", "t0-rebench-engineering-v1"),
        help="Initial reviewed snapshot bundle; new isolated Academic Demo only",
    )
    up.add_argument("--web-port", type=int, help="Initial loopback web port (default 5174)")
    up.add_argument("--api-port", type=int, help="Initial loopback API port (default 8124)")
    up.add_argument(
        "--demo-budget-usd", type=float, help="Initial internal demo allowance (default 100)"
    )
    up.add_argument("--subnet", help="Optional unused private Docker subnet, e.g. 10.254.240.0/27")
    up.add_argument(
        "--financial-binding", type=Path, help="Explicit existing governed conversation binding"
    )
    up.add_argument(
        "--ledger",
        type=Path,
        help="Matching persistent model accounting ledger (never created here)",
    )
    up.add_argument(
        "--research-config", type=Path, help="Explicit existing approved research configuration"
    )
    for name in (
        "down",
        "status",
        "logs",
        "reset-data",
        "initialize-knowledge",
        "invalidate-knowledge",
        "knowledge-preflight",
        "restart-app",
        "enable-web-discovery",
        "enable-research-correction",
    ):
        commands.add_parser(name)
    selection = commands.add_parser("select-snapshot-release", help="Idle engineering demo only")
    selection.add_argument("--release", required=True)
    selection.add_argument("--expected", required=True)
    return result


def save(state: dict) -> None:
    temporary = STATE / "state.tmp"
    temporary.write_text(json.dumps(state, indent=2), encoding="utf-8")
    temporary.chmod(0o600)
    temporary.replace(STATE / "state.json")


def load(*, create: bool) -> dict:
    path = STATE / "state.json"
    if path.exists():
        try:
            state = json.loads(path.read_text(encoding="utf-8"))
            if (
                state["version"] != 1
                or state["root"] != str(ROOT)
                or state["project"] != project_name()
                or len(state["owner"]) != 32
                or len(state["password"]) != 64
            ):
                raise ValueError()
            return state
        except (ValueError, KeyError, TypeError) as error:
            raise Rejected(
                "Invalid launcher state. Preserve state and volumes; do not regenerate credentials."
            ) from error
    if not create:
        raise Rejected(
            "No launcher installation. Run 'python dev.py up'. Existing DEV is not adopted."
        )
    STATE.mkdir(parents=True, exist_ok=True)
    STATE.chmod(0o700)
    state = dict(
        version=1,
        root=str(ROOT),
        project=project_name(),
        owner=secrets.token_hex(16),
        password=secrets.token_hex(32),
        provision="new",
        iam="synthetic",
        providers="simulated",
        live_selected=False,
    )
    # Refuse an orphaned/pre-existing installation before creating any resource.
    names = set(docker("volume", "ls", "--format", "{{.Name}}", capture=True).splitlines())
    if names.intersection(volume_names(state)):
        raise Rejected(
            "Volumes lack matching launcher state. Preserve them; automatic adoption is forbidden."
        )
    if docker(
        "ps",
        "-aq",
        "--filter",
        f"label=com.docker.compose.project={state['project']}",
        capture=True,
    ).strip():
        raise Rejected(
            "Existing project containers have no launcher state. Refusing to adopt them."
        )
    save(state)
    return state


def project_name() -> str:
    return "pib-dev-" + hashlib.sha256(str(ROOT).encode()).hexdigest()[:12]


def resources(state: dict) -> tuple[str, ...]:
    return RESOURCES + (("demo-state", "demo-source-policy") if state.get("demo") else ())


def volume_names(state: dict) -> list[str]:
    return [f"{state['project']}-{name}" for name in resources(state)]


def cloud_release(cloud: dict) -> str:
    if (
        sys.platform != "linux"
        or os.geteuid() != 0
        or any(os.environ.get(key) for key in ("DOCKER_HOST", "DOCKER_CONTEXT"))
    ):
        raise Rejected("Cloud Dev requires root and the local Linux Docker daemon.")
    mount = ROOT.parent.parent
    if (
        ROOT.name != "source"
        or not os.path.ismount(mount)
        or docker("context", "show", capture=True).strip() != "default"
    ):
        raise Rejected("Place the cloud checkout at <encrypted mount>/<installation>/source.")
    uuid = subprocess.check_output(
        ["findmnt", "-n", "-o", "UUID", "--mountpoint", str(mount)], text=True
    ).strip()
    if not uuid or uuid != cloud["mount_uuid"]:
        raise Rejected("Cloud Dev filesystem UUID mismatch.")
    tls_data = mount / "caddy/data"
    if not tls_data.is_dir() or tls_data.resolve() != tls_data:
        raise Rejected("Cloud Dev requires the retained Caddy TLS data directory.")
    sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    dirty = subprocess.check_output(["git", "status", "--porcelain"], cwd=ROOT, text=True)
    if not re.fullmatch(r"[0-9a-f]{40}", sha) or dirty or cloud.get("sha", sha) != sha:
        raise Rejected("Cloud Dev requires its exact clean release checkout.")
    return sha


def cloud_volume_path(state: dict, resource: str) -> Path:
    if resource == "demo-source-policy":
        return Path("/var/lib/pib-academic-witness") / state["owner"]
    return ROOT.parent / "data" / resource


def check_resources(state: dict, *, create: bool = False) -> None:
    networks = docker("network", "ls", "--format", "{{.Name}}", capture=True).splitlines()
    if state["project"] in networks:
        network = json.loads(docker("network", "inspect", state["project"], capture=True))[0]
        if (network.get("Labels") or {}).get(LABEL) != state["owner"]:
            raise Rejected("Unknown network uses the local project name. No changes made.")
    names = set(docker("volume", "ls", "--format", "{{.Name}}", capture=True).splitlines())
    expected = volume_names(state)
    found = names.intersection(expected)
    if found and found != set(expected):
        raise Rejected(
            "Partial local storage. Preserve volumes and launcher state; no repair was attempted."
        )
    if not found:
        if not create or state["provision"] != "new":
            raise Rejected(
                "Storage missing. Refusing to recreate the database or credential storage."
            )
        if state.get("cloud"):
            paths = [cloud_volume_path(state, resource) for resource in resources(state)]
            if any(path.exists() or path.is_symlink() for path in paths):
                raise Rejected(
                    "Cloud data paths already exist. Refusing to adopt or recreate them."
                )
            for path in paths:
                path.mkdir(mode=0o700, parents=True)
        for resource, name in zip(resources(state), expected, strict=True):
            options = []
            if state.get("cloud"):
                options = [
                    "--opt",
                    "type=none",
                    "--opt",
                    "o=bind",
                    "--opt",
                    f"device={cloud_volume_path(state, resource)}",
                ]
            docker(
                "volume",
                "create",
                "--label",
                f"{LABEL}={state['owner']}",
                *options,
                name,
                capture=True,
            )
    for resource, name in zip(resources(state), expected, strict=True):
        info = json.loads(docker("volume", "inspect", name, capture=True))[0]
        if (info.get("Labels") or {}).get(LABEL) != state["owner"]:
            raise Rejected(f"Volume {name} is not owned by this launcher. No changes made.")
        if state.get("cloud"):
            path = cloud_volume_path(state, resource)
            if (
                info.get("Options") != {"device": str(path), "o": "bind", "type": "none"}
                or path.resolve(strict=True) != path
                or not path.is_dir()
            ):
                raise Rejected(f"Unexpected cloud storage for {resource}. Preserve retained state.")
    if state.get("cloud") and state.get("cloud_initialized"):
        for resource, marker in (
            ("postgres-data", "PG_VERSION"),
            ("scheduler-data", "default-dapr-scheduler-server-0/dapr-0.1/member"),
        ):
            if not (cloud_volume_path(state, resource) / marker).exists():
                raise Rejected(f"Retained cloud storage missing {resource} marker.")
    # Never stop or replace a container outside this installation.
    ids = docker(
        "ps",
        "-aq",
        "--filter",
        f"label=com.docker.compose.project={state['project']}",
        capture=True,
    ).split()
    for identity in ids:
        info = json.loads(docker("inspect", identity, capture=True))[0]
        if info["Config"]["Labels"].get(LABEL) != state["owner"]:
            raise Rejected("Unknown containers use this project. Refusing to modify them.")


def environment(state: dict, *, require_iam: bool = False) -> dict[str, str]:
    # Do not inherit provider keys, AWS sessions, research paths or Compose overrides.
    env = {
        k: v
        for k, v in os.environ.items()
        if not k.startswith(
            (
                "PIB_",
                "AWS_",
                "COMPOSE_",
                "OPENAI_",
                "ANTHROPIC_",
                "EXA_",
                "TAVILY_",
                "PARALLEL_",
                "BRAVE_",
                "PERPLEXITY_",
                "FIRECRAWL_",
                "VITE_",
            )
        )
    }
    env["PIB_LOCAL_POSTGRES_PASSWORD"] = state["password"]
    env["PIB_HTTP_PORT"] = str(state.get("api_port", 8124))
    workbench_owners = "PIB_RESEARCH_WORKBENCH_DEV_OWNERS"
    if state.get("demo") and state["iam"] == "simulated_email" and workbench_owners in os.environ:
        env[workbench_owners] = os.environ[workbench_owners]
        # Owner-only retained excerpts for offline evaluation; never set outside the demo.
        evaluation_excerpts = "PIB_RESEARCH_WORKBENCH_EVALUATION_EXCERPTS"
        if os.environ.get(evaluation_excerpts) == "1":
            env[evaluation_excerpts] = "1"
    # Opt-in research behaviour for the Academic Demo only; the runtime refuses it elsewhere.
    for opt_in in (
        "PIB_RESEARCH_INSPECTION_RETRY_ALLOWANCE",
        "PIB_RESEARCH_ACCESS_CHALLENGE",
        "PIB_RESEARCH_INSPECTION_FIND",
        "PIB_RESEARCH_INSPECTION_HOST_DENIALS",
        "PIB_RESEARCH_QUERY_REFUSAL",
    ):
        if state.get("demo") and os.environ.get(opt_in) == "1":
            env[opt_in] = "1"
    if state["iam"] == "platform":
        for name in (
            "AWS_ACCESS_KEY_ID",
            "AWS_SECRET_ACCESS_KEY",
            "AWS_SESSION_TOKEN",
            "PIB_AWS_CREDENTIAL_EXPIRATION",
        ):
            if require_iam and not os.environ.get(name):
                raise Rejected(
                    f"Platform mode requires {name} from your own authorized DEV workload session. "
                    "See the local development guide."
                )
            if os.environ.get(name):
                env[name] = os.environ[name]
    return env


def overlay(state: dict, args: argparse.Namespace | None = None) -> Path:
    project = state["project"]
    labels = {LABEL: state["owner"]}
    runtime_env = {
        "PIB_DEV_LAUNCHER": "1",
        "PIB_DEV_INSTANCE": state["owner"],
        "PIB_DEV_AUTH": state["iam"],
        "PIB_DEV_PROVIDERS": state["providers"],
        "PIB_ACADEMIC_DEMO": "1" if state.get("demo") else "",
        "PIB_LOCAL_ACCEPTANCE_LEDGER": "",
        "PIB_LOCAL_CONVERSATION_CONFIG": "",
        "PIB_LOCAL_FEEDBACK_CONFIG": "",
        "PIB_RESEARCH_CONFIGURATION": "",
        "PIB_LOCAL_KNOWLEDGE_AUTHORITY": "/local-knowledge/authority.json",
        "PIB_KNOWLEDGE_RESTORE_EPOCH": "",
        "PIB_LOCAL_KNOWLEDGE_POLICY_MODULE": "pib.adapters.model.local_knowledge_privacy",
    }
    authority_directory = STATE / "knowledge-authority"
    # Epoch metadata is not secret; UID 10001 must traverse the read-only bind.
    authority_directory.mkdir(mode=0o755, exist_ok=True)
    mounts = [
        {
            "type": "bind",
            "source": str(authority_directory),
            "target": "/local-knowledge",
            "read_only": True,
        },
        {"type": "bind", "source": str(STATE), "target": "/acceptance", "read_only": True},
        {
            "type": "bind",
            "source": str(STATE),
            "target": "/research-configuration",
            "read_only": True,
        },
    ]
    if state.get("demo"):
        runtime_env.update(
            {
                "PIB_DEMO_DIRECTORY": "/demo",
                "PIB_DEV_INSTALLATION_ID": state["owner"],
                "PIB_LOCAL_KNOWLEDGE_AUTHORITY": "/demo/knowledge/authority.json",
                "PIB_SOURCE_POLICY_WITNESS": "/source-policy-witness",
            }
        )
        if state["providers"] == "live":
            runtime_env.update(
                {
                    "PIB_LOCAL_ACCEPTANCE_LEDGER": "/demo/accounting/model-ledger.json",
                    "PIB_RESEARCH_CONFIGURATION": "/demo/research.json",
                }
            )
        if cloud := state.get("cloud"):
            runtime_env.update(
                PIB_ACADEMIC_CLOUD_ORIGIN=cloud["origin"],
                PIB_ACADEMIC_CLOUD_PROXY=str(ipaddress.ip_network(state["subnet"])[2]),
            )
        mounts.extend(
            [
                {"type": "volume", "source": "demo-state", "target": "/demo"},
                {
                    "type": "volume",
                    "source": "demo-source-policy",
                    "target": "/source-policy-witness",
                    "read_only": True,
                },
            ]
        )
    if state["providers"] == "live" and args is not None and not state.get("demo"):
        if not args.ledger or not (args.financial_binding or args.research_config):
            raise Rejected(
                "--live-providers requires --ledger FILE and --financial-binding FILE "
                "or --research-config FILE on every up. "
                "Selecting a mode grants no spending authority."
            )
        for path, target, setting in (
            (args.financial_binding, "/live/binding.json", True),
            (args.ledger, "/live/ledger.json", False),
            (args.research_config, "/live/research.json", "research"),
        ):
            if path is None:
                continue
            if not path.resolve().is_file():
                raise Rejected(f"Required governed file does not exist: {path}")
            # Accounting uses sibling lock/atomic replacement files: mount directory.
            if not setting:
                mounts.append(
                    {
                        "type": "bind",
                        "source": str(path.resolve().parent),
                        "target": "/live-accounting",
                    }
                )
                runtime_env["PIB_LOCAL_ACCEPTANCE_LEDGER"] = "/live-accounting/" + path.name
            else:
                mounts.append(
                    {
                        "type": "bind",
                        "source": str(path.resolve()),
                        "target": target,
                        "read_only": True,
                    }
                )
                key = (
                    "PIB_RESEARCH_CONFIGURATION"
                    if setting == "research"
                    else "PIB_LOCAL_CONVERSATION_CONFIG"
                )
                runtime_env[key] = target
    services = {
        name: {"labels": labels}
        for name in (
            "postgres",
            "migrate",
            "dapr-placement",
            "dapr-scheduler",
            "pii-runtime-dapr",
            "pii-runtime",
        )
    }
    # Unique image tags avoid replacing the owner's images on rebuild.
    for name in ("migrate", "pii-runtime"):
        services[name]["image"] = project + "-runtime:local"
    for name, suffix in (
        ("dapr-placement", "placement"),
        ("dapr-scheduler", "scheduler"),
        ("pii-runtime-dapr", "sidecar"),
        ("postgres", "postgres"),
    ):
        services[name]["image"] = project + "-" + suffix + ":local"
    services["pii-runtime"].update(
        entrypoint=["python", "-m", "pib.bootstrap.developer_runtime"],
        command=[],
        environment=runtime_env,
        volumes=mounts,
    )
    services["secret-check"] = {
        "image": project + "-runtime:local",
        "pull_policy": "never",
        "labels": labels,
        "entrypoint": ["python", "-m", "pib.bootstrap.developer_secrets"],
        "volumes": ["provider-credentials:/provider-credentials", "provider-key:/provider-key:ro"],
    }
    services["secret-provision"] = {
        "image": project + "-runtime:local",
        "pull_policy": "never",
        "labels": labels,
        "user": "0:0",
        "profiles": ["operator"],
        "entrypoint": ["python", "-m", "pib.bootstrap.provision_secrets"],
        "volumes": ["provider-credentials:/provider-credentials", "provider-key:/provider-key"],
    }
    services["knowledge-setup"] = {
        "image": project + "-runtime:local",
        "pull_policy": "never",
        "labels": labels,
        "profiles": ["operator"],
        "user": "0:0",
        "entrypoint": ["python", "-m", "pib.bootstrap.local_knowledge_setup"],
        "environment": {
            "PIB_POSTGRES_DSN": (
                "postgresql://pii_migrator:${PIB_LOCAL_POSTGRES_PASSWORD}@postgres:5432/pii_dev"
            ),
        },
        "volumes": [
            {"type": "bind", "source": str(authority_directory), "target": "/local-knowledge"},
        ],
    }
    if state.get("demo"):
        services["demo-setup"] = {
            "image": project + "-runtime:local",
            "pull_policy": "never",
            "labels": labels,
            "profiles": ["operator"],
            "user": "0:0",
            "entrypoint": ["python", "-m", "pib.bootstrap.demo_setup"],
            "command": [
                "--installation",
                state["owner"],
                "--budget-usd",
                str(state["demo_budget_usd"]),
                *(["--india-quotation-pilot"] if state.get("demo_india_quotation_pilot") else []),
                *(
                    ["--snapshot-library", state["demo_snapshot_library"]]
                    if state.get("demo_snapshot_library")
                    else []
                ),
            ],
            "environment": {
                **runtime_env,
                "PIB_DEPLOYMENT_ENVIRONMENT": "DEV",
                "PIB_POSTGRES_DSN": "postgresql://pii_migrator:${PIB_LOCAL_POSTGRES_PASSWORD}@postgres:5432/pii_dev",
            },
            "volumes": ["demo-state:/demo", "demo-source-policy:/source-policy-witness"],
        }
    services["web"] = {
        "image": project + "-web:local",
        "build": {"context": str(ROOT / "pib-app")},
        "labels": labels,
        "ports": [f"127.0.0.1:{state.get('web_port', 5174)}:5173"],
        "environment": {
            "PIB_DOCKER_WEB": "1",
            "PIB_API_TARGET": "http://pii-runtime:8000",
            "PIB_AUTH_TARGET": "https://api-dev.suyogjoshi.com"
            if state["iam"] == "platform"
            else "http://pii-runtime:8000",
            "VITE_PIB_LOCAL_AUTH": "1" if state["iam"] in {"synthetic", "simulated_email"} else "0",
            "VITE_PIB_ACADEMIC_DEMO": "1" if state.get("demo") else "0",
            "VITE_PIB_SIMULATED": "1" if state["providers"] == "simulated" else "0",
        },
        "volumes": [
            {
                "type": "bind",
                "source": str(ROOT / "pib-app" / "src"),
                "target": "/app/src",
                "read_only": True,
            },
            {
                "type": "bind",
                "source": str(ROOT / "pib-app" / "vite.config.ts"),
                "target": "/app/vite.config.ts",
                "read_only": True,
            },
        ],
        "depends_on": {"pii-runtime": {"condition": "service_healthy"}},
        "healthcheck": {
            "test": [
                "CMD",
                "node",
                "-e",
                "fetch('http://127.0.0.1:5173').then(r=>process.exit(r.ok?0:1)).catch(()=>process.exit(1))",
            ],
            "interval": "3s",
            "timeout": "3s",
            "retries": 30,
        },
    }
    # Published loopback ports require a normal bridge on Docker Desktop.
    # Simulated no-egress is enforced by composition: no IAM transport, live
    # model, research configuration, inherited keys or financial configuration.
    networks = {"default": {"name": project, "labels": labels}}
    if state.get("subnet"):
        networks["default"]["ipam"] = {"config": [{"subnet": state["subnet"]}]}
    if cloud := state.get("cloud"):
        sha = cloud["sha"]
        subnet = ipaddress.ip_network(state["subnet"])
        # Reserve the static proxy address outside Docker's dynamic allocation range.
        networks["default"]["ipam"]["config"][0]["ip_range"] = str(list(subnet.subnets())[1])
        services["web"] = {
            "image": f"{project}-academic-edge:{sha}-{state['providers']}",
            "build": {
                "context": str(ROOT),
                "dockerfile": "infra/cloud/pib-dev/Dockerfile.frontend",
                "args": {
                    "PIB_FRONTEND_PROFILE": "academic",
                    "PIB_EDGE_CONFIG": "Caddyfile.academic",
                    "SIMULATED": "1" if state["providers"] == "simulated" else "0",
                },
            },
            "environment": {
                "ACADEMIC_HOST": cloud["origin"].removeprefix("https://"),
            },
            "labels": labels,
            "depends_on": {"pii-runtime": {"condition": "service_healthy"}},
            "ports": ["0.0.0.0:443:443"],
            "volumes": [
                {
                    "type": "bind",
                    "source": str(ROOT.parent.parent / "caddy/data"),
                    "target": "/data",
                    "bind": {"create_host_path": False},
                }
            ],
            "tmpfs": ["/config"],
            "networks": {
                "default": {"ipv4_address": runtime_env["PIB_ACADEMIC_CLOUD_PROXY"]},
            },
        }
        for service in services.values():
            if service.get("image", "").endswith(":local"):
                service["image"] = service["image"].removesuffix(":local") + ":" + sha
        services["pii-runtime"]["environment"]["PIB_POSTGRES_POOL_ENABLED"] = "true"
        services["pii-runtime"]["healthcheck"] = {
            "test": [
                "CMD",
                "python",
                "-c",
                "import http.client,json,sys; "
                "c=http.client.HTTPConnection('127.0.0.1',8000,timeout=5); "
                "c.request('GET','/healthz'); r=c.getresponse(); "
                "sys.exit(not (r.status == 200 and all(json.load(r).values())))",
            ],
        }
        for name in (
            "postgres",
            "dapr-placement",
            "dapr-scheduler",
            "pii-runtime-dapr",
            "pii-runtime",
            "web",
        ):
            services[name].update(
                restart="no",
                logging={"driver": "json-file", "options": {"max-size": "10m", "max-file": "3"}},
            )
        for service in services.values():
            service["cap_drop"] = ["NET_RAW", "NET_ADMIN"]
    data = {
        "services": services,
        "networks": networks,
        "volumes": {
            name: {"name": f"{project}-{name}", "external": True} for name in resources(state)
        },
    }
    data["volumes"]["local-config"] = {"name": project + "-unused-config"}
    # Preserve the existing amd64/Python 3.11 wheel lock and pinned Dapr images.
    # Docker Desktop supplies amd64 emulation on Apple Silicon.
    for service in services.values():
        service["platform"] = "linux/amd64"
    path = STATE / "compose.json"
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return path


def compose(state: dict, *args: str, capture: bool = False) -> str:
    return docker(
        "compose",
        "--project-name",
        state["project"],
        "--project-directory",
        str(ROOT),
        "--env-file",
        str(ROOT / ".env.example"),
        "-f",
        str(ROOT / "compose.yaml"),
        "-f",
        str(ROOT / "compose.credentials.yaml"),
        "-f",
        str(STATE / "compose.json"),
        *args,
        capture=capture,
        env=environment(state),
    )


def check_demo_publications(services: dict, *, cloud: bool) -> None:
    for name, service in services.items():
        if service.get("network_mode") == "host":
            raise Rejected("Academic Demo cannot use host networking.")
        for port in service.get("ports", []):
            if port.get("host_ip") in {"127.0.0.1", "::1"}:
                continue
            if (
                cloud
                and name == "web"
                and port.get("host_ip") == "0.0.0.0"
                and str(port.get("published")) == "443"
                and port.get("target") == 443
                and port.get("protocol") == "tcp"
            ):
                continue
            raise Rejected(
                "Academic Demo only publishes loopback ports and its explicit cloud HTTPS edge."
            )


def up(state: dict, args: argparse.Namespace) -> None:
    cloud = state.get("cloud")
    if args.academic_cloud_origin or args.cloud_mount_uuid:
        if (
            state.get("cloud")
            or state["provision"] != "new"
            or not args.demo
            or not args.cloud_mount_uuid
            or not args.subnet
            or not re.fullmatch(
                r"https://[a-z0-9-]+(?:\.[a-z0-9-]+)+", args.academic_cloud_origin or ""
            )
        ):
            raise Rejected(
                "Cloud opt-in requires a new demo, exact HTTPS origin, mount UUID and subnet."
            )
        cloud = {"origin": args.academic_cloud_origin, "mount_uuid": args.cloud_mount_uuid}
        cloud["sha"] = cloud_release(cloud)
    if cloud and (
        args.demo_india_quotation_pilot
        or state.get("demo_india_quotation_pilot")
        or args.demo_snapshot_library not in (None, "t0-v2")
        or state.get("demo_snapshot_library") not in (None, "t0-v2")
    ):
        raise Rejected("Cloud Dev requires its standard snapshot and quotation policy.")
    if (
        cloud
        and docker(
            "ps", "-aq", "--filter", "label=com.docker.compose.project=pib-dev", capture=True
        ).strip()
    ):
        raise Rejected("Retire the legacy pib-dev Compose project before starting Cloud Dev.")
    for key, default in (("web_port", 5174), ("api_port", 8124)):
        selected_port = getattr(args, key, None)
        if selected_port is not None:
            if not 1 <= selected_port <= 65535:
                raise Rejected("Ports must be between 1 and 65535.")
            if state["provision"] != "new" and selected_port != state.get(key, default):
                raise Rejected("Retained installation ports cannot change; use a fresh directory.")
    web_port = args.web_port if args.web_port is not None else state.get("web_port", 5174)
    api_port = args.api_port if args.api_port is not None else state.get("api_port", 8124)
    if web_port == api_port:
        raise Rejected("Web and API ports must differ.")
    demo = bool(args.demo or state.get("demo"))
    if args.demo and not state.get("demo") and state["provision"] != "new":
        raise Rejected(
            "Demo requires a new/empty installation; existing installations are not adopted."
        )
    if demo and (
        args.platform_iam or args.ledger or args.financial_binding or args.research_config
    ):
        raise Rejected(
            "Demo uses its own retained local configuration; "
            "cannot combine Platform or funding files."
        )
    if args.demo_budget_usd is not None and not demo:
        raise Rejected("--demo-budget-usd requires --demo")
    if args.demo_snapshot_library and not demo:
        raise Rejected("--demo-snapshot-library requires --demo")
    if args.demo_india_quotation_pilot and not demo:
        raise Rejected("--demo-india-quotation-pilot requires --demo")
    if (
        args.demo_india_quotation_pilot
        and state["provision"] != "new"
        and not state.get("demo_india_quotation_pilot")
    ):
        raise Rejected("Quotation policy requires a new isolated demo installation.")
    snapshot_choice = args.demo_snapshot_library or state.get("demo_snapshot_library")
    if (
        state.get("demo")
        and args.demo_snapshot_library
        and (
            "demo_snapshot_library" not in state
            or snapshot_choice != state["demo_snapshot_library"]
        )
    ):
        raise Rejected("Retained snapshot selection cannot change; use a new installation.")
    budget = (
        args.demo_budget_usd
        if args.demo_budget_usd is not None
        else state.get("demo_budget_usd", 100)
    )
    if not math.isfinite(budget) or not 4 <= budget <= 1000000:
        raise Rejected("Demo internal budget must be finite and between 4 and 1000000 USD.")
    if state.get("demo") and budget != state["demo_budget_usd"]:
        raise Rejected("Retained demo allowance cannot be replaced or replenished.")
    selected = args.providers or (
        "live"
        if args.live_providers or demo and not state.get("demo")
        else state["providers"]
        if demo
        else "simulated"
    )
    args.live_providers = selected == "live"
    candidate = dict(
        state,
        web_port=web_port,
        api_port=api_port,
        iam="simulated_email" if demo else "platform" if args.platform_iam else "synthetic",
        providers=selected,
        live_selected=bool(state.get("live_selected"))
        or state["providers"] == "live"
        or args.live_providers,
    )
    if demo:
        demo_options = dict(demo=True, demo_budget_usd=budget)
        # Unspecified fresh defaults belong to the initializer. Retained launches
        # without this field keep verifying their stored settings, never a new default.
        if snapshot_choice is not None:
            demo_options["demo_snapshot_library"] = snapshot_choice
        if args.demo_india_quotation_pilot or state.get("demo_india_quotation_pilot"):
            demo_options["demo_india_quotation_pilot"] = True
        state.update(demo_options)
        candidate.update(demo_options)
    if args.subnet:
        try:
            subnet = ipaddress.ip_network(args.subnet)
            if (
                subnet.version != 4
                or subnet.prefixlen > 27
                or not any(
                    subnet.subnet_of(ipaddress.ip_network(block))
                    for block in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")
                )
            ):
                raise ValueError()
        except ValueError as error:
            raise Rejected(
                "Use an unused private IPv4 subnet with at least 32 addresses."
            ) from error
        if (
            state.get("subnet") not in (None, str(subnet))
            or state["provision"] != "new"
            and state.get("subnet") != str(subnet)
        ):
            raise Rejected("Cannot change an existing installation's subnet. Preserve its network.")
        candidate["subnet"] = str(subnet)
    if cloud:
        state.update(cloud=cloud, subnet=candidate["subnet"])
        candidate["cloud"] = cloud
    if demo:
        save(state)  # Persist profile intent before creating any protected volume.
    if not args.live_providers and (args.ledger or args.financial_binding or args.research_config):
        raise Rejected("Financial/research files require explicit --live-providers selection.")
    if args.live_providers and args.financial_binding and not args.platform_iam:
        raise Rejected(
            "v0.1 conversation financial bindings require --platform-iam: synthetic IAM "
            "does not support the live conversation/knowledge composition. "
            "Use your own authorized Platform DEV session; this grants no spending authority."
        )
    environment(candidate, require_iam=True)
    print(
        f"Using launcher-owned {candidate['project']}: "
        f"{candidate['iam']} IAM, {candidate['providers']} providers.",
        flush=True,
    )
    check_resources(state, create=True)
    if state["provision"] != "new" and (candidate["iam"], candidate["providers"]) != (
        state["iam"],
        state["providers"],
    ):
        # Revoke the previous mode before builds/validation can leave it running.
        compose(state, "stop", "pii-runtime", "web")
    overlay(candidate, args)
    config = json.loads(compose(candidate, "config", "--format", "json", capture=True))
    if demo:
        check_demo_publications(config["services"], cloud=bool(cloud))
    build_services = [name for name, service in config["services"].items() if "build" in service]
    if args.build or args.clean_build:
        compose(candidate, "build", *(["--no-cache"] if args.clean_build else []), *build_services)
    else:
        present = set(
            docker("image", "ls", "--format", "{{.Repository}}:{{.Tag}}", capture=True).splitlines()
        )
        missing = [
            name for name in build_services if config["services"][name]["image"] not in present
        ]
        if missing:
            compose(candidate, "build", *missing)
    if args.live_providers and not demo:
        check_live_access(candidate)
    if state["provision"] == "new":
        state["provision"] = "started"
        save(state)  # An interrupted provisioning attempt must never generate a second key.
        compose(candidate, "run", "--rm", "--no-deps", "secret-provision")
        state["provision"] = "ready"
        save(state)
    elif state["provision"] != "ready":
        raise Rejected(
            "Secret provisioning interrupted. Preserve both volumes; automatic retry is forbidden."
        )
    compose(candidate, "run", "--rm", "--no-deps", "secret-check")
    candidate["provision"] = "ready"
    save(candidate)
    if demo:
        compose(candidate, "up", "-d", "--no-build", "--wait", "postgres")
        # --wait accepts a running one-shot container; await migrations' exit
        # before testing whether the protected installation is empty.
        compose(candidate, "run", "--rm", "--no-deps", "migrate")
        compose(candidate, "run", "--rm", "--no-deps", "demo-setup")
        if args.live_providers:
            check_live_access(candidate)
    compose(
        candidate,
        "up",
        "-d",
        "--no-build",
        "--wait",
        "--wait-timeout",
        "180",
        "postgres",
        "migrate",
        "dapr-placement",
        "dapr-scheduler",
        "pii-runtime-dapr",
        "pii-runtime",
        "web",
    )
    if candidate.get("cloud") and not candidate.get("cloud_initialized"):
        candidate["cloud_initialized"] = True
        save(candidate)
    status(candidate)


def prepare_demo_update(state: dict) -> None:
    """Stop serving before the operator proves idle state; never release charges.

    The caller holds installation_lock through this check and source replacement.
    A refusal leaves serving stopped and protected state intact for inspection.
    """
    if not state.get("demo") or state["provision"] != "ready":
        raise Rejected("Only a ready academic demo can be updated by the setup command.")
    check_resources(state)
    compose(state, "stop", "web", "pii-runtime")
    compose(
        state,
        "run",
        "--rm",
        "--no-deps",
        "-T",
        "demo-setup",
        "--installation",
        state["owner"],
        "--budget-usd",
        str(state["demo_budget_usd"]),
        "--check-idle",
    )


def amend_demo(state: dict, option: str, label: str) -> None:
    """Explicit retained-demo amendment; caller holds the installation lock."""
    if not state.get("demo") or state["providers"] != "live":
        raise Rejected(f"{label} requires an existing live-provider Academic Demo.")
    prepare_demo_update(state)
    compose(
        state,
        "run",
        "--rm",
        "--no-deps",
        "-T",
        "demo-setup",
        "--installation",
        state["owner"],
        "--budget-usd",
        str(state["demo_budget_usd"]),
        option,
    )
    compose(
        state,
        "up",
        "-d",
        "--no-build",
        "--no-deps",
        "--wait",
        "--wait-timeout",
        "120",
        "pii-runtime",
        "web",
    )


def enable_web_discovery(state: dict) -> None:
    amend_demo(state, "--enable-web-discovery", "Web discovery")


def enable_research_correction(state: dict) -> None:
    amend_demo(state, "--enable-research-correction", "Research correction")


def select_snapshot_release(state: dict, args: argparse.Namespace) -> None:
    """Installation lock + existing quiesce/idle operator; no source-policy mutation."""
    allowed = {
        "f6e5bf2975016634639d84b0cf24d285e7ff9286fc82994776ceaa913fb5a5c9",
        "fa50e6a72d901d99397f8685c08dc6ee15b030b05891d6f60494e39ae9976e38",
    }
    if (
        not state.get("demo")
        or state.get("iam") != "simulated_email"
        or state.get("demo_snapshot_library") != "t0-rebench-engineering-v1"
        or args.release not in allowed
        or args.expected not in allowed
    ):
        raise Rejected("Select only the exact pair in an opt-in engineering Academic Demo.")
    prepare_demo_update(state)
    compose(
        state,
        "run",
        "--rm",
        "--no-deps",
        "-T",
        "demo-setup",
        "--installation",
        state["owner"],
        "--select-release",
        args.release,
        "--expected-release",
        args.expected,
    )
    # A refusal above deliberately leaves serving stopped; never repair/reselect on failure.
    compose(state, "up", "-d", "--no-build", "--no-deps", "--wait", "pii-runtime", "web")


def check_live_access(state: dict) -> None:
    """Exercise actual bind-mount permissions without modifying governed files."""
    probe = """
import os
import stat
import tempfile
from pathlib import Path
for name in ('PIB_LOCAL_CONVERSATION_CONFIG', 'PIB_RESEARCH_CONFIGURATION',
             'PIB_LOCAL_ACCEPTANCE_LEDGER'):
    value = os.environ.get(name)
    if value:
        with open(value, 'rb') as source:
            source.read(1)
ledger = Path(os.environ['PIB_LOCAL_ACCEPTANCE_LEDGER'])
with ledger.open('r+b'):
    pass
for sibling in (ledger.with_suffix('.dispatch.lock'), ledger.with_suffix('.pending')):
    if sibling.exists():
        with sibling.open('r+b'):
            pass
# A sticky directory may permit new files but forbid replacement of the ledger.
parent = ledger.parent.stat()
if parent.st_mode & stat.S_ISVTX and os.geteuid() not in (parent.st_uid, ledger.stat().st_uid):
    raise PermissionError('Sticky accounting directory forbids ledger replacement')
# Exercise sibling creation, write, rename and removal; preserve original ledger bytes.
paths = []
try:
    for _ in range(2):
        descriptor, name = tempfile.mkstemp(prefix='.pib-access-', dir=ledger.parent)
        paths.append(Path(name))
        with os.fdopen(descriptor, 'wb') as target:
            target.write(b'permission probe')
    paths[0].replace(paths[1])
finally:
    for path in paths:
        path.unlink(missing_ok=True)
"""
    try:
        compose(
            state,
            "run",
            "--rm",
            "--no-deps",
            "--user",
            "10001:10001",
            "--entrypoint",
            "python",
            "pii-runtime",
            "-c",
            probe,
            capture=True,
        )
    except Rejected as error:
        raise Rejected(
            "Live accounting preflight failed for container UID/GID 10001. "
            "Check Docker and grant that identity read access to financial configuration, "
            "read/write access to the ledger and write/search access to its dedicated "
            "directory (including existing sibling lock files). See the Linux preparation "
            "in docs/development/developer-quickstart.md. No permissions were changed."
        ) from error


def status(state: dict) -> None:
    label = "Cloud Dev" if state.get("cloud") else "PIB"
    print(f"{label}: {state['project']} | IAM: {state['iam']} | providers: {state['providers']}")
    browser = (
        state["cloud"]["origin"]
        if state.get("cloud")
        else f"http://127.0.0.1:{state.get('web_port', 5174)}"
    )
    print(
        f"Browser: {browser} | API health: http://127.0.0.1:{state.get('api_port', 8124)}/healthz"
    )
    compose(state, "ps", "--all")


def knowledge_command(state: dict, command: str) -> None:
    if state.get("demo") and command != "knowledge-preflight":
        raise Rejected(
            "Academic demo knowledge authority is managed by the one-time demo initializer. "
            "Preserve retained authority; manual changes need separate review."
        )
    # Use the saved overlay, retaining live mounts and the exact installation.
    # Never regenerate it without the operator's explicit live funding files.
    config = json.loads((STATE / "compose.json").read_text(encoding="utf-8"))
    if "knowledge-setup" not in config.get("services", {}):
        raise Rejected(
            "Knowledge setup is absent from the saved configuration. Run the updated "
            "launcher up --build first, retaining the same IAM/provider flags and governed files."
        )
    if command == "knowledge-preflight":
        compose(
            state,
            "exec",
            "-T",
            "pii-runtime",
            "python",
            "-m",
            "pib.bootstrap.developer_knowledge",
        )
        return
    operation = "initialize" if command == "initialize-knowledge" else "invalidate"
    compose(state, "run", "--rm", "--no-deps", "-T", "knowledge-setup", operation)
    if operation == "initialize":
        print(
            "Knowledge initialized; user consent remains unchanged. Run restart-app "
            "with fresh Platform workload credentials if applicable, then knowledge-preflight."
        )
    else:
        print("Knowledge invalidated. Populated restores remain blocked; do not reinitialize.")


def reset(state: dict) -> None:
    if state.get("live_selected") or state["providers"] == "live":
        raise Rejected(
            "Live configuration has been selected for this installation. Preserve evidence and "
            "accounting; destructive recovery requires separate owner/security review."
        )
    check_resources(state)
    print(
        "DESTRUCTIVE: deletes this launcher's database, evidence, financial records, "
        "workflows AND encrypted store/key."
    )
    print("\n".join(volume_names(state)))
    if (
        input(f"Type RESET {state['project']} to permanently delete these disposable resources: ")
        != f"RESET {state['project']}"
    ):
        raise Rejected("Reset cancelled. Data preserved.")
    check_resources(state)
    # Reject any foreign user of a volume, including stopped containers.
    for name in volume_names(state):
        ids = docker("ps", "-aq", "--filter", f"volume={name}", capture=True).split()
        for identity in ids:
            info = json.loads(docker("inspect", identity, capture=True))[0]
            if info["Config"]["Labels"].get(LABEL) != state["owner"]:
                raise Rejected("A foreign container uses local storage. Reset rejected.")
    compose(state, "down")
    state["provision"] = "resetting"
    save(state)  # Any interrupted/partial Docker deletion prevents automatic reprovisioning.
    # One command, the complete identified recovery boundary. No broad Compose -v/prune.
    docker("volume", "rm", *volume_names(state))
    # The independent marker belongs to this disposable storage boundary too.
    authority_directory = STATE / "knowledge-authority"
    for name in ("authority.json", "authority.pending"):
        (authority_directory / name).unlink(missing_ok=True)
    (STATE / "state.json").unlink()
    (STATE / "compose.json").unlink()
    print("Disposable local installation reset. Existing owner DEV resources were not selected.")


def main() -> int:
    args = parser().parse_args()
    with ExitStack() as stack:
        try:
            if args.command in (
                "up",
                "down",
                "reset-data",
                "initialize-knowledge",
                "invalidate-knowledge",
                "knowledge-preflight",
                "restart-app",
                "enable-web-discovery",
                "enable-research-correction",
                "select-snapshot-release",
            ):
                stack.enter_context(installation_lock())
            if sys.version_info < (3, 11):  # noqa: UP036 - stdlib launcher runs before PIB installation
                raise Rejected(
                    "Python 3.11 or newer is required for the launcher; containers use Python 3.11."
                )
            if not shutil.which("docker"):
                raise Rejected("Install Docker with Compose and start its Linux container engine.")
            if docker("info", "--format", "{{.OSType}}", capture=True).strip() != "linux":
                raise Rejected("Docker must use Linux containers.")
            docker("compose", "version", capture=True)
            state = load(create=args.command == "up")
            if state.get("cloud"):
                cloud_release(state["cloud"])
                if args.command in {
                    "reset-data",
                    "initialize-knowledge",
                    "invalidate-knowledge",
                    "select-snapshot-release",
                    "enable-web-discovery",
                    "enable-research-correction",
                }:
                    raise Rejected("This operation is unavailable through the Cloud Dev launcher.")
            if args.command == "up":
                up(state, args)
            else:
                check_resources(state)
                if args.command == "reset-data":
                    reset(state)
                elif args.command == "status":
                    status(state)
                elif args.command == "logs":
                    compose(state, "logs", "--follow", "--tail", "100")
                elif args.command == "select-snapshot-release":
                    select_snapshot_release(state, args)
                elif args.command == "enable-web-discovery":
                    enable_web_discovery(state)
                elif args.command == "enable-research-correction":
                    enable_research_correction(state)
                elif args.command == "restart-app":
                    environment(state, require_iam=True)
                    compose(
                        state,
                        "up",
                        "-d",
                        "--no-build",
                        "--no-deps",
                        "--force-recreate",
                        "--wait",
                        "--wait-timeout",
                        "120",
                        "pii-runtime",
                    )
                elif args.command in (
                    "initialize-knowledge",
                    "invalidate-knowledge",
                    "knowledge-preflight",
                ):
                    knowledge_command(state, args.command)
                else:
                    compose(state, "down")
            return 0
        except (Rejected, OSError, EOFError) as error:
            print(f"PIB: {error}", file=sys.stderr)
            return 1
        except KeyboardInterrupt:
            return 130


if __name__ == "__main__":
    raise SystemExit(main())
