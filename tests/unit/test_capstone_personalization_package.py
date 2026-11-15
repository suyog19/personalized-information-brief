"""Offline study-packet integrity; no installation, provider or semantic acceptance."""

import hashlib
import json
import re
import runpy
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "evals/capstone-demo/personalization/part1-v0.1"
MANIFEST = json.loads((PACKAGE / "scenarios.json").read_text(encoding="utf-8"))
STUDY = MANIFEST["operator_only"]


def test_frozen_expressions_and_operator_material_are_separate():
    assert set(MANIFEST) == {"version", "model_visible_intents", "operator_only"}
    expected = {
        "AI-A": "14d771213f52132c4310005c358d553eb79a361949bf6608b97147640e636d59",
        "PY-A": "b5f981ac64b1f7a6224ee0521cb2fa209de472ebf3e64e183655d7ef53658e70",
        "CR-A": "ee690c85eec8defa045e49ef4b1c36ebd45bcb2e9c2c9e36814038f083448f56",
        "AI-X": "709af57dca5521302e97cef22e85cac4fd92f6c1779f53a1ae0fa2aaeec070a5",
    }
    assert {
        key: hashlib.sha256(value.encode()).hexdigest()
        for key, value in MANIFEST["model_visible_intents"].items()
    } == expected
    assert "controls" in STUDY and "outcome_alternatives" in STUDY
    assert "scenarios" not in MANIFEST["model_visible_intents"]


def test_stage_allocation_and_all_ten_primary_users():
    scenarios = STUDY["scenarios"]
    assert Counter(s["stage"] for s in scenarios) == {"A": 2, "B": 5, "C": 11}
    assert [s["runs"] for s in STUDY["stages"]] == [2, 5, 11]
    assert all(s["state"] == "NOT_RUN" for s in STUDY["stages"])
    assert STUDY["execution_order"] == [s["id"] for s in scenarios]
    assert len(set(STUDY["execution_order"])) == 18
    assert {s["profile_id"] for s in scenarios if s["cohort"] == "primary"} == {
        f"user{i}" for i in range(1, 11)
    }
    assert {s["cohort"] for s in scenarios} == {"primary", "user2-off", "user2-on"}
    for s in scenarios:
        assert s["partition"] == ("VALIDATION" if s["stage"] == "C" else "DEV")
        assert s["intent_id"] in MANIFEST["model_visible_intents"]
        assert s["configuration_ref"] in STUDY["configurations"]
        assert s["source_release_ref"] == "source_release"
        assert s["legitimate_alternatives_ref"] in STUDY["outcome_alternatives"]
        assert set(s["negative_controls"]) <= STUDY["controls"].keys()
        assert s["personalization_enabled"] == (s["profile_id"] not in {"user10", "user2-off"})
        assert s["user_email"] == s["profile_id"] + "@demo.test"
    # Independent repetitions/changed intents cannot inherit the same owner's earlier work.
    assert len({(s["clean_history_group"], s["user_email"]) for s in scenarios}) == 18


def test_comparison_membership_consent_and_matched_history():
    scenarios = {s["id"]: s for s in STUDY["scenarios"]}
    comparisons = STUDY["comparisons"]
    assert Counter(c["kind"] for c in comparisons) == {
        "MATCHED_OFF_ON": 4,
        "DESCRIPTIVE": 3,
        "SINGLE_CONTROL": 1,
    }
    assigned = []
    for comparison in comparisons:
        members = [scenarios[ref] for ref in comparison["scenarios"]]
        assigned.extend(comparison["scenarios"])
        assert all(s["comparison_id"] == comparison["id"] for s in members)
        assert all(s["evaluation_purpose_ref"] == comparison["id"] for s in members)
        if comparison["kind"] == "MATCHED_OFF_ON":
            assert len(members) == 2
            assert {s["cohort"] for s in members} == {"user2-off", "user2-on"}
            assert {s["personalization_enabled"] for s in members} == {True, False}
            for key in ("intent_id", "stage", "partition", "clean_history_group"):
                assert len({s[key] for s in members}) == 1
    assert Counter(assigned) == Counter(scenarios.keys())
    assert scenarios["A-01"]["cohort"] == scenarios["B-02"]["cohort"] == "user2-off"


def test_pending_release_fixture_pin_and_baseline_guards():
    source = STUDY["source_release"]
    assert source["state"] == "PENDING_194" and source["release_sha256"] is None
    expected = {f"PY-{i:02}" for i in range(1, 7)} | {f"CR-{i:02}" for i in range(1, 7)}
    expected |= {"AI-01", "AI-02", "AI-03", "AI-04", "AI-05", "AI-07"}
    assert len(source["registry_ids"]) == source["required_documents"] == 18
    assert set(source["registry_ids"]) == expected
    fixture = STUDY["fixture"]
    body = (ROOT / fixture["path"]).read_bytes()
    assert hashlib.sha256(body).hexdigest() == fixture["sha256"]
    users = json.loads(body)["users"]
    assert len(users) == fixture["primary_users"] == 10
    assert sum(len(u["statements"]) for u in users) == fixture["statements"] == 45
    assert fixture["modifications_permitted"] is False
    config = STUDY["configurations"]["baseline"]
    assert {key for key, value in config.items() if value is True} == {
        "enable_personalized_research",
        "enable_brief_composition",
    }
    assert config["source_mode"] == "SNAPSHOT" and config["discovery_mode"] == "DISABLED"
    assert not config["paid_execution_authorized"]
    assert not config["capability_changes_authorized"]


def test_package_relative_links_resolve():
    paths = [PACKAGE / filename for filename in STUDY["documents"].values()]
    paths.append(ROOT / "evals/capstone-demo/README.md")
    for path in paths:
        assert path.is_file()
        for target in re.findall(r"\]\(([^)]+)\)", path.read_text(encoding="utf-8")):
            if not target.startswith(("https://", "#")):
                assert (path.parent / target.split("#", 1)[0]).resolve().exists(), target


def test_documented_launcher_options_exist_without_starting_installation():
    parser = runpy.run_path(str(ROOT / "dev.py"))["parser"]()
    args = parser.parse_args(
        [
            "up",
            "--demo",
            "--providers",
            "simulated",
            "--demo-budget-usd",
            "12",
            "--web-port",
            "15188",
            "--api-port",
            "18188",
        ]
    )
    assert args.demo and args.providers == "simulated" and args.demo_budget_usd == 12
    assert parser.parse_args(["up", "--demo", "--providers", "live"]).providers == "live"
    for command in ("status", "knowledge-preflight", "down"):
        assert parser.parse_args([command]).command == command
