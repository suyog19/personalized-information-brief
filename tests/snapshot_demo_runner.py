"""Fresh unpaid Academic Demo witness using dev.py unchanged startup orchestration.

python -m tests.snapshot_demo_runner --api-port 18174 --web-port 15174
Preserves the new installation and all receipts; stops only its own test services.
"""

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from uuid import uuid4

import dev


def fixture_overlay(path: Path) -> None:
    """Only provider transports change. No source grants/configuration are seeded."""
    value = json.loads(path.read_text(encoding="utf-8"))
    runtime = value["services"]["pii-runtime"]
    runtime["entrypoint"] = ["python", "-m", "tests.academic_demo_fixture"]
    runtime["volumes"].append(
        {
            "type": "bind",
            "source": str(dev.ROOT / "tests"),
            "target": "/app/tests",
            "read_only": True,
        }
    )
    path.write_text(json.dumps(value, indent=2), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--api-port", type=int, default=18174)
    parser.add_argument("--web-port", type=int, default=15174)
    parser.add_argument("--run-id", help="Explicit retained TEST UUID; launcher guards still apply")
    parser.add_argument("--users", action="store_true", help="Combined #193 cohort acceptance")
    parser.add_argument(
        "--t0", action="store_true", help="Reviewed eligible #194 partial T0 bundle"
    )
    parser.add_argument("--library", choices=("pilot-v1", "t0-v1", "t0-v2"))
    parser.add_argument(
        "--keep-serving",
        action="store_true",
        help="Keep this TEST project for browser verification",
    )
    args = parser.parse_args()
    if args.t0 and args.library:
        parser.error("Use --library or legacy --t0, not both")
    library_choice = "t0-v1" if args.t0 else args.library
    identity = args.run_id or uuid4().hex
    if not re.fullmatch(r"[a-f0-9]{32}", identity):
        parser.error("run-id must be an existing TEST UUID")
    dev.STATE = dev.ROOT / "local-dev-private" / "snapshot-pilot" / identity
    dev.project_name = lambda: "pib-snapshot-test-" + identity[:12]
    ordinary_overlay = dev.overlay

    def overlay(state, options=None):
        path = ordinary_overlay(state, options)
        fixture_overlay(path)
        return path

    dev.overlay = overlay
    sys.argv = [
        "dev.py",
        "up",
        "--demo",
        "--providers",
        "live",
        "--api-port",
        str(args.api_port),
        "--web-port",
        str(args.web_port),
        *(["--demo-snapshot-library", library_choice] if library_choice else []),
    ]
    # The UUID directory starts empty; no retained installations are adopted.
    result = dev.main()
    if result:
        return result
    state = dev.load(create=False)
    try:
        if args.users:
            from urllib.request import urlopen

            from scripts.demo_users import main as demo_users

            def counters():
                with urlopen(
                    f"http://127.0.0.1:{args.api_port}/__academic_demo_fixture"
                ) as response:
                    return json.load(response)

            before_seed = counters()

            for command in ("seed", "verify", "seed"):
                sys.argv = ["demo_users.py", command]
                if demo_users():
                    return 1
            if counters() != before_seed:
                raise AssertionError("Seeding dispatched a model/source provider")
        return subprocess.run(
            [
                sys.executable,
                "-m",
                "pytest",
                "tests/integration/test_snapshot_demo_journey.py",
                *(["tests/integration/test_demo_users_journey.py"] if args.users else []),
                "-q",
                "--tb=short",
                "-p",
                "no:cacheprovider",
            ],
            cwd=dev.ROOT,
            env={
                **os.environ,
                "PIB_TEST_ACADEMIC_DEMO_URL": f"http://127.0.0.1:{args.api_port}",
                "PIB_TEST_DEMO_RESTART_CONTAINER": state["project"] + "-pii-runtime-1",
                "PIB_TEST_DEMO_USERS": "1" if args.users else "",
                "PIB_TEST_SNAPSHOT_T0": "" if library_choice == "pilot-v1" else "1",
                "PIB_TEST_SNAPSHOT_LIBRARY": library_choice or "t0-v2",
            },
            check=False,
        ).returncode
    finally:
        if not args.keep_serving:
            dev.compose(state, "stop")
        print(f"Preserved isolated TEST installation and receipts: {dev.STATE}")


if __name__ == "__main__":
    raise SystemExit(main())
