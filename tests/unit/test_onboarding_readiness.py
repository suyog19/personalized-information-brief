"""Scanner exceptions cannot hide new credentials or changed source snapshots."""

import json
import subprocess
from pathlib import Path

import pytest

from scripts import check_onboarding_readiness as scanner


def setup_scan(monkeypatch, tmp_path, content, *, snapshot=False, reviewed=False):
    file = tmp_path / "sample.md"
    file.write_text(content, "utf-8")
    (tmp_path / "scripts").mkdir()
    policy = {"copied_document_links": {}, "non_secret_patterns": []}
    if snapshot:
        policy["copied_document_links"]["sample.md"] = {"sha256": scanner.digest(content)}
    if reviewed:
        label, pattern = scanner.SECRET[0]
        match = pattern.search(content)
        assert match
        policy["non_secret_patterns"].append(
            {
                "path": "sample.md",
                "label": label,
                "match_sha256": scanner.digest(match.group()),
                "line_sha256": scanner.digest(content),
            }
        )
    (tmp_path / "scripts/onboarding-scan-review.json").write_text(json.dumps(policy), "utf-8")
    monkeypatch.setattr(scanner, "ROOT", tmp_path)
    monkeypatch.setattr(scanner, "tracked", lambda: [file])
    monkeypatch.setattr(scanner, "archive_failures", lambda: [])
    return file


def test_copied_source_must_remain_unchanged(monkeypatch, tmp_path, capsys):
    file = setup_scan(monkeypatch, tmp_path, "[upstream](missing.md)", snapshot=True)
    assert scanner.main() == 0
    file.write_text("[upstream](changed.md)", "utf-8")
    assert scanner.main() == 1
    assert "copied document changed" in capsys.readouterr().out


def test_copied_source_is_still_scanned_for_credentials(monkeypatch, tmp_path, capsys):
    value = "ghp_" + "x" * 30
    setup_scan(monkeypatch, tmp_path, value, snapshot=True)
    assert scanner.main() == 1
    output = capsys.readouterr().out
    assert "GitHub token" in output
    assert value not in output


def test_reviewed_header_does_not_exempt_private_key_body(monkeypatch, tmp_path):
    header = "-----BEGIN " + "PRIVATE KEY-----"
    file = setup_scan(monkeypatch, tmp_path, header, reviewed=True)
    assert scanner.main() == 0
    file.write_text(header + " actual-key-body", "utf-8")
    assert scanner.main() == 1


def test_link_with_spaces_must_resolve(monkeypatch, tmp_path):
    setup_scan(monkeypatch, tmp_path, "[local](<file with spaces.md>)")
    assert scanner.main() == 1
    Path(tmp_path / "file with spaces.md").touch()
    assert scanner.main() == 0


def test_archive_allows_relocation_but_preserves_link_labels(monkeypatch, tmp_path):
    monkeypatch.setattr(scanner, "ROOT", tmp_path)
    monkeypatch.setattr(scanner.subprocess, "check_output", lambda *a, **kw: b"[claim](old.md)")
    directory = tmp_path / "archive/implementation-handoffs"
    directory.mkdir(parents=True)
    for name in (
        "integrated-research-workbench-iteration0.md",
        "iteration0-complete-build-codex-handoff-v1.md",
        "research-workbench-checkpoint1.md",
    ):
        (directory / name).write_text("[claim](new.md)", "utf-8")
    assert scanner.archive_failures() == []
    (directory / name).write_text("[changed claim](new.md)", "utf-8")
    assert len(scanner.archive_failures()) == 1


REVIEW = "docs/performance/Issue91_Independent_Review_2026-10-18.md"
REPOSITORY = Path(__file__).resolve().parents[2]
REVIEW_BYTES = (REPOSITORY / REVIEW).read_bytes()


