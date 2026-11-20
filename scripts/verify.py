"""Thin local verification entry point; dependencies must already be installed."""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time
from pathlib import Path
from urllib.error import URLError
from urllib.request import urlopen
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]


def execute(*args: str, web: bool = False) -> None:
    command = list(args)
    if os.name == "nt" and command[0] == "npm":
        command[0] = "npm.cmd"
    print("+ " + " ".join(command), flush=True)
    subprocess.run(command, cwd=ROOT / "web" if web else ROOT, check=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile", choices=("fast", "integration", "full"))
    parser.add_argument("--part", choices=("all", "python", "web"), default="all")
    args = parser.parse_args()
    if args.part != "web" and sys.version_info[:2] != (3, 11):
        parser.error("PIB supports Python 3.11 only; use its virtual environment")
    if args.profile == "fast":
        if args.part in {"all", "python"}:
            for command in (("ruff", "check", "."), ("ruff", "format", "--check", "."), ("mypy",)):
                execute(sys.executable, "-m", *command)
            isolated_root = os.name == "posix" and os.geteuid() != 0
            root_modules = (
                "tests/cloud/test_cloud_state.py",
                "tests/unit/test_developer_launcher_permissions.py",
            )
            execute(
                sys.executable,
                "-m",
                "pytest",
                "tests/unit",
                "tests/evaluation",
                "tests/cloud",
                *(
                    [argument for module in root_modules for argument in ("--ignore", module)]
                    if isolated_root
                    else []
                ),
            )
            if isolated_root:
                # This required partition executes the exact unchanged assertions
                # as real root, rather than skipping or mocking privileged chown.
                execute(sys.executable, "scripts/verify_root_permissions.py")
            execute(
                sys.executable,
                "-m",
                "pib.evaluation",
                "inspect-corpus",
                "--partition",
                "development",
            )
        if args.part in {"all", "web"}:
            execute("npm", "test", web=True)
            execute("npm", "run", "build", web=True)
            execute("npm", "run", "build:admin", web=True)
            execute("npm", "--prefix", "consumer", "test")
            execute("npm", "--prefix", "consumer", "run", "build")
    else:
        if not os.environ.get("PIB_TEST_POSTGRES_DSN") or os.environ.get("PIB_TEST_DAPR") != "1":
            parser.error(
                "integration/full requires an explicitly enabled disposable PostgreSQL/Dapr "
                "environment"
            )
        if args.part != "all":
            parser.error("--part applies only to fast")
        if args.profile == "full":
            for name in ("PIB_TEST_POSTGRES_CONTAINER", "PIB_TEST_DAPRD", "PIB_TEST_DAPRD_PID"):
                if not os.environ.get(name):
                    parser.error(f"full requires {name} to enable all failure-injection tests")
            execute(sys.executable, "scripts/verify.py", "fast")
            execute(sys.executable, "-m", "build")
        execute(sys.executable, "-m", "pytest", "tests/integration", "tests/runtime")
        # The browser boundary uses synthetic owners and fixed models only.
        # Enable consent explicitly so the real-boundary test cannot silently skip.
        os.environ["PIB_CONSENT_TEST_ID"] = "local-ci-" + uuid4().hex
        os.environ["PIB_CONSENT_LOCAL_URL"] = "http://127.0.0.1:18145"
        if args.profile != "full":
            execute("npm", "run", "build", web=True)
            execute("npm", "run", "build:admin", web=True)
        (ROOT / "web/test-results").mkdir(parents=True, exist_ok=True)
        with (ROOT / "web/test-results/consent-server.log").open("w", encoding="utf-8") as log:
            server = subprocess.Popen(
                [sys.executable, "-m", "tests.standard_local_server"],
                cwd=ROOT,
                stdout=log,
                stderr=subprocess.STDOUT,
            )
            try:
                ready = False
                deadline = time.monotonic() + 60
                while server.poll() is None and time.monotonic() < deadline:
                    try:
                        with urlopen(os.environ["PIB_CONSENT_LOCAL_URL"], timeout=1):
                            ready = True
                            break
                    except (URLError, TimeoutError, ConnectionError):
                        time.sleep(0.2)
                if not ready:
                    raise RuntimeError(
                        "Synthetic consent server did not become ready; inspect its log"
                    )
                execute("npm", "run", "test:browser", web=True)
                execute("npm", "run", "test:browser:admin", web=True)
                execute("npm", "--prefix", "consumer", "run", "test:browser")
            finally:
                server.terminate()
                server.wait(timeout=10)


if __name__ == "__main__":
    main()
