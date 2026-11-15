"""The fresh witness changes TEST transports only, preserving ordinary demo startup."""

import json

import dev
from tests.snapshot_demo_runner import fixture_overlay


def test_fixture_overlay_has_no_policy_funding_or_source_override(tmp_path):
    path = tmp_path / "compose.json"
    setup = {"entrypoint": ["python", "-m", "pib.bootstrap.demo_setup"]}
    value = {
        "services": {
            "demo-setup": setup,
            "pii-runtime": {
                "entrypoint": ["python", "-m", "pib.bootstrap.developer_runtime"],
                "environment": {"PIB_ACADEMIC_DEMO": "1", "PIB_DEV_PROVIDERS": "live"},
                "volumes": [],
            },
        }
    }
    path.write_text(json.dumps(value), encoding="utf-8")
    fixture_overlay(path)
    result = json.loads(path.read_text(encoding="utf-8"))
    assert result["services"]["demo-setup"] == setup
    runtime = result["services"]["pii-runtime"]
    assert runtime["environment"] == value["services"]["pii-runtime"]["environment"]
    assert runtime["entrypoint"] == ["python", "-m", "tests.academic_demo_fixture"]
    assert runtime["volumes"] == [
        {
            "type": "bind",
            "source": str(dev.ROOT / "tests"),
            "target": "/app/tests",
            "read_only": True,
        }
    ]
