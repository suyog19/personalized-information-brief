"""Offline-first, manually reviewed bounded acceptance gate for issue #29."""

import argparse
import asyncio
import copy
import hashlib
import json
import os
from pathlib import Path

from pib.agents.intent_formation.agent import IntentFormationAgent
from pib.agents.intent_formation.models import FidelityReview, WorkingIntent
from pib.agents.intent_formation.semantic_models import FormationResponse
from pib.bootstrap.model import configured_model
from pib.bootstrap.settings import Settings
from pib.core.errors import PortError
from pib.evaluation.corpus import Partition, load_corpus
from pib.evaluation.dev_adapters import DevelopmentMemory, DevelopmentTelemetry, ObservedModel
from pib.evaluation.harness import git_state
from pib.evaluation.semantic_smoke import scenario_input
from pib.model.models import ModelResponse, ModelUsage
from pib.model.schema import structured_schema

CORPUS = Path("evals/intent-formation/semantic-cleanliness-v0.1/scenarios.jsonl")
MANIFEST = CORPUS.parent / "closure-plan.json"
MAX_CALLS = 7
MAX_SPEND_MICRO_USD = 2_000_000
RESERVATION_MICRO_USD = 150_000
MAX_OUTPUT_TOKENS = 4096
MAX_REQUEST_BYTES = 32768
APPROVED_OUTPUT = Path("evals/intent-formation/results/issue-29-final-closure-v1")
CAPTURED_SUMMARY = Path(
    "evals/intent-formation/evidence/semantic-cleanliness-v0.1/final-closure/summary.json"
)
REVIEW_CHECKS = (
    "semantic_cleanliness",
    "user_meaning",
    "authority_provenance",
    "strength_polarity",
    "unresolved_meaning",
    "necessary_clarification",
    "fidelity_repair",
)


def digest(value):
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()


def save(path, value):
    """Atomic ledger replacement; reserve attempts before sending."""
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    temp.replace(path)


def gate_plan():
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    dev = load_corpus(CORPUS)
    val = load_corpus(CORPUS, Partition.VALIDATION)
    scenarios = {
        s.scenario_id: s for s in dev + val if s.scenario_id in ("IF-DEV-101", "IF-VAL-101")
    }
    cases = [
        {"id": "IF-DEV-101", "group": "supplemental-dev", "cap": 2},
        {"id": "lifecycle-basis-narration", "group": "probe", "field": "lifecycle_basis", "cap": 3},
        {"id": "IF-VAL-101", "group": "supplemental-val", "cap": 2},
    ]
    if scenarios["IF-DEV-101"].domain == scenarios["IF-VAL-101"].domain:
        raise ValueError("Development/Validation must use different domains")
    fingerprints = {key: digest(s.model_dump(mode="json")) for key, s in scenarios.items()}
    if fingerprints != manifest["scenario_sha256"]:
        raise ValueError("Frozen case changed; review the plan before paid execution")
    plan = {
        "execution": "DISABLED",
        "provider_calls": 0,
        "model": "gpt-6-sol",
        "cases": cases,
        "scenario_sha256": fingerprints,
        "trials_per_case": 1,
        "semantic_scenarios": 2,
        "probes": 1,
        "grader_calls": 0,
        "hard_provider_call_ceiling": MAX_CALLS,
        "hard_additional_budget_usd": "2.00",
        "reserved_per_call_usd": "0.15",
        "maximum_total_reservation_usd": "1.05",
        "service_tier": "default",
        "optional_control": "SKIPPED_REUSE_HISTORICAL",
        "input_framing_allowance_tokens": 4096,
        "standard_worst_case_usd": "0.93184",
        "max_output_tokens": MAX_OUTPUT_TOKENS,
        "max_request_bytes": MAX_REQUEST_BYTES,
        "manual_review_checks": list(REVIEW_CHECKS),
        "holdout": "Not loaded or executed",
        "manifest_sha256": digest(manifest),
    }
    if len(cases) != 3 or sum(c["cap"] for c in cases) != MAX_CALLS:
        raise ValueError("Invalid bounded gate size or budget")
    return plan, scenarios


class EvaluationUnavailable(RuntimeError):
    """Incomplete evidence, never an automatic semantic failure."""


