"""Isolation receipts cannot be detached from their owner, run or latest review."""

import asyncio

import pytest

from pib.adapters.postgres.research_execution import validate_evidence_isolation_review
from pib.core.errors import PortError


class Events:
    def __init__(self, events):
        self.events = events
        self.result = None

    async def execute(self, sql, parameters):
        owner, run = parameters[:2]
        scoped = [e for e in self.events if e["owner"] == owner and e["run"] == run]
        if "research.evidence-isolation' LIMIT 1" in sql:
            self.result = next(
                (
                    {"found": 1}
                    for e in scoped
                    if e["body"]["kind"] == "research.evidence-isolation"
                ),
                None,
            )
        elif "evaluation.started" in sql:
            starts = [e for e in scoped if e["body"]["kind"] == "evaluation.started"]
            self.result = {"event_ref": starts[-1]["ref"]} if starts else None
        else:
            self.result = next(
                ({"body": e["body"]} for e in scoped if e["ref"] == parameters[2]), None
            )
        return self

    async def fetchone(self):
        return self.result


def event(ref, kind, data=None, *, owner="owner", run="run"):
    return {"owner": owner, "run": run, "ref": ref, "body": {"kind": kind, "data": data}}


def validate(events, digest="digest", assessment="run:review"):
    return asyncio.run(
        validate_evidence_isolation_review(Events(events), "owner", "run", assessment, digest)
    )


def test_isolation_receipt_and_legacy_review_are_accepted():
    validate([], None)
    validate(
        [
            event("run:review-started", "evaluation.started"),
            event(
                "run:review:evidence-isolation",
                "research.evidence-isolation",
                {"version": "v0.1", "fingerprint": "digest"},
            ),
        ]
    )


@pytest.mark.parametrize(
    "scenario",
    [
        "digest_mismatch",
        "missing_event",
        "wrong_owner",
        "wrong_run",
        "wrong_review",
        "missing_start",
        "newer_review",
        "bad_version",
        "wrong_kind",
        "malformed_data",
    ],
)
def test_invalid_isolation_bindings_fail_closed(scenario):
    start = event("run:review-started", "evaluation.started")
    isolation = event(
        "run:review:evidence-isolation",
        "research.evidence-isolation",
        {"version": "v0.1", "fingerprint": "digest"},
    )
    events = [start, isolation]
    digest = "digest"
    if scenario == "digest_mismatch":
        digest = "different"
    elif scenario == "missing_event":
        events = [start]
    elif scenario == "wrong_owner":
        isolation["owner"] = "other"
    elif scenario == "wrong_run":
        isolation["run"] = "other"
    elif scenario == "wrong_review":
        isolation["ref"] = "run:other-review:evidence-isolation"
    elif scenario == "missing_start":
        events.remove(start)
    elif scenario == "newer_review":
        events.append(event("run:other:review-started", "evaluation.started"))
    elif scenario == "bad_version":
        isolation["body"]["data"]["version"] = "v0.2"
    elif scenario == "wrong_kind":
        isolation["body"]["kind"] = "other"
    else:
        isolation["body"]["data"] = []
    with pytest.raises(PortError):
        validate(events, digest)


def test_fresh_clean_review_after_isolated_review_and_stale_review_rejection():
    events = [
        event("run:old:review-started", "evaluation.started"),
        event(
            "run:old:review:evidence-isolation",
            "research.evidence-isolation",
            {"version": "v0.1", "fingerprint": "digest"},
        ),
        event("run:review-started", "evaluation.started"),
    ]
    validate(events, None)
    with pytest.raises(PortError):
        validate(events, "digest", "run:old:review")
    with pytest.raises(PortError):
        validate(events, "digest")


def test_retained_isolated_review_receipt_can_be_reused():
    events = [
        event("run:review-started", "evaluation.started"),
        event(
            "run:review:evidence-isolation",
            "research.evidence-isolation",
            {"version": "v0.1", "fingerprint": "digest"},
        ),
    ]
    validate(events)
    validate(events)
