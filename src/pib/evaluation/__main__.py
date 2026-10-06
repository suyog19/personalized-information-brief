"""Development observations, schema acceptance and partition-safe inspection."""

import argparse
import asyncio
import json

from pib.bootstrap.settings import Settings
from pib.evaluation.corpus import Partition, load_corpus


def main() -> None:
    settings = Settings.from_environment()
    parser = argparse.ArgumentParser(description=__doc__)
    subcommands = parser.add_subparsers(dest="command", required=True)
    inspect = subcommands.add_parser("inspect-corpus")
    inspect.add_argument("--corpus", type=type(settings.corpus_path), default=settings.corpus_path)
    inspect.add_argument(
        "--partition", choices=[p.value.lower() for p in Partition], default="development"
    )
    inspect.add_argument("--allow-holdout", action="store_true")
    run = subcommands.add_parser("run-agent", help="real model, selected Development only")
    run.add_argument("--scenario", action="append", required=True)
    run.add_argument("--output", type=type(settings.corpus_path), required=True)
    acceptance = subcommands.add_parser("check-schemas", help="real provider acceptance checks")
    acceptance.add_argument("--output", type=type(settings.corpus_path), required=True)
    args = parser.parse_args()
    try:
        if args.command != "inspect-corpus":
            from pib.evaluation.semantic_smoke import check_schemas, run_scenarios

            if args.command == "run-agent":
                asyncio.run(run_scenarios(settings, args.scenario, args.output))
            else:
                asyncio.run(check_schemas(settings, args.output))
            return
        scenarios = load_corpus(
            args.corpus, Partition(args.partition.upper()), allow_holdout=args.allow_holdout
        )
    except (ValueError, OSError) as error:
        parser.error(str(error))
    print(json.dumps({"partition": args.partition.upper(), "scenario_count": len(scenarios)}))


if __name__ == "__main__":
    main()
