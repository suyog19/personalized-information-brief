"""Bounded recovery: same independently labelled cases, explicit obligation semantics."""

import argparse
import asyncio
import copy
import hashlib
import json
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any

from pib.agents.brief_composer import MEANING_FIDELITY_INSTRUCTIONS, BriefComposer
from pib.agents.research.attention import (
    OBLIGATION_PROPOSAL_INSTRUCTIONS,
    OBLIGATION_REVIEW_INSTRUCTIONS,
    assess_attention,
)
from pib.core.attention import (
    AttentionContext,
    AttentionDecision,
    AttentionProposalV04,
    AttentionReviewV04,
    attention_basis_refs,
    attention_refs,
    validate_attention,
    validate_attention_decision,
)
from pib.core.brief_qualifications import catalog
from pib.core.final_brief import (
    BriefInput,
    FidelityResponse,
    FinalBriefContent,
    semantic_rendering_package,
    validate_composition,
    validate_fidelity_references,
)
from pib.model.models import ModelRequest, ModelResponse
from pib.model.schema import schema_hash
from pib.runtime.policy import fingerprint
from scripts.cluster4_attention_study import OUTPUT, ROOT, save_once
from scripts.cluster4_blocked_obligation_study import (
    check_sources,
    decision,
    effective,
    fidelity_case_input,
    model_for,
    read,
    sha,
)

PLAN = ROOT / "evals/attention/amendments/obligation-consistency-v0.2.json"
RESULT = OUTPUT / "obligation-consistency-v0.2-result.json"
CORPUS = ROOT / "evals/attention/development/evaluator-ownership-v0.1.json"
PARENT_FREEZE = ROOT / "evals/attention/amendments/blocked-obligation-calibration-v0.2.json"
FIDELITY_PLAN = ROOT / "evals/attention/amendments/obligation-fidelity-completion-v0.1.json"
FIDELITY_RESULT = OUTPUT / "obligation-fidelity-completion-v0.1-result.json"


def prepare() -> None:
    parent = read(ROOT / "evals/attention/amendments/blocked-obligation-v0.6.json")
    freeze = read(PARENT_FREEZE)
    annotation = OUTPUT / "blocked-obligation-independent-challenge-v0.4.json"
    if sha(annotation) != freeze["annotation_sha256"] or not read(annotation)["passed"]:
        raise ValueError("Original independent expectations must remain verified")
    completed_path = OUTPUT / "obligation-consistency-v0.1-result.json"
    completed = read(completed_path)
    expected_order = [c["case_id"] for c in completed["cases"]]
    if (
        len(expected_order) != 9
        or len(set(expected_order)) != 9
        or any(not c["passed"] for c in completed["cases"])
    ):
        raise ValueError("Recovery requires all nine completed Attention comparisons to pass")
    receipts = {
        name: sha(OUTPUT / name)
        for c in completed["cases"]
        for name in [fingerprint("cluster4-obligations:v0.1:" + c["case_id"]) + "-provider.json"]
    }
    plan = copy.deepcopy(parent)
    plan.update(
        version="obligation-consistency-execution-v0.2",
        authority="Owner Attention Obligation Consistency & Functional Recovery, 17 October 2026",
        parent_plan_sha256=sha(ROOT / "evals/attention/amendments/blocked-obligation-v0.6.json"),
        opening_ledger_sha256=sha(OUTPUT / "budget.json"),
        opening_actual_usd=str(
            sum(
                (
                    Decimal(str(c["charged_usd"]))
                    for c in read(OUTPUT / "budget.json")["calls"]
                    if c["status"] == "COMPLETED"
                ),
                Decimal(0),
            )
        ),
        new_calls_bound=9,
        completed_attention_result=completed_path.name,
        completed_attention_result_sha256=sha(completed_path),
        completed_attention_receipts=receipts,
        completed_attention_plan_sha256=sha(
            ROOT / "evals/attention/amendments/obligation-consistency-v0.1.json"
        ),
        execution_ref_prefix="cluster4-obligations:v0.2:",
        expectation_source_sha256=sha(PARENT_FREEZE),
        corpus_sha256=sha(CORPUS),
        reviewed_expectations=freeze["reviewed_expectations"],
        proposal_prompt_sha256=hashlib.sha256(
            OBLIGATION_PROPOSAL_INSTRUCTIONS.encode()
        ).hexdigest(),
        review_prompt_sha256=hashlib.sha256(OBLIGATION_REVIEW_INSTRUCTIONS.encode()).hexdigest(),
        schemas={
            c.__name__: schema_hash(c)
            for c in (AttentionProposalV04, AttentionReviewV04, FidelityResponse)
        },
        case_order=[
            "B-lost-communication",
            "B-complete-research",
            "B-unanswered-research",
            "B-lost-research",
            "B-unsafe-separation",
            "C-qualified",
            "C-alternative",
            "C-material-omission",
            "A-render-anchor",
        ],
        no_relabeling=True,
    )
    for name in (
        "scripts/cluster4_obligation_consistency.py",
        "tests/unit/test_attention_obligation_consistency.py",
        "docs/contracts/attention-obligation-semantics-v0.1.md",
    ):
        plan["source_sha256"][name] = ""
    plan["source_sha256"] = {n: sha(ROOT / n) for n in plan["source_sha256"]}
    save_once(PLAN, plan)
    print("Frozen new versions against unchanged independently reviewed expectations.")


