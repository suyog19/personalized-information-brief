"""Explicit immutable campaign activation; historical offline entry points stay disabled."""

from __future__ import annotations

import argparse
import http.client
import json
import re
import ssl
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from controls import Ledger, amount, digest, encode, lock, redact
from evidence import factual_projection, verify_bundle

ROOT = Path(__file__).resolve().parent
CAP = 2 * 1024 * 1024


def credential() -> str:
    """Read Windows user environment directly, never print or persist the value."""
    import winreg

    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as key:
        value, _ = winreg.QueryValueEx(key, "TAVILY_API_KEY")
    if not isinstance(value, str) or not value.startswith("tvly-") or "\n" in value:
        raise ValueError("Windows user credential unavailable")
    return value


class CampaignLedger(Ledger):
    def observed(self, operation: str, credits: str | None, *, ambiguous: bool) -> dict[str, Any]:
        with lock(self.path.with_suffix(".lock")):
            rows = self.events()
            holds = [r for r in rows if r["kind"] == "reserve" and r["operation"] == operation]
            if len(holds) != 1 or any(r["kind"] == "seal" for r in rows):
                raise ValueError("missing reservation or sealed campaign")
            if any(r["kind"] == "outcome" and r["operation"] == operation for r in rows):
                raise ValueError("duplicate outcome")
            breached = credits is not None and amount(credits) > amount(holds[0]["credits"])
            return self.append(
                rows,
                kind="outcome",
                operation=operation,
                status="AMBIGUOUS" if ambiguous else "OBSERVED_EXECUTED",
                observed_credits=credits,
                bound_breached=breached,
            )

    def close_campaign(self) -> dict[str, Any]:
        """Seal even a fenced run, preserving every hold and unresolved job."""
        with lock(self.path.with_suffix(".execution.lock")):
            with lock(self.path.with_suffix(".lock")):
                rows = self.events()
                if any(r["kind"] == "seal" for r in rows):
                    raise ValueError("already sealed")
                outcomes = {r["operation"] for r in rows if r["kind"] == "outcome"}
                unfinished = [
                    r["operation"]
                    for r in rows
                    if r["kind"] == "reserve" and r["operation"] not in outcomes
                ]
                return self.append(
                    rows,
                    kind="seal",
                    open_jobs=sorted(self.open_jobs(rows)),
                    unfinished=unfinished,
                    fenced=bool(
                        unfinished
                        or self.open_jobs(rows)
                        or any(
                            r.get("status") == "AMBIGUOUS" or r.get("bound_breached") for r in rows
                        )
                    ),
                )


def structure(value: Any) -> Any:
    if isinstance(value, dict):
        return {k: structure(v) for k, v in value.items()}
    if isinstance(value, list):
        return {"type": "array", "count": len(value), "items": [structure(v) for v in value[:5]]}
    return type(value).__name__