def setup_raw_review(monkeypatch, tmp_path, data=REVIEW_BYTES, name=REVIEW):
    file = tmp_path / name
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_bytes(data)
    policy = json.loads((REPOSITORY / "scripts/onboarding-scan-review.json").read_bytes())
    (tmp_path / "scripts").mkdir()
    (tmp_path / "scripts/onboarding-scan-review.json").write_text(json.dumps(policy), "utf-8")
    monkeypatch.setattr(scanner, "ROOT", tmp_path)
    monkeypatch.setattr(scanner, "tracked", lambda: [file])
    monkeypatch.setattr(scanner, "archive_failures", lambda: [])
    return file


def test_exact_raw_review_is_exempt(monkeypatch, tmp_path):
    setup_raw_review(monkeypatch, tmp_path)
    assert scanner.main() == 0


@pytest.mark.parametrize("mutation", ["lf", "cr", "content", "whitespace", "invalid_utf8"])
def test_changed_raw_review_is_not_exempt(monkeypatch, tmp_path, capsys, mutation):
    modified = {
        "lf": REVIEW_BYTES.replace(b"\r\n", b"\n"),
        "cr": REVIEW_BYTES.replace(b"\r\n", b"\r"),
        "content": REVIEW_BYTES + b"changed content",
        "whitespace": REVIEW_BYTES + b" ",
        "invalid_utf8": REVIEW_BYTES + b"\xff",
    }[mutation]
    assert modified != REVIEW_BYTES
    setup_raw_review(monkeypatch, tmp_path, modified)
    assert scanner.main() == 1
    assert "copied document changed" in capsys.readouterr().out


@pytest.mark.parametrize("name", ["docs/performance/unrelated.md", "elsewhere/" + REVIEW])
def test_raw_review_exception_requires_exact_path(monkeypatch, tmp_path, capsys, name):
    setup_raw_review(monkeypatch, tmp_path, name=name)
    assert scanner.main() == 1
    assert "broken local link" in capsys.readouterr().out


def test_raw_snapshot_still_checks_credentials(monkeypatch, tmp_path, capsys):
    token = "ghp_" + "x" * 30
    data = token.encode()
    setup_raw_review(monkeypatch, tmp_path, data)
    policy_path = tmp_path / "scripts/onboarding-scan-review.json"
    policy = json.loads(policy_path.read_bytes())
    # A matching raw snapshot must still run the ordinary credential checks.
    import hashlib

    policy["copied_document_links"][REVIEW]["raw_sha256"] = hashlib.sha256(data).hexdigest()
    policy_path.write_text(json.dumps(policy), "utf-8")
    assert scanner.main() == 1
    output = capsys.readouterr().out
    assert "potential GitHub token" in output and token not in output


def test_legacy_snapshot_normalization_is_unchanged(monkeypatch, tmp_path):
    file = setup_scan(monkeypatch, tmp_path, "[upstream](missing.md)\n", snapshot=True)
    for ending in (b"\r\n", b"\n"):
        file.write_bytes(b"[upstream](missing.md)" + ending)
        assert scanner.main() == 0


def test_review_whitespace_attribute_is_exact_path_only(tmp_path):
    subprocess.run(["git", "-C", str(tmp_path), "init", "-q"], check=True)
    (tmp_path / ".gitattributes").write_bytes((REPOSITORY / ".gitattributes").read_bytes())
    paths = [REVIEW, REVIEW + ".changed", "elsewhere/" + REVIEW, "docs/performance/unrelated.md"]
    result = subprocess.check_output(
        ["git", "-C", str(tmp_path), "check-attr", "whitespace", "--", *paths], text=True
    ).splitlines()
    assert result[0] == REVIEW + ": whitespace: -blank-at-eol,cr-at-eol"
    assert result[1:] == [name + ": whitespace: unspecified" for name in paths[1:]]


EPIC117_EVIDENCE = (
    "docs/implementation/evidence/epic117-admin-controls-20261024/global-source-verification.json"
)
EPIC117_EVIDENCE_BYTES = (REPOSITORY / EPIC117_EVIDENCE).read_bytes()


