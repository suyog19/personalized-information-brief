"""Offline simulations only. No HTTP/SDK/CLI/MCP or credential acquisition path."""

from __future__ import annotations

import contextlib
import hashlib
import json
import os
import re
import sqlite3
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit, urlunsplit

METERS = {"micro_usd", "credit_micro_usd", "tokens", "queries", "calls", "byte_hours", "pages"}
AUTHORIZED_MICRO_USD = 0


def encode(value: object) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def digest(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def units(value: dict[str, int]) -> None:
    if not value or set(value) - METERS:
        raise ValueError("known nonempty meter vector required")
    if any(type(n) is not int or n < 0 for n in value.values()):
        raise ValueError("nonnegative integer units required")


def identifier(value: str) -> None:
    if not re.fullmatch(r"offline:[a-z0-9-]{1,64}", value):
        raise ValueError("synthetic identity required")


class Ledger:
    """SQLite serialized transactions plus fsynced external chain head.

    Holds are retained forever; neither failures nor credits reduce gross USD.
    A crash between DB commit and head write fences subsequent admission. This
    detects ordinary truncation/divergence, not an attacker replacing both files.
    Unknown outcomes fence workload; separately reserved cleanup remains possible.
    """

    def __init__(self, path: Path, caps: dict[str, int]) -> None:
        units(caps)
        self.path = path
        self.caps = dict(caps)
        self.anchor = path.with_suffix(".head")
        path.parent.mkdir(parents=True, exist_ok=True)
        with contextlib.closing(sqlite3.connect(path)) as db, db:
            db.execute("PRAGMA synchronous=FULL")
            db.execute("CREATE TABLE IF NOT EXISTS events (seq INTEGER PRIMARY KEY, body BLOB)")

    @contextlib.contextmanager
    def transaction(self) -> Iterator[tuple[sqlite3.Connection, list[dict[str, Any]]]]:
        with contextlib.closing(sqlite3.connect(self.path, timeout=0)) as db, db:
            db.execute("PRAGMA synchronous=FULL")
            db.execute("BEGIN IMMEDIATE")
            rows = [json.loads(r[0]) for r in db.execute("SELECT body FROM events ORDER BY seq")]
            previous = "0" * 64
            for i, row in enumerate(rows):
                body = {k: v for k, v in row.items() if k != "sha256"}
                if (
                    body["seq"] != i + 1
                    or body["previous"] != previous
                    or body["caps"] != self.caps
                    or digest(encode(body)) != row["sha256"]
                ):
                    raise ValueError("ledger integrity/cap drift")
                previous = row["sha256"]
            head = self.anchor.read_text() if self.anchor.exists() else "0" * 64
            if head != previous:
                raise ValueError("ledger/head mismatch; manual reconciliation")
            yield db, rows

    def append(
        self, db: sqlite3.Connection, rows: list[dict[str, Any]], event: dict[str, Any]
    ) -> None:
        body = {
            "seq": len(rows) + 1,
            "previous": rows[-1]["sha256"] if rows else "0" * 64,
            "caps": self.caps,
            "evidence": "OFFLINE_SIMULATION",
            **event,
        }
        row = {**body, "sha256": digest(encode(body))}
        db.execute("INSERT INTO events VALUES (?, ?)", (row["seq"], encode(row)))
        db.commit()
        temp = self.anchor.with_suffix(".head.tmp")
        with temp.open("wb") as stream:
            stream.write(row["sha256"].encode())
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp, self.anchor)

    def reserve(
        self,
        operation: str,
        request: object,
        hold: dict[str, int],
        *,
        cleanup: bool = False,
        now: int = 0,
    ) -> bool:
        identifier(operation)
        units(hold)
        if set(hold) - set(self.caps) or type(now) is not int or now < 0:
            raise ValueError("uncapped meter/time")
        fingerprint = digest(encode(request))
        with self.transaction() as (db, rows):
            reservations = [r for r in rows if r["kind"] == "hold"]
            for row in reservations:
                if row["operation"] == operation:
                    if (
                        row["fingerprint"] != fingerprint
                        or row["hold"] != hold
                        or row["cleanup"] != cleanup
                    ):
                        raise ValueError("operation identity drift")
                    return False
                if row["fingerprint"] == fingerprint:
                    raise ValueError("payload replay under new identity")
            finished = {r["operation"] for r in rows if r["kind"] == "outcome"}
            if not cleanup:
                if any(r.get("status") == "AMBIGUOUS" for r in rows) or any(
                    r["operation"] not in finished and not r["cleanup"] for r in reservations
                ):
                    raise ValueError("unresolved attempt; workload fenced")
                resources = {r["resource"]: r for r in rows if r["kind"] == "resource"}
                if any(r["expires"] <= now and r["state"] != "absent" for r in resources.values()):
                    raise ValueError("expired resource; cleanup only")
            for meter, cap in self.caps.items():
                total = sum(r["hold"].get(meter, 0) for r in reservations)
                if total + hold.get(meter, 0) > cap:
                    raise ValueError(f"retained {meter} ceiling")
            self.append(
                db,
                rows,
                {
                    "kind": "hold",
                    "operation": operation,
                    "fingerprint": fingerprint,
                    "hold": hold,
                    "cleanup": cleanup,
                    "at": now,
                },
            )
            return True

    def outcome(self, operation: str, status: str, observed: dict[str, int]) -> None:
        units(observed)
        if status not in {"COMPLETE", "FAILED", "AMBIGUOUS"}:
            raise ValueError("invalid outcome")
        with self.transaction() as (db, rows):
            holds = [r for r in rows if r["kind"] == "hold" and r["operation"] == operation]
            if len(holds) != 1 or any(
                r.get("operation") == operation and r["kind"] == "outcome" for r in rows
            ):
                raise ValueError("one unsettled attempt required")
            breached = any(v > holds[0]["hold"].get(k, 0) for k, v in observed.items())
            self.append(
                db,
                rows,
                {
                    "kind": "outcome",
                    "operation": operation,
                    "status": "AMBIGUOUS" if breached else status,
                    "observed": observed,
                    "bound_breached": breached,
                },
            )

    def resource(
        self,
        name: str,
        owner: str,
        state: str,
        expires: int,
        *,
        lease: str,
        cleanup: str,
        observation: str = "",
    ) -> None:
        identifier(name)
        identifier(owner)
        if type(expires) is not int or expires <= 0:
            raise ValueError("finite lease required")
        transitions = {
            "planned": {"creation_pending"},
            "creation_pending": {"active", "ambiguous"},
            "active": {"deletion_pending"},
            "ambiguous": {"deletion_pending"},
            "deletion_pending": {"absence_once", "ambiguous"},
            "absence_once": {"absent", "ambiguous"},
            "absent": set(),
        }
        with self.transaction() as (db, rows):
            history = [r for r in rows if r.get("resource") == name]
            if history:
                prior = history[-1]
                if (
                    owner != prior["owner"]
                    or expires != prior["expires"]
                    or lease != prior["lease"]
                    or cleanup != prior["cleanup"]
                    or state not in transitions[prior["state"]]
                ):
                    raise ValueError("resource identity/lifecycle drift")
            else:
                if state != "planned":
                    raise ValueError("resource must be planned first")
                holds = {r["operation"]: r for r in rows if r["kind"] == "hold"}
                if (
                    lease not in holds
                    or cleanup not in holds
                    or not holds[cleanup]["cleanup"]
                    or holds[lease]["hold"].get("byte_hours", 0) <= 0
                    or expires <= holds[lease]["at"]
                ):
                    raise ValueError("storage and cleanup holds required before creation")
                if any(r.get("lease") == lease for r in rows):
                    raise ValueError("lease reused")
            if state in {"absence_once", "absent"}:
                identifier(observation)
                if any(r.get("observation") == observation for r in rows):
                    raise ValueError("independent absence observation required")
            self.append(
                db,
                rows,
                {
                    "kind": "resource",
                    "resource": name,
                    "owner": owner,
                    "state": state,
                    "expires": expires,
                    "lease": lease,
                    "cleanup": cleanup,
                    "observation": observation,
                },
            )