def once(
    method: str,
    path: str,
    body: dict[str, Any] | None,
    secret: str,
    factory: Any = http.client.HTTPSConnection,
) -> tuple[int, bytes, dict[str, str]]:
    """One explicit request, strict TLS, direct origin, no redirects/proxy/retry."""
    if method == "POST":
        if path not in {"/search", "/extract", "/map", "/crawl", "/research"} or body is None:
            raise ValueError("unapproved POST")
        if path == "/research" and (body.get("model") != "mini" or body.get("stream") is not False):
            raise ValueError("unrecoverable or unapproved Research creation")
    elif method == "GET":
        if (
            not re.fullmatch(r"/research/[A-Za-z0-9_-]+\?include_usage=true", path)
            or body is not None
        ):
            raise ValueError("unapproved lifecycle GET")
    else:
        raise ValueError("unapproved method")
    if body and any(re.search(r"(?i)key|token|secret|password", k) for k in body):
        raise ValueError("body credential forbidden")
    connection = factory(
        "api.tavily.com", port=443, timeout=30, context=ssl.create_default_context()
    )
    try:
        connection.request(
            method,
            path,
            None if body is None else encode(body),
            {
                "Authorization": "Bearer " + secret,
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
        )
        response = connection.getresponse()
        wire = response.read(CAP + 1)
        if len(wire) > CAP:
            raise ValueError("response exceeds retention cap; outcome ambiguous")
        headers = {
            k.lower(): v
            for k, v in response.getheaders()
            if k.lower() in {"content-type", "x-request-id", "request-id", "retry-after"}
        }
        return response.status, wire, headers
    finally:
        connection.close()


def bundle(
    base: Path,
    identity: str,
    request: dict[str, Any],
    status: int | None,
    wire: bytes,
    headers: dict[str, str],
    hold: str,
    elapsed: float,
    secret: str,
    error: str | None = None,
) -> dict[str, Any]:
    target = base / identity
    target.mkdir(parents=True, exist_ok=False)
    result: dict[str, Any] = {}
    try:
        parsed = json.loads(wire)
        if isinstance(parsed, dict):
            result = parsed
    except (ValueError, UnicodeDecodeError):
        pass
    projection = factual_projection(result)
    # Field types preserve answer/content/citation presence without retaining their prose.
    projection["response_structure"] = structure(result)
    projection["http_status"] = status
    projection["headers"] = headers
    projection["error_class"] = error
    artifacts = {
        "request.json": encode(redact(request, secret)) + b"\n",
        "response.json": encode(redact(projection, secret)) + b"\n",
    }
    readable = (
        f"# {identity}\n\nEXECUTED: HTTP {status}; "
        f"{len(projection['results'])} returned source records.\n\n"
    )
    readable += (
        "Source prose, generated report and image bytes were omitted. "
        "Source links were not independently validated.\n\n"
    )
    readable += (
        "\n".join(json.dumps(redact(r, secret), ensure_ascii=False) for r in projection["results"])
        + "\n"
    )
    artifacts["response-readable.md"] = readable.encode()
    for name, data in artifacts.items():
        (target / name).write_bytes(data)
    manifest = {
        "id": identity,
        "provider": "Tavily",
        "evidence_level": "EXECUTED",
        "provider_execution": True,
        "timestamp": datetime.now(UTC).isoformat(),
        "latency_seconds": elapsed,
        "reservation_sha256": hold,
        "wire_sha256": digest(wire),
        "wire_retained": False,
        "method": request["method"],
        "path": request["path"],
        "rights": "Facts and structure only; no source prose or public benchmark assertions",
        "artifacts": {k: digest(v) for k, v in artifacts.items()},
    }
    (target / "manifest.json").write_bytes(encode(manifest) + b"\n")
    return result


def validate(directory: Path) -> dict[str, Any]:
    manifest = json.loads((directory / "manifest.json").read_bytes())
    for name, expected in manifest["artifacts"].items():
        if Path(name).name != name or digest((directory / name).read_bytes()) != expected:
            raise ValueError("activation integrity")
    for name, expected in manifest["code"].items():
        if Path(name).name != name or digest((ROOT / name).read_bytes()) != expected:
            raise ValueError("activation code integrity")
    activation: dict[str, Any] = json.loads((directory / "activation.json").read_bytes())
    if activation["authority"] != {"credits": "249", "usd": "0", "dispatch": True}:
        raise ValueError("unapproved financial authority")
    if activation["plan_sha256"] != digest((ROOT / "plan.json").read_bytes()):
        raise ValueError("plan changed")
    account = activation["account"]
    if not (
        account["key_match"]
        and account["paygo_off"]
        and account["auto_upgrade_off"]
        and account["free"]
        and account["available_credits"] >= 249
    ):
        raise ValueError("account preflight failed")
    original = json.loads((ROOT / "plan.json").read_bytes())["cases"]
    if (
        activation["cases"] != original[:19]
        or sum(amount(c["reserve_credits"]) for c in activation["cases"]) != 249
    ):
        raise ValueError("basket changed")
    return activation


def run(directory: Path, operation: str) -> None:
    activation = validate(directory)
    case = next(c for c in activation["cases"] if c["id"] == operation)
    if operation not in activation["eligible"] or case["interface"] != "REST":
        raise ValueError("case gate blocked or requires guarded MCP")
    if (
        datetime.now(UTC) - datetime.fromisoformat(activation["account"]["verified_at"])
    ).total_seconds() > 3600:
        raise ValueError("account preflight stale")
    ledger = CampaignLedger(Path(activation["ledger_path"]), "249", "0")
    secret = credential()
    with lock(ledger.path.with_suffix(".execution.lock")):
        hold = ledger.reserve(operation, digest(encode(case)), case["reserve_credits"], "0")
        start = time.monotonic()
        status: int | None = None
        wire = b""
        headers: dict[str, str] = {}
        error = None
        try:
            status, wire, headers = once("POST", case["path"], case["body"], secret)
        except Exception as exc:
            error = type(exc).__name__
        result = bundle(
            directory / "evidence",
            operation,
            case,
            status,
            wire,
            headers,
            hold["sha256"],
            time.monotonic() - start,
            secret,
            error,
        )
        observed = result.get("usage", {}).get("credits")
        ambiguous = error is not None or status not in {200, 201} or not result
        if case["path"] == "/research":
            ambiguous = (
                ambiguous
                or not isinstance(result.get("request_id"), str)
                or not re.fullmatch(r"[A-Za-z0-9_-]+", str(result.get("request_id", "")))
            )
        ledger.observed(
            operation, str(observed) if observed is not None else None, ambiguous=ambiguous
        )
        if case["path"] == "/research" and not ambiguous:
            job = result.get("request_id")
            if not isinstance(job, str) or not re.fullmatch(r"[A-Za-z0-9_-]+", job):
                raise ValueError("Research identity missing; unfinished resource fence")
            ledger.record(kind="job", operation=operation, job_id=job)
        print(
            json.dumps(
                {
                    "operation": operation,
                    "http_status": status,
                    "ambiguous": ambiguous,
                    "observed_credits": observed,
                    "retained_credits": str(ledger.exposure(ledger.events(), "credits")),
                }
            )
        )
        if ambiguous or any(r.get("bound_breached") for r in ledger.events()):
            raise RuntimeError("campaign fenced; no retry")


def poll(directory: Path, operation: str) -> None:
    activation = validate(directory)
    ledger = CampaignLedger(Path(activation["ledger_path"]), "249", "0")
    with lock(ledger.path.with_suffix(".execution.lock")):
        rows = ledger.events()
        if any(r["kind"] == "seal" for r in rows):
            raise ValueError("sealed")
        jobs = [
            r
            for r in rows
            if r["kind"] == "job"
            and r["operation"] == operation
            and r["job_id"] in ledger.open_jobs(rows)
        ]
        if len(jobs) != 1:
            raise ValueError("no unique owned open job")
        job = jobs[0]
        existing = list((directory / "evidence").glob(operation + "-poll-*"))
        if len(existing) >= 12:
            raise ValueError("poll cap reached; unresolved task remains fenced")
        hold = next(r for r in rows if r["kind"] == "reserve" and r["operation"] == operation)
        path = "/research/" + job["job_id"] + "?include_usage=true"
        secret = credential()
        start = time.monotonic()
        status, wire, headers = once("GET", path, None, secret)
        result = bundle(
            directory / "evidence",
            f"{operation}-poll-{len(existing) + 1:02}",
            {"method": "GET", "path": path},
            status,
            wire,
            headers,
            hold["sha256"],
            time.monotonic() - start,
            secret,
        )
        terminal = status == 200 and result.get("status") in {"completed", "failed"}
        if terminal:
            ledger.record(
                kind="cleanup_verified",
                operation=operation,
                job_id=job["job_id"],
                meaning="terminal execution verified; retained-state deletion NOT verified",
                terminal_status=result["status"],
                observed_usage=result.get("usage"),
            )
        print(
            json.dumps(
                {
                    "job_id": job["job_id"],
                    "http_status": status,
                    "status": result.get("status"),
                    "terminal": terminal,
                    "usage": result.get("usage"),
                }
            )
        )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["verify", "execute", "poll", "seal"])
    parser.add_argument("activation", type=Path)
    parser.add_argument("operation", nargs="?")
    args = parser.parse_args()
    activation = validate(args.activation)
    if args.action in {"execute", "poll"}:
        if args.operation is None:
            parser.error("operation required")
        (run if args.action == "execute" else poll)(args.activation, args.operation)
    elif args.action == "seal":
        print(
            json.dumps(CampaignLedger(Path(activation["ledger_path"]), "249", "0").close_campaign())
        )
    else:
        for path in (args.activation / "evidence").glob("*/manifest.json"):
            verify_bundle(path.parent)
        rows = CampaignLedger(Path(activation["ledger_path"]), "249", "0").events()
        print(
            json.dumps(
                {
                    "activation_valid": True,
                    "events": len(rows),
                    "reserved": str(Ledger.exposure(rows, "credits")),
                    "open_jobs": sorted(Ledger.open_jobs(rows)),
                }
            )
        )


if __name__ == "__main__":
    main()
