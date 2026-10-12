"""Offline CP-01 fixture validation and research model-input projection.

The fixture is synthetically shaped like the current PII CanonicalIntent, but was
not committed by the PII canonicalization service. No provider or model calls.
"""
from __future__ import annotations

import copy
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(REPO / "src"))

from pib.core.canonicalization import CanonicalIntent  # noqa: E402
from pib.core.intent_semantics import (  # noqa: E402
    INTENT_SEMANTICS_VERSION, Authority, Lifecycle, Polarity, Strength
)
from pib.memory.personalization import AdvisoryContext  # noqa: E402

FIXTURE = HERE / "context-cp01-v0.1.json"
ORIGINAL_INTENTS = HERE.parent / "20261012" / "intents.json"
METHOD_DIR = HERE.parent / "20261012"
TOPICS = ("permission scope", "user consent", "revocation", "auditing",
          "operational complexity", "failure and security risks")


def read_fixture() -> dict[str, Any]:
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


def model_projection(data: dict[str, Any]) -> dict[str, Any]:
    """Freeze legitimate model-facing semantics; omit synthetic identity/policy internals."""
    assert data["fixture_kind"] == "SYNTHETIC_PRODUCTION_SHAPED_NOT_CANONICALLY_COMMITTED"
    assert data["trusted_binding"]["principal_origin"] == "SYNTHETIC_TEST_ONLY"
    assert data["trusted_binding"]["information_boundary"] == "PUBLIC"
    assert data["handling"]["no_paid_dispatch"] is True
    assert data["handling"]["allow_model_to_override_canonical_intent"] is False
    assert data["handling"]["allow_model_to_treat_advisory_as_world_evidence"] is False
    assert data["experiment_variable"]["provider_catalog_treatment"] == (
        "FROZEN_ELIGIBLE_TOOLS_WITH_EXPLICIT_COMPARISON_ARMS"
    )
    original = json.loads(ORIGINAL_INTENTS.read_text(encoding="utf-8"))["CP-01"]
    assert data["original_expression"] == original, "accepted original expression drift"

    intent = CanonicalIntent.model_validate(data["canonical_intent"])
    assert intent.intent_semantics_version == INTENT_SEMANTICS_VERSION
    assert intent.version == 1
    assert intent.semantic_payload.lifecycle == Lifecycle.ONE_SHOT
    assert intent.semantic_payload.source_requirements == (), (
        "no source was mandated by user; do not insert source policy"
    )
    assert len(intent.semantic_payload.requirements) == 7
    assert len(intent.semantic_payload.subjects) == 2
    ref = data["evidence_basis"]["user_expression_ref"]
    assert intent.provenance_refs == (ref,)
    meanings = (
        intent.semantic_payload.goal, *intent.semantic_payload.subjects,
        *(r.meaning for r in intent.semantic_payload.requirements),
        intent.semantic_payload.lifecycle_basis
    )
    for m in meanings:
        assert m is not None and m.authority == Authority.CURRENT_USER
        assert m.evidence_refs == (ref,)

    for topic, requirement in zip(TOPICS, intent.semantic_payload.requirements[:6]):
        assert topic in requirement.meaning.text.casefold()
        assert requirement.strength == Strength.REQUIRED
        assert requirement.polarity == Polarity.INCLUDE
    exclusion = intent.semantic_payload.requirements[-1]
    assert exclusion.strength == Strength.REQUIRED
    assert exclusion.polarity == Polarity.EXCLUDE
    assert "implementation" in exclusion.meaning.text.lower()

    advisory = AdvisoryContext(task_ref=data["trusted_binding"]["task_ref"],
                               purpose="research", outcome="EMPTY")
    assert data["advisory_personalization"] == advisory.model_payload()
    assert data["fulfilment_context"]["plan"] is None
    assert data["fulfilment_context"]["status"] == "NOT_PRESENT_FOR_ON_DEMAND_CASE"
    assert data["world_knowledge"]["status"] == "NOT_IMPLEMENTED_IN_THIS_PILOT"
    assert data["world_knowledge"]["records"] == []
    assert data["prior_task_history"]["records"] == []
    assert not data["initial_research_working_state"]["observations"]
    assert not data["initial_research_working_state"]["findings"]

    for asset, expected in (
        ("research-skill.md", data["research_methodology"]["skill_sha256"]),
        ("evaluator.md", data["research_methodology"]["evaluator_sha256"]),
    ):
        assert hashlib.sha256((METHOD_DIR / asset).read_bytes()).hexdigest() == expected

    return copy.deepcopy({
        "accepted_intent": {
            "canonical_ref": intent.canonical_ref, "version": intent.version,
            "intent_semantics_version": intent.intent_semantics_version,
            "semantic_payload": intent.semantic_payload.model_dump(mode="json"),
            "original_expression": original,
            "user_expression_evidence_ref": ref,
        },
        "task_context": {
            "purpose": "research",
            "information_boundary": "PUBLIC",
            "as_of_date": data["trusted_binding"]["date_of_knowledge"],
            "fulfilment_context": data["fulfilment_context"],
            "advisory_personalization": advisory.model_payload(),
            "world_knowledge": data["world_knowledge"],
            "prior_task_history": data["prior_task_history"],
        },
        "research_methodology_skill": (METHOD_DIR / "research-skill.md").read_text(
            encoding="utf-8"
        ),
        "working_state": data["initial_research_working_state"],
    })


def main() -> None:
    projection = model_projection(read_fixture())
    encoded = json.dumps(projection, ensure_ascii=False, sort_keys=True).encode()
    assert b"synthetic-operator" not in encoded
    print(json.dumps({"status": "OFFLINE_VALIDATED",
                      "accepted_intent_version": 1,
                      "context_sha256": hashlib.sha256(encoded).hexdigest(),
                      "advisory_status": "EMPTY",
                      "world_knowledge_status": "NOT_IMPLEMENTED_IN_THIS_PILOT",
                      "model_calls": 0, "search_calls": 0}, indent=2))


if __name__ == "__main__":
    main()
