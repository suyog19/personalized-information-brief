"""One frozen, explicitly authorized Atlas tranche; no production integration."""

from __future__ import annotations

import argparse
import json
import os
import re
import ssl
import time
import urllib.error
import urllib.request
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

from controls import Ledger, amount, digest, encode, lock, redact
from fixture_host import ORIGIN, ROOT, NoRedirect

PLAN_SHA = "2096d9e5b23d4de80e27b64802bc50fb8cf4cdf95db5673da24a09ff62258ef1"
TERMINAL = {"completed", "failed", "cancelled", "deleted"}
RUN = ROOT / "execution-20261012"


def frozen_cases() -> list[dict[str, Any]]:
    raw = (ROOT / "plan.json").read_bytes()
    if digest(raw) != PLAN_SHA:
        raise ValueError("original plan changed")
    plan = json.loads(raw)
    proposed = [c for c in plan["cases"] if c["admission"] == "PROPOSED"]
    if len(proposed) != 17 or sum(amount(c["reserve_credits"]) for c in proposed) != 64:
        raise ValueError("original basket mismatch")
    cases: list[dict[str, Any]] = json.loads(
        json.dumps(proposed).replace("https://atlas-fixture.invalid", ORIGIN)
    )
    return [c for c in cases if c["id"] != "browser-code"]


def live_ledger() -> Ledger:
    base = Path(os.environ["LOCALAPPDATA"]) / "PII-Research-Budgets"
    return Ledger(base / "firecrawl-atlas-live-20261012/ledger.jsonl", "64", "0")


def credential() -> str:
    import winreg

    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as registry:
        key, _ = winreg.QueryValueEx(registry, "FIRECRAWL_API_KEY")
    if not isinstance(key, str) or not key.startswith("fc-"):
        raise ValueError("credential unavailable")
    return key


def project(value: Any) -> Any:
    """Keep factual provenance/usage/errors, omit third-party excerpts and images."""
    if isinstance(value, list):
        return [project(v) for v in value]
    if isinstance(value, dict):
        return {
            k: project(v)
            for k, v in value.items()
            if k
            in {
                "success",
                "status",
                "error",
                "code",
                "id",
                "searchId",
                "url",
                "sourceURL",
                "statusCode",
                "creditsUsed",
                "creditsBilled",
                "data",
                "web",
                "news",
                "images",
                "results",
                "documents",
                "metadata",
                "total",
                "completed",
                "expiresAt",
                "next",
                "warning",
                "warnings",
            }
        }
    return value


