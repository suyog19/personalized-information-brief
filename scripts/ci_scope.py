"""Conservative CI routing. Unknown paths and shared boundaries receive integration."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
from pathlib import Path


def classify(paths: list[str]) -> dict[str, bool]:
    scope = dict(python=False, web=False, integration=False)
    for path in paths:
        # Only known prose/assets are exempt. Contract/architecture changes can
        # affect every boundary even when their file extension is Markdown.
        if path.startswith(("docs/contracts/", "docs/architecture/", "docs/security/")):
            scope.update(python=True, web=True, integration=True)
        elif path in {"README.md", "CONTRIBUTING.md", "AGENTS.md", "LICENSE"} or (
            path.startswith(("docs/", "archive/")) and path.endswith((".md", ".png", ".svg"))
        ):
            continue
        elif path.startswith("pib-app/"):
            scope.update(web=True, integration=True)
        else:
            # Includes source, tests, prompts, schemas, migrations, infra, CI,
            # dependency metadata and unknown/new top-level directories.
            scope.update(python=True, web=True, integration=True)
    return scope


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base")
    parser.add_argument("--head", default="HEAD")
    parser.add_argument(
        "--profile", choices=("AUTO", "FAST", "INTEGRATION", "FULL"), default="AUTO"
    )
    args = parser.parse_args()
    if args.profile == "AUTO":
        if not args.base:
            parser.error("AUTO requires --base")
        raw = subprocess.check_output(
            ["git", "diff", "--name-only", "--no-renames", "-z", f"{args.base}...{args.head}"]
        )
        scope = classify([p.decode("utf-8") for p in raw.split(b"\0") if p])
    else:
        scope = dict(python=True, web=True, integration=args.profile != "FAST")
    values = {key: str(value).lower() for key, value in scope.items()}
    values["full"] = str(args.profile == "FULL").lower()
    print(json.dumps(values, indent=2))
    if output := os.environ.get("GITHUB_OUTPUT"):
        with Path(output).open("a", encoding="utf-8") as stream:
            stream.writelines(f"{key}={value}\n" for key, value in values.items())


if __name__ == "__main__":
    main()
