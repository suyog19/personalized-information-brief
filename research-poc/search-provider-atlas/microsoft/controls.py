"""Offline-only durable budget/resource simulations; no provider transport or credentials."""

from __future__ import annotations

import contextlib
import hashlib
import json
import os
import re
from collections.abc import Iterator
from pathlib import Path
from typing import Any, Literal

Outcome = Literal["COMPLETE", "FAILED", "AMBIGUOUS"]
PROPOSED_MICRO_USD = 25_000_000
AUTHORIZED_MICRO_USD = 0


def encode(value: object) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def digest(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def amount(value: int) -> int:
    if type(value) is not int or value < 0:
        raise ValueError("nonnegative integer micro-USD required")
    return value


def identifier(value: str) -> None:
    if not re.fullmatch(r"offline:[a-z0-9-]{1,60}", value):
        raise ValueError("only synthetic offline identifiers accepted")


class Ledger:
    """Hash-chained, fsynced, lock-protected retained holds, with a durable history floor.

    A stale lock is never cleared automatically. An unmatched floor fences recovery.
    All methods simulate operations locally; this class cannot authorize live execution.
    """

    def __init__(self, path: Path, ceiling: int = PROPOSED_MICRO_USD) -> None:
        self.path = path
        self.ceiling = amount(ceiling)
        if self.ceiling > PROPOSED_MICRO_USD:
            raise ValueError("simulation exceeds proposed envelope")
        self.floor = path.with_suffix(".floor")

    @contextlib.contextmanager
    def locked(self) -> Iterator[None]:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        lock = self.path.with_suffix(".lock")
        fd = os.open(lock, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        try:
            os.write(fd, b"offline simulation\n")
            os.fsync(fd)
            yield
        finally:
            os.close(fd)
            lock.unlink()

    def events(self) -> list[dict[str, Any]]:
        data = self.path.read_bytes() if self.path.exists() else b""
        floor = self.floor.read_bytes() if self.floor.exists() else b""
        if floor and not data.startswith(floor):
            raise ValueError("ledger rollback/divergence; manual reconciliation required")
        if data and not data.endswith(b"\n"):
            raise ValueError("partial ledger; retain reservations")
        previous = "0" * 64
        rows: list[dict[str, Any]] = []
        for line in data.splitlines():
            row = json.loads(line)
            checksum = row.pop("sha256")
            if (
                row["seq"] != len(rows) + 1
                or row["previous"] != previous
                or digest(encode(row)) != checksum
                or row.get("ceiling_micro_usd") != self.ceiling
            ):
                raise ValueError("ledger integrity")
            row["sha256"] = checksum
            rows.append(row)
            previous = checksum
        return rows

    def append(self, rows: list[dict[str, Any]], fields: dict[str, Any]) -> None:
        row = {
            "seq": len(rows) + 1,
            "previous": rows[-1]["sha256"] if rows else "0" * 64,
            "evidence": "OFFLINE_SIMULATION",
            "ceiling_micro_usd": self.ceiling,
            **fields,
        }
        row["sha256"] = digest(encode(row))
        with self.path.open("ab") as stream:
            stream.write(encode(row) + b"\n")
            stream.flush()
            os.fsync(stream.fileno())
        # The authoritative ledger is never truncated. A crash between these writes
        # can leave the floor older; unmatched reservations still fence dispatch.
        temporary = self.floor.with_suffix(".tmp")
        with temporary.open("wb") as stream:
            stream.write(self.path.read_bytes())
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, self.floor)

    @staticmethod
    def exposure(rows: list[dict[str, Any]]) -> int:
        return sum(int(row["micro_usd"]) for row in rows if row["kind"] == "reserve")

    @staticmethod
    def admitted(rows: list[dict[str, Any]], now: int) -> None:
        if any(row["kind"] == "seal" or row.get("status") == "AMBIGUOUS" for row in rows):
            raise ValueError("sealed/ambiguous tranche")
        outcomes = {row["operation"] for row in rows if row["kind"] == "outcome"}
        if any(row["kind"] == "reserve" and row["operation"] not in outcomes for row in rows):
            raise ValueError("unfinished operation; no retry")
        for row in rows:
            if row["kind"] == "resource_plan" and now >= row["expires"]:
                states = [r for r in rows if r.get("resource") == row["resource"]]
                if states[-1].get("state") != "deleted":
                    raise ValueError("resource lease expired; cleanup only")

    def reserve(self, operation: str, fingerprint: str, micro_usd: int, now: int) -> bool:
        identifier(operation)
        amount(micro_usd)
        amount(now)
        if not re.fullmatch(r"[0-9a-f]{64}", fingerprint):
            raise ValueError("request fingerprint required")
        with self.locked():
            rows = self.events()
            prior = [r for r in rows if r["kind"] == "reserve" and r["operation"] == operation]
            if prior:
                if prior[0]["fingerprint"] != fingerprint or prior[0]["micro_usd"] != micro_usd:
                    raise ValueError("idempotency identity changed")
                return False
            if any(r.get("fingerprint") == fingerprint for r in rows):
                raise ValueError("duplicate payload under another identity")
            self.admitted(rows, now)
            if self.exposure(rows) + micro_usd > self.ceiling:
                raise ValueError("retained exposure ceiling")
            self.append(
                rows,
                {
                    "kind": "reserve",
                    "operation": operation,
                    "fingerprint": fingerprint,
                    "micro_usd": micro_usd,
                    "at": now,
                },
            )
            return True

    def outcome(self, operation: str, status: Outcome, observed_micro_usd: int = 0) -> None:
        amount(observed_micro_usd)
        if status not in {"COMPLETE", "FAILED", "AMBIGUOUS"}:
            raise ValueError("invalid outcome")
        with self.locked():
            rows = self.events()
            holds = [r for r in rows if r["kind"] == "reserve" and r["operation"] == operation]
            if len(holds) != 1 or any(
                r["kind"] == "outcome" and r["operation"] == operation for r in rows
            ):
                raise ValueError("outcome requires one unsettled reservation")
            breached = observed_micro_usd > holds[0]["micro_usd"]
            self.append(
                rows,
                {
                    "kind": "outcome",
                    "operation": operation,
                    "status": "AMBIGUOUS" if breached else status,
                    "observed_micro_usd": observed_micro_usd,
                    "bound_breached": breached,
                },
            )

    def plan_resource(self, resource: str, owner: str, lease_operation: str, expires: int) -> None:
        identifier(resource)
        identifier(owner)
        amount(expires)
        with self.locked():
            rows = self.events()
            if any(r.get("resource") == resource for r in rows):
                raise ValueError("resource already planned")
            if any(
                r["kind"] == "resource_plan" and r["lease_operation"] == lease_operation
                for r in rows
            ):
                raise ValueError("lease cannot fund multiple resources")
            lease = [
                r for r in rows if r["kind"] == "reserve" and r["operation"] == lease_operation
            ]
            if len(lease) != 1 or expires <= lease[0]["at"] or lease[0]["micro_usd"] == 0:
                raise ValueError("resource lease must be reserved before simulated creation")
            if not any(
                r["kind"] == "outcome"
                and r["operation"] == lease_operation
                and r["status"] == "COMPLETE"
                for r in rows
            ):
                raise ValueError("lease reservation needs confirmed simulation outcome")
            self.admitted(rows, lease[0]["at"])
            self.append(
                rows,
                {
                    "kind": "resource_plan",
                    "resource": resource,
                    "owner": owner,
                    "state": "planned",
                    "lease_operation": lease_operation,
                    "expires": expires,
                },
            )

    def resource_state(self, resource: str, owner: str, state: str) -> None:
        transitions = {
            "planned": {"creation_pending"},
            "creation_pending": {"active", "ambiguous"},
            "active": {"deletion_pending"},
            "ambiguous": {"deletion_pending"},
            "deletion_pending": {"deleted", "ambiguous"},
            "deleted": set(),
        }
        with self.locked():
            rows = self.events()
            history = [r for r in rows if r.get("resource") == resource]
            if not history or history[-1]["owner"] != owner:
                raise ValueError("unowned resource")
            if state not in transitions[history[-1]["state"]]:
                raise ValueError("invalid lifecycle transition")
            self.append(
                rows,
                {
                    "kind": "resource_state",
                    "resource": resource,
                    "owner": owner,
                    "state": state,
                    "status": "AMBIGUOUS" if state == "ambiguous" else state,
                },
            )

    def seal(self) -> None:
        with self.locked():
            rows = self.events()
            if not any(r["kind"] == "seal" for r in rows):
                self.append(rows, {"kind": "seal"})


def dispatch_provider() -> None:
    """There is deliberately no credential, HTTP, SDK, CLI or MCP dispatch path."""
    raise PermissionError("Microsoft provider execution is not authorized; offline-only build")
