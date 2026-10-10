"""Hosted Exa MCP verification, separate $0.15 tranche; no local MCP server.

The strict cost policy has no proven hosted financial bound. A separate, explicit
user acceptance of unknown charges authorizes only the fixed hosted_session basket.
"""

from __future__ import annotations

import argparse
import json
import sys
from decimal import Decimal

import workbench as w

ROOT = w.ROOT / "hosted-mcp"
ENDPOINT = "https://mcp.exa.ai/mcp"
TRANCHE_ID = "hosted-mcp-2026-10-10"
CEILING = Decimal("0.15")
POLICY = ROOT / "cost-policy.json"
INITIAL = w.ROOT / "evidence/budget-ledger.jsonl"
EXPORT = ROOT / "budget-ledger.jsonl"
CASES = {
    "A": (
        "web_search_exa",
        {
            "query": w.QUERY,
            "objective": w.CASES["objective"][1]["objective"],
            "numResults": 2,
        },
    ),
    "B": (
        "web_search_advanced_exa",
        {
            "query": w.QUERY,
            "type": "auto",
            "numResults": 2,
            "includeDomains": ["docs.python.org"],
            "textMaxCharacters": 500,
            "enableHighlights": False,
            "enableSummary": False,
        },
    ),
    "C": (
        "web_fetch_exa",
        {"urls": ["https://docs.python.org/3/library/itertools.html"], "maxCharacters": 500},
    ),
}


class CostBlocked(ValueError):
    """An operation has no proven hosted financial bound; no dispatch permitted."""


def maximum(policy, tool=None):
    if policy.get("endpoint") != ENDPOINT:
        raise CostBlocked("cost proof does not cover official hosted endpoint")
    value = (
        policy.get("tool_maximum_usd", {}).get(tool) if tool else policy.get("metadata_maximum_usd")
    )
    source = policy.get("tool_bound_source" if tool else "metadata_bound_source")
    if value is None or not source or policy.get("classification") != "CONFIRMED_HOSTED_BOUND":
        raise CostBlocked("hosted maximum charge is unverified")
    amount = Decimal(str(value))
    if not amount.is_finite() or amount < 0 or amount > CEILING:
        raise CostBlocked("invalid hosted cost bound")
    return amount


