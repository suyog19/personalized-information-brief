"""Explicit authenticated deployment smoke; two durable budgets total <= $0.90."""

import argparse
import json
import os
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

import httpx
from smoke_dev_iam import check

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "docs/development/local-docker-dev-smoke-evidence.json"
CONTAINER = "pii-local-dev-pii-runtime-1"


def docker(*arguments, input_text=None):
    result = subprocess.run(
        ["docker", *arguments], input=input_text, text=True, capture_output=True, check=False
    )
    if result.returncode:
        # Never echo SDK/command output which might contain authentication data.
        raise RuntimeError("Container diagnostic failed")
    return result.stdout


def wait_health(base_url):
    deadline = time.monotonic() + 120
    while time.monotonic() < deadline:
        try:
            response = httpx.get(base_url + "/healthz", timeout=5)
            if response.status_code == 200 and all(response.json().values()):
                return
        except (httpx.HTTPError, ValueError):
            pass
        time.sleep(2)
    raise RuntimeError("Runtime recovery health timed out")


def inspect_run(run_id, result_ref):
    code = """
import asyncio,json,os,sys
from pib.adapters.postgres.database import Database
async def inspect():
    async with Database(os.environ['PIB_POSTGRES_DSN']).transaction() as c:
        cursor=await c.execute(
            'SELECT event FROM pii.audit WHERE run_id=%s ORDER BY id', (sys.argv[1],))
        names=[r['event']['name'] for r in await cursor.fetchall()]
        cursor=await c.execute(
            "SELECT record->'snapshot' AS snapshot FROM pii.runs WHERE run_id=%s", (sys.argv[1],))
        snapshot=(await cursor.fetchone())['snapshot']
        cursor=await c.execute(
            "SELECT count(*) AS count FROM pii.operations WHERE run_id=%s "
            "AND record->>'kind'='MODEL' AND record->>'status'='STARTED'", (sys.argv[1],))
        unsettled=(await cursor.fetchone())['count']
        receipt=None
        if sys.argv[2]:
            ref,version=sys.argv[2].rsplit('@',1)
            cursor=await c.execute(
                "SELECT version FROM pii.canonical_versions "
                "WHERE body->>'canonical_ref'=%s AND version=%s", (ref,int(version)))
            row=await cursor.fetchone()
            if row: receipt={'canonical_ref':ref,'version':row['version']}
        print(json.dumps({'receipt':receipt,'model_replays':names.count('model.replayed'),
            'status':snapshot['status'],'usage':snapshot['usage'],'error':snapshot['error'],
            'unsettled_model_operations':unsettled}))
asyncio.run(inspect())
"""
    return json.loads(docker("exec", CONTAINER, "python", "-c", code, run_id, result_ref or ""))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--command", choices=("readiness", "smoke", "continue-smoke"), default="readiness"
    )
    args = parser.parse_args()
    token = sys.stdin.readline(8193).strip()
    if not token or len(token) > 8192:
        raise RuntimeError("Valid DEV bearer session required on stdin")
    # Never restart this client blindly: previous paid runs remain durable.
    if args.command == "smoke" and EVIDENCE.exists():
        raise RuntimeError(
            "Smoke evidence already exists; review previous runs before authorizing more calls"
        )
    previous = None
    if args.command == "continue-smoke":
        previous = json.loads(EVIDENCE.read_text(encoding="utf-8"))
        if previous.get("failed_cases") or len(previous["cases"]) != 2:
            raise RuntimeError("Only one explicitly diagnosed clarification retry is supported")
        for item in previous["cases"]:
            item.update(inspect_run(item["agent_run_id"], item.get("result_ref")))
            if (
                item["status"] not in {"COMPLETED", "FAILED", "CANCELLED"}
                or item["unsettled_model_operations"]
            ):
                raise RuntimeError(
                    "Existing run has active or ambiguous work; refusing more paid calls"
                )
        if (
            previous["cases"][0]["status"] != "COMPLETED"
            or not previous["cases"][0]["receipt"]
            or previous["cases"][1]["error"]["code"] != "CONTEXT_SCOPE_DENIED"
        ):
            raise RuntimeError("Continuation requires the diagnosed context-scope denial")
        prior_cost = sum(item["usage"]["cost_usd"] for item in previous["cases"])
        if prior_cost + 0.45 >= 0.90:
            raise RuntimeError("Aggregate deployment smoke budget would be exceeded")
        previous["failed_cases"] = [previous["cases"].pop()]
        previous["diagnosis"] = (
            "The original smoke omitted the latest conversation evidence ref from its "
            "declared lookup scope. The Runtime correctly denied the model's request "
            "to reread that turn. The corrected client explicitly scopes that owned "
            "conversation evidence; authorization and Agent semantics are unchanged."
        )
    base = "http://127.0.0.1:" + os.environ.get("PIB_HTTP_PORT", "8123")
    wait_health(base)
    print(
        docker(
            "exec",
            "-i",
            CONTAINER,
            "python",
            "-m",
            "pib.bootstrap.local_dev",
            "readiness",
            input_text=token + "\n",
        ).strip()
    )
    user = httpx.get(
        "https://api-dev.suyogjoshi.com/me",
        headers={"Authorization": "Bearer " + token},
        timeout=15,
    )
    user.raise_for_status()
    subject = user.json()["user"]["userId"]
    valid = {
        "schema_version": "pii-authorization-v0.1",
        "action": "pii.runtime.start",
        "principal": {"subject_id": subject, "tenant_id": None},
    }
    evidence = previous or {
        "recorded_at": datetime.now(UTC).isoformat(),
        "model": "gpt-6-sol",
        "aggregate_max_cost_usd": 0.90,
        "iam": {},
        "cases": [],
    }
    for label, profile, payload, allowed, expected_status in (
        ("active-user", "pii-dev-workload", valid, True, 200),
        ("malformed", "pii-dev-workload", {}, False, 400),
        (
            "unsupported-action",
            "pii-dev-workload",
            {**valid, "action": "pii.unsupported"},
            False,
            400,
        ),
        ("non-workload", "platform-dev-sso", valid, False, 403),
    ):
        status, passed = check(profile, payload, allowed)
        evidence["iam"][label] = {
            "http_status": status,
            "passed": passed and status == expected_status,
        }
        outcome = "PASS" if evidence["iam"][label]["passed"] else "FAIL"
        print(
            f"DEV IAM {label}: HTTP {status}; {outcome}",
            flush=True,
        )
        if not evidence["iam"][label]["passed"]:
            raise RuntimeError("Live DEV IAM contract failed")
    if args.command == "readiness":
        return
    versions = json.loads(
        docker("exec", CONTAINER, "python", "-m", "pib.bootstrap.local_dev", "versions")
    )

    def save():
        EVIDENCE.write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8", newline="\n")

    with httpx.Client(
        base_url=base, headers={"Authorization": "Bearer " + token}, timeout=30
    ) as client:

        def status_of(run_id):
            response = client.get("/v0.1/runs/" + run_id)
            response.raise_for_status()
            snapshot = response.json()
            for item in evidence["cases"]:
                if item["agent_run_id"] == run_id:
                    observed = item.setdefault("observed_statuses", [])
                    if snapshot["status"] not in observed:
                        observed.append(snapshot["status"])
            return snapshot

        def wait_run(run_id):
            deadline = time.monotonic() + 300
            while time.monotonic() < deadline:
                snapshot = status_of(run_id)
                if snapshot["status"] in {"COMPLETED", "FAILED", "CANCELLED", "WAITING_FOR_USER"}:
                    return snapshot
                time.sleep(1)
            raise RuntimeError("Runtime run timed out; inspect durable run before retrying")

        smoke_cases = (
            (
                "direct",
                "Explain why coding agents sometimes hallucinate package names. "
                "I only need this once.",
            ),
            ("clarification", "Keep me updated about it every week."),
        )
        if previous is not None:
            smoke_cases = smoke_cases[1:]
        for name, expression in smoke_cases:
            identity = uuid4().hex
            run_id = "run:" + identity
            record = {"case": name, "agent_run_id": run_id, "status": "SUBMITTING"}
            evidence["cases"].append(record)
            save()  # Preserve identity before a possibly ambiguous HTTP acknowledgement.
            request = {
                "agent_run_id": run_id,
                "agent_definition": versions["agent_definition"],
                "idempotency_key": "local-dev:start:" + identity,
                "versions": versions,
                "limits": {"max_model_calls": 6, "max_cost_usd": 0.45},
                "input": {
                    "conversation_id": "local-dev:" + identity,
                    # The current owned turn is already persisted by start admission;
                    # declare it if the Agent needs to reread conversation evidence.
                    "conversation_evidence_refs": ["turn:" + identity],
                    "latest_user_input": {
                        "kind": "NATURAL_LANGUAGE",
                        "evidence_ref": "turn:" + identity,
                        "original_expression": expression,
                    },
                },
            }
            response = client.post("/v0.1/runs", json=request)
            response.raise_for_status()
            record["admitted_status"] = response.json()["status"]
            snapshot = wait_run(run_id)
            if name == "clarification":
                record["wait_status"] = snapshot["status"]
                record["status"] = snapshot["status"]
                record.update(inspect_run(run_id, snapshot["result_ref"]))
                evidence["estimated_total_cost_usd"] = sum(
                    item.get("usage", {}).get("cost_usd", 0)
                    for item in (*evidence["cases"], *evidence.get("failed_cases", []))
                )
                save()
                if snapshot["status"] != "WAITING_FOR_USER":
                    raise RuntimeError(
                        "Expected clarification was not requested; no additional paid case started"
                    )
                pending = snapshot["pending_input"]
                record["interaction_ref"] = pending["interaction_ref"]
                for service in (
                    "pii-runtime",
                    "pii-runtime-dapr",
                    "dapr-scheduler",
                    "dapr-placement",
                ):
                    docker("restart", "pii-local-dev-" + service + "-1")
                    wait_health(base)
                    recovered = status_of(run_id)
                    if recovered != snapshot:
                        raise RuntimeError("Waiting snapshot changed across restart")
                    record["wait_survived_" + service] = True
                    save()
                ref = "turn:" + uuid4().hex
                resume = {
                    "agent_run_id": run_id,
                    "idempotency_key": "local-dev:resume:" + identity,
                    "expected_revision": snapshot["revision"],
                    "expected_versions": snapshot["versions"],
                    "response": {
                        "interaction_ref": pending["interaction_ref"],
                        "input_schema_version": pending["input_schema_version"],
                        "evidence_ref": ref,
                        "payload": {
                            "kind": "STRUCTURED_RESPONSE",
                            "evidence_ref": ref,
                            "original_expression": (
                                "By 'it' I mean clean energy research and deployment. "
                                "I want broad weekly updates worldwide."
                            ),
                        },
                    },
                }
                resumed = client.post("/v0.1/resume", json=resume)
                resumed.raise_for_status()
                if resumed.json()["agent_run_id"] != run_id:
                    raise RuntimeError("Resume changed logical run identity")
                record["same_run_resumed"] = True
                snapshot = wait_run(run_id)
            record.update(inspect_run(run_id, snapshot["result_ref"]))
            record["result_ref"] = snapshot["result_ref"]
            evidence["estimated_total_cost_usd"] = sum(
                item.get("usage", {}).get("cost_usd", 0)
                for item in (*evidence["cases"], *evidence.get("failed_cases", []))
            )
            save()
            print(json.dumps(record), flush=True)
            if snapshot["status"] != "COMPLETED" or (name == "direct" and not record["receipt"]):
                raise RuntimeError("Deployment smoke did not reach the required terminal outcome")
        # Restart proves canonical receipts and completed runs survive.
        docker("restart", CONTAINER)
        wait_health(base)
        for record in evidence["cases"]:
            recovered = status_of(record["agent_run_id"])
            if (
                recovered["status"] != record["status"]
                or recovered["result_ref"] != record["result_ref"]
            ):
                raise RuntimeError("Completed result changed after restart")
            if (
                inspect_run(record["agent_run_id"], record["result_ref"])["receipt"]
                != record["receipt"]
            ):
                raise RuntimeError("Canonical receipt was not durable")
        evidence["completed_receipts_survived_restart"] = True
        save()
    print(
        f"Deployment smoke PASS; estimated model cost ${evidence['estimated_total_cost_usd']:.6f}"
    )


if __name__ == "__main__":
    try:
        main()
    except Exception:
        print(
            "Deployment check failed. Review sanitized evidence and durable run status; "
            "no secrets printed.",
            file=sys.stderr,
        )
        raise SystemExit(1) from None
