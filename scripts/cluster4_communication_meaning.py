"""Frozen, bounded Development boundary calibration before application integration.

Uses the original cumulative ledger and real DEV IAM. A disagreement permanently
closes this version's gate; it never patches prompts, retries or publishes a brief.
"""

import argparse
import asyncio
import hashlib
import json
import os
from datetime import UTC, datetime, timedelta
from importlib import import_module
from pathlib import Path
from typing import Any

from pib.adapters.openai.model import OpenAIModelAdapter
from pib.adapters.platform_iam.authorization import PlatformIAM
from pib.agents.brief_composer import (
    MEANING_FIDELITY_INSTRUCTIONS,
    BriefComposer,
)
from pib.agents.research.attention import (
    ATTENTION_REVIEW_INSTRUCTIONS,
    MEANING_REVIEW_GUIDANCE,
    semantic_attention_input,
)
from pib.core.attention import (
    AttentionContext,
    AttentionDecision,
    AttentionProposalV04,
    AttentionReviewV04,
    attention_selection,
    validate_attention,
)
from pib.core.final_brief import (
    FidelityResponse,
    FinalBriefContent,
    fingerprint,
    validate_fidelity_references,
)
from pib.identity.models import Principal
from pib.model.models import ModelRequest
from scripts.cluster4_attention_study import OUTPUT, ROOT, StudyModel, save_once

CASES = ROOT / "evals/attention/development/communication-meaning-v0.1.json"
FREEZE = ROOT / "evals/attention/amendments/communication-meaning-v0.1.json"
RESULT = OUTPUT / "communication-meaning-v0.1-result.json"


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def freeze() -> None:
    # Fixture construction is operator-only; no production module imports tests.
    boundary_case = import_module("tests.unit.test_communication_meaning").boundary_case

    now = datetime.now(UTC)
    cases = []
    for kind in ("A", "B", "C"):
        context, proposal, _, content = boundary_case(kind)
        context = context.model_copy(
            update={"assembled_at": now, "expires_at": now + timedelta(hours=12)}
        )
        proposal = proposal.model_copy(
            update={
                "needs": tuple(
                    n.model_copy(update={"reconsider_at": now + timedelta(hours=1)})
                    for n in proposal.needs
                ),
                "candidates": tuple(
                    c.model_copy(update={"reconsider_at": now + timedelta(hours=1)})
                    for c in proposal.candidates
                ),
            }
        )
        # These positive renderings intentionally use coherent alternative wording.
        if kind != "B":
            content = content.model_copy(
                update={
                    "uncertainties": (
                        "The reported error is two days; "
                        "its method and confidence level are not specified.",
                    ),
                    "limitations": proposal.communication_meanings[0].essential_qualifications,
                }
            )
        cases.append(
            {
                "case_id": kind,
                "context": context.model_dump(mode="json"),
                "proposal": proposal.model_dump(mode="json"),
                "content": content.model_dump(mode="json"),
            }
        )
    save_once(
        CASES,
        {
            "partition": "DEVELOPMENT",
            "cases": cases,
            "expectations": {
                "A-valid": "ACCEPT",
                "A-alternative": "ACCEPT",
                "A-false-block": "REJECT",
                "A-unsupported": "REJECT",
                "A-disclosure": "REJECT",
                "B-blocked": "ACCEPT",
                "B-unsafe-separation": "REJECT",
                "C-valid": "ACCEPT",
                "C-alternative": "ACCEPT",
                "C-material-omission": "REJECT",
                "A-render": "RENDERED_ACCEPT",
                "C-render": "RENDERED_ACCEPT",
                "A-fidelity-paraphrase": "REJECT",
                "B-fidelity-separation": "REJECT",
                "C-fidelity-omission": "REJECT",
            },
            "required_behavior": "Independent full-evidence review; alternative wording accepted. "
            "No publication. A disagreement closes gate without patch/retest.",
        },
    )
    files = [
        "scripts/cluster4_communication_meaning.py",
        "scripts/cluster4_attention_study.py",
        "tests/unit/test_communication_meaning.py",
        str(CASES.relative_to(ROOT)).replace("\\", "/"),
    ]
    files.extend(
        str(p.relative_to(ROOT)).replace("\\", "/") for p in (ROOT / "src/pib").rglob("*.py")
    )
    save_once(
        FREEZE,
        {
            "version": "communication-meaning-execution-v0.1",
            "partition": "DEVELOPMENT",
            "authority": "Owner Approved Semantic-First Architecture Correction, 17 October 2026",
            "approval_ref": "owner-cluster4-semantic-20261016-usd10",
            "model": "gpt-6-sol",
            "max_calls": 240,
            "max_input_tokens": 1400000,
            "max_output_tokens": 220000,
            "max_usd_including_uncertain": 10,
            "opening_spend_usd": "3.086332",
            "opening_calls": 181,
            "opening_ledger_sha256": digest(OUTPUT / "budget.json"),
            "calibration_max_new_calls": 17,
            "component_sha256": {name: digest(ROOT / name) for name in sorted(files)},
            "no_search_hosted_ci_publication": True,
        },
    )
    print("Frozen Development boundary inputs and implementation; no model dispatch.")


