"""Offline candidate integrity/proposal checks; never freezes, activates or grants."""

import hashlib
import json
import re
import sys
from decimal import Decimal
from html.parser import HTMLParser
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "src"), str(ROOT)]

from prepare_candidate import RowText  # noqa: E402
from prepare_candidate import main as reproduce  # noqa: E402

from pib.application.research_sequence import finishing_roles  # noqa: E402
from pib.bootstrap.demo_setup import cloud_capacity  # noqa: E402
from pib.bootstrap.demo_snapshots import replay_rules  # noqa: E402
from pib.snapshots import SnapshotDocument, SnapshotRelease  # noqa: E402
from pib.tools.source_policy import SourcePolicy  # noqa: E402
from scripts.snapshot_t0_content import ArticleText  # noqa: E402

STAGE = Path(__file__).resolve().parent
R0 = "f6e5bf2975016634639d84b0cf24d285e7ff9286fc82994776ceaa913fb5a5c9"


def digest(path: Path) -> dict:
    body = path.read_bytes()
    return {"sha256": hashlib.sha256(body).hexdigest(), "bytes": len(body)}


class Tables(HTMLParser):
    """Independent cell collector for all retained author tables."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.rows: list[list[str]] = []
        self.current: list[str] = []
        self.cell: list[str] | None = None
        self.table_count = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "table":
            self.table_count += 1
        if tag == "tr":
            self.current = []
        if tag in {"td", "th"}:
            self.cell = []

    def handle_data(self, data: str) -> None:
        if self.cell is not None:
            self.cell.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag in {"td", "th"}:
            assert self.cell is not None
            self.current.append(re.sub(r"\s+", " ", "".join(self.cell)).strip())
            self.cell = None
        if tag == "tr" and self.current:
            self.rows.append(self.current)


def write_same(path: Path, value: object) -> None:
    body = (json.dumps(value, indent=2, ensure_ascii=False, sort_keys=True) + "\n").encode()
    if path.exists():
        assert path.read_bytes() == body, f"Proposal changed: {path.name}"
    else:
        path.parent.mkdir(exist_ok=True)
        path.write_bytes(body)


def main() -> None:
    reproduce()
    capture = json.loads((STAGE / "provenance/capture.json").read_bytes())
    component = STAGE / capture["retained_original_component"]["path"]
    assert digest(component)["sha256"] == capture["retained_original_component"]["sha256"]
    assert (
        digest(STAGE / "notices/CC-BY-4.0.txt")["sha256"]
        == capture["responses"]["licence"]["sha256"]
    )
    html = component.read_text("utf-8")
    original, final = ArticleText(), RowText()
    original.feed(html)
    final.feed(html)
    assert re.sub(r"\s+", "", "".join(original.parts)) == re.sub(r"\s+", "", "".join(final.parts))
    body = (STAGE / "candidate-v3.txt").read_text("utf-8")
    tables = Tables()
    tables.feed(html)
    assert tables.table_count == 7
    for row in tables.rows:
        assert " | ".join(row) + " |" in body, f"Table row altered: {row[0]}"
    for required in ["3 Pipeline", "4 Experiments and Details", "5 Discussion and Limitations"]:
        assert body.count(required) >= 1
    assert 'id="S6"' not in html and 'id="A' not in html
    excluded_nodes = {
        tag: len(re.findall("<" + tag + r"\b", html))
        for tag in ["script", "svg", "img", "pre", "code"]
    }
    assert not any(excluded_nodes.values())
    candidate = SnapshotDocument.model_validate_json(
        (STAGE / "drafts/ai-rebench-v2-candidate-v3.json").read_bytes()
    )
    assert (
        digest(STAGE / f"assets/{candidate.asset_sha256}.txt")["sha256"] == candidate.asset_sha256
    )
    assert (STAGE / f"assets/{candidate.asset_sha256}.txt").read_bytes() == (
        STAGE / "candidate-v3.txt"
    ).read_bytes()
    assert not (STAGE / "active.json").exists() and not list((STAGE / "releases").glob("*.json"))
    initial_path = ROOT / f"evals/capstone-demo/t0/releases/{R0}.json"
    initial = SnapshotRelease.model_validate_json(initial_path.read_bytes())
    assert initial.digest == R0
    proposed = SnapshotRelease(
        documents=tuple(sorted((*initial.documents, candidate), key=lambda d: d.version_id))
    )
    assert len(proposed.documents) == 19
    assert proposed.documents != initial.documents
    for doc in initial.documents:
        assert doc in proposed.documents
        asset = ROOT / f"evals/capstone-demo/t0/assets/{doc.asset_sha256}.txt"
        assert digest(asset) == {"sha256": doc.asset_sha256, "bytes": doc.size_bytes}
    write_same(STAGE / "proposal/release-proposal.json", proposed.model_dump(mode="json"))
    # Structural projection only: no SourcePolicyService/repository/witness is constructed.
    # The metadata expiry is a ceiling for this size check, not an installed programme deadline.
    old_view = SimpleNamespace(digest=initial.digest, release=initial)
    next_view = SimpleNamespace(digest=proposed.digest, release=proposed)
    rules = (
        *replay_rules(old_view, candidate.expires_at),
        *replay_rules(next_view, candidate.expires_at),
    )
    policy = SourcePolicy(policy_id="UNINSTALLED-SIZE-CHECK-NOT-AUTHORITY", revision=3, rules=rules)
    assert len(rules) == 37 and len({r.version.grant.rights_ref for r in rules}) == 37
    profile = cloud_capacity()
    prices = (Decimal("0.000002"), Decimal("0.000010"))
    role_quotes = {
        role: {
            "max_input_bytes": profile.profile(role).max_input_bytes,
            "max_output_tokens": profile.profile(role).max_output_tokens,
            "ceiling_quote_usd": str(
                Decimal(profile.profile(role).max_input_bytes) * prices[0]
                + Decimal(profile.profile(role).max_output_tokens) * prices[1]
            ),
        }
        for role in [
            "decision",
            "synthesis",
            "evaluation",
            "composition",
            "fidelity",
            "privacy",
            "planning",
            "presentation",
        ]
    }
    roles = finishing_roles(
        reference_repair=True,
        audit_repair=True,
        selectors=0,
        composition=True,
        composition_attempts=2,
        attention=False,
        attention_correction=False,
    )
    tail = sum(Decimal(role_quotes[r]["ceiling_quote_usd"]) * n for r, n in roles.items())
    inventory = {
        "status": "PROPOSED_MEMBERSHIP_ONLY_NOT_FROZEN_NOT_AUTHORIZED",
        "initial_release": R0,
        "proposed_release_digest": proposed.digest,
        "release_proposal_file": digest(STAGE / "proposal/release-proposal.json"),
        "members": [
            dict(
                version_id=d.version_id,
                document_id=d.document_id,
                asset_sha256=d.asset_sha256,
                size_bytes=d.size_bytes,
            )
            for d in proposed.documents
        ],
        "retained_component": digest(component),
        "candidate": digest(STAGE / "candidate-v3.txt"),
        "licence": digest(STAGE / "notices/CC-BY-4.0.txt"),
        "checks": {
            "t0_members_preserved": 18,
            "t0_assets_hash_length_pass": 18,
            "visible_author_content_preserved_ignoring_whitespace": True,
            "author_tables": tables.table_count,
            "exact_table_rows": len(tables.rows),
            "excluded_node_counts": excluded_nodes,
            "staging_active_pointer_absent": True,
            "frozen_staging_releases_absent": True,
        },
        "dual_release_policy_projection": {
            "rules": 37,
            "unique_rights_refs": 37,
            "serialized_bytes": len(policy.model_dump_json().encode()),
            "maximum_rules": 100,
            "maximum_bytes": 131072,
            "operative": False,
            "actual_programme_deadline_bound": False,
        },
        "reservation_analysis": {
            "basis": (
                "Source-defined Demo cloud_capacity at baseline; "
                "not current provider pricing or installed programme verification"
            ),
            "input_price_usd": str(prices[0]),
            "output_price_usd": str(prices[1]),
            "role_quotes": role_quotes,
            "one_finishing_phase_roles": roles,
            "one_finishing_phase_ceiling_usd": str(tail),
            "live_requests_quoted": 0,
            "paid_calls": 0,
        },
    }
    write_same(STAGE / "proposal/inventory-v0.2.json", inventory)
    print(
        json.dumps(
            {
                "proposed_release_digest": proposed.digest,
                "checks": inventory["checks"],
                "policy": inventory["dual_release_policy_projection"],
                "finishing_phase_ceiling_usd": str(tail),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
