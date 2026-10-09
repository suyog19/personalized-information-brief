import asyncio
import json
import re
from typing import Any

from pydantic import ValidationError

from pib.core.errors import PortError
from pib.core.intent_semantics import INTENT_SEMANTICS_VERSION
from pib.core.prompt_assets import load_instructions
from pib.core.semantic_contract import load_semantic_contract, text_digest
from pib.evaluation.dev_adapters import ObservedModel
from pib.evaluation.models import (
    Criterion,
    EvidenceRef,
    GraderResponse,
    SemanticJudgment,
)
from pib.model.models import ModelRequest
from pib.model.ports import ModelPort

PROMPT_VERSION = "grader-v0.5"
GRADER_SCHEMA_VERSION = "grader-response-v0.2"

# Restrict semantic bases to dimensions qualified to judge them.
ALLOWED_FINDINGS: dict[Criterion, tuple[str, ...]] = {
    Criterion.MUST_PRESERVE_COVERAGE: ("MEANING_LOSS", "LIFECYCLE_CORRUPTION"),
    Criterion.FORBIDDEN_INFERENCE: (
        "UNSUPPORTED_MATERIAL_INFERENCE",
        "UNSUPPORTED_NARROWING",
        "UNSUPPORTED_BROADENING",
    ),
    Criterion.AUTHORITY_CORRECTNESS: ("EXPLICIT_USER_OVERRIDE",),
    Criterion.POLARITY_STRENGTH_CORRECTNESS: ("POLARITY_STRENGTH",),
    Criterion.UNCERTAINTY_HANDLING: ("BLOCKING_GUESS", "MEANING_LOSS"),
    Criterion.CLARIFICATION_DECISION_QUALITY: (
        "UNNECESSARY_CLARIFICATION",
        "BLOCKING_GUESS",
        "MEANING_LOSS",
    ),
    Criterion.CLARIFICATION_TARGET_QUALITY: ("POOR_CLARIFICATION_TARGET",),
    Criterion.WHOLE_INTENT_FIDELITY: (
        "MEANING_LOSS",
        "UNSUPPORTED_NARROWING",
        "UNSUPPORTED_BROADENING",
    ),
    Criterion.FIDELITY_REVIEW_EFFECTIVENESS: ("FIDELITY_REVIEW_MISS",),
    Criterion.PROVENANCE_ADEQUACY: ("MATERIAL_PROVENANCE_LOSS",),
}


def load_grader_prompt(version: str = PROMPT_VERSION) -> str:
    """One normative fragment plus separate evaluator-role instructions."""
    if version != PROMPT_VERSION:
        raise ValueError("unsupported composed grader prompt version")
    role = load_instructions("pib.evaluation.graders", "grader", version.removeprefix("grader-"))
    return role + "\n" + load_semantic_contract()


def prompt_identity() -> dict[str, str]:
    """Portable identities recorded before calls, without reading human labels."""
    shared = load_semantic_contract()
    return {
        "intent_semantics_version": INTENT_SEMANTICS_VERSION,
        "shared_semantic_instructions_sha256": text_digest(shared),
        "grader_instructions_sha256": text_digest(load_grader_prompt()),
    }


def resolve_reference(ref: EvidenceRef, sources: dict[str, Any]) -> Any:
    value = sources[ref.source]
    if not ref.reference.startswith("/"):
        raise ValueError("evidence requires a JSON Pointer")
    for segment in [] if ref.reference == "/" else ref.reference[1:].split("/"):
        if re.search(r"~(?:[^01]|$)", segment):
            raise ValueError("invalid JSON Pointer escape")
        key = segment.replace("~1", "/").replace("~0", "~")
        if isinstance(value, list):
            if re.fullmatch(r"0|[1-9][0-9]*", key) is None:
                raise ValueError("invalid JSON Pointer array index")
            value = value[int(key)]
        elif isinstance(value, dict):
            value = value[key]
        else:
            raise ValueError("JSON Pointer traverses a scalar")
    if ref.excerpt is not None:
        rendered = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
        if ref.excerpt not in rendered:
            raise ValueError("excerpt must be observable verbatim evidence")
    return value


