"""Byte-exact old privacy requests; new admission cannot reinterpret old authority."""

import hashlib
import json
from pathlib import Path

import pytest

from pib.adapters.model import local_knowledge_privacy as privacy
from pib.bootstrap.research_execution import research_versions
from pib.core.errors import PortError
from pib.memory.task_privacy import TaskPrivacyBuilder
from pib.runtime.policy import compatible
from tests.integration.test_integrated_research_storage import program
from tests.presentation_support import OWNER, run
from tests.unit.test_research_agent import Model

PINS = json.loads(Path("tests/fixtures/correction_privacy_versions.json").read_text())


@pytest.mark.parametrize("mode", ["raw", "typed"])
def test_legacy_complete_privacy_request_and_policy_match_the_issue225_base(mode):
    model = Model(
        {"decision": "PERMIT", "minimized_excerpt": ""}
        if mode == "raw"
        else {
            "decision": "PERMIT",
            "reason": "PERMITTED",
        }
    )
    service = privacy.LocalKnowledgePrivacy(model)
    if mode == "raw":
        assert run(service.permit_task_output(OWNER, "A controlled public measurement is 42."))
    else:
        builder = TaskPrivacyBuilder()
        builder.add("RESEARCH_OUTPUT", {"text": "A controlled public measurement is 42."})
        assert run(
            service.permit_task_context(
                OWNER,
                builder.build("TASK_RESPONSE", "synthetic-source-fingerprint"),
            )
        )
    assert len(model.calls) == 1
    assert (
        hashlib.sha256(model.calls[0][0].model_dump_json().encode()).hexdigest()
        == (PINS["legacy_request_sha256"][mode])
    )
    assert (
        hashlib.sha256(privacy.TASK_INSTRUCTIONS.encode()).hexdigest()
        == (PINS["task_instruction_sha256"])
    )


def test_privacy_schemas_capacity_and_remaining_sequence_contracts_are_unchanged():
    for name, digest in PINS["schema_sha256"].items():
        schema = getattr(privacy, name).model_json_schema()
        assert (
            hashlib.sha256(
                json.dumps(schema, ensure_ascii=False, separators=(",", ":")).encode()
            ).hexdigest()
            == digest
        )
    for path, digest in PINS["unchanged_source_sha256"].items():
        assert hashlib.sha256(Path(path).read_bytes()).hexdigest() == digest


def test_new_runtime_binding_cannot_resume_an_old_root_or_rewrite_retained_records():
    current = research_versions(program())
    old_versions = dict(current.capability_versions)
    assert old_versions.pop("model-post-response-child") == "v0.1"
    old = current.model_copy(update={"capability_versions": old_versions})
    assert old.model_validate_json(old.model_dump_json()) == old
    for before, after in ((old, current), (current, old)):
        with pytest.raises(PortError, match="VERSION_INCOMPATIBLE"):
            compatible(before, after)
