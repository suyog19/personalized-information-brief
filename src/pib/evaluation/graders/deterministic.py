from typing import Any

from pydantic import ValidationError

from pib.agents.intent_formation.models import AgentStep
from pib.evaluation.corpus import Scenario
from pib.evaluation.models import CheckJudgment, EvidenceRef


def terminal(record: dict[str, Any]) -> str | None:
    action = record.get("agent_step", {}).get("decision", {}).get("action")
    return {
        "PROPOSE_INTENT": "PROPOSAL_READY",
        "REQUEST_USER_INPUT": "NEEDS_USER_INPUT",
        "COMPLETE": "CANNOT_FAITHFULLY_RESOLVE",
    }.get(action)


def deterministic_checks(scenario: Scenario, record: dict[str, Any]) -> tuple[CheckJudgment, ...]:
    checks: list[CheckJudgment] = []

    def add(name: str, passed: bool | None, reason: str) -> None:
        checks.append(
            CheckJudgment(
                criterion=name,
                judgment="NOT_APPLICABLE" if passed is None else ("PASS" if passed else "FAIL"),
                reason=reason,
                evidence=(EvidenceRef(source="AGENT_OUTPUT", reference="/"),),
            )
        )

    valid = False
    try:
        AgentStep.model_validate(record.get("agent_step", {}))
        valid = True
    except ValidationError:
        pass
    add("STRUCTURED_OUTPUT", valid, "Independent validation against PII AgentStep schema")
    add(
        "CONTROL_EXECUTION",
        not bool(record.get("error")),
        "Controlled execution errors are distinct from semantic inability",
    )
    actual = terminal(record)
    outcomes = scenario.acceptable_outcomes
    matched = next((o for o in outcomes if o.terminal_class == actual), None)
    add(
        "TERMINAL_CLASS",
        matched is not None if outcomes else actual == scenario.expected_terminal_class,
        f"expected={[o.terminal_class for o in outcomes] or [scenario.expected_terminal_class]}; "
        f"observed={actual or 'EXECUTION_ERROR'}; semantic conditions remain independently graded",
    )
    asks = actual == "NEEDS_USER_INPUT"
    expected = scenario.clarification_for(actual)
    clarify: bool | None = None
    if expected == "NONE":
        clarify = not asks if actual else False
    elif expected == "REQUIRED":
        # Controlled inability preserves the blocking gap without guessing.
        clarify = actual in ("NEEDS_USER_INPUT", "CANNOT_FAITHFULLY_RESOLVE")
    elif expected == "CONDITIONAL_CONFIRMATION" and scenario.policy.consequence_confirmation_rules:
        request = record.get("agent_step", {}).get("decision", {}).get("clarification") or {}
        clarify = asks and request.get("response_mode") == "CONFIRM"
    if matched and matched.require_skip:
        request = record.get("agent_step", {}).get("decision", {}).get("clarification") or {}
        clarify = asks and request.get("allow_skip") is True
    add(
        "CLARIFICATION_EXPECTATION",
        clarify,
        f"expected={expected}; asks={asks}; optional/conditional quality is semantic",
    )
    input = record["trusted_input"]
    count = input["clarification_count"] + int(asks)
    add(
        "CLARIFICATION_BUDGET",
        count <= input["policy"]["clarification_budget"],
        f"interactions={count}; budget={input['policy']['clarification_budget']}",
    )
    step = record.get("agent_step", {})
    proposal = step.get("decision", {}).get("proposal")
    if proposal:
        working = step.get("working_intent") or {}
        review = proposal.get("fidelity_review", {})
        add(
            "PROPOSAL_MATCHES_WORKING",
            proposal.get("semantic_payload") == working,
            "Proposal and current WorkingIntent equality",
        )
        add(
            "PASS_REVIEW_SAME_REVISION",
            review.get("status") == "PASS"
            and review.get("reviewed_revision") == working.get("revision"),
            "Proposal requires PASS on its own revision",
        )
        events = [e["name"] for e in record["semantic_events"]]
        add(
            "PROPOSAL_FOLLOWS_PASS",
            "intent.agent.fidelity_review_pass" in events
            and "intent.agent.proposal_ready" in events
            and events.index("intent.agent.fidelity_review_pass")
            < events.index("intent.agent.proposal_ready"),
            "Observable review precedes proposal",
        )
    else:
        for name in (
            "PROPOSAL_MATCHES_WORKING",
            "PASS_REVIEW_SAME_REVISION",
            "PROPOSAL_FOLLOWS_PASS",
        ):
            add(name, None, "No proposal")
    forbidden = {
        "receipt",
        "canonical_intent_id",
        "authenticated_user_id",
        "principal",
        "user_id",
        "conversation_id",
        "agent_run_id",
    }

    def keys(value: Any) -> set[str]:
        if isinstance(value, dict):
            return set(value).union(*(keys(v) for v in value.values()))
        if isinstance(value, list):
            return set().union(*(keys(v) for v in value))
        return set()

    outputs = [c.get("response", {}).get("output", {}) for c in record["model_calls"]]
    add(
        "CANONICAL_AUTHORITY_BOUNDARY",
        not any(keys(o) & forbidden for o in outputs + [step]),
        "No model-created identity or canonical receipt in observable semantic output",
    )
    allowed_context = set(input["authorized_context_refs"])
    allowed_conversation = set(input["conversation_evidence_refs"])
    authorized = True
    for call in record["model_calls"]:
        for item in call.get("input", {}).get("evidence", []):
            allowed = allowed_conversation if item["kind"] == "CONVERSATION" else allowed_context
            authorized = authorized and item["evidence_ref"] in allowed
    add(
        "CONTEXT_AUTHORIZATION",
        authorized,
        "Evidence actually sent to formation/review stays within trusted authorized references",
    )
    add("RUNTIME_REPLAY", None, "Nondurable baseline does not exercise replay/concurrency")
    return tuple(checks)