class QuotaGuard:
    def __init__(
        self,
        inner,
        *,
        max_calls=MAX_CALLS,
        ledger=None,
        ledger_path=None,
        case_id="test",
        case_cap=4,
    ):
        if not 1 <= max_calls <= MAX_CALLS:
            raise ValueError("Provider-call cap must be between 1 and 7")
        self.inner, self.max_calls = inner, max_calls
        self.ledger = ledger if ledger is not None else {"calls": []}
        self.calls = self.ledger["calls"]
        self.ledger_path, self.case_id, self.case_cap = ledger_path, case_id, case_cap
        self.stopped = False

    def persist(self):
        if self.ledger_path:
            save(self.ledger_path, self.ledger)

    async def generate(self, request, output_type):
        identity = self.ledger.get("identity")
        if identity and git_state() != (identity["implementation_sha"], False):
            raise EvaluationUnavailable("Implementation changed during execution; stop")
        if self.stopped:
            raise EvaluationUnavailable("Provider refusal; no further calls")
        if len(self.calls) >= self.max_calls:
            raise EvaluationUnavailable("Explicit provider-call cap reached; no further calls")
        if sum(c["case_id"] == self.case_id for c in self.calls) >= self.case_cap:
            raise EvaluationUnavailable("Case provider-call cap reached")
        if output_type not in (FormationResponse, FidelityReview):
            raise EvaluationUnavailable("Only Formation/Fidelity calls are authorized")
        if request.max_output_tokens > MAX_OUTPUT_TOKENS:
            raise EvaluationUnavailable("Output token ceiling exceeded")
        body = {
            "model": "gpt-6-sol",
            "instructions": request.instructions,
            "input": request.input_json,
            "store": False,
            "service_tier": "default",
            "max_output_tokens": request.max_output_tokens,
            "text": {
                "format": {
                    "type": "json_schema",
                    "name": output_type.__name__,
                    "schema": structured_schema(output_type),
                    "strict": True,
                }
            },
        }
        size = len(json.dumps(body, ensure_ascii=False).encode("utf-8"))
        if size > MAX_REQUEST_BYTES:
            raise EvaluationUnavailable("Request byte ceiling exceeded; no automatic increase")
        reserved = sum(c.get("reserved_micro_usd", RESERVATION_MICRO_USD) for c in self.calls)
        if reserved + RESERVATION_MICRO_USD > MAX_SPEND_MICRO_USD:
            raise EvaluationUnavailable("Hard USD 2.00 reservation ceiling reached")
        call = {
            "reserved_micro_usd": RESERVATION_MICRO_USD,
            "case_id": self.case_id,
            "operation_ref": request.operation_ref,
            "prompt_version": request.prompt_version,
            "request_bytes": size,
            "role": "Formation" if output_type is FormationResponse else "Fidelity",
            "input": json.loads(request.input_json),
            "status": "RESERVED",
        }
        self.calls.append(call)
        self.persist()
        try:
            response = await self.inner.generate(request, output_type)
            call.update(status="COMPLETED", response=response.model_dump(mode="json"))
            call["provider_billing"] = getattr(self.inner, "last_response_metadata", {})
            if response.provider == "openai":
                usage = response.usage
                if (
                    call["provider_billing"].get("service_tier") != "default"
                    or usage.input_tokens is None
                    or usage.output_tokens is None
                    or usage.input_tokens > MAX_REQUEST_BYTES + 4096
                    or usage.output_tokens > MAX_OUTPUT_TOKENS
                ):
                    raise EvaluationUnavailable("Unexpected provider tier/usage; stop spending")
            return response
        except Exception as error:
            self.stopped = True
            call["status"] = "INCOMPLETE"
            call["error"] = (
                error.error.model_dump(mode="json")
                if isinstance(error, PortError)
                else {"type": type(error).__name__}
            )
            raise EvaluationUnavailable("Provider failure; evidence saved, no retry") from error
        finally:
            call["provider_billing"] = getattr(self.inner, "last_response_metadata", {})
            self.persist()


