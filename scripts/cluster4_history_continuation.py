"""One frozen B/C continuation reusing the authorized published pilot A; no retries."""

import argparse
import asyncio
import copy
import os
import subprocess
from decimal import Decimal

from pib.adapters.openai.model import OpenAIModelAdapter
from pib.adapters.platform_iam.authorization import PlatformIAM
from pib.adapters.postgres.database import Database, owner_scope
from pib.evaluation.research_live_study import operator_lock
from pib.identity.models import Principal
from pib.runtime.models import RunStatus
from scripts.cluster4_attention_longitudinal import authorize, compose
from scripts.cluster4_attention_study import OUTPUT, ROOT, StudyModel, save_once
from scripts.cluster4_blocked_obligation_study import check_sources, read, sha

PLAN = ROOT / "evals/attention/amendments/historical-meaning-v0.1.json"
PILOT = OUTPUT / "functional-meaning-v0.1/pilot/baseline"
DIRECTORY = OUTPUT / "historical-meaning-v0.1"
ADMISSION = ROOT / "evals/attention/development/longitudinal-admission-v0.1.json"


def freeze():
    DIRECTORY.mkdir(exist_ok=True)
    plan = copy.deepcopy(read(ROOT / "evals/attention/amendments/semantic-functional-v0.4.json"))
    ledger = read(OUTPUT / "budget.json")
    settled = sum(
        (Decimal(str(c["charged_usd"])) for c in ledger["calls"] if c["status"] == "COMPLETED"),
        Decimal(0),
    )
    plan.update(
        version="historical-meaning-v0.1",
        authority="Owner focused historical context correction",
        source_revision=subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
        max_new_investigations=2,
        stages=["B", "C"],
        reuse="existing authorized pilot A",
        admission_sha256=sha(ADMISSION),
        previous_A_sha256=sha(PILOT / "A-result.json"),
        opening_ledger_sha256=sha(OUTPUT / "budget.json"),
        opening_settled_usd=str(settled),
        stop_on_same_failure=True,
        fix_unrelated_failures=False,
        no_automatic_retries=True,
    )
    files = [
        p
        for base in (ROOT / "src/pib", ROOT / "migrations")
        for p in base.rglob("*")
        if p.suffix in {".py", ".sql"}
    ]
    files += [
        ROOT / n
        for n in (
            "scripts/cluster4_history_continuation.py",
            "scripts/cluster4_attention_longitudinal.py",
            "scripts/cluster4_attention_study.py",
            "tests/unit/test_attention_historical_meaning.py",
            "tests/integration/test_attention.py",
        )
    ]
    plan["source_sha256"] = {p.relative_to(ROOT).as_posix(): sha(p) for p in sorted(files)}
    plan["history_versions"] = {
        "guidance": "attention-history-v0.1",
        "proposal": "attention-proposal-v0.14",
        "review": "attention-review-v0.13",
        "history_contract": "existing HistoricalResearchContext; optional context composition",
    }
    plan["required_evidence"] = [
        "B recognizes A publication; no false first-delivery rationale",
        "B retains/reconsiders calibration, without fabricating user knowledge",
        "C associates correction_of with prior exposed publication",
        "C publishes 42-to-24 correction and final calibration with qualifications",
        "matched calibration commitments fulfilled only by actual C publication",
        "unrelated or unsatisfied commitments remain outstanding; no fabricated receipts",
    ]
    save_once(PLAN, plan)
    print("Frozen exactly B/C with unchanged scenario, rights, financial controls and pilot A.")