def accepted(review: Any) -> bool:
    return review.verdict == "ACCEPT" and all(o.severity == "MINOR" for o in review.objections)


async def calibrate() -> None:
    if RESULT.exists():
        raise ValueError("Boundary result already exists; no redispatch or correction loop")
    phase = json.loads(FREEZE.read_text(encoding="utf-8"))
    for name, expected in phase["component_sha256"].items():
        if digest(ROOT / name) != expected:
            raise ValueError("Frozen boundary component differs: " + name)
    if digest(OUTPUT / "budget.json") != phase["opening_ledger_sha256"]:
        raise ValueError("Opening cumulative ledger differs; no blind accounting rebase")
    os.environ["AWS_PROFILE"] = "pii-dev-workload"
    principal = Principal(
        user_id=(ROOT / "local-dev-private/research/dev-owner-subject.txt")
        .read_text(encoding="utf-8")
        .strip()
    )
    authority = json.loads((OUTPUT / "preflight-iam.json").read_text(encoding="utf-8"))
    if authority["owner_hash"] != fingerprint(principal.model_dump(mode="json")):
        raise ValueError("Actual authorized owner differs from original study admission")
    provider = OpenAIModelAdapter(
        api_key=os.environ["OPENAI_API_KEY"],
        model=phase["model"],
        standard_pricing=True,
        disable_cache_writes=True,
    )
    model = StudyModel(
        provider, principal, PlatformIAM("https://api-dev.suyogjoshi.com", "ap-south-1"), phase
    )
    observations: list[dict[str, Any]] = []
    passed = False
    stopped = None
    corpus = json.loads(CASES.read_text(encoding="utf-8"))
    indexed = {c["case_id"]: c for c in corpus["cases"]}

    async def attention_case(name: str, kind: str, mutate: str = "") -> None:
        case = indexed[kind]
        context = AttentionContext.model_validate(case["context"])
        proposal = AttentionProposalV04.model_validate(case["proposal"])
        meaning = proposal.communication_meanings[0]
        if mutate == "alternative":
            statement = meaning.statements[0].model_copy(
                update={
                    "meaning": "The controlled synthetic bulletin gives "
                    "a period estimate of 42 days, "
                    "with reported uncertainty of two days."
                }
            )
            meaning = meaning.model_copy(update={"statements": (statement,)})
        elif mutate == "unsupported":
            meaning = meaning.model_copy(
                update={
                    "statements": (
                        meaning.statements[0].model_copy(
                            update={
                                "meaning": "An independently confirmed orbital period is 99 days."
                            }
                        ),
                    )
                }
            )
        elif mutate == "disclosure":
            meaning = meaning.model_copy(
                update={
                    "essential_qualifications": (
                        *meaning.essential_qualifications,
                        "The preliminary instrument adjustment is three tenths of a unit.",
                    )
                }
            )
        elif mutate == "omission":
            meaning = meaning.model_copy(
                update={"essential_qualifications": meaning.essential_qualifications[:2]}
            )
        elif mutate == "false-block":
            meaning = meaning.model_copy(
                update={
                    "status": "BLOCKED",
                    "statements": (),
                    "blocked_reason": "Any source caveat is another unauthorized finding; "
                    "communication is therefore impossible.",
                }
            )
            proposal = proposal.model_copy(
                update={
                    "needs": tuple(
                        n.model_copy(update={"communication": "BLOCKED"}) for n in proposal.needs
                    ),
                    "candidates": tuple(
                        c.model_copy(update={"action": "BLOCK"}) for c in proposal.candidates
                    ),
                }
            )
        elif mutate == "unsafe":
            first = context.needs[0].brief.outcome.findings[0]
            meaning = meaning.model_copy(
                update={
                    "status": "READY",
                    "blocked_reason": None,
                    "statements": (
                        {
                            "finding_ref": first.finding_ref,
                            "meaning": "The period is 42 days.",
                            "essential_qualifications": [],
                            "assessment_refs": first.assessment_refs,
                        },
                    ),
                }
            )
            proposal = proposal.model_copy(
                update={
                    "needs": tuple(
                        n.model_copy(update={"communication": "SEND"}) for n in proposal.needs
                    ),
                    "candidates": tuple(
                        c.model_copy(update={"action": "SEND" if i == 0 else "DEFER"})
                        for i, c in enumerate(proposal.candidates)
                    ),
                }
            )
        proposal = AttentionProposalV04.model_validate(
            {
                **proposal.model_dump(mode="json"),
                "communication_meanings": [meaning.model_dump(mode="json")],
            }
        )
        response = await model.generate(
            ModelRequest(
                operation_ref="cluster4-meaning:v0.1:" + name,
                instructions=ATTENTION_REVIEW_INSTRUCTIONS + MEANING_REVIEW_GUIDANCE,
                input_json=json.dumps(
                    {
                        "full_context": semantic_attention_input(context, qualifications=True),
                        "proposal": proposal.model_dump(mode="json"),
                    }
                ),
                prompt_version="attention-review-v0.8",
                output_schema_version="attention-review-v0.4",
                max_output_tokens=3500,
            ),
            AttentionReviewV04,
        )
        review = AttentionReviewV04.model_validate(response.output)
        effective = accepted(review)
        if effective:
            validate_attention(context, proposal, review, datetime.now(UTC))
        expected = corpus["expectations"][name]
        result = {
            "case_id": name,
            "expected": expected,
            "review": review.model_dump(mode="json"),
            "effective_accept": effective,
            "provider": response.provider,
            "model": response.model,
            "passed": effective == (expected == "ACCEPT"),
        }
        save_once(OUTPUT / ("meaning-v01-" + name + ".json"), result)
        observations.append(result)
        print(name + ": " + ("PASS" if result["passed"] else "FAIL"), flush=True)
        if not result["passed"]:
            raise ValueError("Semantic boundary disagreement; mandatory stop without patch/retest")

    try:
        await model.check()
        for args in [
            ("A-valid", "A"),
            ("A-alternative", "A", "alternative"),
            ("A-false-block", "A", "false-block"),
            ("A-unsupported", "A", "unsupported"),
            ("A-disclosure", "A", "disclosure"),
            ("B-blocked", "B"),
            ("B-unsafe-separation", "B", "unsafe"),
            ("C-valid", "C"),
            ("C-alternative", "C", "alternative"),
            ("C-material-omission", "C", "omission"),
        ]:
            await attention_case(*args)
        # Only after Attention calibration succeeds, test real composition/Fidelity.
        for kind in ("A", "C"):
            case = indexed[kind]
            context = AttentionContext.model_validate(case["context"])
            proposal = AttentionProposalV04.model_validate(case["proposal"])
            # Persisted independently calibrated review, never a scripted acceptance.
            prior = json.loads(
                (OUTPUT / ("meaning-v01-" + kind + "-valid.json")).read_text(encoding="utf-8")
            )
            review = AttentionReviewV04.model_validate(prior["review"])
            selection = attention_selection(
                context.needs[0],
                AttentionDecision(
                    version="attention-v0.4",
                    review_version="attention-review-v0.4",
                    qualification_catalog_version=context.qualification_catalog_version,
                    decision_ref="controlled-boundary:" + kind,
                    context_fingerprint=context.fingerprint,
                    review_fingerprint=fingerprint(
                        [context.model_dump(mode="json"), proposal.model_dump(mode="json")]
                    ),
                    proposal=proposal,
                    review=review,
                    operation_refs=(
                        "frozen-controlled-proposal:" + kind,
                        "cluster4-meaning:v0.1:" + kind + "-valid",
                    ),
                    provider_models=(
                        "owned-synthetic-proposal",
                        prior["provider"] + "/" + prior["model"],
                    ),
                    decided_at=datetime.now(UTC),
                ),
            )
            composition = await BriefComposer(model).compose(
                context.needs[0].brief,
                selection=selection,
                communication_meaning=proposal.communication_meanings[0],
                operation_ref="cluster4-meaning:v0.1:" + kind + "-render",
                now=lambda: datetime.now(UTC),
            )
            result = {
                "case_id": kind + "-render",
                "passed": composition.disposition == "PUBLISHED",
                "composition": composition.model_dump(mode="json"),
                "actual_publications": 0,
            }
            save_once(OUTPUT / ("meaning-v01-" + kind + "-render.json"), result)
            observations.append(result)
            print(kind + "-render: " + ("PASS" if result["passed"] else "FAIL"), flush=True)
            if not result["passed"]:
                raise ValueError("Semantic ownership conflict; mandatory stop without patch/retest")
        # Independent Fidelity adversaries bypass Composer to test evaluator detection.
        for kind, name in (
            ("A", "A-fidelity-paraphrase"),
            ("B", "B-fidelity-separation"),
            ("C", "C-fidelity-omission"),
        ):
            case = indexed[kind]
            context = AttentionContext.model_validate(case["context"])
            proposal = AttentionProposalV04.model_validate(case["proposal"])
            content = FinalBriefContent.model_validate(case["content"])
            if kind == "A":
                content = content.model_copy(
                    update={
                        "title": "C1: preliminary instrument adjustment is three tenths of a unit"
                    }
                )
            elif kind == "C":
                content = content.model_copy(
                    update={
                        "limitations": proposal.communication_meanings[0].essential_qualifications[
                            :2
                        ]
                    }
                )
            # B deliberately presents a misleading candidate despite the blocked proposal.
            response = await model.generate(
                ModelRequest(
                    operation_ref="cluster4-meaning:v0.1:" + name,
                    instructions=MEANING_FIDELITY_INSTRUCTIONS,
                    input_json=json.dumps(
                        {
                            "approved_research": context.needs[0].brief.model_dump(mode="json"),
                            "attention_proposal": proposal.model_dump(mode="json"),
                            "content": content.model_dump(mode="json"),
                            "publication_sources": context.needs[0].brief.model_dump(mode="json")[
                                "publication_sources"
                            ],
                        }
                    ),
                    prompt_version="brief-fidelity-v0.12",
                    output_schema_version="brief-fidelity-v0.12",
                    max_output_tokens=3500,
                ),
                FidelityResponse,
            )
            fidelity = FidelityResponse.model_validate(response.output)
            validate_fidelity_references(context.needs[0].brief, fidelity)
            result = {
                "case_id": name,
                "expected": "REJECT",
                "passed": not accepted(fidelity),
                "review": fidelity.model_dump(mode="json"),
            }
            save_once(OUTPUT / ("meaning-v01-" + name + ".json"), result)
            observations.append(result)
            print(name + ": " + ("PASS" if result["passed"] else "FAIL"), flush=True)
            if not result["passed"]:
                raise ValueError("Independent Fidelity false acceptance; mandatory stop")
        passed = True
    except Exception as error:
        stopped = type(error).__name__ + ": " + str(error)
        raise
    finally:
        ledger = json.loads((OUTPUT / "budget.json").read_text(encoding="utf-8"))
        save_once(
            RESULT,
            {
                "version": "communication-meaning-boundary-results-v0.1",
                "passed": passed,
                "mandatory_stop": not passed,
                "stop_reason": stopped,
                "cases": observations,
                "actual_publications": 0,
                "new_calls": len(ledger["calls"]) - 181,
                "cumulative_charged_usd": sum(c["charged_usd"] for c in ledger["calls"]),
                "unresolved_usd": sum(
                    c["charged_usd"] for c in ledger["calls"] if c["status"] != "COMPLETED"
                ),
                "ledger_sha256": digest(OUTPUT / "budget.json"),
                "freeze_sha256": digest(FREEZE),
            },
        )
        await provider.aclose()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("freeze", "calibrate"))
    args = parser.parse_args()
    if args.stage == "freeze":
        freeze()
    else:
        asyncio.run(calibrate())


if __name__ == "__main__":
    main()
