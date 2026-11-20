"""Required root-only FAST partition in a disposable, networkless Linux container."""

import hashlib
import subprocess
from pathlib import Path
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
MODULES = ("tests/cloud/test_cloud_state.py", "tests/unit/test_developer_launcher_permissions.py")


def main() -> None:
    dockerfile = ROOT / "tests/cloud/Dockerfile.permissions"
    image = "pib-root-permissions:" + hashlib.sha256(dockerfile.read_bytes()).hexdigest()[:16]
    subprocess.run(["docker", "build", "-f", str(dockerfile), "-t", image, str(ROOT)], check=True)
    subprocess.run(
        [
            "docker",
            "run",
            "--rm",
            "--name",
            "pib-root-permissions-" + uuid4().hex,
            "--label",
            "pib.root-permissions-test=disposable",
            "--network",
            "none",
            "--read-only",
            "--cap-drop",
            "ALL",
            "--cap-add",
            "CHOWN",
            "--cap-add",
            "SETUID",
            "--cap-add",
            "SETGID",
            "--cap-add",
            "DAC_OVERRIDE",
            "--cap-add",
            "FOWNER",
            "--tmpfs",
            "/tmp:rw,nosuid,nodev,size=32m",
            "--mount",
            f"type=bind,src={ROOT},dst=/workspace,readonly",
            image,
            *MODULES,
            "-q",
            "-p",
            "no:cacheprovider",
        ],
        check=True,
    )


if __name__ == "__main__":
    main()