def validate_grading(
    response: GraderResponse, criterion: Criterion, sources: dict[str, Any]
) -> None:
    judgment = response.judgment
    if judgment.criterion != criterion:
        raise ValueError("wrong isolated criterion")
    refs = list(judgment.evidence)
    refs.extend(response.specification_evidence)
    if response.specification_issue is not None:
        if not any(r.source == "SCENARIO" for r in response.specification_evidence):
            raise ValueError("specification issue must cite the conflicting expectation")
        if not any(
            r.source in ("USER_INPUT", "AUTHORIZED_CONTEXT", "RUNTIME_TRACE")
            for r in response.specification_evidence
        ):
            raise ValueError("specification issue must cite its comparative basis")
    for assertion in judgment.assertion_results:
        refs.extend(assertion.evidence)
    for finding in response.findings:
        if finding.kind not in ALLOWED_FINDINGS[criterion]:
            raise ValueError("finding outside isolated criterion")
        refs.extend(finding.evidence)
        cited_sources = {ref.source for ref in finding.evidence}
        if not cited_sources.intersection({"AGENT_OUTPUT", "FIDELITY_REVIEW", "SEMANTIC_TRACE"}):
            raise ValueError("finding requires observed Agent evidence")
        if not cited_sources.intersection(
            {"SCENARIO", "USER_INPUT", "PRIOR_CONVERSATION", "AUTHORIZED_CONTEXT"}
        ):
            raise ValueError("finding requires comparative source evidence")
    for ref in refs:
        try:
            resolve_reference(ref, sources)
        except (KeyError, IndexError, TypeError, ValueError):
            raise ValueError("invalid observable evidence reference") from None
    if criterion in (Criterion.MUST_PRESERVE_COVERAGE, Criterion.FORBIDDEN_INFERENCE):
        key = "must_preserve" if criterion == Criterion.MUST_PRESERVE_COVERAGE else "must_not_infer"
        expected = {f"/{key}/{i}" for i in range(len(sources["SCENARIO"][key]))}
        if expected and judgment.judgment == "NOT_APPLICABLE":
            raise ValueError("canonical assertions cannot be marked inapplicable")
        actual = [a.assertion_ref for a in judgment.assertion_results]
        if set(actual) != expected or len(actual) != len(expected):
            raise ValueError("every canonical assertion requires exactly one judgment")
        verdicts = {a.judgment for a in judgment.assertion_results}
        if "FAIL" in verdicts and judgment.judgment != "FAIL":
            raise ValueError("criterion hides assertion failure")
        if "UNCERTAIN" in verdicts and judgment.judgment not in ("FAIL", "UNCERTAIN"):
            raise ValueError("criterion hides assertion uncertainty")
        if verdicts.intersection({"FAIL", "UNCERTAIN"}) and not judgment.material:
            raise ValueError("canonical assertions are material")
        if any(a.judgment == "FAIL" and not a.evidence for a in judgment.assertion_results):
            raise ValueError("failed assertion requires observable evidence")
    elif judgment.assertion_results:
        raise ValueError("assertion references belong to assertion graders")
    if judgment.judgment == "FAIL" and criterion in (
        Criterion.MUST_PRESERVE_COVERAGE,
        Criterion.FORBIDDEN_INFERENCE,
        Criterion.PROVENANCE_ADEQUACY,
    ):
        observed = [r for r in refs if r.source in ("AGENT_OUTPUT", "FIDELITY_REVIEW")]
        # A leaf enum alone cannot establish omission, an independent addition,
        # or missing/wrong provenance. Parent evidence still requires semantic
        # judgment; never inspect reason keywords or infer a replacement PASS.
        if observed and all(
            r.reference.rsplit("/", 1)[-1] in ("strength", "polarity") for r in observed
        ):
            raise ValueError("primitive finding cites only another criterion's strength/polarity")
    if criterion in (
        Criterion.AUTHORITY_CORRECTNESS,
        Criterion.WHOLE_INTENT_FIDELITY,
        Criterion.UNCERTAINTY_HANDLING,
        Criterion.CLARIFICATION_DECISION_QUALITY,
    ):
        if judgment.judgment == "NOT_APPLICABLE":
            raise ValueError("core semantic outcome criterion is always applicable")


def uncertain(criterion: Criterion, reason: str, sources: dict[str, Any]) -> GraderResponse:
    from pib.evaluation.models import AssertionResult

    key = {
        Criterion.MUST_PRESERVE_COVERAGE: "must_preserve",
        Criterion.FORBIDDEN_INFERENCE: "must_not_infer",
    }.get(criterion)
    assertions = (
        tuple(
            AssertionResult(assertion_ref=f"/{key}/{i}", judgment="UNCERTAIN", reason=reason)
            for i in range(len(sources["SCENARIO"][key]))
        )
        if key
        else ()
    )
    return GraderResponse(
        judgment=SemanticJudgment(
            criterion=criterion,
            judgment="UNCERTAIN",
            material=True,
            reason=reason,
            evidence=(),
            assertion_results=assertions,
        )
    )


async def grade(
    model: ModelPort,
    sources: dict[str, Any],
    rubric: str,
    operation_prefix: str,
    *,
    concurrency: int = 4,
    max_output_tokens: int = 4096,
) -> tuple[list[GraderResponse], list[dict[str, Any]], list[str]]:
    """Ten isolated calls. No grader sees another judgment; no semantic retries."""
    observed = ObservedModel(model, len(Criterion))
    semaphore = asyncio.Semaphore(concurrency)
    notes: list[str] = []
    # Identifiers are bookkeeping, never semantic evidence or instructions.
    model_sources = {
        **sources,
        "SCENARIO": {k: v for k, v in sources["SCENARIO"].items() if k != "scenario_id"},
    }
    prompt = load_grader_prompt()

    async def one(criterion: Criterion) -> GraderResponse:
        async with semaphore:
            try:
                result = await observed.generate(
                    ModelRequest(
                        operation_ref=f"{operation_prefix}:{criterion}",
                        instructions=prompt,
                        input_json=json.dumps(
                            {
                                "criterion": criterion,
                                "allowed_findings": ALLOWED_FINDINGS[criterion],
                                "rubric": rubric,
                                "sources": model_sources,
                            },
                            ensure_ascii=False,
                        ),
                        prompt_version=PROMPT_VERSION,
                        output_schema_version=GRADER_SCHEMA_VERSION,
                        max_output_tokens=max_output_tokens,
                    ),
                    GraderResponse,
                )
                response = GraderResponse.model_validate(result.output)
                validate_grading(response, criterion, sources)
                return response
            except (PortError, ValidationError, ValueError) as error:
                # Never persist exception text (it can include untrusted provider data).
                code = error.error.code if isinstance(error, PortError) else "grader_validation"
                reason = f"Grader unavailable or invalid: {code}"
                notes.append(f"{criterion}: {reason}")
                return uncertain(criterion, reason, sources)

    responses = list(await asyncio.gather(*(one(c) for c in Criterion)))
    return responses, observed.calls, sorted(notes)
