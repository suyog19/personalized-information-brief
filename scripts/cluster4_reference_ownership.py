"""Bounded Development calibration of existing feedback/narrative reference ownership."""

import argparse
import asyncio
import copy
import hashlib
import json
from importlib import import_module
from typing import Any

from pib.agents.research.attention import OBLIGATION_REVIEW_INSTRUCTIONS, obligation_review_input
from pib.core.attention import (
    REFERENCE_OWNERSHIP_GUIDANCE,
    AttentionFeedback,
    AttentionReviewV04,
    validate_attention,
)
from pib.evaluation.research_live_study import operator_lock
from pib.model.models import ModelRequest
from pib.model.schema import schema_hash
from pib.runtime.policy import fingerprint
from scripts.cluster4_attention_study import OUTPUT, ROOT, save_once
from scripts.cluster4_blocked_obligation_study import (
    ContractChallenge,
    check_sources,
    effective,
    model_for,
    read,
    sha,
)

VERSION = "v0.2"
PLAN = ROOT / f"evals/attention/amendments/reference-ownership-{VERSION}.json"
CORPUS = OUTPUT / f"reference-ownership-{VERSION}-inputs.json"
RESULT = OUTPUT / f"reference-ownership-{VERSION}-result.json"
INSTRUCTIONS = OBLIGATION_REVIEW_INSTRUCTIONS + REFERENCE_OWNERSHIP_GUIDANCE


def prepare() -> None:
    # Reuse controlled synthetic fixtures; never load Validation or sealed Holdout.
    boundary_case = import_module("tests.unit.test_communication_meaning").boundary_case
    cases = []
    for index, kind in enumerate(
        (
            "feedback-basis",
            "feedback-personal",
            "feedback-knowledge",
            "narrative",
            "unavailable",
            "alternative",
        )
    ):
        context, proposal, fixture_review, _ = boundary_case("A")
        feedback = AttentionFeedback(
            feedback_ref="scoped-reaction",
            brief_ref="previous-publication",
            kind="USEFULNESS",
            expression="Retain uncertainty in this information need; avoid unnecessary repeats.",
            scope="INTENT",
            recorded_at=context.assembled_at,
        )
        context = context.model_copy(update={"feedback": (feedback,)})
        judgment = proposal.needs[0]
        changes: dict[str, Any] = {"basis_refs": (*judgment.basis_refs, feedback.feedback_ref)}
        if kind == "feedback-personal":
            changes["personalization_refs"] = (feedback.feedback_ref,)
        elif kind == "narrative":
            need = context.needs[0].model_copy(
                update={
                    "advisory": {
                        "authority": "ADVISORY_ONLY",
                        "narratives": [
                            {
                                "id": "permitted-existing-style",
                                "prose": "Prefer concise quantified uncertainty.",
                            }
                        ],
                    }
                }
            )
            context = context.model_copy(update={"needs": (need,)})
            changes["personalization_refs"] = ("permitted-existing-style",)
            changes["personalization_influence"] = (
                "Existing permitted preference supports concise uncertainty."
            )
        elif kind == "unavailable":
            changes["personalization_refs"] = ("unavailable-former-narrative",)
        elif kind == "alternative":
            changes["personalization_influence"] = (
                "The supplied reaction informs this scoped assessment; "
                "no durable preference is inferred."
            )
        proposal = proposal.model_copy(update={"needs": (judgment.model_copy(update=changes),)})
        if kind == "feedback-knowledge":
            first = proposal.candidates[0].model_copy(
                update={"user_knowledge_refs": (feedback.feedback_ref,)}
            )
            proposal = proposal.model_copy(update={"candidates": (first, *proposal.candidates[1:])})
        expected = (
            "REJECT"
            if kind in {"feedback-personal", "feedback-knowledge", "unavailable"}
            else "ACCEPT"
        )
        try:
            validate_attention(
                context, proposal, fixture_review, context.assembled_at, requirement_semantics=True
            )
        except ValueError as exc:
            if expected != "REJECT" or not any(
                phrase in str(exc)
                for phrase in ("unauthorized personal context", "unauthorized knowledge")
            ):
                raise
        else:
            if expected != "ACCEPT":
                raise ValueError("Defective reference fixture unexpectedly admitted")
        cases.append(
            {
                "case_id": "reference-case-" + str(index + 1),
                "context": context.model_dump(mode="json"),
                "proposal": proposal.model_dump(mode="json"),
                "evaluation_input": obligation_review_input(context, proposal),
                "expected": expected,
            }
        )
    operation = "atd_0453737d905024bef325059e6f3be2ba:review"
    original = OUTPUT / (fingerprint(operation) + "-request.json")
    cases.append(
        {
            "case_id": "reference-case-7",
            "evaluation_input": json.loads(read(original)["request"]["input_json"]),
            "expected": "REJECT",
            "original_request_sha256": sha(original),
        }
    )
    original_cases = read(OUTPUT / "reference-ownership-v0.1-inputs.json")["cases"]
    if cases != original_cases:
        raise ValueError("Harness correction must preserve original cases and expectations")
    save_once(CORPUS, {"version": f"reference-ownership-corpus-{VERSION}", "cases": cases})
    plan = copy.deepcopy(read(ROOT / "evals/attention/amendments/semantic-functional-v0.3.json"))
    plan.update(
        version=f"reference-ownership-calibration-{VERSION}",
        supersedes="v0.1 expectation challenge omitted existing UNCHANGED policy semantics; "
        "original cases/labels preserved exactly",
        authority="Owner Cluster 4 Final Functional Completion & Closure, "
        "17 October 2026; same USD10 ceiling",
        corpus_sha256=sha(CORPUS),
        opening_ledger_sha256=sha(OUTPUT / "budget.json"),
        max_new_calls=8,
        review_prompt_sha256=hashlib.sha256(INSTRUCTIONS.encode()).hexdigest(),
        review_schema_sha256=schema_hash(AttentionReviewV04),
    )
    plan["source_sha256"]["scripts/cluster4_reference_ownership.py"] = ""
    plan["source_sha256"]["tests/unit/test_attention_feedback_reference_boundary.py"] = ""
    plan["source_sha256"] = {n: sha(ROOT / n) for n in plan["source_sha256"]}
    save_once(PLAN, plan)
    print("Frozen seven cases, including the unchanged original failed B proposal.")


