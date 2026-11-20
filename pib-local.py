"""Set up and run an isolated PIB academic demo on Windows, macOS or Linux.

Download this file once. Only Git, Python 3.11 and Docker Compose are required.
Application dependencies and protected demo initialization stay in containers.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import re
import shutil
import socket
import stat
import subprocess
import sys
import tempfile
import webbrowser
from contextlib import contextmanager
from pathlib import Path
from urllib.request import HTTPRedirectHandler, ProxyHandler, build_opener

REPOSITORY = "https://github.com/suyog19/personalized-information-brief.git"
VERSION = 1


class SetupError(RuntimeError):
    pass


def parser():
    result = argparse.ArgumentParser(description=__doc__)
    commands = result.add_subparsers(dest="command", required=True)
    for name in (
        "setup",
        "start",
        "stop",
        "status",
        "doctor",
        "update",
        "enable-web-discovery",
        "enable-research-correction",
    ):
        command = commands.add_parser(name)
        command.add_argument("--directory", type=Path, default=Path.home() / "pib-demo")
        if name == "setup":
            command.add_argument("--branch", default="main")
            command.add_argument("--web-port", type=port, default=None)
            command.add_argument("--api-port", type=port, default=None)
            command.add_argument("--providers", choices=("live", "simulated"), default=None)
        if name in ("setup", "start", "update"):
            command.add_argument("--no-open", action="store_true", help="Do not open a browser")
    return result


def port(value):
    try:
        number = int(value)
        if 1 <= number <= 65535:
            return number
    except ValueError:
        pass
    raise argparse.ArgumentTypeError("Port must be between 1 and 65535")


def execute(*arguments, cwd=None):
    """Argument arrays work with spaces on Windows and POSIX; never invoke a shell.

    Captured output may contain Git credentials or Docker configuration. Errors
    deliberately report categories, not raw subprocess output.
    """
    try:
        result = subprocess.run(
            list(arguments),
            cwd=cwd,
            text=True,
            encoding="utf-8",
            errors="replace",
            capture_output=True,
            check=False,
        )
    except OSError:
        raise SetupError(f"Cannot run {arguments[0]}; check installation and PATH.") from None
    if result.returncode:
        operation = arguments[3] if arguments[0] == "git" and arguments[1] == "-C" else arguments[1]
        raise SetupError(
            f"{arguments[0]} {operation} failed. Check access, connectivity and prerequisites; "
            "retained installation data has been preserved."
        )
    return result.stdout.strip()


def git(source, *arguments):
    return execute("git", "-C", str(source), *arguments)


def prerequisites():
    if sys.version_info[:2] != (3, 11):
        raise SetupError("Use Python 3.11: 'py -3.11' on Windows or 'python3.11' on macOS.")
    for binary in ("git", "docker"):
        if not shutil.which(binary):
            raise SetupError(f"Install {binary} and make it available on PATH, then retry.")
    execute("git", "--version")
    try:
        engine = execute("docker", "info", "--format", "{{.OSType}}")
    except SetupError:
        raise SetupError(
            "Docker is unavailable. Start Docker Desktop, select Linux containers, "
            "and check that your account can access its engine."
        ) from None
    if engine != "linux":
        raise SetupError("Start Docker Desktop with its Linux container engine.")
    # The Compose CLI plugin (v2 command syntax) continued numbering past 2.x.
    version = re.match(r"v?(\d+)\.", execute("docker", "compose", "version", "--short"))
    if not version or int(version.group(1)) < 2:
        raise SetupError("Docker Compose v2 or newer is required; update Docker Desktop.")


@contextmanager
def installation_lock(directory):
    """Stable OS lock outside the checkout, including during source updates."""
    descriptor = os.open(directory / "operation.lock", os.O_CREAT | os.O_RDWR, 0o600)
    with os.fdopen(descriptor, "r+b", buffering=0) as stream:
        if os.name == "nt":
            import msvcrt

            def acquire():
                msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)

            def release():
                msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl

            def acquire():
                fcntl.flock(stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)

            def release():
                fcntl.flock(stream.fileno(), fcntl.LOCK_UN)

        try:
            acquire()
        except OSError:
            raise SetupError(
                "Installation is busy. Wait and retry; never delete operation.lock."
            ) from None
        try:
            yield
        finally:
            release()


def save(directory, record):
    descriptor, name = tempfile.mkstemp(prefix="installation-", suffix=".tmp", dir=directory)
    with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(record, indent=2) + "\n")
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(name, directory / "installation.json")


def read(directory):
    try:
        record = json.loads((directory / "installation.json").read_text(encoding="utf-8"))
        if (
            record["version"] != VERSION
            or record["directory"] != str(directory)
            or record["repository"] != REPOSITORY
            or record["profile"] != "academic-demo-v1"
            or record["phase"] not in ("preparing", "ready", "updating")
            or not isinstance(record["branch"], str)
            or record["providers"] not in ("live", "simulated")
            or any(
                type(record[k]) is not int or not 1 <= record[k] <= 65535
                for k in ("web_port", "api_port")
            )
            or record["web_port"] == record["api_port"]
            or any(
                record[k] is not None and not re.fullmatch(r"[a-f0-9]{40,64}", record[k])
                for k in ("revision", "built_revision")
            )
        ):
            raise ValueError()
        return record
    except (OSError, ValueError, KeyError, TypeError):
        raise SetupError(
            "Missing or invalid installation.json. Preserve the directory and Docker volumes; "
            "automatic adoption/recreation is forbidden."
        ) from None


def validate_paths(directory):
    # Resolve only after rejecting symlinks in the installation/replaceable ancestors.
    for path in (directory, *directory.parents):
        if linked(path):
            raise SetupError(
                "Use a local installation directory without symbolic links or junctions."
            )
    for relative in (
        "source",
        "installation.json",
        "operation.lock",
        "source/.git",
        "source/local-dev-private",
        "source/local-dev-private/launcher",
    ):
        path = directory / relative
        if linked(path):
            raise SetupError(
                "Linked installation state is unsupported; preserve it for inspection."
            )


def linked(path):
    if path.is_symlink():
        return True
    try:
        # Path.is_junction is absent in host Python 3.11. Windows exposes all
        # reparse points (including junctions) through lstat instead.
        attributes = getattr(path.lstat(), "st_file_attributes", 0)
        return bool(attributes & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0))
    except FileNotFoundError:
        return False


def new_record(directory, args):
    web_port, api_port = args.web_port or 5174, args.api_port or 8124
    if web_port == api_port:
        raise SetupError("Web and API ports must differ.")
    return dict(
        version=VERSION,
        directory=str(directory),
        repository=REPOSITORY,
        profile="academic-demo-v1",
        branch=args.branch,
        revision=None,
        built_revision=None,
        web_port=web_port,
        api_port=api_port,
        providers=args.providers or "live",
        phase="preparing",
    )


def check_branch(branch):
    if not branch or branch.startswith("-"):
        raise SetupError("Specify a remote branch name, for example main or feat/example.")
    execute("git", "check-ref-format", "refs/heads/" + branch)


def fetch(source, branch):
    print(f"Resolving {branch} from the PIB repository...", flush=True)
    reference = f"refs/remotes/origin/{branch}"
    git(source, "fetch", "--no-tags", "origin", f"+refs/heads/{branch}:{reference}")
    return git(source, "rev-parse", "--verify", reference + "^{commit}")


def verify_source(source, record):
    if git(source, "remote", "get-url", "origin") != REPOSITORY:
        raise SetupError("Managed source origin changed; refusing to modify this checkout.")
    if git(source, "status", "--porcelain", "--untracked-files=normal"):
        raise SetupError("Managed checkout has local changes. Preserve them before setup/update.")
    if record["revision"] and git(source, "rev-parse", "HEAD") != record["revision"]:
        raise SetupError("Managed checkout revision changed outside the bootstrap; preserve it.")


def prepare_source(directory, record):
    source = directory / "source"
    if record["revision"] is not None:
        verify_source(source, record)
        return source
    if not (source / ".git").exists():
        if source.exists() and any(source.iterdir()):
            raise SetupError(
                "Incomplete source directory is not empty; preserve it for inspection."
            )
        execute("git", "init", str(source))
        # Docker bind-mounted shell scripts must retain LF on Windows too.
        git(source, "config", "core.autocrlf", "false")
        git(source, "remote", "add", "origin", REPOSITORY)
    verify_source(source, record)
    revision = fetch(source, record["branch"])
    git(source, "checkout", "--detach", revision)
    record["revision"] = revision
    save(directory, record)
    return source


def launcher(source):
    path = source / "dev.py"
    if not path.is_file() or not (source / "src/pib/bootstrap/demo_setup.py").is_file():
        raise SetupError("Selected branch lacks Academic Demo Mode; select a compatible branch.")
    spec = importlib.util.spec_from_file_location("pib_managed_launcher", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    if not hasattr(module, "prepare_demo_update"):
        raise SetupError(
            "Selected revision lacks this setup interface. Use an updated main branch."
        )
    return module


def check_ports(module, state, record):
    owned = set()
    if state["provision"] != "new":
        module.check_resources(state)
        ids = module.docker(
            "ps",
            "-q",
            "--filter",
            f"label=com.docker.compose.project={state['project']}",
            capture=True,
        ).split()
        if ids:
            for container in json.loads(module.docker("inspect", *ids, capture=True)):
                for bindings in container["NetworkSettings"]["Ports"].values():
                    for binding in bindings or []:
                        if binding["HostIp"] == "127.0.0.1":
                            owned.add(int(binding["HostPort"]))
    for key in ("web_port", "api_port"):
        number = record[key]
        if number in owned:
            continue
        with socket.socket() as probe:
            # SO_REUSEADDR would mask conflicts on Windows; use exclusive binding.
            if os.name == "nt":
                probe.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
            try:
                probe.bind(("127.0.0.1", number))
            except OSError:
                raise SetupError(
                    f"Port {number} is occupied. Stop its owner or choose another installation "
                    "with --web-port and --api-port; no unrelated process was stopped."
                ) from None


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def readiness(module, state, record):
    # Ignore host proxies and refuse redirects: only the local installation is probed.
    opener = build_opener(ProxyHandler({}), NoRedirect())
    for number, path in ((record["api_port"], "/healthz"), (record["web_port"], "/")):
        try:
            with opener.open(f"http://127.0.0.1:{number}{path}", timeout=10) as response:
                if response.status != 200:
                    raise OSError()
        except OSError:
            raise SetupError(
                "Local HTTP readiness failed. Use status/doctor; stores are preserved."
            ) from None
    module.knowledge_command(state, "knowledge-preflight")
    summary = module.compose(
        state,
        "run",
        "--rm",
        "--no-deps",
        "-T",
        "secret-check",
        "--summary",
        capture=True,
    )
    try:
        key_present = json.loads(summary)["openai_configured"]
        if type(key_present) is not bool:
            raise ValueError()
    except (ValueError, KeyError, TypeError):
        raise SetupError(
            "Credential readiness summary unavailable; no provider call was made."
        ) from None
    print(f"\nPIB demo is running\nSource: {record['branch']} @ {record['revision']}")
    print(f"Open: http://127.0.0.1:{record['web_port']}")
    print("Demo policies and retained authority: verified; user settings preserved.")
    if state["providers"] == "simulated":
        print("Providers: simulated; AI execution unavailable.")
    print("OpenAI key: " + ("stored; validity/credit unverified" if key_present else "required"))
    print("Sign in with an email. Add your own funded key in Administration if needed.")
    print("Local demo: unverified email/Admin access; use localhost and throwaway data only.")
    print("Startup made no provider calls. Internal USD100 allowance is not provider credit.")


def start(directory, source, record, *, create, open_browser):
    module = launcher(source)
    try:
        with module.installation_lock():
            state = module.load(create=create)
            if state["provision"] != "new" and not state.get("demo"):
                raise SetupError(
                    "Managed checkout contains a non-demo installation; refusing adoption."
                )
            check_ports(module, state, record)
            arguments = [
                "up",
                "--demo",
                "--web-port",
                str(record["web_port"]),
                "--api-port",
                str(record["api_port"]),
            ]
            if state["provision"] == "new":
                arguments += ["--providers", record["providers"]]
            if record["built_revision"] != record["revision"]:
                arguments.append("--build")
            print("Preparing containers and verifying the demo installation...", flush=True)
            module.up(state, module.parser().parse_args(arguments))
            record.update(built_revision=record["revision"], phase="ready")
            save(directory, record)
            readiness(module, module.load(create=False), record)
    except module.Rejected as error:
        raise SetupError(str(error)) from None
    if open_browser:
        try:
            webbrowser.open(f"http://127.0.0.1:{record['web_port']}")
        except webbrowser.Error:
            print("Browser could not be opened; use the URL above.")


def update(directory, source, record):
    revision = fetch(source, record["branch"])
    if revision == record["revision"]:
        print("Already at the latest branch revision.")
        return
    # A force-pushed branch or downgrade cannot silently reinterpret retained state.
    git(source, "merge-base", "--is-ancestor", record["revision"], revision)
    old_module = launcher(source)
    try:
        with old_module.installation_lock():
            state = old_module.load(create=False)
            old_module.prepare_demo_update(state)
            record["phase"] = "updating"
            save(directory, record)
            git(source, "checkout", "--detach", revision)
            record["revision"] = revision
            # The new launcher is checked before attempting any new startup/migration.
            launcher(source)
            record["phase"] = "ready"
            save(directory, record)
    except old_module.Rejected as error:
        raise SetupError(str(error)) from None


def operate(directory, source, record, command):
    module = launcher(source)
    try:
        with module.installation_lock():
            state = module.load(create=False)
            if not state.get("demo"):
                raise SetupError("This is not a demo installation; refusing to operate on it.")
            module.check_resources(state)
            if command == "stop":
                module.compose(state, "down")
                print("Demo stopped. All data, credentials and accounting retained.")
            elif command == "status":
                print(f"Source: {record['branch']} @ {record['revision']}")
                print(f"Build: {record['built_revision']} | phase: {record['phase']}")
                module.status(state)
            elif command == "enable-web-discovery":
                if record["built_revision"] != record["revision"] or not hasattr(
                    module, "enable_web_discovery"
                ):
                    raise SetupError("Update/start the managed demo before enabling web discovery.")
                module.enable_web_discovery(state)
                readiness(module, state, record)
            elif command == "enable-research-correction":
                if record["built_revision"] != record["revision"] or not hasattr(
                    module, "enable_research_correction"
                ):
                    raise SetupError(
                        "Update/start the managed demo before enabling Research correction."
                    )
                module.enable_research_correction(state)
                readiness(module, state, record)
            else:
                # Verify retained authority without creating/migrating/refilling anything.
                module.compose(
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
                    "--check-only",
                )
                readiness(module, state, record)
    except module.Rejected as error:
        raise SetupError(str(error)) from None


def main(argv=None):
    args = parser().parse_args(argv)
    try:
        prerequisites()
        directory = args.directory.expanduser().absolute()
        validate_paths(directory)
        directory = directory.resolve()
        if args.command == "setup":
            check_branch(args.branch)
            if directory.exists() and not (directory / "installation.json").is_file():
                if any(directory.iterdir()):
                    raise SetupError(
                        "Target is not an empty managed directory. Choose --directory."
                    )
            directory.mkdir(parents=True, exist_ok=True)
        elif not directory.is_dir():
            raise SetupError("No managed installation. Run setup first.")
        with installation_lock(directory):
            if args.command == "setup":
                if (directory / "installation.json").exists():
                    record = read(directory)
                    if args.branch != record["branch"]:
                        raise SetupError(
                            "Branch differs from this installation. Use another --directory."
                        )
                    for argument, key in (
                        (args.web_port, "web_port"),
                        (args.api_port, "api_port"),
                        (args.providers, "providers"),
                    ):
                        if argument is not None and argument != record[key]:
                            raise SetupError(
                                "Retained setup options differ; use a separate installation."
                            )
                else:
                    record = new_record(directory, args)
                    save(directory, record)
                if record["phase"] == "updating":
                    raise SetupError(
                        "Interrupted update: preserve source/state for inspection; no repair."
                    )
                source = prepare_source(directory, record)
                start(directory, source, record, create=True, open_browser=not args.no_open)
            else:
                record = read(directory)
                source = directory / "source"
                verify_source(source, record)
                if args.command in ("start", "update"):
                    if record["phase"] == "updating":
                        raise SetupError(
                            "Interrupted update: preserve source/state for inspection; no repair."
                        )
                    if args.command == "update":
                        update(directory, source, record)
                    start(directory, source, record, create=False, open_browser=not args.no_open)
                else:
                    operate(directory, source, record, args.command)
        return 0
    except (SetupError, OSError) as error:
        print(f"PIB setup: {error}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("Interrupted. Retained state preserved; no automatic cleanup.", file=sys.stderr)
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