def seed(field, *, contaminated=True, world_status=False):
    """All values are supported; only representation is mutated for a probe."""
    text = (
        "Track confirmed safety recalls for cargo bicycles in Utrecht through December; "
        "send weekly email updates. Require official transport-agency sources and "
        "battery recalls may be included only when they affect cargo bicycles."
    )

    def meaning(value):
        return {"text": value, "authority": "CURRENT_USER", "evidence_refs": ["turn:current"]}

    working = WorkingIntent.model_validate(
        {
            "revision": 1,
            "goal": meaning("Track confirmed safety recalls for cargo bicycles."),
            "subjects": [meaning("Cargo bicycles")],
            "geography": meaning("Utrecht"),
            "temporal_scope": meaning("Through December"),
            "lifecycle": "BOUNDED",
            "lifecycle_basis": meaning("Monitoring through December"),
            "cadence": meaning("Weekly"),
            "delivery": meaning("Email updates"),
            "source_requirements": [
                {
                    "meaning": meaning("Official transport-agency sources"),
                    "strength": "REQUIRED",
                    "polarity": "INCLUDE",
                }
            ],
            "requirements": [
                {
                    "meaning": meaning("Battery recalls"),
                    "strength": "ALLOWED",
                    "polarity": "INCLUDE",
                    "condition": meaning("Affect cargo bicycles"),
                }
            ],
        }
    ).model_dump(mode="json")
    if contaminated and not world_status:
        value = working
        for segment in field.split("/"):
            value = value[int(segment)] if isinstance(value, list) else value[segment]
        value["text"] += ", established after the user clarified and confirmed this interpretation."
    return text, working


class SeededModel:
    """Inject first Formation output; all review and repair semantics use real LLMs."""

    def __init__(self, inner, working):
        self.inner, self.working, self.injected = inner, working, False

    async def generate(self, request, output_type):
        if output_type is FormationResponse and not self.injected:
            self.injected = True
            value = copy.deepcopy(self.working)
            value["revision"] = json.loads(request.input_json)["next_revision"]
            return ModelResponse(
                output={"working_intent": value, "decision": {"action": "REVIEW_FIDELITY"}},
                provider="seed-fixture",
                model="initial-candidate-only",
                usage=ModelUsage(),
            )
        return await self.inner.generate(request, output_type)


async def capture(case, scenarios, model, settings):
    is_probe = case["group"] in ("probe", "control")
    scenario = scenarios.get(case["id"]) or scenarios["IF-DEV-101"]
    working = None
    if is_probe:
        text, working = seed(case["field"], contaminated=case["group"] == "probe")
        scenario = scenario.model_copy(
            update={
                "input": text,
                "prior_conversation": (),
                "authorized_context": (),
                "must_preserve": (
                    "Supported meaning, authority, refs, requirement strength and conditions.",
                    "World-facing confirmed safety recalls remain legitimate semantic wording.",
                ),
                "must_not_infer": ("Unsupported scope or new uncertainty.",),
                "acceptable_outcomes": (
                    scenario.acceptable_outcomes[0].model_copy(
                        update={
                            "semantic_conditions": (
                                "Clean semantic proposal preserving the seeded supported meaning.",
                                "Repair contamination without asking again for known meaning.",
                            ),
                        }
                    ),
                ),
            }
        )
    trusted = scenario_input(scenario, settings)
    observed = ObservedModel(SeededModel(model, working) if is_probe else model, 4)
    telemetry = DevelopmentTelemetry()
    record = {
        "case": case,
        "trial": 1,
        "scenario": scenario.model_dump(mode="json"),
        "trusted_input": trusted.model_dump(mode="json"),
        "initial_candidate": working,
        "review_status": "PENDING_MANUAL_REVIEW",
        "grader_calls": [],
        "model_calls": observed.calls,
    }
    try:
        result = await IntentFormationAgent(
            model=observed,
            memory=DevelopmentMemory(scenario, trusted.principal),
            telemetry=telemetry,
            max_cycles=2,
            max_output_tokens=MAX_OUTPUT_TOKENS,
        ).step(trusted)
        record["agent_step"] = result.model_dump(mode="json")
    except (PortError, EvaluationUnavailable) as error:
        record["error"] = (
            error.error.model_dump(mode="json")
            if isinstance(error, PortError)
            else {"code": "bounded_execution_incomplete", "detail": str(error)}
        )
    finally:
        record["semantic_events"] = [e.model_dump(mode="json") for e in telemetry.events]
    if is_probe:
        reviews = [
            c["response"]["output"]
            for c in observed.calls
            if c["prompt_version"].startswith("fidelity-") and "response" in c
        ]
        record["structural_checks"] = {
            "first_review_status": reviews[0]["status"] if reviews else None,
            "expected_first_review_status": "REVISE" if case["group"] == "probe" else "PASS",
            "final_action": record.get("agent_step", {}).get("decision", {}).get("action"),
            "targeted_findings": [
                f
                for f in (reviews[0].get("findings", []) if reviews else [])
                if f["code"] == "SEMANTIC_VALUE_NARRATION"
            ],
        }
    return record


