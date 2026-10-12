"""Durable dual-unit admissions. Independent of production PII code."""

from __future__ import annotations

import contextlib
import hashlib
import json
import os
import re
from collections.abc import Iterator
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any
from urllib.parse import quote, quote_plus, urlsplit, urlunsplit


def encode(value: Any) -> bytes:
    return json.dumps(
        value, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def amount(value: str) -> Decimal:
    result = Decimal(value)
    if not result.is_finite() or result < 0:
        raise ValueError("invalid nonnegative finite budget")
    return result


@contextlib.contextmanager
def lock(path: Path) -> Iterator[None]:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    try:
        os.write(fd, encode({"pid": os.getpid()}))
        os.fsync(fd)
        yield
    finally:
        os.close(fd)
        path.unlink()


def redact(value: Any, secret: str = "") -> Any:
    if isinstance(value, dict):
        return {
            str(redact(k, secret)): "[REDACTED]"
            if re.search(
                r"(?i)(authorization|cookie|api.?key|token|secret|password|email|phone|cdpurl|liveviewurl)",
                str(k),
            )
            else redact(v, secret)
            for k, v in value.items()
        }
    if isinstance(value, list):
        return [redact(v, secret) for v in value]
    if isinstance(value, str):
        if value.startswith(("wss://", "ws://")):
            return "[CAPABILITY URL REDACTED]"
        if value.startswith(("https://", "http://")):
            parts = urlsplit(value)
            value = urlunsplit((parts.scheme, parts.hostname or "", parts.path, "", ""))
        if secret:
            for variant in (secret, quote(secret, safe=""), quote_plus(secret)):
                value = value.replace(variant, "[REDACTED]")
        value = re.sub(r'(?i)bearer\s+[^\s"\']+', "Bearer [REDACTED]", value)
        value = re.sub(r"tvly-[A-Za-z0-9_-]{8,}", "[KEY REDACTED]", value)
        value = re.sub(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}", "[EMAIL REDACTED]", value)
        return value
    return value


class Ledger:
    """Permanent reservations; crashes and errors never return budget headroom."""

    def __init__(
        self, path: Path, credits: str = "0", usd: str = "0", floor: Path | None = None
    ) -> None:
        self.path = path
        self.credits = amount(credits)
        self.usd = amount(usd)
        self.floor = floor

    def events(self) -> list[dict[str, Any]]:
        raw = self.path.read_bytes() if self.path.exists() else b""
        floor = self.floor.read_bytes() if self.floor and self.floor.exists() else b""
        if floor and not raw:
            with self.path.open("xb") as stream:
                stream.write(floor)
                stream.flush()
                os.fsync(stream.fileno())
            raw = floor
        if not raw.startswith(floor) or (raw and not raw.endswith(b"\n")):
            raise ValueError("ledger divergence or torn append")
        rows: list[dict[str, Any]] = []
        previous = "0" * 64
        for line in raw.splitlines():
            row = json.loads(line)
            checksum = row.pop("sha256")
            if (
                row["seq"] != len(rows) + 1
                or row["previous"] != previous
                or digest(encode(row)) != checksum
            ):
                raise ValueError("ledger integrity failure")
            row["sha256"] = checksum
            rows.append(row)
            previous = checksum
        return rows

    def append(self, rows: list[dict[str, Any]], **fields: Any) -> dict[str, Any]:
        row = {
            "seq": len(rows) + 1,
            "previous": rows[-1]["sha256"] if rows else "0" * 64,
            "timestamp": datetime.now(UTC).isoformat(),
            **fields,
        }
        row["sha256"] = digest(encode(row))
        with self.path.open("ab") as stream:
            stream.write(encode(row) + b"\n")
            stream.flush()
            os.fsync(stream.fileno())
        return row

    @staticmethod
    def exposure(rows: list[dict[str, Any]], unit: str) -> Decimal:
        return sum((amount(row[unit]) for row in rows if row["kind"] == "reserve"), Decimal(0))

    @staticmethod
    def open_jobs(rows: list[dict[str, Any]]) -> set[str]:
        created = {r["job_id"] for r in rows if r["kind"] == "job"}
        closed = {r["job_id"] for r in rows if r["kind"] == "cleanup_verified"}
        return created - closed

    def reserve(self, operation: str, fingerprint: str, credits: str, usd: str) -> dict[str, Any]:
        credit_max, cash_max = amount(credits), amount(usd)
        if not re.fullmatch(r"[A-Za-z0-9_-]+", operation) or not re.fullmatch(
            r"[0-9a-f]{64}", fingerprint
        ):
            raise ValueError("invalid operation identity")
        with lock(self.path.with_suffix(".lock")):
            rows = self.events()
            if any(r["kind"] == "seal" for r in rows):
                raise ValueError("sealed tranche")
            if any(
                r["kind"] == "reserve"
                and (r["operation"] == operation or r["fingerprint"] == fingerprint)
                for r in rows
            ):
                raise ValueError("replay prevented")
            outcomes = {r["operation"] for r in rows if r["kind"] == "outcome"}
            if any(r["kind"] == "reserve" and r["operation"] not in outcomes for r in rows):
                raise ValueError("unfinished dispatch; manual reconciliation required")
            if any(r.get("status") == "AMBIGUOUS" or r.get("bound_breached") for r in rows):
                raise ValueError("ambiguous dispatch or bound breach fences tranche")
            if self.open_jobs(rows):
                raise ValueError("unresolved provider resource")
            if (
                self.exposure(rows, "credits") + credit_max > self.credits
                or self.exposure(rows, "usd") + cash_max > self.usd
            ):
                raise ValueError("authorization ceiling exceeded")
            return self.append(
                rows,
                kind="reserve",
                operation=operation,
                fingerprint=fingerprint,
                credits=str(credit_max),
                usd=str(cash_max),
                ceiling_credits=str(self.credits),
                ceiling_usd=str(self.usd),
            )

    def record(self, **fields: Any) -> dict[str, Any]:
        with lock(self.path.with_suffix(".lock")):
            rows = self.events()
            if any(r["kind"] == "seal" for r in rows):
                raise ValueError("sealed tranche")
            operation = fields.get("operation")
            if fields.get("kind") in {"outcome", "job", "cleanup_attempt", "cleanup_verified"}:
                reserves = [
                    r for r in rows if r["kind"] == "reserve" and r["operation"] == operation
                ]
                if len(reserves) != 1:
                    raise ValueError("event without reservation")
                if fields["kind"] == "outcome" and any(
                    r["kind"] == "outcome" and r["operation"] == operation for r in rows
                ):
                    raise ValueError("duplicate outcome")
                if fields["kind"] == "outcome":
                    if fields.get("status") not in {
                        "OBSERVED_SYNTHETIC",
                        "AMBIGUOUS",
                        "UNRESOLVED",
                    }:
                        raise ValueError("unreviewed outcome status")
                    observed = fields.get("observed_credits")
                    if observed is not None and amount(str(observed)) > amount(
                        reserves[0]["credits"]
                    ):
                        fields["bound_breached"] = True
                if fields["kind"] == "job" and (
                    not isinstance(fields.get("job_id"), str)
                    or not fields["job_id"]
                    or any(r.get("job_id") == fields["job_id"] for r in rows)
                ):
                    raise ValueError("invalid or replayed job identity")
                if fields["kind"] == "cleanup_verified" and fields["job_id"] not in self.open_jobs(
                    rows
                ):
                    raise ValueError("cleanup without open job")
                if fields["kind"] in {"cleanup_attempt", "cleanup_verified"} and not any(
                    r["kind"] == "job"
                    and r["operation"] == operation
                    and r["job_id"] == fields.get("job_id")
                    for r in rows
                ):
                    raise ValueError("cleanup ownership mismatch")
            else:
                raise ValueError("unknown ledger event")
            return self.append(rows, **fields)

    def seal(self) -> dict[str, Any]:
        with lock(self.path.with_suffix(".execution.lock")):
            with lock(self.path.with_suffix(".lock")):
                rows = self.events()
                if (
                    any(r["kind"] == "seal" for r in rows)
                    or self.open_jobs(rows)
                    or any(r.get("status") == "AMBIGUOUS" or r.get("bound_breached") for r in rows)
                ):
                    raise ValueError("sealed or unresolved resources")
                outcomes = {r["operation"] for r in rows if r["kind"] == "outcome"}
                if any(r["kind"] == "reserve" and r["operation"] not in outcomes for r in rows):
                    raise ValueError("unfinished dispatch")
                return self.append(rows, kind="seal")


def default_ledger() -> Ledger:
    base = Path(os.environ.get("LOCALAPPDATA", str(Path.home() / ".local/share")))
    return Ledger(
        base / "PII-Research-Budgets/tavily-atlas-offline-20261010/ledger.jsonl",
        floor=Path(__file__).resolve().parent / "sources/ledger-floor.jsonl",
    )
