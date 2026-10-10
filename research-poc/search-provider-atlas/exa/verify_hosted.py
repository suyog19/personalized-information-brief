"""Read-only hosted evidence/ledger verification; --write-index writes only new index."""

import argparse
import json

import hosted_mcp as h
import hosted_session as s
import verify_evidence
import workbench as w


def inventory():
    return {
        path.relative_to(h.ROOT).as_posix(): w.digest(path.read_bytes())
        for path in sorted(h.ROOT.rglob("*"))
        if path.suffix in (".json", ".jsonl") and path.name != "integrity.json"
    }


def verify():
    historical = verify_evidence.verify(w.ROOT)
    prefix = h.INITIAL.read_bytes()
    if not h.EXPORT.read_bytes().startswith(prefix):
        raise ValueError("historical ledger prefix changed")
    book = h.TrancheLedger(h.EXPORT)
    events = book.events()
    new = events[len(prefix.splitlines()) :]
    reservations = [e for e in new if e["kind"] == "reserve"]
    if len(reservations) != 1 or reservations[0]["reserve_usd"] != "0.15":
        raise ValueError("fixed basket hold mismatch")
    if book.tranche_exposure(events) > h.CEILING or book.exposure(events) > w.OVERALL:
        raise ValueError("accounting ceiling exceeded")
    if not any(e["kind"] == "seal" for e in events[: len(prefix.splitlines())]):
        raise ValueError("initial seal missing")
    if not any(e["kind"] == "tranche-seal" for e in new):
        raise ValueError("new seal missing")
    risk = [e for e in new if e["kind"] == "risk-acceptance"]
    if len(risk) != 1 or risk[0]["maximum_financial_exposure_usd"] is not None:
        raise ValueError("unknown exposure improperly quantified")
    if risk[0]["approval_sha256"] != w.digest(s.APPROVAL.read_bytes()):
        raise ValueError("risk approval checksum mismatch")
    rows = []
    for path in sorted((h.ROOT / "evidence").glob("*/manifest.json")):
        manifest = json.loads(path.read_text(encoding="utf-8"))
        for filename in ("request.json", "response.json"):
            if w.digest((path.parent / filename).read_bytes()) != manifest["sha256"][filename]:
                raise ValueError("hosted artifact checksum mismatch")
        request = json.loads((path.parent / "request.json").read_text(encoding="utf-8"))
        if request["url"] not in (h.ENDPOINT, s.ADVANCED):
            raise ValueError("unexpected endpoint")
        ledger = manifest["ledger"]
        intent, outcome = events[ledger["intent_seq"] - 1], events[ledger["outcome_seq"] - 1]
        if ledger["reserve_seq"] != reservations[0]["seq"]:
            raise ValueError("reservation reference mismatch")
        if intent["request_fingerprint"] != w.digest(w.encode(request["body"])):
            raise ValueError("dispatch intent fingerprint mismatch")
        for event in (intent, outcome):
            if event["operation"] != manifest["evidence_id"]:
                raise ValueError("ledger operation mismatch")
        if (
            outcome["http_status"] != manifest["http_status"]
            or outcome["estimated_usd"] != manifest["provider_estimated_usd"]
        ):
            raise ValueError("outcome mismatch")
        if manifest["tool"]:
            name, args = h.CASES[manifest["evidence_id"].removeprefix("EXA-HMCP-test-")]
            if request["body"]["params"] != {"name": name, "arguments": args}:
                raise ValueError("reviewed tool request mismatch")
            catalog = json.loads(
                (h.ROOT / "authenticated-advanced-catalog.json").read_text(encoding="utf-8")
            )
            tool = next(t for t in catalog["tools"] if t["name"] == name)
            if manifest["input_schema"] != tool["inputSchema"]:
                raise ValueError("executed schema diverges from discovery")
            s.validate(args, tool["inputSchema"])
        rows.append(manifest["evidence_id"])
    if len(rows) != 9:
        raise ValueError("incomplete observed basket")
    for mode in ("default", "advanced"):
        response = json.loads(
            (h.ROOT / "evidence" / f"EXA-HMCP-auth-{mode}-tools-list" / "response.json").read_text(
                encoding="utf-8"
            )
        )
        catalog = json.loads(
            (h.ROOT / f"authenticated-{mode}-catalog.json").read_text(encoding="utf-8")
        )
        if response["result"] != catalog:
            raise ValueError("derived catalog diverges from discovery")
    index = h.ROOT / "integrity.json"
    if index.exists() and json.loads(index.read_text(encoding="utf-8")) != inventory():
        raise ValueError("new evidence inventory mismatch")
    return {
        "historical_verification": historical,
        "hosted_operations": len(rows),
        "accounting_hold_usd": "0.15",
        "total_accounting_reservations_usd": "0.382",
        "proven_maximum_financial_exposure_usd": None,
        "historical_prefix_sha256": w.digest(prefix),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write-index", action="store_true")
    args = parser.parse_args()
    if args.write_index:
        w.save(h.ROOT / "integrity.json", inventory())
    print(json.dumps(verify()))


if __name__ == "__main__":
    main()
