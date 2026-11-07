"""Unpaid, offline contract checks for pib-dev cloud runtime preparation.

No AWS, provider, Docker, IAM, platform or database service is accessed.
"""

import importlib.util
import json
import os
import stat
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
CLOUD = ROOT / "infra" / "cloud" / "pib-dev"
CLOUD_BOOTSTRAP = ROOT / "src" / "pib" / "bootstrap" / "cloud_dev.py"


def load_local_module(name: str, file: Path):
    spec = importlib.util.spec_from_file_location(name, file)
    if spec is None or spec.loader is None:
        raise AssertionError("Expected cloud module missing")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


preflight = load_local_module("pib_dev_preflight", CLOUD / "preflight.py")
bootstrap = load_local_module("pib_dev_bootstrap", CLOUD_BOOTSTRAP)


class CloudBootstrapContract(unittest.TestCase):
    def valid_environment(self) -> dict[str, str]:
        return {**bootstrap.EXPECTED, "PIB_DEV_INSTANCE": "persistent-private-id"}

    def test_rejects_changed_identity_origin_or_provider_mode(self) -> None:
        bootstrap.validate_cloud_environment(self.valid_environment())
        for name, bad in (
            ("PIB_DEV_AUTH", "synthetic"),
            ("PIB_DEV_PROVIDERS", "live"),
            ("PIB_BROWSER_ORIGIN", "http://pib-dev.suyogjoshi.com"),
            ("PIB_IAM_BASE_URL", "https://different.example.com"),
            ("PIB_SECRET_BACKEND", "environment"),
            ("PIB_DEPLOYMENT_ENVIRONMENT", "PROD"),
        ):
            with self.subTest(name=name):
                env = self.valid_environment()
                env[name] = bad
                with self.assertRaises(ValueError):
                    bootstrap.validate_cloud_environment(env)

    def test_rejects_static_aws_and_unapproved_spend_modes(self) -> None:
        for field in bootstrap.FORBIDDEN_CREDENTIAL_ENV + bootstrap.FORBIDDEN_FUNDED_MODE_ENV:
            with self.subTest(field=field):
                env = self.valid_environment()
                env[field] = "sensitive-not-real"
                with self.assertRaises(ValueError):
                    bootstrap.validate_cloud_environment(env)

    def test_requires_real_instance_identity_and_imds(self) -> None:
        for key, value in (("PIB_DEV_INSTANCE", ""), ("AWS_EC2_METADATA_DISABLED", "true")):
            env = self.valid_environment()
            env[key] = value
            with self.assertRaises(ValueError):
                bootstrap.validate_cloud_environment(env)

    def test_missing_browser_bridge_refuses_start(self) -> None:
        with patch.object(bootstrap.importlib, "import_module", side_effect=ImportError):
            with self.assertRaisesRegex(ValueError, "#143"):
                bootstrap.require_browser_bridge()

    def test_live_mode_requires_workload_and_exact_retained_paths(self) -> None:
        env = {
            **self.valid_environment(),
            "PIB_CLOUD_LIVE": "1",
            "PIB_CLOUD_WORKLOAD": "1",
            "AWS_DEFAULT_REGION": "ap-south-1",
            "PIB_DEV_PROVIDERS": "live",
            "PIB_LOCAL_ACCEPTANCE_LEDGER": "/acceptance/model-ledger.json",
            "PIB_RESEARCH_CONFIGURATION": "/research-configuration/research.json",
        }
        bootstrap.validate_cloud_environment(env)
        for field in (
            "PIB_CLOUD_WORKLOAD",
            "PIB_LOCAL_ACCEPTANCE_LEDGER",
            "PIB_RESEARCH_CONFIGURATION",
        ):
            changed = {**env, field: ""}
            with self.subTest(field=field), self.assertRaises(ValueError):
                bootstrap.validate_cloud_environment(changed)
        for field in ("PIB_LOCAL_CONVERSATION_CONFIG", "PIB_LOCAL_BUDGET_CONTINUATION"):
            with self.subTest(field=field), self.assertRaises(ValueError):
                bootstrap.validate_cloud_environment({**env, field: "/unapproved"})


