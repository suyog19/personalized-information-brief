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
    grader_acceptance = subcommands.add_parser("check-grader-schema")
    grader_acceptance.add_argument("--model", default=settings.model)
    grader_acceptance.add_argument("--output", type=type(settings.corpus_path), required=True)
    baseline = subcommands.add_parser("run", help="complete real-model Development evaluator")
    baseline.add_argument(
        "--partition", choices=["development", "validation"], default="development"
    )
    baseline.add_argument("--corpus", type=type(settings.corpus_path), default=settings.corpus_path)
    baseline.add_argument("--scenario", action="append")
    baseline.add_argument("--trials", type=int, default=1)
    baseline.add_argument("--agent-model", default=settings.model)
    baseline.add_argument("--grader-model", default=settings.model)
    baseline.add_argument("--agent-provider", default=settings.model_provider)
    baseline.add_argument("--grader-provider", default=settings.model_provider)
    baseline.add_argument("--grader-concurrency", type=int, default=4)
    baseline.add_argument("--intent-prompt", choices=("v0.13", "v0.14"), default="v0.13")
    baseline.add_argument("--output", type=type(settings.corpus_path), required=True)
    packet = subcommands.add_parser("calibration-packet")
    packet.add_argument("--run", type=type(settings.corpus_path), required=True)
    packet.add_argument("--output", type=type(settings.corpus_path), required=True)
    packet.add_argument("--size", type=int, default=12)
    adjudicate = subcommands.add_parser("adjudicate")
    adjudicate.add_argument("--run", type=type(settings.corpus_path), required=True)
    adjudicate.add_argument("--labels", type=type(settings.corpus_path), required=True)
    adjudicate.add_argument("--output", type=type(settings.corpus_path), required=True)
    regrade = subcommands.add_parser("regrade", help="real graders on frozen Development evidence")
    regrade.add_argument("--run", type=type(settings.corpus_path), required=True)
    regrade.add_argument("--selection", type=type(settings.corpus_path), required=True)
    regrade.add_argument("--output", type=type(settings.corpus_path), required=True)
    regrade.add_argument("--model", default=settings.model)
    regrade.add_argument("--grader-concurrency", type=int, default=4)
    args = parser.parse_args()
    try:
        if args.command == "regrade":
            from pib.evaluation.regrade import regrade as regrade_evidence

            grader_settings = Settings.model_validate(
                {**settings.model_dump(), "model": args.model}
            )
            asyncio.run(
                regrade_evidence(
                    args.run,
                    args.selection,
                    args.output,
                    grader_settings,
                    concurrency=args.grader_concurrency,
                )
            )
            return
        if args.command == "check-grader-schema":
            from pib.evaluation.graders.acceptance import check_grader_schema

            grader_settings = Settings.model_validate(
                {**settings.model_dump(), "model": args.model}
            )
            asyncio.run(check_grader_schema(grader_settings, args.output))
            return
        if args.command == "run":
            from pib.evaluation.harness import run as run_evaluation

            agent_settings = Settings.model_validate(
                {
                    **settings.model_dump(),
                    "model": args.agent_model,
                    "model_provider": args.agent_provider,
                    "corpus_path": args.corpus,
                }
            )
            grader_settings = Settings.model_validate(
                {
                    **settings.model_dump(),
                    "model": args.grader_model,
                    "model_provider": args.grader_provider,
                }
            )
            asyncio.run(
                run_evaluation(
                    agent_settings,
                    grader_settings,
                    args.output,
                    ids=args.scenario,
                    trials=args.trials,
                    concurrency=args.grader_concurrency,
                    partition=Partition(args.partition.upper()),
                    intent_prompt=args.intent_prompt,
                )
            )
            return
        if args.command in ("calibration-packet", "adjudicate"):
            from pib.evaluation.calibration import export_packet, import_labels

            if args.command == "calibration-packet":
                export_packet(args.run, args.output, args.size)
            else:
                import_labels(args.run, args.labels, args.output)
            return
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
