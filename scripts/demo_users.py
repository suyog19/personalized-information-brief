"""List/validate offline; seed/verify/reset only the current ready Academic Demo."""

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("list", "validate", "seed", "verify", "reset"))
    parser.add_argument("--seed", action="store_true")
    parser.add_argument(
        "--cohort",
        choices=("primary", "user2-off", "user2-on", "user2-maintenance"),
        default="primary",
    )
    args = parser.parse_args()
    if args.seed != (args.command == "reset"):
        parser.error("Only reset requires --seed")
    if args.command in {"list", "validate"}:
        from pib.demo_fixtures.users import FIXTURE_SHA256, load_fixture

        fixture = load_fixture()
        print(
            json.dumps(
                {
                    "version": fixture.version,
                    "sha256": FIXTURE_SHA256,
                    "users": [u.model_dump(mode="json") for u in fixture.users],
                    "experiments": fixture.experiments,
                },
                indent=2,
            )
        )
        return 0
    import dev

    try:
        with dev.installation_lock():
            state = dev.load(create=False)
            if (
                not state.get("demo")
                or state.get("iam") != "simulated_email"
                or state["provision"] != "ready"
            ):
                raise dev.Rejected(
                    "Current ready Academic Demo required; no initialization/adoption"
                )
            dev.check_resources(state)
            arguments = [
                "exec",
                "-T",
                "pii-runtime",
                "python",
                "-m",
                "pib.bootstrap.demo_users",
                args.command,
                "--cohort",
                args.cohort,
            ]
            if args.seed:
                arguments.append("--seed")
            dev.compose(state, *arguments)
        return 0
    except dev.Rejected as error:
        print(f"REFUSED: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
