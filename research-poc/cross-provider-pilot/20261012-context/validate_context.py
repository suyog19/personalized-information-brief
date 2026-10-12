"""Offline validation and safe model projection for one fixed PII research-context fixture.

No network calls, no provider credentials, no PII production mutations.
Run from repository checkout: python research-poc/cross-provider-pilot/20261012-context/validate_context.py
"""
from __future__ import annotations

import hashlib
import copy
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))

from pib.core.canonicalization import CanonicalIntent  # noqa: E402
from pib.core.intent_semantics import (  # noqa: E402
    INTENT_SEMANTICS_VERSION, Authority, Lifecycle, Polarity, Strength
)
from pib.memory.personalization import AdvisoryContext  # noqa: E402

HERE = Path(__file__).resolve().parent
FIXTURE = HERE / "context-sf01-v0.1.json"


def read_fixture() -> dict[str, Any]:
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


def validated_projection(data: dict[str, Any]) -> dict[str, Any]:
    """Return the researcher's safe, fixed inputs — NOT a new application contract."""
    assert data["fixture_kind"] == "SYNTHETIC_PRODUCTION_SHAPED_NOT_CANONICALLY_COMMITTED"
    assert data["trusted_binding"]["principal_origin"] == "SYNTHETIC_TEST_ONLY"
    assert data["trusted_binding"]["information_boundary"] == "PUBLIC"
    assert data["handling"]["no_paid_dispatch"] is True
    assert data["handling"]["allow_model_to_override_canonical_intent"] is False
    assert data["handling"]["allow_model_to_treat_advisory_as_world_evidence"] is False
    assert data["experiment_variable"]["provider_catalog_treatment"] == "EXTERNAL_EXPLICIT_PER_ARM"

    intent = CanonicalIntent.model_validate(data["canonical_intent"])
    assert intent.intent_semantics_version == INTENT_SEMANTICS_VERSION
    assert intent.version == 1
    assert intent.semantic_payload.lifecycle == Lifecycle.ONE_SHOT
    assert len(intent.semantic_payload.source_requirements) == 1
    required_source = intent.semantic_payload.source_requirements[0]
    assert required_source.strength == Strength.REQUIRED
    assert required_source.polarity == Polarity.INCLUDE
    assert required_source.meaning.authority == Authority.CURRENT_USER

    ref = data["evidence_basis"]["user_expression_ref"]
    assert set(intent.provenance_refs) == {ref}
    for meaning in (
        intent.semantic_payload.goal,
        *intent.semantic_payload.subjects,
        *(r.meaning for r in intent.semantic_payload.requirements),
        *(r.meaning for r in intent.semantic_payload.source_requirements),
        intent.semantic_payload.lifecycle_basis,
    ):
        assert meaning is not None
        assert meaning.authority == Authority.CURRENT_USER
        assert set(meaning.evidence_refs) == {ref}

    advisory = AdvisoryContext(
        task_ref=data["trusted_binding"]["task_ref"],
        purpose="research",
        outcome="EMPTY",
    )
    assert data["advisory_personalization"] == advisory.model_payload()
    assert data["fulfilment_context"]["plan"] is None
    assert data["fulfilment_context"]["status"] == "NOT_PRESENT_FOR_ON_DEMAND_CASE"
    assert data["world_knowledge"]["status"] == "NOT_IMPLEMENTED_IN_THIS_PILOT"
    assert data["world_knowledge"]["records"] == []
    assert data["prior_task_history"]["records"] == []
    assert data["initial_research_working_state"]["observations"] == []
    assert data["initial_research_working_state"]["findings"] == []
    assert data["initial_research_working_state"]["evaluator_feedback"] == []

    for file_field, sha_field in (
        ("skill_ref", "skill_sha256"),
        ("evaluator_ref", "evaluator_sha256"),
    ):
        p = (HERE / data["research_methodology"][file_field]).resolve()
        assert ROOT in p.parents, "asset must remain inside repository"
        assert hashlib.sha256(p.read_bytes()).hexdigest() == data["research_methodology"][sha_field]

    # Do not include principal/tenant identity, operation ref, credential data,
    # hidden adjudicator seeds or synthetic formation bookkeeping in model input.
    # The authoritative canonical payload is identical for all experimental arms.
    return copy.deepcopy({
        "accepted_intent": {
            "canonical_ref": intent.canonical_ref,
            "version": intent.version,
            "intent_semantics_version": intent.intent_semantics_version,
            "semantic_payload": intent.semantic_payload.model_dump(mode="json"),
            "original_expression": data["original_expression"],
            "user_expression_evidence_ref": ref,
        },
        "task_context": {
            "purpose": "research",
            "information_boundary": "PUBLIC",
            "date_of_knowledge": data["trusted_binding"]["date_of_knowledge"],
            "fulfilment_context": data["fulfilment_context"],
            "advisory_personalization": advisory.model_payload(),
            "world_knowledge": data["world_knowledge"],
            "prior_task_history": data["prior_task_history"],
        },
        "research_methodology_skill": (HERE / data["research_methodology"]["skill_ref"]).read_text(
            encoding="utf-8"
        ),
        "working_state": data["initial_research_working_state"],
    })


def main() -> None:
    payload = validated_projection(read_fixture())
    assert "PostgreSQL 15" not in json.dumps(payload), "gold answer leaked"
    print(json.dumps({"status": "OFFLINE_VALIDATED", "fixture": FIXTURE.name,
                      "intent_version": payload["accepted_intent"]["version"],
                      "context_status": payload["task_context"]["advisory_personalization"]["outcome"],
                      "world_knowledge": payload["task_context"]["world_knowledge"]["status"],
                      "model_input_sha256": hashlib.sha256(
                          json.dumps(payload, ensure_ascii=False, sort_keys=True).encode("utf-8")
                      ).hexdigest(),
                      "provider_calls": 0, "model_calls": 0}, indent=2))


if __name__ == "__main__":
    main()