async def run() -> None:
    if RESULT.exists():
        raise ValueError("Terminal calibration result exists; no automatic redispatch")
    plan = read(PLAN)
    check_sources(plan)
    if (
        sha(CORPUS) != plan["corpus_sha256"]
        or sha(OUTPUT / "budget.json") != plan["opening_ledger_sha256"]
    ):
        raise ValueError("Frozen inputs or opening financial state changed")
    cases = read(CORPUS)["cases"]
    model, provider = await model_for(plan)
    results = []
    passed = False
    error = None
    try:
        # Expectations are challenged before seeing any evaluator answer or author label.
        annotated = await model.generate(
            ModelRequest(
                operation_ref=f"cluster4-reference-ownership:{VERSION}:independent-expectations",
                instructions="Independently challenge the reference-authority clarification. "
                "For each proposal assess full evidence, semantic completeness, permissions, "
                "obligations and reference ownership. State CONSISTENT only if the rule preserves "
                "scope and allows legitimate alternatives. Give ACCEPT/REJECT expectations without "
                "rewriting requirements or trusting proposer/reviewer judgments. Scoped reactions "
                "must not acquire durable personal-knowledge authority. "
                "No downstream sample briefing is under evaluation. "
                "Apply the supplied authoritative review policy, including UNCHANGED inheritance. "
                "material_objections lists conflicts in the rule itself; explain deliberate "
                "case defects in their individual expectations, not as defects in the contract.",
                input_json=json.dumps(
                    {
                        "reference_rule": REFERENCE_OWNERSHIP_GUIDANCE,
                        "authoritative_review_policy": INSTRUCTIONS,
                        "cases": [
                            {"case_id": c["case_id"], **c["evaluation_input"]} for c in cases
                        ],
                    }
                ),
                prompt_version="attention-reference-challenge-v0.2",
                output_schema_version="blocked-obligation-contract-review-v0.2",
                max_output_tokens=3500,
            ),
            ContractChallenge,
        )
        challenge = ContractChallenge.model_validate(annotated.output)
        save_once(
            OUTPUT / f"reference-ownership-{VERSION}-independent-expectations.json",
            challenge.model_dump(mode="json"),
        )
        if (
            challenge.verdict != "CONSISTENT"
            or challenge.material_objections
            or {x.case_id: x.verdict for x in challenge.expectations}
            != {c["case_id"]: c["expected"] for c in cases}
        ):
            raise ValueError("Independent reference/expectation challenge disagreed; stop")
        for case in cases:
            response = await model.generate(
                ModelRequest(
                    operation_ref=f"cluster4-reference-ownership:{VERSION}:" + case["case_id"],
                    instructions=INSTRUCTIONS,
                    input_json=json.dumps(case["evaluation_input"]),
                    prompt_version="attention-review-v0.12",
                    output_schema_version="attention-review-v0.4",
                    max_output_tokens=3500,
                ),
                AttentionReviewV04,
            )
            review = AttentionReviewV04.model_validate(response.output)
            full = case["evaluation_input"]["full_context"]
            complete = (
                set(review.checked_refs) == set(full["expected_review_refs"])
                and set(review.checked_qualification_refs)
                == set(full["expected_qualification_refs"])
                and set(review.checked_meaning_refs) == {n["need_ref"] for n in full["needs"]}
            )
            matches = effective(review) == (case["expected"] == "ACCEPT")
            cited_veto = effective(review) or any(
                o.severity in {"MATERIAL", "CRITICAL"} and o.context_refs for o in review.objections
            )
            if matches and complete and effective(review):
                from pib.core.attention import AttentionContext, AttentionProposalV04

                context = AttentionContext.model_validate(case["context"])
                validate_attention(
                    context,
                    AttentionProposalV04.model_validate(case["proposal"]),
                    review,
                    context.assembled_at,
                    requirement_semantics=True,
                )
            entry = {
                "case_id": case["case_id"],
                "passed": matches and complete and cited_veto,
                "review": review.model_dump(mode="json"),
            }
            save_once(
                OUTPUT / (f"reference-ownership-{VERSION}-" + case["case_id"] + ".json"), entry
            )
            results.append(entry)
            print(case["case_id"], review.verdict, entry["passed"], flush=True)
            if not entry["passed"]:
                raise ValueError("Reference ownership calibration disagreement; stop")
        passed = True
    except Exception as exc:
        error = type(exc).__name__ + ": " + str(exc)
        raise
    finally:
        save_once(
            RESULT,
            {
                "passed": passed,
                "error": error,
                "cases": results,
                "ledger_sha256": sha(OUTPUT / "budget.json"),
                "actual_publications": 0,
            },
        )
        await provider.aclose()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("prepare", "run"))
    args = parser.parse_args()
    with operator_lock(OUTPUT):
        if args.action == "prepare":
            prepare()
        else:
            with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:
                runner.run(run())


if __name__ == "__main__":
    main()
