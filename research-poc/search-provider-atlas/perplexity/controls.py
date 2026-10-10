"""Isolated Perplexity research controls; standard library, no PII imports."""

from __future__ import annotations

import contextlib
import hashlib
import json
import os
import re
import sys
import urllib.parse
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
TRANCHE = Decimal("0.15")
OVERALL = Decimal("0.30")


def now():
    return datetime.now(UTC).isoformat()


def encode(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode(
        "utf-8"
    )


def digest(data):
    return hashlib.sha256(data).hexdigest()


def credential():
    # Read HKCU directly. Never trust a process-level override or print the value.
    if sys.platform != "win32":
        raise ValueError("credential access requires the Windows user registry")
    import winreg

    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as k:
        value, _ = winreg.QueryValueEx(k, "PERPLEXITY_API_KEY")
    if not isinstance(value, str) or not value.strip():
        raise ValueError("missing user credential")
    return value


def sanitize(value, secret=""):
    if isinstance(value, dict):
        return {
            sanitize(k, secret): "[REDACTED]"
            if re.search(
                r"^(api.?key|authorization|cookie|token|secret|session|session_id|email|phone|x-subscription-token)$",
                k,
                re.I,
            )
            else sanitize(v, secret)
            for k, v in value.items()
        }
    if isinstance(value, list):
        return [sanitize(v, secret) for v in value]
    if isinstance(value, str):
        if secret:
            for s in (secret, urllib.parse.quote(secret, safe=""), urllib.parse.quote_plus(secret)):
                value = value.replace(s, "[REDACTED]")
        value = re.sub(r'(?i)bearer\s+[^\s"\']+', "Bearer [REDACTED]", value)
        return re.sub(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}", "[EMAIL REDACTED]", value)
    return value


def save(path, value, secret=""):
    path.parent.mkdir(parents=True, exist_ok=True)
    b = encode(value) + b"\n"
    if secret and secret.encode() in b:
        raise ValueError("secret at artifact boundary")
    with path.open("xb") as f:
        f.write(b)
        f.flush()
        os.fsync(f.fileno())
    return digest(b)


class Ledger:
    """Durable retained reservations, hash chain, exclusive cross-process lock."""

    def __init__(self, path, snapshot=None):
        self.path = Path(path)
        self.snapshot = Path(snapshot) if snapshot else None

    @contextlib.contextmanager
    def locked(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        lock = self.path.with_suffix(".lock")
        fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        try:
            os.write(fd, str(os.getpid()).encode())
            os.fsync(fd)
            yield
        finally:
            os.close(fd)
            lock.unlink()

    def events(self):
        b = self.path.read_bytes() if self.path.exists() else b""
        floor = self.snapshot.read_bytes() if self.snapshot and self.snapshot.exists() else b""
        if floor and not b:
            with self.path.open("xb") as f:
                f.write(floor)
                f.flush()
                os.fsync(f.fileno())
            b = floor
        if floor and not b.startswith(floor):
            raise ValueError("ledger divergence")
        if b and not b.endswith(b"\n"):
            raise ValueError("partial ledger")
        rows: list[dict[str, Any]] = []
        prev = "0" * 64
        for line in b.splitlines():
            e = json.loads(line)
            h = e.pop("sha256")
            if e["seq"] != len(rows) + 1 or e["previous"] != prev or digest(encode(e)) != h:
                raise ValueError("ledger corruption")
            e["sha256"] = h
            rows.append(e)
            prev = h
        return rows

    @staticmethod
    def exposure(rows):
        return sum((Decimal(e["reserve_usd"]) for e in rows if e["kind"] == "reserve"), Decimal(0))

    def append(self, rows, **fields):
        e = {
            "seq": len(rows) + 1,
            "previous": rows[-1]["sha256"] if rows else "0" * 64,
            "timestamp": now(),
            **fields,
        }
        e["sha256"] = digest(encode(e))
        with self.path.open("ab") as f:
            f.write(encode(e) + b"\n")
            f.flush()
            os.fsync(f.fileno())
        return e

    def reserve(self, operation, fingerprint, amount):
        amount = Decimal(amount)
        if not amount.is_finite() or amount < 0:
            raise ValueError("invalid amount")
        with self.locked():
            rows = self.events()
            if any(
                e["kind"] == "reserve"
                and (e["operation"] == operation or e["fingerprint"] == fingerprint)
                for e in rows
            ):
                return None
            if any(e["kind"] == "seal" for e in rows):
                raise ValueError("sealed tranche")
            total = self.exposure(rows) + amount
            if total > TRANCHE or total > OVERALL:
                raise ValueError("authorization ceiling")
            if any(e.get("bound_breached") for e in rows):
                raise ValueError("observed bound breach")
            outcomes = {e.get("operation") for e in rows if e["kind"] == "outcome"}
            if any(e["kind"] == "reserve" and e["operation"] not in outcomes for e in rows):
                raise ValueError("unfinished dispatch; reconcile before proceeding")
            if any(e.get("status") == "AMBIGUOUS" for e in rows):
                raise ValueError("ambiguous dispatch fences tranche")
            return self.append(
                rows,
                kind="reserve",
                operation=operation,
                fingerprint=fingerprint,
                reserve_usd=str(amount),
                cumulative_usd=str(total),
                tranche_ceiling_usd=str(TRANCHE),
                overall_ceiling_usd=str(OVERALL),
            )

    def record(self, **fields):
        with self.locked():
            return self.append(self.events(), **fields)

    def export(self):
        with self.locked():
            rows = self.events()
            out = self.snapshot or self.path
            out.parent.mkdir(parents=True, exist_ok=True)
            if self.path.exists():
                if out != self.path:
                    # Atomic export; never truncate the authoritative append-only ledger.
                    temporary = out.with_suffix(".tmp")
                    with temporary.open("wb") as f:
                        f.write(self.path.read_bytes())
                        f.flush()
                        os.fsync(f.fileno())
                    os.replace(temporary, out)
            return {
                "retained_exposure_usd": str(self.exposure(rows)),
                "tranche_ceiling_usd": str(TRANCHE),
                "overall_ceiling_usd": str(OVERALL),
                "sealed": any(e["kind"] == "seal" for e in rows),
                "billing": "UNRECONCILED; no reservation released",
                "events": len(rows),
            }


def default_ledger():
    base = Path(os.environ.get("LOCALAPPDATA", str(Path.home() / ".local")))
    return Ledger(
        base / "PII-Research-Budgets/perplexity-atlas-2026-10-10/ledger.jsonl",
        ROOT / "evidence/budget-ledger.jsonl",
    )
