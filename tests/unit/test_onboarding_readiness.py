"""Scanner exceptions cannot hide new credentials or changed source snapshots."""

import json
from pathlib import Path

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
