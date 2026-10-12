"""Read-only evidence/financial closure. No credentials read for invocation."""
import json
from decimal import Decimal
from pathlib import Path

from pilot import ROOT, sha


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def main():
    config = load(ROOT / "configuration.json")
    for filename, expected in config["pins"].items():
        assert sha((ROOT / filename).read_bytes()) == expected, filename
    repair = load(ROOT / "repair-configuration.json")
    for filename, expected in repair["pins"].items():
        assert sha((ROOT / filename).read_bytes()) == expected, filename
    expected_intent = load(ROOT / "intents.json")["SF-01"]
    rows = [json.loads(line) for line in (ROOT / "ledger-snapshot.jsonl").read_text(encoding="utf-8").splitlines()]
    previous = "0" * 64
    reserves, reconciled = {}, {}
    for row in rows:
        content = {k: v for k, v in row.items() if k != "hash"}
        from pilot import encode
        assert content["previous"] == previous and sha(encode(content)) == row["hash"]
        previous = row["hash"]
        op = row["id"]
        if row["event"] == "reserve":
            assert op not in reserves
            # Serial runner must have reconciled every previous request first.
            assert set(reserves) == set(reconciled)
            exposure = sum(reconciled.values(), Decimal(0)) + Decimal(row["usd"])
            assert exposure <= Decimal("1.00") <= Decimal("5.00")
            reserves[op] = Decimal(row["usd"])
        elif row["event"] == "reconcile":
            assert op in reserves and op not in reconciled
            assert Decimal(row["usd"]) <= reserves[op]
            reconciled[op] = Decimal(row["usd"])
        else:
            raise AssertionError("unexpected ledger event")
    assert set(reserves) == set(reconciled)
    manifests = list((ROOT / "evidence").glob("*/*/manifest.json"))
    assert len(manifests) == len(reserves) == 23
    for p in manifests:
        manifest = load(p)
        assert manifest["id"] in reserves
        assert manifest["http_status"] == 200
        assert manifest["level"] == "EXECUTED"
        assert manifest["response_wire_sha256"] and manifest["request_wire_sha256"]
        assert load(p.parent / "request.json")
        assert load(p.parent / "response.json")
        assert (p.parent / "response-readable.md").is_file()
        if manifest["provider"] == "openai":
            assert manifest["request_wire_sha256"] == next(r["request_sha256"] for r in rows if r["event"] == "reserve" and r["id"] == manifest["id"])
    for run in ["SF-01-A", "SF-01-B", "SF-01-C", "SF-01-C-recovery"]:
        result = load(ROOT / "evidence" / run / "result.json")
        assert result["intent"] == expected_intent
        assert result["intent_sha256"] == sha(expected_intent.encode())
        sources = {}
        for p in (ROOT / "evidence" / run).glob("source-*.json"):
            source = load(p)
            assert sha(source["text"].encode()) == source["text_sha256"]
            assert source["url"].startswith("https://www.postgresql.org/")
            assert source["http_status"] == 200
            sources[source["id"]] = source
        for claim in result["proposal"]["claims"]:
            assert claim["evidence_ids"] and set(claim["evidence_ids"]).issubset(sources)
    assert len(list((ROOT / "evidence").glob("*/result.json"))) == 4
    assert not list((ROOT / "evidence").glob("*/*-failure.json"))
    integrity = load(ROOT / "integrity.json")
    for filename, expected in integrity.items():
        assert sha((ROOT / filename).read_bytes()) == expected, filename
    print(json.dumps({"validation": "PASS", "runs": 4, "paid_or_credit_operations": 23,
                      "unreconciled_operations": 0, "conservative_budget_debit_usd": str(sum(reconciled.values(), Decimal(0))),
                      "warning": "Integrity/reference closure does not establish semantic support; A and C failed operator audit."}))


if __name__ == "__main__":
    main()
