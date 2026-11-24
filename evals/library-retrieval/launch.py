"""Run the retrieval evaluation in disposable containers (no model or provider calls).

Starts a throwaway pgvector PostgreSQL on a private Docker network, then runs run.py
inside a PIB runtime image, which carries the pinned embedding model. This
checkout's source is mounted read-only, so the code being measured is the code
here, not the code the image was built from. Nothing touches a demo or DEV
installation, and both containers and the network are removed afterwards.

    python3.11 evals/library-retrieval/launch.py --label baseline
    python3.11 evals/library-retrieval/launch.py --label baseline \
        --partition holdout --confirm-holdout
"""

import argparse
import subprocess
import sys
import time
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
POSTGRES_IMAGE = "pii-postgres:local-dev"


def docker(*args: str, capture: bool = False) -> str:
    result = subprocess.run(["docker", *args], check=True, text=True, capture_output=capture)
    return result.stdout.strip() if capture else ""


def runtime_image(explicit: str | None) -> str:
    if explicit:
        return explicit
    images = docker(
        "image", "ls", "--format", "{{.Repository}}:{{.Tag}}", capture=True
    ).splitlines()
    found = [i for i in images if i.endswith("-runtime:local")]
    if not found:
        raise SystemExit(
            "No PIB runtime image found. Build one with `python3.11 dev.py up --demo "
            "--providers simulated --build`, or pass --runtime-image."
        )
    return found[0]


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--label", required=True)
    parser.add_argument("--partition", choices=("development", "holdout"), default="development")
    parser.add_argument("--confirm-holdout", action="store_true")
    parser.add_argument(
        "--local", action="store_true", help="Include evals/library-retrieval/local/ (git-ignored)"
    )
    parser.add_argument("--runtime-image")
    args = parser.parse_args()
    image = runtime_image(args.runtime_image)
    docker("build", "--quiet", "-t", POSTGRES_IMAGE, str(ROOT / "infra" / "postgres"), capture=True)
    tag = uuid.uuid4().hex[:10]
    network, database = f"pib-retrieval-eval-{tag}", f"pib-retrieval-eval-pg-{tag}"
    docker("network", "create", "--internal", network, capture=True)
    try:
        docker(
            "run",
            "-d",
            "--name",
            database,
            "--network",
            network,
            "--network-alias",
            "pg",
            "--label",
            "pib.task=retrieval-eval",
            "-e",
            "POSTGRES_PASSWORD=pib-eval",
            "-e",
            "POSTGRES_DB=pib",
            POSTGRES_IMAGE,
            capture=True,
        )
        for _ in range(60):
            probe = subprocess.run(
                [
                    "docker",
                    "exec",
                    database,
                    "psql",
                    "-U",
                    "postgres",
                    "-d",
                    "pib",
                    "-Atqc",
                    "SELECT 1",
                ],
                capture_output=True,
                text=True,
            )
            if probe.stdout.strip() == "1":
                break
            time.sleep(1)
        else:
            raise SystemExit("Disposable PostgreSQL did not become ready.")
        # Mirror the TEST cluster roles (scripts/start_runtime_tests.sh): migrations
        # grant to pii_app; pii_migrator exists without rights or members.
        for statement in (
            "CREATE ROLE pii_app LOGIN PASSWORD 'pib-eval' NOSUPERUSER NOCREATEDB NOCREATEROLE "
            "NOREPLICATION NOBYPASSRLS",
            "CREATE ROLE pii_migrator NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION "
            "NOBYPASSRLS",
        ):
            docker(
                "exec",
                database,
                "psql",
                "-U",
                "postgres",
                "-d",
                "pib",
                "-v",
                "ON_ERROR_STOP=1",
                "-c",
                statement,
                capture=True,
            )
        (HERE / "results").mkdir(exist_ok=True)
        command = [
            "python",
            "/work/evals/library-retrieval/run.py",
            "--dsn",
            "postgresql://postgres:pib-eval@pg:5432/pib",
            "--label",
            args.label,
            "--partition",
            args.partition,
            "--out",
            "/results",
        ]
        if args.confirm_holdout:
            command.append("--confirm-holdout")
        if args.local:
            command += ["--local", "/work/evals/library-retrieval/local"]
        code = subprocess.run(
            [
                "docker",
                "run",
                "--rm",
                "--network",
                network,
                "-v",
                f"{ROOT}:/work:ro",
                "-v",
                f"{HERE / 'results'}:/results",
                "-e",
                "PYTHONPATH=/work/src:/work",
                "-e",
                "PYTHONDONTWRITEBYTECODE=1",
                "-w",
                "/work",
                "--entrypoint",
                "",
                image,
                *command,
            ]
        ).returncode
    finally:
        subprocess.run(["docker", "rm", "-fv", database], capture_output=True)
        subprocess.run(["docker", "network", "rm", network], capture_output=True)
    sys.exit(code)


if __name__ == "__main__":
    main()