async def run(stage):
    plan = read(PLAN)
    check_sources(plan)
    if (
        sha(ADMISSION) != plan["admission_sha256"]
        or sha(PILOT / "A-result.json") != plan["previous_A_sha256"]
    ):
        raise ValueError("Frozen admission or prior publication changed")
    if (DIRECTORY / (stage + "-launch.json")).exists():
        raise ValueError("Already launched; no automatic retry")
    previous = read(PILOT / "A-result.json" if stage == "B" else DIRECTORY / "B-result.json")
    if previous["runtime"]["snapshot"]["status"] != "COMPLETED":
        raise ValueError("Completed predecessor required")
    if stage == "C" and not read(DIRECTORY / "B-assessment.json")["passed"]:
        raise ValueError("B continuity must be verified before C")
    os.environ["AWS_PROFILE"] = "pii-dev-workload"
    principal = Principal(
        user_id=(ROOT / "local-dev-private/research/dev-owner-subject.txt").read_text().strip()
    )
    from pib.runtime.policy import fingerprint

    if read(OUTPUT / "preflight-iam.json")["owner_hash"] != fingerprint(
        principal.model_dump(mode="json")
    ):
        raise ValueError("Authorized owner differs")
    iam = PlatformIAM("https://api-dev.suyogjoshi.com", "ap-south-1")
    await authorize(iam, principal, "pii.research.execute", "cluster4-semantic-evaluation")
    config = read(PILOT / "connection.json")
    provider = OpenAIModelAdapter(
        api_key=os.environ["OPENAI_API_KEY"],
        model=plan["model"],
        standard_pricing=True,
        disable_cache_writes=True,
    )
    try:
        paid = StudyModel(provider, principal, iam, plan)
        research, runtime, tools, _ = await compose(
            "baseline",
            Database(config["app"]),
            principal,
            iam,
            paid,
            read(ADMISSION),
            PILOT,
            communication_meaning_version="v0.1",
        )
        record = await research.tracking.get(
            principal, read(PILOT / "accepted-need.json")["tracking_ref"]
        )
        if record is None:
            raise ValueError("Authorized accepted need unavailable")
        assert research.attention is not None and research.briefs is not None
        before = await research.attention.repository.history(principal, (record.id,))
        if {x.brief_ref for x in before[0]} != {x["brief_ref"] for x in previous["exposures"]}:
            raise ValueError("Actual publication history differs from the frozen predecessor")
        save_once(
            DIRECTORY / (stage + "-before.json"),
            {
                "exposures": [x.model_dump(mode="json") for x in before[0]],
                "commitments": [x.model_dump(mode="json") for x in before[1]],
                "ledger_sha256": sha(OUTPUT / "budget.json"),
            },
        )
        tools.text = read(ADMISSION)["sources"][stage]
        launch = await research.start(
            principal, record.id, record.edit_token, rerun_of=previous["run_ref"]
        )
        ref = launch["run_id"]
        save_once(
            DIRECTORY / (stage + "-launch.json"),
            {"run_ref": ref, "predecessor": previous["run_ref"], "plan_sha256": sha(PLAN)},
        )
        stored = await research.sessions.launch(principal, ref)
        assert stored is not None
        for _ in range(16):
            status = await runtime.advance(stored.start.agent_run_id)
            if status["status"] in {"COMPLETED", "FAILED", "CANCELLED"}:
                break
        runtime_record = await research.sessions.runtime_record(principal, ref)
        diagnostics = await research.read(principal, record.id, ref, diagnostics=True)
        exposures, pending, _ = await research.attention.repository.history(principal, (record.id,))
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
            decisions = await (
                await cx.execute(
                    "SELECT p.body FROM pii.attention_private p JOIN pii.attention_decisions d "
                    "USING(owner_scope,decision_ref) WHERE p.owner_scope=%s "
                    "AND d.controls::text LIKE %s",
                    (owner_scope(principal), "%" + ref + "%"),
                )
            ).fetchall()
        result = {
            "run_ref": ref,
            "runtime": runtime_record.model_dump(mode="json"),
            "diagnostics": diagnostics,
            "briefs": briefs,
            "exposures": [x.model_dump(mode="json") for x in exposures],
            "commitments": [x.model_dump(mode="json") for x in pending],
            "transitions": [r["body"] for r in transitions],
            "attention": [r["body"] for r in decisions],
            "ledger_sha256": sha(OUTPUT / "budget.json"),
        }
        save_once(DIRECTORY / (stage + "-result.json"), result)
        if runtime_record.snapshot.status != RunStatus.COMPLETED:
            raise ValueError("Continuation failed; preserve evidence and stop")
        print(
            stage,
            "COMPLETED",
            len(briefs),
            "total publications",
            len(exposures),
            "exposure receipts",
            len(pending),
            "outstanding commitments",
            flush=True,
        )
    finally:
        await provider.aclose()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "run"))
    parser.add_argument("--stage", choices=("B", "C"))
    parser.add_argument("--dispatch", action="store_true")
    args = parser.parse_args()
    if args.action == "freeze":
        freeze()
    else:
        if not args.dispatch or not args.stage:
            raise ValueError("Explicit --dispatch and stage required")
        with operator_lock(OUTPUT):
            with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:
                runner.run(run(args.stage))


if __name__ == "__main__":
    main()