class TrancheLedger(w.Ledger):
    """Shared authority, immutable old prefix, separately sealed new authorization."""

    def authorize(self):
        with self.locked():
            events = self.events()
            existing = [
                e
                for e in events
                if e["kind"] == "authorization" and e.get("tranche_id") == TRANCHE_ID
            ]
            if existing:
                if existing[0]["ceiling_usd"] != str(CEILING):
                    raise ValueError("authorization mismatch")
                return existing[0]
            if not any(e["kind"] == "seal" for e in events):
                raise ValueError("initial tranche must remain sealed")
            return self.append(
                events,
                kind="authorization",
                tranche_id=TRANCHE_ID,
                ceiling_usd=str(CEILING),
                overall_ceiling_usd=str(w.OVERALL),
                historical_exposure_usd=str(self.exposure(events)),
                reason="User authorized separate hosted MCP verification; old seal remains intact",
            )

    @staticmethod
    def tranche_exposure(events):
        return sum(
            (
                Decimal(e["reserve_usd"])
                for e in events
                if e["kind"] == "reserve" and e.get("tranche_id") == TRANCHE_ID
            ),
            Decimal(0),
        )

    def reserve(self, operation, fingerprint, amount):
        amount = Decimal(amount)
        if not operation.startswith("EXA-HMCP-") or not amount.is_finite() or amount < 0:
            raise ValueError("invalid hosted reservation")
        with self.locked():
            events = self.events()
            if not any(
                e["kind"] == "authorization" and e.get("tranche_id") == TRANCHE_ID for e in events
            ):
                raise ValueError("new tranche authorization is required")
            if any(
                e["kind"] == "reserve"
                and (e["operation"] == operation or e["fingerprint"] == fingerprint)
                for e in events
            ):
                return None
            if any(
                e["kind"] == "tranche-seal" and e.get("tranche_id") == TRANCHE_ID for e in events
            ):
                raise ValueError("hosted tranche is sealed")
            if self.tranche_exposure(events) + amount > CEILING:
                raise ValueError("hosted tranche ceiling exceeded")
            if self.exposure(events) + amount > w.OVERALL:
                raise ValueError("overall Exa ceiling exceeded")
            if any(e.get("cost_bound_breached") for e in events):
                raise ValueError("cost-bound breach fences further calls")
            return self.append(
                events,
                kind="reserve",
                tranche_id=TRANCHE_ID,
                operation=operation,
                fingerprint=fingerprint,
                reserve_usd=str(amount),
                cumulative_usd=str(self.exposure(events) + amount),
                tranche_cumulative_usd=str(self.tranche_exposure(events) + amount),
                tranche_ceiling_usd=str(CEILING),
                overall_ceiling_usd=str(w.OVERALL),
            )

    def seal(self):
        with self.locked():
            events = self.events()
            if not any(
                e["kind"] == "authorization" and e.get("tranche_id") == TRANCHE_ID for e in events
            ):
                raise ValueError("new tranche authorization is required")
            for event in events:
                if event["kind"] == "tranche-seal" and event.get("tranche_id") == TRANCHE_ID:
                    return event
            return self.append(
                events,
                kind="tranche-seal",
                tranche_id=TRANCHE_ID,
                reason="Admission audit complete; unknown hosted costs prevented execution",
            )

    def export(self, destination=EXPORT):
        with self.locked():
            events = self.events()
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(self.path.read_bytes())
            return {
                "tranche_id": TRANCHE_ID,
                "new_exposure_usd": str(self.tranche_exposure(events)),
                "total_exposure_usd": str(self.exposure(events)),
                "initial_sealed": any(e["kind"] == "seal" for e in events),
                "new_sealed": any(
                    e["kind"] == "tranche-seal" and e.get("tranche_id") == TRANCHE_ID
                    for e in events
                ),
            }


def ledger():
    authority = w.default_ledger().path
    return TrancheLedger(authority, EXPORT if EXPORT.exists() else INITIAL)


def policy():
    return json.loads(POLICY.read_text(encoding="utf-8"))


def planned_requests():
    return {
        "classification": "PLANNED_NOT_EXECUTED",
        "endpoint": ENDPOINT,
        "auth_mode": "x-api-key from Windows environment; never in URL/artifact",
        "cases": {name: {"tool": tool, "arguments": args} for name, (tool, args) in CASES.items()},
        "hypothetical_only": {
            "three_attempt_basket_with_content_and_100_percent_contingency_usd": "0.138",
            "calculation": (
                "A: 3*2*(.007+2*.002)=.066; B conservatively same .066; C: 3*2*.001=.006"
            ),
            "admissible": False,
            "reason": "Three attempts is source-only, not a confirmed hosted deployment bound",
        },
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("prepare", "discover", "admission", "budget", "seal"))
    parser.add_argument("--advanced", action="store_true")
    args = parser.parse_args(argv)
    book = ledger()
    if args.command == "prepare":
        book.authorize()
        print(json.dumps(book.export()))
        w.save(ROOT / "planned-requests.json", planned_requests())
    elif args.command == "discover":
        maximum(policy())
        raise CostBlocked("Authenticated transport requires a reviewed hosted billing bound")
    elif args.command == "admission":
        for tool in (None, *[case[0] for case in CASES.values()]):
            try:
                maximum(policy(), tool)
            except CostBlocked:
                continue
            raise ValueError("policy changed; blocked report no longer describes all operations")
        print("Strict cost-bound audit: no confirmed hosted financial bound; see risk acceptance")
    elif args.command == "budget":
        print(json.dumps(book.export()))
    elif args.command == "seal":
        book.seal()
        print(json.dumps(book.export()))


if __name__ == "__main__":
    try:
        main()
    except CostBlocked:
        print("Blocked before dispatch: hosted maximum charge is unverified.", file=sys.stderr)
        sys.exit(2)
    except (ValueError, OSError, KeyError) as error:
        print(f"Blocked: {type(error).__name__}; no automatic retry.", file=sys.stderr)
        sys.exit(2)