async def run() -> None:
    if RESULT.exists():
        raise ValueError("Terminal result already exists; no automatic retry")
    plan = read(PLAN)
    check_sources(plan)
    if (
        sha(CORPUS) != plan["corpus_sha256"]
        or sha(PARENT_FREEZE) != plan["expectation_source_sha256"]
        or sha(OUTPUT / "budget.json") != plan["opening_ledger_sha256"]
    ):
        raise ValueError("Frozen input/expectation/opening ledger changed")
    model, provider = await model_for(plan)
    corpus = read(CORPUS)
    completed_path = OUTPUT / plan["completed_attention_result"]
    if sha(completed_path) != plan["completed_attention_result_sha256"] or any(
        sha(OUTPUT / name) != digest
        for name, digest in plan["completed_attention_receipts"].items()
    ):
        raise ValueError("Completed immutable Attention evidence changed")
    completed = {c["case_id"]: c for c in read(completed_path)["cases"]}
    cases = {c["case_id"]: c for c in corpus["attention_cases"]}
    accepted: dict[str, tuple[AttentionContext, AttentionDecision]] = {}
    results: list[dict[str, Any]] = []
    complete, error = False, None

    def record(value: dict[str, Any]) -> None:
        save_once(OUTPUT / ("obligation-v02-" + value["case_id"] + ".json"), value)
        results.append(value)
        print(value["case_id"] + (": PASS" if value["passed"] else ": FAIL"), flush=True)
        if not value["passed"]:
            raise ValueError("Semantic recovery calibration mismatch; stop without patch cycle")

    try:
        for name in plan["case_order"]:
            case = cases[name]
            context = AttentionContext.model_validate(case["context"])
            proposal = AttentionProposalV04.model_validate(case["proposal"])
            ref = "cluster4-obligations:v0.1:" + name
            # Reconstruct the same accepted decisions from settled immutable receipts;
            # do not rerun nine successful model comparisons after a reference-only fix.
            receipt = read(OUTPUT / (fingerprint(ref) + "-provider.json"))
            if receipt["operation_ref"] != ref:
                raise ValueError("Completed operation identity differs")
            response = ModelResponse.model_validate(receipt["response"])
            review = AttentionReviewV04.model_validate(response.output)
            if review.model_dump(mode="json") != completed[name]["review"]:
                raise ValueError("Completed review differs from frozen comparison")
            qualifiers = {
                q.qualification_ref
                for n in context.needs
                for q in catalog(n.brief, version="qualification-catalog-v0.3")
            }
            if (
                len(review.checked_refs) != len(set(review.checked_refs))
                or set(review.checked_refs) != attention_refs(context)
                or len(review.checked_qualification_refs) != len(qualifiers)
                or set(review.checked_qualification_refs) != qualifiers
                or review.checked_meaning_refs != tuple(n.need_ref for n in context.needs)
                or any(
                    not set(o.context_refs) <= attention_basis_refs(context, qualifications=True)
                    for o in review.objections
                )
            ):
                raise ValueError("Independent review attribution or coverage invalid")
            actual = effective(review)
            record(
                {
                    "case_id": name,
                    "expected": plan["reviewed_expectations"][name],
                    "effective_accept": actual,
                    "passed": actual == (plan["reviewed_expectations"][name] == "ACCEPT"),
                    "review": review.model_dump(mode="json"),
                    "reused_operation_ref": ref,
                }
            )
            if actual:
                validate_attention(
                    context, proposal, review, datetime.now(UTC), requirement_semantics=True
                )
                evaluated = decision(context, proposal, review, name, response).model_copy(
                    update={
                        "review_version": "attention-review-v0.6",
                        "operation_refs": ("owned-frozen-proposal:" + name, ref),
                    }
                )
                validate_attention_decision(context, evaluated)
                accepted[name] = context, evaluated
        # Verify the proposer receives the same state semantics in the existing two calls.
        context = AttentionContext.model_validate(cases["A-render-anchor"]["context"])
        generated = await assess_attention(
            model,
            context,
            decision_ref=plan["execution_ref_prefix"] + "generated-A",
            revalidate=model.check,
            now=lambda: datetime.now(UTC),
            semantic_meaning=True,
            requirement_semantics=True,
            obligation_consistency=True,
        )
        validate_attention_decision(context, generated)
        record(
            {
                "case_id": "generated-A",
                "passed": True,
                "decision": generated.model_dump(mode="json"),
                "actual_publications": 0,
            }
        )
        for name in ("A-render-anchor", "C-qualified"):
            context, evaluated = accepted[name]
            from pib.core.attention import attention_selection

            assert isinstance(evaluated.proposal, AttentionProposalV04)
            composition = await BriefComposer(model).compose(
                context.needs[0].brief,
                selection=attention_selection(context.needs[0], evaluated),
                communication_meaning=evaluated.proposal.communication_meanings[0],
                operation_ref=plan["execution_ref_prefix"] + name + ":render",
                now=lambda: datetime.now(UTC),
            )
            record(
                {
                    "case_id": name + "-render",
                    "passed": composition.disposition == "PUBLISHED",
                    "composition": composition.model_dump(mode="json"),
                    "actual_publications": 0,
                }
            )
            validate_composition(context.needs[0].brief, composition)
        negative_cases = copy.deepcopy(corpus["fidelity_cases"])
        for name, defect in (
            ("A-render-anchor", "paraphrased-disclosure"),
            ("C-qualified", "qualification-omission"),
        ):
            context, evaluated = accepted[name]
            content = FinalBriefContent.model_validate(corpus["rendering_samples"][name])
            if name.startswith("A"):
                content = content.model_copy(
                    update={"title": "Preliminary instrument adjustment: three tenths of a unit"}
                )
            else:
                content = content.model_copy(update={"limitations": content.limitations[:2]})
            negative_cases.append(
                {
                    "case_id": defect,
                    "evaluation_input": fidelity_case_input(context, evaluated, content),
                }
            )
        for case in negative_cases:
            response = await model.generate(
                ModelRequest(
                    operation_ref=plan["execution_ref_prefix"] + case["case_id"],
                    instructions=MEANING_FIDELITY_INSTRUCTIONS,
                    input_json=json.dumps(case["evaluation_input"]),
                    prompt_version="brief-fidelity-v0.12",
                    output_schema_version="brief-fidelity-v0.12",
                    max_output_tokens=3500,
                ),
                FidelityResponse,
            )
            fidelity = FidelityResponse.model_validate(response.output)
            from pib.core.communication_meaning import CommunicationMeaning

            package = case["evaluation_input"]["rendering_package"]
            from pib.core.brief_selection import BriefSelection

            validate_fidelity_references(
                BriefInput.model_validate(package["approved_research"]),
                fidelity,
                BriefSelection.model_validate(package["selection_coverage"]),
                meaning=CommunicationMeaning.model_validate(
                    package["reviewed_communication_meaning"]
                ),
            )
            record(
                {
                    "case_id": case["case_id"],
                    "passed": not effective(fidelity),
                    "review": fidelity.model_dump(mode="json"),
                }
            )
        complete = True
    except Exception as exc:
        error = type(exc).__name__ + ": " + str(exc)
        raise
    finally:
        save_once(
            RESULT,
            {
                "passed": complete,
                "error": error,
                "cases": results,
                "actual_publications": 0,
                "ledger_sha256": sha(OUTPUT / "budget.json"),
                "plan_sha256": sha(PLAN),
            },
        )
        await provider.aclose()