def test_epic117_original_evidence_bytes_are_pinned(monkeypatch, tmp_path):
    import hashlib

    assert hashlib.sha256(EPIC117_EVIDENCE_BYTES).hexdigest() == (
        "819d6f5927e2e84bd123ffa25e514a6d00de4a5a9f3762e81288138c496bf9a2"
    )
    setup_raw_review(monkeypatch, tmp_path, EPIC117_EVIDENCE_BYTES, EPIC117_EVIDENCE)
    assert scanner.main() == 0


@pytest.mark.parametrize("mutation", ["lf", "content", "whitespace", "invalid_utf8"])
def test_epic117_changed_evidence_fails_raw_integrity(monkeypatch, tmp_path, mutation):
    modified = {
        "lf": EPIC117_EVIDENCE_BYTES.replace(b"\r\n", b"\n"),
        "content": EPIC117_EVIDENCE_BYTES.replace(b'"date"', b'"changed_date"'),
        "whitespace": EPIC117_EVIDENCE_BYTES + b" ",
        "invalid_utf8": EPIC117_EVIDENCE_BYTES + b"\xff",
    }[mutation]
    assert modified != EPIC117_EVIDENCE_BYTES
    setup_raw_review(monkeypatch, tmp_path, modified, EPIC117_EVIDENCE)
    assert scanner.main() == 1


def test_epic117_raw_integrity_still_scans_credentials(monkeypatch, tmp_path, capsys):
    import hashlib

    token = "ghp_" + "x" * 30
    data = json.dumps({"synthetic": token}).encode()
    setup_raw_review(monkeypatch, tmp_path, data, EPIC117_EVIDENCE)
    policy_path = tmp_path / "scripts/onboarding-scan-review.json"
    policy = json.loads(policy_path.read_bytes())
    policy["copied_document_links"][EPIC117_EVIDENCE]["raw_sha256"] = hashlib.sha256(
        data
    ).hexdigest()
    policy_path.write_text(json.dumps(policy), "utf-8")
    assert scanner.main() == 1
    output = capsys.readouterr().out
    assert "potential GitHub token" in output and token not in output


def test_epic117_crlf_attribute_is_exact_path_only(tmp_path):
    subprocess.run(["git", "-C", str(tmp_path), "init", "-q"], check=True)
    (tmp_path / ".gitattributes").write_bytes((REPOSITORY / ".gitattributes").read_bytes())
    paths = [
        EPIC117_EVIDENCE,
        EPIC117_EVIDENCE + ".changed",
        "elsewhere/" + EPIC117_EVIDENCE,
        EPIC117_EVIDENCE.replace("global-source-verification", "unrelated"),
    ]
    result = subprocess.check_output(
        ["git", "-C", str(tmp_path), "check-attr", "whitespace", "--", *paths], text=True
    ).splitlines()
    assert result[0] == (
        EPIC117_EVIDENCE + ": whitespace: trailing-space,space-before-tab,cr-at-eol"
    )
    assert result[1:] == [name + ": whitespace: unspecified" for name in paths[1:]]


@pytest.mark.parametrize(
    "name,content,passes",
    [
        (EPIC117_EVIDENCE, b'{"fixture": true}\r\n', True),
        (EPIC117_EVIDENCE, b'{"fixture": true} \r\n', False),
        (EPIC117_EVIDENCE + ".changed", b'{"fixture": true}\r\n', False),
    ],
)
def test_epic117_crlf_exception_keeps_whitespace_gate(tmp_path, name, content, passes):
    subprocess.run(["git", "-C", str(tmp_path), "init", "-q"], check=True)
    (tmp_path / ".gitattributes").write_bytes((REPOSITORY / ".gitattributes").read_bytes())
    target = tmp_path / name
    target.parent.mkdir(parents=True)
    target.write_bytes(content)
    subprocess.run(["git", "-C", str(tmp_path), "add", "--", name], check=True)
    result = subprocess.run(
        ["git", "-C", str(tmp_path), "diff", "--cached", "--check", "--", name],
        capture_output=True,
    )
    assert (result.returncode == 0) is passes
