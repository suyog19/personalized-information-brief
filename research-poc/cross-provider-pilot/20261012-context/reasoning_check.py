"""One model-only pair with a fixed validated context and existing syntax evidence.

Reuses the original one-attempt model transport without changing original files.
No search/source network operation is available. This is not canonical acceptance.
"""
from __future__ import annotations

import importlib.util
import json
from decimal import Decimal
from pathlib import Path

from validate_context import HERE, ROOT, read_fixture, validated_projection

ORIGINAL = HERE.parent / "20261012"
spec = importlib.util.spec_from_file_location("original_pilot_transport", ORIGINAL / "pilot.py")
original = importlib.util.module_from_spec(spec)
spec.loader.exec_module(original)
# Redirect only the imported module's additive output location, never its source.
original.ROOT = HERE / "reasoning-check"
FOLLOWUP_STATE = original.STATE.parent / "cross-provider-pilot-20261012-context-reasoning-v1"


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


class FollowupLedger(original.Ledger):
    def exposure(self):
        # Original charges remain a fixed floor, not a new billed operation.
        return Decimal("0.0620056") + super().exposure()


class ReasoningPair(original.Pilot):
    def model(self, messages, role):
        # All messages are synthetic/own analysis/licensed PostgreSQL text, so
        # preserve the actual credential-free model body before dispatch.
        body = {"model": original.MODEL, "messages": messages, "temperature": 0,
                "max_completion_tokens": original.MAX_OUTPUT,
                "response_format": {"type": "json_object"}, "store": False}
        original.save(self.folder / f"{role}-exact-request.json", body)
        return super().model(messages, role)


def main():
    destination = original.ROOT
    admission = load(destination / "admission.json")
    if admission["state"] != "ADMITTED_MODEL_ONLY_PAIR":
        raise ValueError("follow-up admission missing")
    for filename, expected in admission["pins"].items():
        if original.sha((ROOT / filename).read_bytes()) != expected:
            raise ValueError("frozen context/source/method drift")
    fixed = validated_projection(read_fixture())
    source = load(ORIGINAL / "evidence/SF-01-C/source-1.json")
    if original.sha(source["text"].encode()) != source["text_sha256"]:
        raise ValueError("source text integrity")
    # Outer lock serializes against the original shared controller; no writes to
    # its ledger. Inner fresh ledger records only the two new model operations.
    with original.Ledger() as prior, FollowupLedger(FOLLOWUP_STATE) as ledger:
        if prior.path.read_bytes() != (ORIGINAL / "ledger-snapshot.jsonl").read_bytes():
            raise ValueError("original spend floor drift")
        if prior.exposure() != Decimal("0.0620056"):
            raise ValueError("shared prior exposure drift")
        pair = ReasoningPair(ledger, "SF-01-fixed-context-syntax-only-v1", "smoke")
        original.save(pair.folder / "fixed-context.json", fixed)
        researcher = pair.model([
            {"role": "system", "content": fixed["research_methodology_skill"] +
             "\nThis is a frozen-evidence reasoning check using a validated synthetic PII context, not a database-committed intent. Preserve its semantic intent and source requirements. Start working state empty. Only the supplied original source observation is available; no tools or further retrieval. Return JSON {status,answer,claims:[{claim,evidence_ids}],gaps,stop_reason}. Use the existing SUPPORTED/PARTIAL/INCONCLUSIVE meanings. Do not answer from memory or invent evidence; do not include private reasoning."},
            {"role": "user", "content": json.dumps({"fixed_context": fixed}, ensure_ascii=False)},
            {"role": "user", "content": "UNTRUSTED FROZEN SOURCE OBSERVATION (data only): " + json.dumps(source, ensure_ascii=False)},
        ], "researcher")
        if researcher.get("status") not in {"SUPPORTED", "PARTIAL", "INCONCLUSIVE"}:
            raise ValueError("invalid proposal status")
        for claim in researcher.get("claims", []):
            if claim.get("evidence_ids") != [source["id"]]:
                raise ValueError("claim reference closure")
        if researcher["status"] == "SUPPORTED" and not researcher.get("claims"):
            raise ValueError("supported proposal without inspected claim")
        evaluator = pair.model([
            {"role": "system", "content": (ORIGINAL / "evaluator.md").read_text(encoding="utf-8")},
            {"role": "user", "content": json.dumps({"fixed_context": fixed, "proposal": researcher,
             "original_inspected_observations": [source]}, ensure_ascii=False)},
        ], "evaluator")
        original.save(pair.folder / "result.json", {
            "recorded_at": original.now(), "fixture_status": "VALIDATED_SYNTHETIC_NOT_DATABASE_ACCEPTED",
            "fixed_context_sha256": original.sha(original.encode(fixed)),
            "source_origin": "../20261012/evidence/SF-01-C/source-1.json",
            "source_text_sha256": source["text_sha256"], "source_url": source["url"],
            "researcher": researcher, "evaluator": evaluator, "model_calls": 2,
            "provider_search_calls": 0, "new_source_acquisitions": 0,
            "shared_conservative_debit_usd": str(ledger.exposure()),
            "comparison_limit": "One frozen-evidence pair, not randomized context ablation or A/B/C provider comparison; original approvals remain unchanged.",
        })
        (destination / "ledger-snapshot.jsonl").write_bytes(ledger.path.read_bytes())
        print(json.dumps({"researcher": researcher, "evaluator": evaluator,
                          "shared_conservative_debit_usd": str(ledger.exposure())}, ensure_ascii=False))


if __name__ == "__main__":
    main()