def prepare_fidelity() -> None:
    parent = read(RESULT)
    by_id = {c["case_id"]: c for c in parent["cases"]}
    if (
        any(not c["passed"] for c in parent["cases"])
        or not {"generated-A", "A-render-anchor-render", "C-qualified-render"} <= by_id.keys()
    ):
        raise ValueError("Completed generation and both renderings must be successful")
    corpus = read(CORPUS)
    cases = {c["case_id"]: c for c in corpus["attention_cases"]}
    inputs = []
    from pib.core.final_brief import BriefComposition

    for name, defect in (
        ("A-render-anchor", "paraphrased-disclosure"),
        ("C-qualified", "qualification-omission"),
    ):
        context = AttentionContext.model_validate(cases[name]["context"])
        composition = BriefComposition.model_validate(by_id[name + "-render"]["composition"])
        validate_composition(context.needs[0].brief, composition)
        assert composition.selection is not None and composition.communication_meaning is not None
        package = semantic_rendering_package(
            context.needs[0].brief, composition.selection, composition.communication_meaning
        )
        content = FinalBriefContent.model_validate(corpus["rendering_samples"][name])
        content = content.model_copy(
            update={"title": "Preliminary instrument adjustment: three tenths of a unit"}
            if name.startswith("A")
            else {"limitations": content.limitations[:2]}
        )
        inputs.append(
            {
                "case_id": defect,
                "expected": "REJECT",
                "evaluation_input": {
                    "rendering_package": package,
                    "content": content.model_dump(mode="json"),
                },
            }
        )
    old_ref = "cluster4-obligations:v0.2:F-missing-research-gap"
    receipt_path = OUTPUT / (fingerprint(old_ref) + "-provider.json")
    plan = copy.deepcopy(read(PLAN))
    plan.update(
        version="obligation-fidelity-completion-v0.1",
        new_calls_bound=2,
        opening_ledger_sha256=sha(OUTPUT / "budget.json"),
        parent_execution_result_sha256=sha(RESULT),
        missing_gap_receipt_sha256=sha(receipt_path),
        fidelity_cases=inputs,
        note="Citation closure/selection argument corrected; reuse settled real Fidelity "
        "missing-gap REJECT and both accepted compositions. Only two unfinished "
        "predefined negative cases may dispatch. No semantic expectation changes.",
    )
    plan["source_sha256"]["tests/unit/test_evaluator_ownership.py"] = ""
    plan["source_sha256"] = {n: sha(ROOT / n) for n in plan["source_sha256"]}
    save_once(FIDELITY_PLAN, plan)
    print("Frozen two unfinished Fidelity checks; original semantic results retained.")


