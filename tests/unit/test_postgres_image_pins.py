"""Every PostgreSQL that runs PIB migrations uses the pinned pgvector image."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = (
    "postgres:17.6-alpine@sha256:ef257d85f76e48da1c64832459b59fcaba1a4dac97bf5d7450c77753542eee94"
)


def test_image_keeps_the_existing_alpine_base_and_pins_pgvector_by_commit():
    dockerfile = (ROOT / "infra/postgres/Dockerfile").read_text()
    assert f"ARG POSTGRES_IMAGE={BASE}\n" in dockerfile
    assert "FROM ${POSTGRES_IMAGE}\n" in dockerfile
    assert re.search(r"^ARG PGVECTOR_COMMIT=[0-9a-f]{40}$", dockerfile, re.M)
    assert 'test "$(git -C /tmp/pgvector rev-parse HEAD)" = "${PGVECTOR_COMMIT}"' in dockerfile
    # Portable build: no host-specific CPU flags baked into the extension.
    assert dockerfile.count('OPTFLAGS="" with_llvm=no') == 2


def test_no_migration_database_uses_a_plain_postgres_image():
    checked = [
        "compose.yaml",
        "compose.phase8.yaml",
        "infra/test/compose.trace-acceptance.yaml",
        "infra/cloud/pib-dev/compose.runtime.yaml",
        "scripts/start_runtime_tests.sh",
        "scripts/local_test_stack.py",
        ".github/workflows/checks.yml",
    ]
    for name in checked:
        text = (ROOT / name).read_text()
        assert not re.search(r"(?<![\w/-])postgres:17", text), name
    compose = (ROOT / "compose.yaml").read_text()
    assert "      context: ./infra/postgres\n    image: pii-postgres:local-dev\n" in compose
    migration = (ROOT / "migrations/0064_library_storage.sql").read_text()
    assert migration.startswith("-- Ask My Knowledge")
    assert "CREATE EXTENSION IF NOT EXISTS vector WITH SCHEMA public;" in migration
    assert migration.rstrip().endswith("INSERT INTO pii.schema_migrations(version) VALUES (64);")