@unittest.skipUnless(os.name == "posix", "Linux filesystem contract")
class PersistentRootContract(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        for name in preflight.DIRS:
            (self.root / name).mkdir(parents=True, exist_ok=True)
        (self.root / "installation.json").write_text(
            json.dumps(
                {"schema_version": 1, "environment": "pib-dev", "installation_id": "owned-test"}
            ),
            encoding="utf-8",
        )
        (self.root / "provider-credentials/.identity").write_bytes(b"synthetic-marker")
        key = self.root / "provider-key/master.key"
        key.write_bytes(b"synthetic-key")
        key.chmod(stat.S_IRUSR | stat.S_IWUSR)
        (self.root / "postgres/PG_VERSION").write_text("17")
        (self.root / "dapr-scheduler/.pib-scheduler-initialized").write_text("retained")
        scheduler = self.root / "dapr-scheduler/default-dapr-scheduler-server-0/dapr-0.1/member"
        (scheduler / "snap").mkdir(parents=True)
        (scheduler / "wal").mkdir()
        (scheduler / "snap/db").write_bytes(b"synthetic-db")
        (scheduler / "wal/1.wal").write_bytes(b"synthetic-wal")

    def verify(self) -> None:
        preflight.preflight(self.root, "owned-test", require_mount=False, min_available_bytes=0)

    def test_complete_retained_boundary_passes(self) -> None:
        self.verify()

    def test_missing_or_mismatched_installation_refuses(self) -> None:
        with self.assertRaises(ValueError):
            preflight.preflight(self.root, "foreign", require_mount=False, min_available_bytes=0)
        (self.root / "installation.json").unlink()
        with self.assertRaises(ValueError):
            self.verify()

    def test_partial_or_missing_key_postgres_and_scheduler_refuse(self) -> None:
        for name in (
            "provider-key/master.key",
            "provider-credentials/.identity",
            "postgres/PG_VERSION",
            "dapr-scheduler/.pib-scheduler-initialized",
        ):
            with self.subTest(name=name):
                path = self.root / name
                old = path.read_bytes()
                path.unlink()
                with self.assertRaises(ValueError):
                    self.verify()
                path.write_bytes(old)
        (self.root / "dapr-scheduler/.pib-scheduler-initialized").unlink()
        with self.assertRaises(ValueError):
            self.verify()

    def test_world_readable_key_and_symlink_refuse(self) -> None:
        key = self.root / "provider-key/master.key"
        key.chmod(0o644)
        with self.assertRaises(ValueError):
            self.verify()
        key.chmod(0o600)
        src = self.root / "research"
        src.rmdir()
        src.symlink_to(self.root / "acceptance", target_is_directory=True)
        with self.assertRaises(ValueError):
            self.verify()

    def test_default_requires_mountpoint(self) -> None:
        with self.assertRaises(ValueError):
            preflight.preflight(self.root, "owned-test", min_available_bytes=0)


class CloudComposeContract(unittest.TestCase):
    def test_no_public_backend_ports_and_explicit_release_gate(self) -> None:
        manifest = (CLOUD / "compose.runtime.yaml").read_text(encoding="utf-8")
        self.assertEqual(manifest.count('profiles: ["release-candidate"]'), 7)
        self.assertNotIn("\n    ports:", manifest)
        self.assertIn("name: pib-dev", manifest)
        self.assertIn("name: pib-dev-internal", manifest)
        self.assertIn("internal: true", manifest)
        self.assertIn("name: pib-dev-edge", manifest)
        self.assertIn("ip_range: 172.30.156.8/29", manifest)
        self.assertIn("pib.bootstrap.cloud_dev", manifest)
        self.assertIn("PIB_DEV_PROVIDERS: simulated", manifest)
        self.assertIn("PIB_DEV_AUTH: platform", manifest)
        self.assertIn("PIB_BROWSER_ORIGIN: https://pib-dev.suyogjoshi.com", manifest)
        self.assertNotIn("AWS_ACCESS_KEY_ID:", manifest)
        self.assertNotIn("AWS_SECRET_ACCESS_KEY:", manifest)
        self.assertNotIn("AWS_SESSION_TOKEN:", manifest)

    def test_retained_paths_refuse_implicit_creation(self) -> None:
        manifest = (CLOUD / "compose.runtime.yaml").read_text(encoding="utf-8")
        self.assertGreaterEqual(manifest.count("create_host_path: false"), 7)
        for resource in (
            "/postgres",
            "/dapr-scheduler",
            "/provider-credentials",
            "/provider-key",
            "/knowledge-authority",
            "/acceptance",
            "/research",
        ):
            self.assertIn(resource, manifest)
        self.assertIn("condition: service_completed_successfully", manifest)
        self.assertIn("Uninitialized pib-dev DB refused", manifest)
        self.assertIn("Missing retained Dapr scheduler state", manifest)


if __name__ == "__main__":
    unittest.main()
