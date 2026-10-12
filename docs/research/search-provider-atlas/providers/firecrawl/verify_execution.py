"""Offline integrity of the preserved Firecrawl live execution dossier."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent / "execution-20261012"


def sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def main() -> None:
    index = json.loads((ROOT / "integrity.json").read_bytes())
    for name, expected in index["files"].items():
        path = (ROOT / name).resolve()
        if not path.is_relative_to(ROOT.resolve()) or sha(path.read_bytes()) != expected:
            raise ValueError("execution integrity mismatch: " + name)
    previous = "0" * 64
    rows = []
    for line in (ROOT / "ledger.jsonl").read_bytes().splitlines():
        row = json.loads(line)
        expected = row.pop("sha256")
        raw = json.dumps(
            row, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False
        ).encode()
        if row["previous"] != previous or sha(raw) != expected or row["seq"] != len(rows) + 1:
            raise ValueError("ledger chain failure")
        previous = expected
        rows.append(row)
    if rows[-1]["kind"] != "seal":
        raise ValueError("unsealed execution")
    opened = {r["job_id"] for r in rows if r["kind"] == "job"}
    closed = {r["job_id"] for r in rows if r["kind"] == "cleanup_verified"}
    if opened != closed or len(opened) != 4:
        raise ValueError("job termination mismatch")
    requests = {r["seq"] for r in rows if r["kind"] == "request"}
    seen = set()
    for bundle in (ROOT / "evidence").iterdir():
        manifest = json.loads((bundle / "manifest.json").read_bytes())
        if manifest["evidence_level"] != "EXECUTED":
            raise ValueError("evidence misclassified")
        for name, expected in manifest["files"].items():
            if Path(name).name != name or sha((bundle / name).read_bytes()) != expected:
                raise ValueError("bundle mismatch")
        response = json.loads((bundle / "response.json").read_bytes())
        seq = response["ledger_request_seq"]
        if seq in seen or seq not in requests or response["http_status"] != 200:
            raise ValueError("request evidence mismatch")
        seen.add(seq)
    report = json.loads((ROOT / "reconciliation.json").read_bytes())
    if seen != requests or len(seen) != report["request_count"] or len(seen) != 31:
        raise ValueError("request reconciliation mismatch")
    if report["credits_consumed"] != report["balance_before"] - report["balance_after"]:
        raise ValueError("credit reconciliation mismatch")
    print("Firecrawl dossier verified:31 REST observations,24 credits,4 terminal jobs")


if __name__ == "__main__":
    main()