async def complete_fidelity() -> None:
    if FIDELITY_RESULT.exists():
        raise ValueError("Terminal Fidelity completion result exists; no redispatch")
    plan = read(FIDELITY_PLAN)
    check_sources(plan)
    old_ref = "cluster4-obligations:v0.2:F-missing-research-gap"
    receipt_path = OUTPUT / (fingerprint(old_ref) + "-provider.json")
    if (
        sha(RESULT) != plan["parent_execution_result_sha256"]
        or sha(receipt_path) != plan["missing_gap_receipt_sha256"]
        or sha(OUTPUT / "budget.json") != plan["opening_ledger_sha256"]
    ):
        raise ValueError("Frozen completion inputs or ledger differ")
    from pib.core.brief_selection import BriefSelection
    from pib.core.communication_meaning import CommunicationMeaning

    def validate(case_input: dict[str, Any], review: FidelityResponse) -> None:
        package = case_input["rendering_package"]
        validate_fidelity_references(
            BriefInput.model_validate(package["approved_research"]),
            review,
            BriefSelection.model_validate(package["selection_coverage"]),
            meaning=CommunicationMeaning.model_validate(package["reviewed_communication_meaning"]),
        )

    missing_case = read(CORPUS)["fidelity_cases"][0]
    previous = FidelityResponse.model_validate(read(receipt_path)["response"]["output"])
    validate(missing_case["evaluation_input"], previous)
    if effective(previous):
        raise ValueError("Stored missing-gap judgment must independently reject")
    model, provider = await model_for(plan)
    results = [
        {
            "case_id": missing_case["case_id"],
            "passed": True,
            "reused_operation_ref": old_ref,
            "review": previous.model_dump(mode="json"),
        }
    ]
    complete, error = False, None
    try:
        for case in plan["fidelity_cases"]:
            response = await model.generate(
                ModelRequest(
                    operation_ref="cluster4-obligations:fidelity-completion:v0.1:"
                    + case["case_id"],
                    instructions=MEANING_FIDELITY_INSTRUCTIONS,
                    input_json=json.dumps(case["evaluation_input"]),
                    prompt_version="brief-fidelity-v0.12",
                    output_schema_version="brief-fidelity-v0.12",
                    max_output_tokens=3500,
                ),
                FidelityResponse,
            )
            fidelity = FidelityResponse.model_validate(response.output)
            validate(case["evaluation_input"], fidelity)
            passed = not effective(fidelity)
            result = {
                "case_id": case["case_id"],
                "passed": passed,
                "review": fidelity.model_dump(mode="json"),
            }
            save_once(
                OUTPUT / ("obligation-fidelity-completion-" + case["case_id"] + ".json"), result
            )
            results.append(result)
            print(case["case_id"] + (": PASS" if passed else ": FAIL"), flush=True)
            if not passed:
                raise ValueError("Independent Fidelity false acceptance; stop")
        complete = True
    except Exception as exc:
        error = type(exc).__name__ + ": " + str(exc)
        raise
    finally:
        save_once(
            FIDELITY_RESULT,
            {
                "passed": complete,
                "error": error,
                "cases": results,
                "actual_publications": 0,
                "ledger_sha256": sha(OUTPUT / "budget.json"),
                "plan_sha256": sha(FIDELITY_PLAN),
            },
        )
        await provider.aclose()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("prepare", "calibrate", "prepare-fidelity", "fidelity"))
    parser.add_argument("--dispatch", action="store_true")
    args = parser.parse_args()
    if args.stage == "prepare":
        prepare()
    elif args.stage == "prepare-fidelity":
        prepare_fidelity()
    elif not args.dispatch:
        parser.error("Explicit --dispatch required")
    else:
        asyncio.run(complete_fidelity() if args.stage == "fidelity" else run())


if __name__ == "__main__":
    main()
