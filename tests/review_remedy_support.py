"""Synthetic reviewer-remedy ports; no private journey or source/provider calls."""

from pib.application.research_capabilities import research_capability_snapshot
from tests.unit.test_evidence_gap_recovery import configured


async def remedy_fixture(monkeypatch, *, missing=False, enabled=True, repair=True):
    execution, record, sessions, model, tools = await configured(
        monkeypatch, "finish", capacity="v0.2", gap_version="v0.2"
    )
    snapshot = research_capability_snapshot(
        inspection_feedback=False,
        html_selection=False,
        pdf_inspection=False,
    )
    if enabled:
        snapshot["versions"]["research-review-remedy"] = "v0.1"
    sessions.value = sessions.value.model_copy(
        update={
            "start": sessions.value.start.model_copy(
                update={
                    "input": {**sessions.value.start.input, "research_capabilities": snapshot},
                }
            ),
        }
    )
    original_generate = model.generate

    async def generate(request, output_type):
        response = await original_generate(request, output_type)
        if "sufficiency" in response.output:
            audit = response.output["sufficiency"]
            if not missing:
                audit["requirements"].pop()
            else:
                audit["requirements"][-1]["status"] = "UNANSWERED"
            repaired = not missing and repair and model.reviews == 2
            audit["stopping"] = "JUSTIFIED" if repaired else "PREMATURE"
            audit["stopping_reason"] = "The stated representation or evidence gap needs review."
            response.output["issues"] = (
                []
                if repaired
                else [
                    {
                        "severity": "MATERIAL",
                        "category": "coverage" if missing else "missing_recognition",
                        "summary": "The comparison needs new inspected evidence."
                        if missing
                        else "The retained representation omitted supported information.",
                        "finding_refs": []
                        if missing
                        else [model.proposal.outcome.findings[0].finding_ref],
                        "observation_refs": [] if missing else [model.sources[0].observation_ref],
                    }
                ]
            )
        return response

    model.generate = generate
    return execution, record, sessions, model, tools