def single_attempt(
    ledger: Ledger,
    operation: str,
    request: object,
    hold: dict[str, int],
    synthetic_transport: Callable[[object], object],
) -> object:
    """Dependency-injected synthetic transport; never selected from an environment variable."""
    if not ledger.reserve(operation, request, hold):
        raise ValueError("already attempted; no dispatch")
    try:
        result = synthetic_transport(request)
    except Exception:
        ledger.outcome(operation, "AMBIGUOUS", {"calls": 0})
        raise
    ledger.outcome(operation, "COMPLETE", {"calls": 1})
    return result


def dispatch_provider() -> None:
    raise PermissionError("Google workload authorization is zero; offline-only build")


SENSITIVE = re.compile(r"authorization|cookie|token|password|secret|api.?key|email|principal", re.I)
PATTERN = re.compile(
    r"AIza[\w-]{20,}|AQ\.[A-Za-z0-9._-]{20,}|Bearer\s+\S+|[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}",
    re.I,
)


def redact(value: Any) -> Any:
    if isinstance(value, dict):
        return {
            k: "[REDACTED]" if SENSITIVE.search(k) and not k.endswith("TokenCount") else redact(v)
            for k, v in value.items()
        }
    if isinstance(value, list):
        return [redact(v) for v in value]
    if isinstance(value, str):
        if value.startswith(("https://", "http://")):
            url = urlsplit(value)
            value = urlunsplit((url.scheme, url.hostname or "", url.path, "", ""))
        return PATTERN.sub("[REDACTED]", value)
    return value


def evidence(directory: Path, evidence_id: str, request: object, response: object) -> None:
    """Only owned synthetic fixture output can use this public capture function."""
    identifier(evidence_id)
    directory.mkdir(exist_ok=False)
    records = {"fixture-input.json": redact(request), "fixture-output.json": redact(response)}
    for name, value in records.items():
        (directory / name).write_bytes(encode(value) + b"\n")
    readable = (
        f"# {evidence_id}\n\nOFFLINE_SIMULATION; synthetic owned content only.\n\n"
        + "```json\n"
        + json.dumps(records["fixture-output.json"], indent=2)
        + "\n```\n"
    )
    (directory / "response-readable.md").write_text(readable, encoding="utf-8")
    manifest = {
        "id": evidence_id,
        "level": "OFFLINE_SIMULATION",
        "rights": "owned synthetic",
        "redactions": "sensitive keys/credential patterns; URL query/fragment removed",
        "files": {p.name: digest(p.read_bytes()) for p in directory.iterdir()},
    }
    (directory / "manifest.json").write_bytes(encode(manifest) + b"\n")


def verify_evidence(directory: Path) -> None:
    manifest = json.loads((directory / "manifest.json").read_bytes())
    if manifest["level"] != "OFFLINE_SIMULATION" or manifest["rights"] != "owned synthetic":
        raise ValueError("fixture mislabeled")
    actual = {p.name for p in directory.iterdir()} - {"manifest.json"}
    if actual != set(manifest["files"]):
        raise ValueError("artifact membership")
    for name, checksum in manifest["files"].items():
        if digest((directory / name).read_bytes()) != checksum:
            raise ValueError("evidence integrity")
