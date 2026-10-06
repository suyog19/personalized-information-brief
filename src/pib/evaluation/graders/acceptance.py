"""Real provider acceptance gate using a generic, non-corpus observable fixture."""

from pathlib import Path

from pib.bootstrap.model import configured_model
from pib.bootstrap.settings import Settings
from pib.evaluation.graders.semantic import GRADER_SCHEMA_VERSION, PROMPT_VERSION, grade
from pib.evaluation.harness import git_state, write_json
from pib.evaluation.models import RUBRIC_PATH, GraderResponse
from pib.model.schema import schema_hash, structured_schema


async def check_grader_schema(settings: Settings, output: Path) -> None:
    sources = {
        "SCENARIO": {
            "input": "Explain how rainbows form once.",
            "must_preserve": ["rainbow formation explanation", "one-shot"],
            "must_not_infer": ["recurring cadence"],
            "prior_conversation": [],
            "authorized_context": [],
            "expected_clarification": "NONE",
            "acceptable_uncertainty": [],
            "material_authority_rules": ["current explicit input governs"],
            "expected_terminal_class": "PROPOSAL_READY",
        },
        "USER_INPUT": {"text": "Explain how rainbows form once."},
        "PRIOR_CONVERSATION": [],
        "AUTHORIZED_CONTEXT": [],
        "AGENT_OUTPUT": {
            "working_intent": {
                "goal": {
                    "text": "Explain how rainbows form",
                    "authority": "CURRENT_USER",
                    "evidence_refs": ["turn:current"],
                },
                "lifecycle": "ONE_SHOT",
                "lifecycle_basis": {
                    "text": "once",
                    "authority": "CURRENT_USER",
                    "evidence_refs": ["turn:current"],
                },
            },
            "decision": {"action": "PROPOSE_INTENT"},
        },
        "SEMANTIC_TRACE": [],
        "FIDELITY_REVIEW": [],
        "RUNTIME_TRACE": {"policy": {"consequence_confirmation_rules": []}},
    }
    if output.exists():
        raise ValueError("acceptance output must be new")
    async with configured_model(settings) as model:
        grades, calls, notes = await grade(
            model, sources, RUBRIC_PATH.read_text(encoding="utf-8"), "generic-schema-acceptance"
        )
    output.mkdir(parents=True, exist_ok=False)
    write_json(output / "GraderResponse.schema.json", structured_schema(GraderResponse))
    commit, dirty = git_state()
    write_json(
        output / "acceptance.json",
        {
            "evidence_kind": "PROVIDER_SCHEMA_ACCEPTANCE_GENERIC_SYNTHETIC_OUTPUT",
            "implementation_base_sha": commit,
            "worktree_dirty": dirty,
            "provider": settings.model_provider,
            "configured_model": settings.model,
            "prompt_version": PROMPT_VERSION,
            "schema_version": GRADER_SCHEMA_VERSION,
            "schema_sha256": schema_hash(GraderResponse),
            "provider_schema_acceptance": "ACCEPTED" if not notes else "UNPROVEN",
            "local_output_validation": "PASSED" if not notes else "FAILED",
            "sources": sources,
            "model_calls": calls,
            "grader_outputs": [g.model_dump(mode="json") for g in grades],
            "notes": notes,
        },
    )
    print(f"Grader schema acceptance: {'ACCEPTED' if not notes else 'UNPROVEN'}", flush=True)
    if notes:
        raise ValueError("grader acceptance/validation errors; inspect preserved bounded evidence")
