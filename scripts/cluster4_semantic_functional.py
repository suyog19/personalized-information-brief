"""Frozen semantic pilot and matched sequences on existing application/Runtime services."""

import argparse
import asyncio
import copy
import hashlib
import json
import os
from decimal import Decimal
from uuid import uuid4

import psycopg
from psycopg import sql
from psycopg.conninfo import make_conninfo

from pib.adapters.openai.model import OpenAIModelAdapter
from pib.adapters.platform_iam.authorization import PlatformIAM
from pib.adapters.postgres.database import Database, owner_scope
from pib.bootstrap.research import ResearchConfiguration, install_program
from pib.core.attention import AttentionFeedback, candidate_ref
from pib.evaluation.research_live_study import operator_lock
from pib.identity.models import Principal
from pib.persistence.research_execution import utc_now
from pib.runtime.models import RunStatus
from scripts.cluster4_attention_longitudinal import accepted_need, authorize, compose, prepare
from scripts.cluster4_attention_study import OUTPUT, ROOT, StudyModel, save_once
from scripts.cluster4_blocked_obligation_study import check_sources, read, sha

PLAN = ROOT / "evals/attention/amendments/semantic-functional-v0.4.json"
DIRECTORY = OUTPUT / "functional-meaning-v0.1"
ADMISSION = ROOT / "evals/attention/development/longitudinal-admission-v0.1.json"
BOUNDARY = OUTPUT / "obligation-boundary-validation-v0.1-result.json"
BUDGET = ROOT / "evals/attention/amendments/functional-execution-budget-v0.1.json"
REFERENCE_CALIBRATION = OUTPUT / "reference-ownership-v0.2-result.json"


def freeze() -> None:
    if not read(BOUNDARY)["passed"]:
        raise ValueError("Semantic boundary not demonstrated")
    if not read(REFERENCE_CALIBRATION)["passed"]:
        raise ValueError("Reference ownership calibration not demonstrated")
    old = read(ROOT / "evals/attention/amendments/obligation-consistency-v0.2.json")
    budget = read(BUDGET)
    ledger = read(OUTPUT / "budget.json")
    if ledger["max_calls"] != 336 or ledger["max_usd"] != 10:
        raise ValueError("Approved operational amendment must be activated before freeze")
    plan = copy.deepcopy(old)
    plan.update(
        version="semantic-functional-v0.4",
        supersedes="semantic-functional-v0.3; original pilot/A success and B failure retained",
        authority="Owner Final Functional Completion & Closure, "
        "17 October 2026; cumulative USD10 and operational limits unchanged",
        max_calls=budget["max_calls"],
        max_input_tokens=budget["max_input_tokens_including_unknown"]
        - budget["retained_unknown_input_bound"],
        max_output_tokens=budget["max_output_tokens_including_unknown"]
        - budget["retained_unknown_output_bound"],
        budget_continuation=budget["budget_continuation"],
        budget_amendment_sha256=sha(BUDGET),
        boundary_sha256=sha(BOUNDARY),
        admission_sha256=sha(ADMISSION),
        pilot_condition="baseline",
        max_new_investigations=5,
        reference_calibration_sha256=sha(REFERENCE_CALIBRATION),
        previous_pilot_sha256=sha(DIRECTORY / "pilot/baseline/A-result.json"),
        no_automatic_retries=True,
        opening_ledger_sha256=sha(OUTPUT / "budget.json"),
        opening_actual_usd=str(
            sum(
                (
                    Decimal(str(c["charged_usd"]))
                    for c in ledger["calls"]
                    if c["status"] == "COMPLETED"
                ),
                Decimal(0),
            )
        ),
    )
    files = [
        str(p.relative_to(ROOT)).replace("\\", "/")
        for base in (ROOT / "src/pib", ROOT / "migrations")
        for p in base.rglob("*")
        if p.suffix in {".py", ".sql"}
    ]
    files += [
        "scripts/cluster4_semantic_functional.py",
        "scripts/cluster4_attention_longitudinal.py",
        "scripts/cluster4_attention_study.py",
        "tests/integration/test_communication_meaning_publication.py",
        "tests/unit/test_semantic_publication_integration.py",
        "tests/unit/test_functional_budget_amendment.py",
    ]
    plan["source_sha256"] = {n: sha(ROOT / n) for n in sorted(files)}
    save_once(PLAN, plan)
    print("Frozen existing canonical need, sources and expected outcomes for pilot/matched study.")


