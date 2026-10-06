"""Corpus inspection only. Semantic run command arrives with the real Agent."""

import argparse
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
    args = parser.parse_args()
    try:
        scenarios = load_corpus(
            args.corpus, Partition(args.partition.upper()), allow_holdout=args.allow_holdout
        )
    except (ValueError, OSError) as error:
        parser.error(str(error))
    print(json.dumps({"partition": args.partition.upper(), "scenario_count": len(scenarios)}))


if __name__ == "__main__":
    main()
