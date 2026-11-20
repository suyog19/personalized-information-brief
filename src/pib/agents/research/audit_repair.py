"""One independently authored audit correction; never a publication or retry grant."""

import json

from pib.core.research import ResearchPublication, SourceObservation
from pib.core.research_review import ResearchReviewResponse
from pib.core.research_sufficiency import validate_sufficiency_review
from pib.model.models import ModelRequest
from pib.model.ports import ModelPort

VERSION = "v0.1"
_MISSING_SUPPORT = {
    "established coverage needs inspected evidence",
    "supported claim review needs inspected evidence",
}
_VERDICT = {"ACCEPT": 0, "QUALIFY": 1, "REJECT": 2}


async def repair_audit(
    *,
    model: ModelPort,
    request: ModelRequest,
    response_type: type[ResearchReviewResponse],
    output: ResearchReviewResponse,
    proposal: ResearchPublication,
    observations: tuple[SourceObservation, ...],
) -> ResearchReviewResponse:
    audit = getattr(output, "sufficiency", None)
    if audit is None:
        return output
    try:
        validate_sufficiency_review(audit, proposal, observations)
        return output
    except ValueError as error:
        if (
            str(error) not in _MISSING_SUPPORT
            or output.verdict == "REJECT"
            or any(i.severity != "MINOR" for i in output.issues)
        ):
            raise
    payload = json.loads(request.input_json)
    payload["invalid_audit_response"] = output.model_dump(mode="json")
    repaired = await model.generate(
        request.model_copy(
            update={
                "operation_ref": request.operation_ref + ":audit-repair:1",
                "prompt_version": request.prompt_version + "-audit-repair-" + VERSION,
                "instructions": request.instructions
                + "\nAudit repair v0.1: one correction of missing inspected-evidence bindings. "
                "Use the same complete investigation and criteria. ESTABLISHED and "
                "REPORTING_OMISSION_ESTABLISHED require actual inspected supporting references. "
                "If support is absent, qualify it as UNANSWERED, UNINSPECTED or UNAVAILABLE; "
                "never invent a citation or infer report silence. Preserve all prior caveats, "
                "issues, material requirements and unsupported-claim judgments. Do not make "
                "the verdict more permissive. Reuse exact requirement labels, caveat strings, "
                "issue records and source-origin groups. Keep stopping judgment unchanged. "
                "Return a complete independent review.",
                "input_json": json.dumps(payload),
            }
        ),
        response_type,
    )
    result = response_type.model_validate(repaired.output)
    revised = getattr(result, "sufficiency", None)
    if revised is None:
        raise ValueError("audit repair omitted sufficiency")
    validate_sufficiency_review(revised, proposal, observations)
    old_requirements = {r.requirement: r for r in audit.requirements}
    new_requirements = {r.requirement: r for r in revised.requirements}
    new_claims = {c.finding_ref: c for c in revised.claims}
    if (
        _VERDICT[result.verdict] < _VERDICT[output.verdict]
        or not set(output.caveats).issubset(result.caveats)
        or not {i.model_dump_json() for i in output.issues}.issubset(
            {i.model_dump_json() for i in result.issues}
        )
        or any(
            key not in new_requirements
            or (r.material and not new_requirements[key].material)
            or (not r.reported_faithfully and new_requirements[key].reported_faithfully)
            or (
                r.status not in {"ESTABLISHED", "REPORTING_OMISSION_ESTABLISHED"}
                and new_requirements[key].status
                in {"ESTABLISHED", "REPORTING_OMISSION_ESTABLISHED"}
            )
            for key, r in old_requirements.items()
        )
        or any(not c.supported and new_claims[c.finding_ref].supported for c in audit.claims)
        or (not audit.summary_supported and revised.summary_supported)
        or (not audit.qualifications_preserved and revised.qualifications_preserved)
        or revised.stopping != audit.stopping
        or {(tuple(sorted(g.observation_refs)), g.common_origin) for g in audit.source_origins}
        != {(tuple(sorted(g.observation_refs)), g.common_origin) for g in revised.source_origins}
    ):
        raise ValueError("audit repair weakened retained judgments")
    return result
