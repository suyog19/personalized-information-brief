"""Bounded real-application development study. Default plan performs no network I/O.

Execution needs a separately approved, already configured local C6 application.
This driver neither creates an allowance nor supplies a substitute IAM principal.
Receipts deliberately contain no conversation text, answers, tokens or source data.
"""

import argparse
import json
import os
import re
import time
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import Request, urlopen
from uuid import uuid4

from pib.bootstrap.conversation_budget import ConversationFinancialBinding

CASES = (
    ("S01", "QUESTION", "Explain the strongest finding and its evidence limitations."),
    ("S01", "QUESTION", "What does that imply, and what does it leave unresolved?"),
    ("S05", "QUESTION", "Challenge that conclusion using the opposing admitted evidence."),
    ("S04", "QUESTION", "Which parts of my question cannot be answered from this evidence?"),
    ("S09", "INVESTIGATE", "Investigate whether the strongest finding remains supported now."),
    ("S27", "QUESTION", "Explain what the investigation established and what remains uncertain."),
    ("S13", "FEEDBACK", "For future reports on this subject, I prefer concise explanations."),
)


def plan(binding: ConversationFinancialBinding) -> dict:
    calls = {
        "QUESTION": binding.calls_per_question,
        "INVESTIGATE": binding.calls_per_investigation,
        "FEEDBACK": binding.calls_per_feedback,
    }
    upper_calls = sum(calls[mode] for _, mode, _ in CASES)
    per_call = (
        binding.max_input_bytes_per_call * binding.input_price_usd
        + binding.max_output_tokens_per_call * binding.output_price_usd
    )
    return {
        "execution": "NOT RUN",
        "semantic_result": "NOT RUN",
        "cases": [{"scenario": s, "mode": m, "question": q} for s, m, q in CASES],
        "provider": binding.provider,
        "model": binding.model,
        "maximum_calls": upper_calls,
        "maximum_reserved_usd": upper_calls * per_call,
        "inclusive_ceiling_usd": binding.total_ceiling_usd,
        "fits_binding": upper_calls <= binding.max_calls
        and len(CASES) <= binding.max_turns
        and upper_calls * per_call <= binding.total_ceiling_usd,
    }


def execute(args, binding: ConversationFinancialBinding) -> None:
    parsed = urlparse(args.url)
    if parsed.scheme != "http" or parsed.hostname != "127.0.0.1" or parsed.query:
        raise ValueError("Use the separately governed local application only")
    if args.approval_ref != binding.approval_ref or not plan(binding)["fits_binding"]:
        raise ValueError("Explicit applicable approval and inclusive headroom required")
    # The application verifies the actual principal, allowance and source authority.
    token = os.environ["PIB_C6_STUDY_ACCESS_TOKEN"]
    base = args.url.rstrip("/") + args.conversation_path
    if not re.fullmatch(
        r"/api/v1/tracking/trk_[a-f0-9]{32}/briefs/brf_[a-f0-9]{32}/conversations",
        args.conversation_path,
    ):
        raise ValueError("Existing published brief conversation path required")
    receipt = {
        "study_ref": str(uuid4()),
        "approval_ref": binding.approval_ref,
        "execution": "STARTED",
        "semantic_result": "NOT ASSESSED",
        "operations": [],
    }
    path = Path(args.receipt)
    if path.exists():
        raise ValueError("Never overwrite/retry an existing or ambiguous study")
    with path.open("x", encoding="utf-8"):
        pass

    def save():
        path.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8", newline="\n")

    def request(url, body=None):
        headers = {"Authorization": "Bearer " + token, "Content-Type": "application/json"}
        req = Request(
            url, data=json.dumps(body).encode() if body is not None else None, headers=headers
        )
        with urlopen(req, timeout=60) as response:
            return json.load(response)

    save()  # Durable attempt precedes every potentially charge-bearing submission.
    try:
        view = request(base, {"idempotency_key": receipt["study_ref"]})
        endpoint = base + "/" + view["id"]
        for scenario, mode, question in CASES:
            key = str(uuid4())
            operation = {"scenario": scenario, "key": key, "state": "SUBMITTING"}
            receipt["operations"].append(operation)
            save()
            view = request(
                endpoint + "/turns",
                {
                    "idempotency_key": key,
                    "expected_revision": view["revision"],
                    "expression": question,
                    "mode": mode,
                    "historical_authorized": False,
                },
            )
            deadline = time.monotonic() + 600
            while True:
                turn = next(t for t in view["turns"] if t["submission_key"] == key)
                child = turn.get("investigation")
                feedback = turn.get("feedback")
                pending = (
                    turn["state"] in {"ADMITTED", "RUNNING"}
                    or (child and child["state"] in {"PENDING", "CREATED", "RUNNING"})
                    or (feedback and feedback["state"] in {"PENDING", "CREATED", "RUNNING"})
                )
                if not pending:
                    break
                if time.monotonic() >= deadline:
                    raise TimeoutError("No automatic retry or reservation release")
                time.sleep(2)
                view = request(endpoint)
            operation["state"] = turn["state"]
            operation["child_state"] = child["state"] if child else None
            operation["feedback_state"] = feedback["state"] if feedback else None
            save()
            if (
                turn["state"] != "COMPLETED"
                or (mode == "QUESTION" and not turn["responses"])
                or (mode == "INVESTIGATE" and (not child or child["state"] != "COMPLETED"))
                or (mode == "FEEDBACK" and (not feedback or feedback["state"] != "COMPLETED"))
            ):
                raise ValueError("Stopped on adverse/unavailable result; preserve for review")
        receipt["execution"] = "FINISHED_REQUIRES_INDEPENDENT_SEMANTIC_AND_OWNER_REVIEW"
        save()
    except Exception:
        receipt["execution"] = "STOPPED_PRESERVE_CHARGES_AND_RECONCILE"
        save()
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binding", type=Path)
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--approval-ref")
    parser.add_argument("--url", default="http://127.0.0.1:8000")
    parser.add_argument("--conversation-path", default="")
    parser.add_argument("--receipt")
    args = parser.parse_args()
    binding = ConversationFinancialBinding.model_validate_json(args.binding.read_text())
    if args.execute:
        if not args.receipt:
            parser.error("An exclusive local receipt path is required")
        execute(args, binding)
    else:
        print(json.dumps(plan(binding), indent=2))


if __name__ == "__main__":
    main()
