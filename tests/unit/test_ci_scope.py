"""Routing must fail closed for shared/unknown boundaries, deletions and renames."""

import pytest

from scripts.ci_scope import classify
from scripts.wait_for_dapr import wait_for_dapr


@pytest.mark.parametrize(
    "path", ["docs/status/current-project-status.md", "README.md", "archive/note.md"]
)
def test_prose_does_not_need_application_suites(path):
    assert not any(classify([path]).values())


@pytest.mark.parametrize(
    "path",
    [
        "src/pib/core/types.py",
        "src/pib/identity/models.py",
        "src/pib/runtime/models.py",
        "migrations/new.sql",
        "infra/dapr/components/store.yaml",
        "pyproject.toml",
        ".github/workflows/checks.yml",
        "scripts/ci_scope.py",
        "tests/unit/test_contracts.py",
        "docs/contracts/example.md",
        "docs/architecture/new.md",
        "new-boundary/schema.json",
    ],
)
def test_shared_or_unknown_boundary_enables_all_checks(path):
    assert all(classify([path]).values())


def test_frontend_keeps_real_consent_boundary():
    assert classify(["pib-app/src/App.tsx"]) == dict(python=False, web=True, integration=True)


def test_rename_out_of_code_cannot_be_hidden_by_docs_destination():
    assert all(classify(["src/old.py", "docs/old.md"]).values())


def test_readiness_expiry_fails_instead_of_proceeding():
    with pytest.raises(TimeoutError):
        wait_for_dapr(timeout=0)


def test_readiness_exited_process_fails_without_probing():
    class Exited:
        def poll(self):
            return 1

    with pytest.raises(RuntimeError, match="exited"):
        wait_for_dapr(process=Exited())