def activate_budget() -> None:
    amendment = read(BUDGET)
    if (
        amendment["max_calls"],
        amendment["max_usd_including_uncertain"],
        amendment["max_input_tokens_including_unknown"],
        amendment["max_output_tokens_including_unknown"],
    ) != (336, 10, 2500000, 450000):
        raise ValueError("Operational bounds differ from explicit owner approval")
    path = OUTPUT / "budget.json"
    if sha(path) != amendment["opening_ledger_sha256"]:
        raise ValueError("Approved opening financial ledger differs")
    original = path.read_bytes()
    ledger = read(path)
    if (ledger["max_usd"], ledger["max_calls"], len(ledger["calls"])) != (10, 240, 212):
        raise ValueError("Approved original allowance differs")
    with (OUTPUT / "budget-before-functional-amendment-v0.1.json").open("xb") as stream:
        stream.write(original)
    ledger["max_calls"] = amendment["max_calls"]
    ledger.setdefault("operational_amendments", []).append(
        {
            "ref": amendment["version"],
            "parent_ledger_sha256": amendment["opening_ledger_sha256"],
            "phase_sha256": sha(BUDGET),
            "old_max_calls": 240,
            "new_max_calls": 336,
            "authority": "owner-functional-operational-amendment-20261017-usd10",
        }
    )
    from pib.adapters.model.local_acceptance_budget import LocalBudgetContinuation

    LocalBudgetContinuation.model_validate(amendment["budget_continuation"]).retained_indices(
        ledger
    )
    assert ledger["calls"] == json.loads(original)["calls"]
    temporary = path.with_suffix(".functional-pending")
    with temporary.open("x") as stream:
        json.dump(ledger, stream, indent=2)
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(temporary, path)
    save_once(
        OUTPUT / "functional-budget-activation-v0.1.json",
        {
            "amendment_sha256": sha(BUDGET),
            "ledger_sha256": sha(path),
            "original_212_call_entries_unchanged": True,
            "uncertain_reservation_released": False,
        },
    )
    print("Owner-approved operational bounds activated; all call entries and USD10 retained.")


