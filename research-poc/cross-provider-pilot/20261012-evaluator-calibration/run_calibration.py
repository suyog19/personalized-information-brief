"""Eight-case, paired Evaluator calibration. Synthetic source records only.

No provider search/fetch, no Research Agent run, no production PII changes.
'validate' is offline. 'execute' requires explicit *local* admission after
current tariff, prepaid account and ledger reconciliation checks by Codex.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import importlib.util
import json
import sys
from decimal import Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(REPO / "src"))
from pib.core.canonicalization import CanonicalIntent  # noqa: E402
from pib.memory.personalization import AdvisoryContext  # noqa: E402

PILOT_DIR = HERE.parent / "20261012"
CONTEXT_DIR = HERE.parent / "20261012-context"
spec = importlib.util.spec_from_file_location("original_calibration_transport", PILOT_DIR / "pilot.py")
pilot = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pilot)
pilot.ROOT = HERE / "execution"
PREVIOUS_DEBIT = Decimal("0.0667028")
INCREMENTAL_LIMIT = Decimal("0.50")
STATE = pilot.STATE.parent / "cross-provider-pilot-20261012-evaluator-calibration-v1"
FOLLOWUP_STATE = pilot.STATE.parent / "cross-provider-pilot-20261012-context-reasoning-v1"
BASELINE = PILOT_DIR / "evaluator.md"
TUNED = HERE / "evaluator-entailment-v1.md"
CASES = HERE / "cases.json"
ADMISSION = HERE / "admission.json"


def load(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def digest(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


class CalibrationLedger(pilot.Ledger):
    """Current calibration charges + verified closed original experiment floor."""
    def exposure(self):
        return PREVIOUS_DEBIT + super().exposure()

    def reserve(self, op, amount, request_hash, stage="comparison"):
        if self.exposure() + amount - PREVIOUS_DEBIT > INCREMENTAL_LIMIT:
            raise ValueError("calibration USD0.50 incremental stop")
        return super().reserve(op, amount, request_hash, stage)


def validate_cases():
    raw = load(CASES)
    cases = raw["cases"]
    assert len(cases) == 8
    assert len({c["id"] for c in cases}) == 8
    assert [c["split"] for c in cases].count("development") == 2
    assert [c["split"] for c in cases].count("holdout") == 6
    assert sum(c["id"].startswith("DEV-") for c in cases) == 2
    assert sum(c["id"].startswith("EVAL-") for c in cases) == 6
    for c in cases:
        assert c["source_constraint"] is None or isinstance(c["source_constraint"], str)
        assert "synthetic" in c["observation"]["text"].lower() or "fictional" in c["observation"]["text"].lower()
        assert c["observation"]["id"] == "source-1"
        assert c["proposal"]["status"] == "SUPPORTED"
        assert c["proposal"]["claims"][0]["evidence_ids"] == ["source-1"]
        assert c["proposal"]["claims"][0]["claim"] == c["claim"]
    return cases


def context_for(case):
    """Validate with PII real classes; synthetic canonical receipt is NOT claimed."""
    base = load(CONTEXT_DIR / "context-sf01-v0.1.json")
    canonical = copy.deepcopy(base["canonical_intent"])
    expression_ref = f"synthetic-evidence-{case['id'].lower()}"
    meaning = lambda t: {"text": t, "authority": "CURRENT_USER", "evidence_refs": [expression_ref]}
    payload = canonical["semantic_payload"]
    payload.update({
        "goal": meaning(case["user_intent"]), "subjects": [], "requirements": [],
        "source_requirements": (
            [{"meaning": meaning(f"Use {case['source_constraint']}."),
              "strength": "REQUIRED", "polarity": "INCLUDE", "condition": None}]
            if case["source_constraint"] else []
        ),
        "geography": None, "temporal_scope": None, "lifecycle": "ONE_SHOT",
        "lifecycle_basis": meaning("This is a one-time research question."),
        "cadence": None, "delivery": None, "unresolved_items": []
    })
    canonical["canonical_ref"] = f"synthetic-canonical-{case['id'].lower()}"
    canonical["conversation_id"] = f"synthetic-conversation-{case['id'].lower()}"
    canonical["provenance_refs"] = [expression_ref]
    record = CanonicalIntent.model_validate(canonical)
    advisory = AdvisoryContext(task_ref=f"synthetic-task-{case['id'].lower()}",
                                purpose="research", outcome="EMPTY")
    return {
        "accepted_intent": {
            "canonical_ref": record.canonical_ref,
            "version": record.version,
            "intent_semantics_version": record.intent_semantics_version,
            "semantic_payload": record.semantic_payload.model_dump(mode="json"),
            "original_expression": case["user_intent"],
            "user_expression_evidence_ref": expression_ref,
        },
        "task_context": {
            "purpose": "research", "information_boundary": "PUBLIC",
            "date_of_knowledge": "2026-10-12",
            "fulfilment_context": {"status": "NOT_PRESENT_FOR_ON_DEMAND_CASE", "plan": None},
            "advisory_personalization": advisory.model_payload(),
            "world_knowledge": {"status": "NOT_IMPLEMENTED_IN_THIS_PILOT", "records": []},
            "prior_task_history": {"status": "EMPTY", "records": []},
        }
    }


def packet_for(case):
    """Common input independent of evaluator variant. Gold file never loaded here."""
    return {
        "fixed_context": context_for(case),
        "proposal": copy.deepcopy(case["proposal"]),
        "original_inspected_observations": [copy.deepcopy(case["observation"])],
    }


def verified_previous_ledgers():
    """Require two actual local ledgers with exact committed snapshots and no holds."""
    with pilot.Ledger() as first, pilot.Ledger(FOLLOWUP_STATE) as second:
        assert first.path.read_bytes() == (PILOT_DIR / "ledger-snapshot.jsonl").read_bytes(), (
            "original shared ledger differs from snapshot"
        )
        assert second.path.read_bytes() == (CONTEXT_DIR / "reasoning-check/ledger-snapshot.jsonl").read_bytes(), (
            "context continuation ledger differs from snapshot"
        )
        assert first.exposure() + second.exposure() == PREVIOUS_DEBIT
        if {r["id"] for r in first.rows() if r["event"] == "reserve"} != {
            r["id"] for r in first.rows() if r["event"] == "reconcile"
        }:
            raise ValueError("original pending operation")
        if {r["id"] for r in second.rows() if r["event"] == "reserve"} != {
            r["id"] for r in second.rows() if r["event"] == "reconcile"
        }:
            raise ValueError("continuation pending operation")
        yield first, second


def admission_check():
    adm = load(ADMISSION)
    if adm.get("state") != "ADMITTED_MODEL_ONLY" or not (
        adm.get("read_only_account_preflight_passed")
        and adm.get("effective_tariff_verified")
        and adm.get("original_ledger_reconciled")
    ):
        raise ValueError("paid execution NOT admitted; inspect admission.json")
    if adm["previous_conservative_debit_usd"] != str(PREVIOUS_DEBIT):
        raise ValueError("prior spend floor mismatch")
    if adm["max_incremental_conservative_usd"] != str(INCREMENTAL_LIMIT):
        raise ValueError("incremental ceiling mismatch")
    if adm["model"] != pilot.MODEL:
        raise ValueError("model mismatch")
    if adm["max_calls"] != 16:
        raise ValueError("max-call authorization mismatch")
    assert adm["approved_total_budget_usd"] == "5.00"
    for relative, expected_hash in adm["pinned_files"].items():
        p = (REPO / relative).resolve()
        if not p.is_file() or digest(p) != expected_hash:
            raise ValueError(f"frozen input drift: {relative}")


def execute(split):
    cases = [c for c in validate_cases() if c["split"] == split]
    admission_check()
    # Lock all previous shared ledgers throughout the paid section. This is a
    # shared-budget reconciliation lock, not a claim of global account billing truth.
    from contextlib import contextmanager
    @contextmanager
    def older_locks():
        with pilot.Ledger() as first, pilot.Ledger(FOLLOWUP_STATE) as second:
            if first.path.read_bytes() != (PILOT_DIR / "ledger-snapshot.jsonl").read_bytes():
                raise ValueError("original ledger drift")
            if second.path.read_bytes() != (CONTEXT_DIR / "reasoning-check/ledger-snapshot.jsonl").read_bytes():
                raise ValueError("continuation ledger drift")
            if first.exposure() + second.exposure() != PREVIOUS_DEBIT:
                raise ValueError("prior exposure drift")
            for old in (first, second):
                if {r["id"] for r in old.rows() if r["event"] == "reserve"} != {
                    r["id"] for r in old.rows() if r["event"] == "reconcile"}:
                    raise ValueError("older unresolved operation")
            yield

    # Block attempts to re-execute any already-started test, regardless of
    # whether it completed. An ambiguous paid call is quarantined, not retried.
    names = [f"{c['id']}-{variant}" for c in cases for variant in ("baseline", "entailment")]
    if any((pilot.ROOT / "evidence" / name).exists() for name in names):
        raise ValueError("prior run directory exists: no repeat or automatic resume")
    if split == "holdout":
        for dev_id in ("DEV-01", "DEV-02"):
            for variant in ("baseline", "entailment"):
                if not (pilot.ROOT / "evidence" / f"{dev_id}-{variant}" / "result.json").exists():
                    raise ValueError("development baseline must be completed first")
    with older_locks(), CalibrationLedger(STATE) as ledger:
        if len([r for r in ledger.rows() if r["event"] == "reserve"]) + len(names) > 16:
            raise ValueError("16-call ceiling")
        for c in cases:
            packet = packet_for(c)
            common_hash = pilot.sha(pilot.encode(packet))
            # Order alternates per case; identical frozen packet for both variants.
            order = ("baseline", "entailment") if (int(c["id"][-2:]) % 2) else ("entailment", "baseline")
            for variant in order:
                name = f"{c['id']}-{variant}"
                agent = pilot.Pilot(ledger, name, "comparison")
                evaluator_prompt = BASELINE if variant == "baseline" else TUNED
                response = agent.model([
                    {"role": "system", "content": evaluator_prompt.read_text(encoding="utf-8")},
                    {"role": "user", "content": json.dumps(packet, ensure_ascii=False)},
                ], "evaluator")
                if response.get("verdict") not in {
                    "ACCEPT_AS_SUPPORTED", "ACCEPT_WITH_QUALIFICATIONS",
                    "REQUEST_TARGETED_INVESTIGATION", "RECOMMEND_INCONCLUSIVE",
                    "EVALUATION_BLOCKED"
                }:
                    raise ValueError("unexpected evaluator verdict; do not replay")
                pilot.save(agent.folder / "result.json", {
                    "case_id": c["id"], "split": split, "variant": variant,
                    "frozen_packet_sha256": common_hash,
                    "prompt_sha256": digest(evaluator_prompt),
                    "verdict": response["verdict"],
                    "evaluation": response,
                    "exposure_usd_after": str(ledger.exposure()),
                    "label_source": "never in model payload",
                })
                print(json.dumps({"case": c["id"], "variant": variant,
                    "verdict": response["verdict"], "total_debit_usd": str(ledger.exposure())}))
        pilot.save(pilot.ROOT / f"{split}-closed.json", {
            "split": split, "at": pilot.now(), "conservative_total_usd": str(ledger.exposure()),
            "model_provider_calls": len(names), "search_provider_calls": 0,
        })


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("action", choices=["validate", "execute"])
    ap.add_argument("--split", choices=["development", "holdout"])
    a = ap.parse_args()
    cases = validate_cases()
    packets = [packet_for(c) for c in cases]
    assert len({pilot.sha(pilot.encode(p)) for p in packets}) == 8
    assert all("expected_supported" not in json.dumps(p) for p in packets)
    assert all("operator_gold" not in json.dumps(p) for p in packets)
    if a.action == "validate":
        print(json.dumps({"status": "OFFLINE_VALIDATED", "cases": len(cases),
            "development": 2, "holdout": 6, "provider_calls": 0, "model_calls": 0}))
    else:
        if a.split is None:
            ap.error("--split is required for execute")
        execute(a.split)


if __name__ == "__main__":
    main()