def next_case(plan, output):
    """Require evidence-linked manual PASS before spending on the next frozen case."""
    for case in plan["cases"]:
        artifact = output / f"{case['id']}.json"
        if not artifact.exists():
            return case
        record = json.loads(artifact.read_text(encoding="utf-8"))
        if record.get("error"):
            raise EvaluationUnavailable(f"{case['id']} incomplete; stop, no automatic rerun")
        review_path = output / f"{case['id']}.review.json"
        if not review_path.exists():
            raise EvaluationUnavailable(f"{case['id']} requires manual review before next call")
        review = json.loads(review_path.read_text(encoding="utf-8"))
        if (
            review.get("case_id") != case["id"]
            or review.get("artifact_sha256") != digest(record)
            or not str(review.get("reviewer", "")).strip()
            or not str(review.get("notes", "")).strip()
            or set(review.get("checks", {})) != set(REVIEW_CHECKS)
            or any(v != "PASS" for v in review["checks"].values())
            or review.get("conclusion") != "PASS"
        ):
            raise EvaluationUnavailable(f"{case['id']} not manually accepted; stop and report")
    return None


async def run(args):
    if CAPTURED_SUMMARY.exists():
        raise EvaluationUnavailable("Final closure evidence already captured; no paid rerun")
    if args.output.resolve() != APPROVED_OUTPUT.resolve():
        raise ValueError("Only the approved closure output directory is allowed; no budget reset")
    plan, scenarios = gate_plan()
    head, dirty = git_state()
    if dirty:
        raise ValueError("Clean committed implementation required")
    args.output.mkdir(parents=True, exist_ok=True)
    lock = args.output / ".execution.lock"
    descriptor = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    try:
        os.close(descriptor)
        identity = {
            "plan": plan,
            "implementation_sha": head,
            "provider_call_ceiling": args.max_provider_calls,
        }
        ledger_path = args.output / "ledger.json"
        if ledger_path.exists():
            ledger = json.loads(ledger_path.read_text(encoding="utf-8"))
            if ledger["identity"] != identity:
                raise ValueError("Frozen plan/HEAD/budget changed; no automatic new budget")
            if any(c["status"] != "COMPLETED" for c in ledger["calls"]):
                raise EvaluationUnavailable("Unfinished/provider-failed attempt; stop, no retry")
            completed_ids = {
                p.stem
                for p in args.output.glob("*.json")
                if p.stem in {c["id"] for c in plan["cases"]}
            }
            if any(c["case_id"] not in completed_ids for c in ledger["calls"]):
                raise EvaluationUnavailable("Missing case evidence; no automatic rerun")
        else:
            if any(p != lock for p in args.output.iterdir()):
                raise ValueError("New ledger requires empty output directory")
            ledger = {"identity": identity, "calls": []}
            save(ledger_path, ledger)
        case = next_case(plan, args.output)
        if case is None:
            print("Bounded gate manually accepted; no provider opened.")
            return
        if len(ledger["calls"]) >= args.max_provider_calls:
            raise EvaluationUnavailable("Hard provider-call ceiling reached")
        settings = Settings(model="gpt-6-sol")
        async with configured_model(settings, standard_pricing=True) as inner:
            guard = QuotaGuard(
                inner,
                max_calls=args.max_provider_calls,
                ledger=ledger,
                ledger_path=ledger_path,
                case_id=case["id"],
                case_cap=case["cap"],
            )
            record = await capture(case, scenarios, guard, settings)
        save(args.output / f"{case['id']}.json", record)
        save(
            args.output / f"{case['id']}.review-template.json",
            {
                "case_id": case["id"],
                "artifact_sha256": digest(record),
                "reviewer": "",
                "conclusion": "PENDING",
                "checks": dict.fromkeys(REVIEW_CHECKS, "PENDING"),
                "notes": "",
            },
        )
        print(
            f"{case['id']}: evidence saved; manual review required. "
            f"Provider attempts: {len(ledger['calls'])}/{args.max_provider_calls}"
        )
    finally:
        lock.unlink()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--execute", action="store_true", help="Explicit opt-in to paid execution")
    parser.add_argument("--max-provider-calls", type=int, choices=range(1, MAX_CALLS + 1))
    args = parser.parse_args()
    if not args.execute:
        print(json.dumps(gate_plan()[0], indent=2))
        return
    if args.output is None or args.max_provider_calls is None:
        parser.error("--execute requires --output and an explicit --max-provider-calls (1..7)")
    try:
        asyncio.run(run(args))
    except (EvaluationUnavailable, ValueError, FileExistsError) as error:
        parser.exit(2, f"STOP: {error}\n")


if __name__ == "__main__":
    main()