async def run(
    cohort: str,
    condition: str,
    stage: str,
    dispatch: bool,
    resume_preparation: bool = False,
    recover_failed_b: bool = False,
) -> None:
    plan = read(PLAN)
    check_sources(plan)
    if sha(BOUNDARY) != plan["boundary_sha256"] or sha(ADMISSION) != plan["admission_sha256"]:
        raise ValueError("Frozen semantic boundary or admission changed")
    if (
        not read(REFERENCE_CALIBRATION)["passed"]
        or sha(REFERENCE_CALIBRATION) != plan["reference_calibration_sha256"]
    ):
        raise ValueError("Frozen reference calibration differs")
    if cohort != "matched" or (condition == "baseline" and stage not in {"B", "C"}):
        raise ValueError("Continuation admits only remaining matched investigations")
    if recover_failed_b != (condition == "baseline" and stage == "B"):
        raise ValueError("Only the failed baseline B has an explicitly versioned recovery")
    if cohort == "pilot" and (
        condition != plan["pilot_condition"] or stage not in {"prepare", "A"}
    ):
        raise ValueError("Exactly one pilot investigation admitted")
    pilot_result = DIRECTORY / "pilot/baseline/A-result.json"
    if sha(pilot_result) != plan["previous_pilot_sha256"]:
        raise ValueError("Original actual pilot differs")
    if cohort == "matched":
        assessment = read(DIRECTORY / "pilot-assessment.json")
        if not assessment["passed"] or assessment["result_sha256"] != sha(pilot_result):
            raise ValueError("Successful actual pilot required before matched execution")
    os.environ["AWS_PROFILE"] = "pii-dev-workload"
    principal = Principal(
        user_id=(ROOT / "local-dev-private/research/dev-owner-subject.txt").read_text().strip()
    )
    from pib.runtime.policy import fingerprint

    if read(OUTPUT / "preflight-iam.json")["owner_hash"] != fingerprint(
        principal.model_dump(mode="json")
    ):
        raise ValueError("Original authorized owner differs")
    iam = PlatformIAM("https://api-dev.suyogjoshi.com", "ap-south-1")
    await authorize(iam, principal, "pii.research.execute", "cluster4-semantic-evaluation")
    directory = DIRECTORY / cohort / condition
    directory.mkdir(parents=True, exist_ok=True)
    config_path = directory / "connection.json"
    admission = read(ADMISSION)
    if resume_preparation and stage != "prepare":
        raise ValueError("Preparation resume cannot dispatch an investigation")
    if stage == "prepare":
        if config_path.exists():
            if not resume_preparation or any(
                (directory / n).exists()
                for n in ("prepared.json", "knowledge-authority.json", "A-launch.json")
            ):
                raise ValueError("Prepared database cannot be reset")
            config = read(config_path)
        else:
            base = read(OUTPUT / "runtime-dsn-meaning-v0.1.json")
            name = "pii_c4_meaning_" + uuid4().hex
            save_once(
                directory / "database-admission.json",
                {
                    "database": name,
                    "cohort": cohort,
                    "condition": condition,
                    "study_histories_untouched": True,
                },
            )
            with psycopg.connect(
                make_conninfo(base[condition], dbname="postgres"), autocommit=True
            ) as cx:
                cx.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
            config = {
                "admin": make_conninfo(base[condition], dbname=name),
                "app": make_conninfo(base[condition + "_app"], dbname=name),
            }
            save_once(config_path, config)
        await prepare(
            condition,
            Database(config["admin"]),
            Database(config["app"]),
            principal,
            iam,
            admission,
            directory,
        )
        print(cohort, condition, "prepared with real DEV IAM; zero model calls.")
        return
    if not dispatch:
        raise ValueError("Explicit --dispatch required for model execution")
    result_stem = "B-recovery-v0.1" if recover_failed_b else stage
    if (directory / (result_stem + "-launch.json")).exists():
        raise ValueError("Investigation already launched; no automatic redispatch")
    config = read(config_path)
    provider = OpenAIModelAdapter(
        api_key=os.environ["OPENAI_API_KEY"],
        model=plan["model"],
        standard_pricing=True,
        disable_cache_writes=True,
    )
    paid = StudyModel(provider, principal, iam, plan)
    try:
        research, runtime, tools, _ = await compose(
            condition,
            Database(config["app"]),
            principal,
            iam,
            paid,
            admission,
            directory,
            communication_meaning_version="v0.1",
        )
        assert research.attention is not None and research.briefs is not None
        await install_program(
            Database(config["admin"]),
            ResearchConfiguration.model_validate(read(directory / "research-configuration.json")),
        )
        accepted_path = directory / "accepted-need.json"
        if not accepted_path.exists():
            if stage != "A":
                raise ValueError("First occurrence required")
            record = await accepted_need(
                research, runtime, Database(config["app"]), principal, iam, admission, directory
            )
        else:
            record = await research.tracking.get(principal, read(accepted_path)["tracking_ref"])
            if record is None:
                raise ValueError("Accepted tracking need unavailable")
        tools.text = admission["sources"][stage]
        previous = (
            read(directory / (("A" if stage == "B" else "B") + "-result.json"))
            if stage != "A"
            else None
        )
        if recover_failed_b:
            previous = read(directory / "B-result.json")
            if (
                previous["runtime"]["snapshot"]["status"] != "FAILED"
                or previous["runtime"]["snapshot"]["error"]["code"] != "RESEARCH_OUTPUT_INVALID"
            ):
                raise ValueError("Recovery requires the retained failed investigation")
        elif condition == "baseline" and stage == "C":
            previous = read(directory / "B-recovery-v0.1-result.json")
            if previous["runtime"]["snapshot"]["status"] != "COMPLETED":
                raise ValueError("Successful recovered B required before C")
        launch = await research.start(
            principal,
            record.id,
            record.edit_token,
            rerun_of=previous["run_ref"] if previous else None,
        )
        ref = launch["run_id"]
        save_once(
            directory / (result_stem + "-launch.json"),
            {
                "run_ref": ref,
                "source_sha256": hashlib.sha256(tools.text.encode()).hexdigest(),
            },
        )
        stored = await research.sessions.launch(principal, ref)
        assert stored is not None
        for _ in range(16):
            status = await runtime.advance(stored.start.agent_run_id)
            if status["status"] in {"COMPLETED", "FAILED", "CANCELLED"}:
                break
        runtime_record = await research.sessions.runtime_record(principal, ref)
        diagnostics = await research.read(principal, record.id, ref, diagnostics=True)
        exposures, commitments, feedback = await research.attention.repository.history(
            principal, (record.id,)
        )
        listing = await research.briefs.list(principal, record.id)
        briefs = [
            await research.briefs.read(principal, record.id, b["brief_id"])
            for b in listing["briefs"]
        ]
        async with Database(config["app"]).transaction() as cx:
            transitions = await (
                await cx.execute(
                    "SELECT body FROM pii.attention_transitions WHERE owner_scope=%s "
                    "AND body->>'tracking_ref'=%s ORDER BY commitment_ref,version",
                    (owner_scope(principal), record.id),
                )
            ).fetchall()
        result = {
            "run_ref": ref,
            "runtime": runtime_record.model_dump(mode="json"),
            "diagnostics": diagnostics,
            "briefs": briefs,
            "exposures": [x.model_dump(mode="json") for x in exposures],
            "commitments": [x.model_dump(mode="json") for x in commitments],
            "transitions": [x["body"] for x in transitions],
            "ledger_sha256": sha(OUTPUT / "budget.json"),
        }
        result_path = directory / (result_stem + "-result.json")
        save_once(result_path, result)
        if runtime_record.snapshot.status != RunStatus.COMPLETED:
            raise ValueError("Investigation failed; retain receipts and stop")
        if cohort == "pilot":
            publications = [
                b
                for b in briefs
                if b["brief_id"] in {x.brief_ref for x in exposures if x.run_ref == ref}
            ]
            if len(publications) != 1:
                raise ValueError("Pilot did not produce exactly one actual publication/exposure")
            public = publications[0]
            expected = {candidate_ref(ref, f["finding_ref"]) for f in public["content"]["findings"]}
            receipt = next(x for x in exposures if x.run_ref == ref)
            if set(receipt.finding_refs) != expected or public.get("attention") is not None:
                raise ValueError("Pilot exposure or complete public permission boundary differs")
            if not any(
                t["state"] == "FULFILLED" and t["publication_ref"] == public["brief_id"]
                for t in result["transitions"]
            ):
                raise ValueError("Pilot lacks actual publication-backed fulfilment")
            save_once(
                DIRECTORY / "pilot-assessment.json",
                {
                    "passed": True,
                    "result_sha256": sha(result_path),
                    "publication_ref": public["brief_id"],
                    "actual_publications": 1,
                    "exact_exposure": True,
                    "publication_backed_fulfilment": True,
                },
            )
        if stage == "A" and briefs:
            await research.briefs.feedback(
                principal,
                record.id,
                briefs[0]["brief_id"],
                AttentionFeedback(
                    feedback_ref="meaning-study-feedback:" + condition,
                    brief_ref=briefs[0]["brief_id"],
                    kind="USEFULNESS",
                    expression=admission["feedback"],
                    scope="BRIEF",
                    recorded_at=utc_now(),
                ),
            )
        print(
            cohort,
            condition,
            stage,
            "COMPLETED;",
            len(briefs),
            "actual brief(s);",
            len(exposures),
            "exposure receipt(s);",
            len(commitments),
            "outstanding commitment(s).",
            flush=True,
        )
    finally:
        await provider.aclose()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "activate-budget", "run"))
    parser.add_argument("--cohort", choices=("pilot", "matched"), default="pilot")
    parser.add_argument("--condition", choices=("baseline", "personalized"), default="baseline")
    parser.add_argument("--stage", choices=("prepare", "A", "B", "C"), default="prepare")
    parser.add_argument("--dispatch", action="store_true")
    parser.add_argument("--resume-preparation", action="store_true")
    parser.add_argument("--recover-failed-B", action="store_true")
    args = parser.parse_args()
    if args.action == "freeze":
        freeze()
    elif args.action == "activate-budget":
        activate_budget()
    else:
        with operator_lock(OUTPUT):
            with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:
                runner.run(
                    run(
                        args.cohort,
                        args.condition,
                        args.stage,
                        args.dispatch,
                        args.resume_preparation,
                        args.recover_failed_B,
                    )
                )


if __name__ == "__main__":
    main()