def preserve_request(
    directory: Path, request: dict[str, Any], record: dict[str, Any], secret: str
) -> None:
    directory.mkdir(parents=True, exist_ok=False)
    safe = redact(record, secret)
    files = {
        "request.json": encode(redact(request, secret)) + b"\n",
        "response.json": encode(safe) + b"\n",
        "response-readable.md": (
            "# "
            + directory.name
            + "\n\nActual single-attempt REST observation.\n\n```json\n"
            + json.dumps(safe, indent=2, ensure_ascii=False)
            + "\n```\n\n"
            "HTTP success and provider success are distinct from extraction quality. "
            "Third-party excerpts/images are omitted; owned CC0 content may be retained.\n"
        ).encode(),
    }
    for name, data in files.items():
        if secret.encode() in data:
            raise ValueError("secret in evidence")
        with (directory / name).open("xb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
    manifest = {
        "id": directory.name,
        "evidence_level": "EXECUTED",
        "rights": record["rights"],
        "response_wire_sha256": record.get("wire_sha256"),
        "wire_hash_scope": "original transient HTTP response bytes; not retained for third parties",
        "accessed_at_utc": record["finished_at_utc"],
        "redactions": ["credentials and contacts", "third-party text/media omitted"],
        "files": {n: digest(b) for n, b in files.items()},
    }
    (directory / "manifest.json").write_bytes(encode(manifest) + b"\n")


class Dispatcher:
    def __init__(self, ledger: Ledger, case: dict[str, Any], key: str) -> None:
        self.ledger, self.case, self.key = ledger, case, key
        self.records: list[dict[str, Any]] = []
        self.job: str | None = None
        self.reads = 0
        self.deletes = 0

    def call(self, method: str, path: str, body: dict[str, Any]) -> dict[str, Any]:
        recipes = self.case["steps"]
        allowed = {(s["method"], s["path"].replace("{id}", self.job or "")) for s in recipes}
        cleanup = self.case.get("cleanup_path", "").replace("{id}", self.job or "")
        if self.job:
            allowed.add(("DELETE", cleanup))
        if (method, path) not in allowed or any(t in path for t in ("://", "..", "?", "#")):
            raise ValueError("outside frozen request basket")
        if method == "POST" and self.records:
            raise ValueError("creation replay forbidden")
        if method == "POST" and body != recipes[0].get("body", {}):
            raise ValueError("body outside frozen recipe")
        if method == "GET":
            self.reads += 1
            if self.reads > 13:  # one errors request plus twelve status reads
                raise ValueError("read ceiling")
        if method == "DELETE":
            self.deletes += 1
            if self.deletes > 1:
                raise ValueError("cancellation ceiling")
        request: dict[str, Any] = {
            "method": method,
            "path": path,
            "body": body,
            "origin": "https://api.firecrawl.dev/v2",
        }
        event = self.ledger.record(
            kind="request",
            operation=self.case["id"],
            request=request,
            request_sha256=digest(encode(request)),
            request_number=len(self.records) + 1,
        )
        start = time.monotonic()
        record: dict[str, Any] = {
            "ledger_request_seq": event["seq"],
            "started_at_utc": event["timestamp"],
            "rights": "owned-synthetic"
            if self.case["id"]
            not in {
                "search-basic",
                "search-filter",
                "search-news",
                "search-images",
                "search-scrape",
                "developer",
                "gov",
            }
            else "factual-metadata-only",
        }
        opener = urllib.request.build_opener(
            urllib.request.ProxyHandler({}),
            NoRedirect(),
            urllib.request.HTTPSHandler(context=ssl.create_default_context()),
        )
        req = urllib.request.Request(
            request["origin"] + path,
            method=method,
            data=encode(body) if method == "POST" else None,
            headers={
                "Authorization": "Bearer " + self.key,
                "Content-Type": "application/json",
                "User-Agent": "PII-Atlas-Firecrawl-Verification/1.0",
            },
        )
        value: dict[str, Any] = {}
        try:
            try:
                response = opener.open(req, timeout=45)
            except urllib.error.HTTPError as error:
                response = error
            with response:
                raw = response.read(2_000_001)
                record.update(
                    http_status=response.code,
                    wire_sha256=digest(raw),
                    wire_bytes=len(raw),
                    content_type=response.headers.get("Content-Type"),
                )
                if len(raw) > 2_000_000:
                    raise ValueError("oversized response; unknown remainder")
                try:
                    decoded = json.loads(raw)
                except ValueError:
                    decoded = {
                        "success": False,
                        "error": raw.decode("utf-8", errors="replace")[:2000],
                    }
                if not isinstance(decoded, dict):
                    raise ValueError("unexpected response envelope")
                value = decoded
                record["response"] = (
                    value if record["rights"] == "owned-synthetic" else project(value)
                )
                record["provider_success"] = (
                    200 <= response.code < 300 and value.get("success") is not False
                )
        except (OSError, ValueError) as error:
            record["transport_outcome"] = "AMBIGUOUS"
            record["error_type"] = type(error).__name__
        record["finished_at_utc"] = datetime.now(UTC).isoformat()
        record["duration_seconds"] = round(time.monotonic() - start, 3)
        self.records.append(record)
        preserve_request(
            RUN / "evidence" / f"{self.case['id']}-{len(self.records):02d}",
            request,
            record,
            self.key,
        )
        if record.get("transport_outcome") == "AMBIGUOUS":
            raise ValueError("ambiguous request; never replay")
        return value


def usage(value: Any) -> Decimal | None:
    found: list[Decimal] = []
    if isinstance(value, dict):
        for k, v in value.items():
            if k in {"creditsUsed", "creditsBilled"} and isinstance(v, (int, float, str)):
                found.append(amount(str(v)))
            elif isinstance(v, (dict, list)):
                child = usage(v)
                if child is not None:
                    found.append(child)
    elif isinstance(value, list):
        for v in value:
            child = usage(v)
            if child is not None:
                found.append(child)
    # Status counters are cumulative; never add repeated snapshots.
    return max(found) if found else None


def run(case: dict[str, Any], ledger: Ledger, key: str) -> dict[str, Any]:
    with lock(ledger.path.with_suffix(".execution.lock")):
        reservation = ledger.reserve(case["id"], digest(encode(case)), case["reserve_credits"], "0")
        dispatch = Dispatcher(ledger, case, key)
        outcome = "FAILED"
        terminal: str | None = None
        try:
            step = case["steps"][0]
            response = dispatch.call(step["method"], step["path"], step.get("body", {}))
            if step.get("register"):
                identifier = response.get("id")
                if dispatch.records[-1]["provider_success"]:
                    if not isinstance(identifier, str) or not re.fullmatch(
                        r"[A-Za-z0-9-]+", identifier
                    ):
                        raise ValueError("unknown resource identity")
                    dispatch.job = identifier
                    ledger.record(
                        kind="job",
                        operation=case["id"],
                        job_id=identifier,
                        family=case["family"],
                        cleanup_path=case["cleanup_path"],
                    )
                elif dispatch.records[-1]["http_status"] >= 500:
                    raise ValueError("ambiguous create rejection")
            if dispatch.records[-1]["provider_success"]:
                outcome = "SUCCEEDED"
                if dispatch.job:
                    for step in case["steps"][1:]:
                        path = step["path"].replace("{id}", dispatch.job)
                        response = dispatch.call(step["method"], path, step.get("body", {}))
                        if step.get("cleanup_attempt"):
                            ledger.record(
                                kind="cleanup_attempt",
                                operation=case["id"],
                                job_id=dispatch.job,
                                response=redact(response, key),
                            )
                        if step.get("verify_terminal"):
                            # Leave the final permitted read for cancellation verification.
                            for _ in range(case["poll_policy"]["max_reads"] - 2):
                                if response.get("status") in TERMINAL:
                                    break
                                time.sleep(case["poll_policy"]["interval_seconds"])
                                response = dispatch.call("GET", path, {})
                            if response.get("status") not in TERMINAL:
                                if dispatch.deletes == 0:
                                    cleanup = dispatch.call("DELETE", path, {})
                                    ledger.record(
                                        kind="cleanup_attempt",
                                        operation=case["id"],
                                        job_id=dispatch.job,
                                        response=redact(cleanup, key),
                                    )
                                response = dispatch.call("GET", path, {})
                                if response.get("status") not in TERMINAL:
                                    raise ValueError("job not terminal within bounded polling")
                            terminal = response["status"]
                            ledger.record(
                                kind="cleanup_verified",
                                operation=case["id"],
                                job_id=dispatch.job,
                                status=terminal,
                            )
                            if terminal == "failed" or response.get("success") is False:
                                outcome = "FAILED"
        except ValueError:
            outcome = "AMBIGUOUS"
            if dispatch.job and dispatch.deletes == 0:
                try:
                    response = dispatch.call(
                        "DELETE", case["cleanup_path"].replace("{id}", dispatch.job), {}
                    )
                    ledger.record(
                        kind="cleanup_attempt",
                        operation=case["id"],
                        job_id=dispatch.job,
                        response=redact(response, key),
                    )
                except ValueError:
                    pass
        reported = usage([r.get("response", {}) for r in dispatch.records])
        breach = reported is not None and reported > amount(case["reserve_credits"])
        summary = {
            "case": case["id"],
            "outcome": outcome,
            "request_count": len(dispatch.records),
            "http_statuses": [r.get("http_status") for r in dispatch.records],
            "reserved_credits": case["reserve_credits"],
            "reported_credits": str(reported) if reported is not None else None,
            "bound_breached": breach,
            "job_id": dispatch.job,
            "terminal": terminal,
            "extraction_quality": "requires marker/source-status review; not implied by outcome",
        }
        ledger.record(
            kind="outcome",
            operation=case["id"],
            status=outcome,
            bound_breached=breach,
            reserve_seq=reservation["seq"],
            summary=summary,
        )
        with (RUN / (case["id"] + ".json")).open("xb") as stream:
            stream.write(encode(summary) + b"\n")
        return summary


def validate_activation() -> None:
    record = json.loads((RUN / "authorization.json").read_bytes())
    if (
        record["original_plan_sha256"] != PLAN_SHA
        or record["cases"] != frozen_cases()
        or record["approved_credits"] != 64
        or record["approved_usd"] != 0
        or record["account"]["plan"] != "Free"
        or record["account"]["payment_method"] != "None"
        or record["account"]["smart_upgrade"] is not False
    ):
        raise ValueError("activation mismatch")
    for name, checksum in record["frozen_artifacts"].items():
        if digest((ROOT / name).read_bytes()) != checksum:
            raise ValueError("activation artifact changed")
    if not json.loads((ROOT / "sources/cloudflare-fixture-https-20261012.json").read_bytes())[
        "passed"
    ]:
        raise ValueError("fixture not verified")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("run", "cleanup", "seal"))
    parser.add_argument("case", nargs="?")
    args = parser.parse_args()
    validate_activation()
    ledger = live_ledger()
    if args.command == "seal":
        ledger.seal()
        (RUN / "ledger.jsonl").write_bytes(ledger.path.read_bytes())
        print("Tranche sealed; no open jobs")
        return
    case = next(c for c in frozen_cases() if c["id"] == args.case)
    key = credential()
    if args.command == "run":
        print(json.dumps(run(case, ledger, key)))
    else:
        # Independent cleanup remains callable despite ambiguous-outcome admission fences.
        with lock(ledger.path.with_suffix(".execution.lock")):
            rows = ledger.events()
            jobs = [
                r
                for r in rows
                if r["kind"] == "job"
                and r["operation"] == case["id"]
                and r["job_id"] in ledger.open_jobs(rows)
            ]
            for job in jobs:
                dispatch = Dispatcher(ledger, case, key)
                dispatch.job = job["job_id"]
                prior = [r for r in rows if r["kind"] == "request" and r["operation"] == case["id"]]
                dispatch.reads = sum(r["request"]["method"] == "GET" for r in prior)
                dispatch.deletes = sum(r["request"]["method"] == "DELETE" for r in prior)
                # Fresh immutable evidence names; no creation replay in cleanup mode.
                dispatch.records = [{}] * sum(
                    r["kind"] == "request" and r["operation"] == case["id"] for r in rows
                )
                path = case["cleanup_path"].replace("{id}", dispatch.job or "")
                response = dispatch.call("GET", path, {})
                if response.get("status") not in TERMINAL:
                    if dispatch.deletes:
                        raise ValueError("cancellation already attempted; no second DELETE")
                    response = dispatch.call("DELETE", path, {})
                    ledger.record(
                        kind="cleanup_attempt",
                        operation=case["id"],
                        job_id=dispatch.job,
                        response=redact(response, key),
                    )
                    response = dispatch.call("GET", path, {})
                if response.get("status") not in TERMINAL:
                    raise ValueError("cleanup still unverified")
                ledger.record(
                    kind="cleanup_verified",
                    operation=case["id"],
                    job_id=dispatch.job,
                    status=response["status"],
                )
            print(json.dumps({"open_jobs": sorted(ledger.open_jobs(ledger.events()))}))


if __name__ == "__main__":
    main()
