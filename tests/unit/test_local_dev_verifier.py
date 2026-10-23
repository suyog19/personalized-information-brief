"""Execute the operational verifier with fake commands; never touches Docker/DEV."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

POWERSHELL = shutil.which("powershell")
pytestmark = pytest.mark.skipif(not POWERSHELL, reason="Windows PowerShell verifier contract")


@pytest.mark.parametrize(
    "encrypted,overlay,success", [(True, False, False), (True, True, True), (False, False, True)]
)
def test_verifier_preserves_backend_before_mutation(
    tmp_path, monkeypatch, encrypted, overlay, success
):
    scripts = tmp_path / "scripts"
    scripts.mkdir()
    (tmp_path / "docs/development").mkdir(parents=True)
    shutil.copyfile(Path("scripts/verify-local-dev.ps1"), scripts / "verify-local-dev.ps1")
    (scripts / "local-dev.ps1").write_text("""param([string]$Command,[switch]$ProviderCredentials)
Add-Content -LiteralPath $env:VERIFIER_CALLS -Value "$Command overlay=$([bool]$ProviderCredentials)"
""")
    calls = tmp_path / "calls.txt"
    monkeypatch.setenv("VERIFIER_CALLS", str(calls))
    monkeypatch.setenv(
        "VERIFIER_BACKEND", json.dumps(["PIB_SECRET_BACKEND=encrypted_file"] if encrypted else [])
    )
    wrapper = tmp_path / "exercise.ps1"
    wrapper.write_text("""param([switch]$UseOverlay)
$ErrorActionPreference='Stop'
function docker {
    $global:LASTEXITCODE=0
    if ($args[0] -eq 'inspect' -and $args[1] -eq '--format') { return $env:VERIFIER_BACKEND }
    Add-Content -LiteralPath $env:VERIFIER_CALLS -Value 'docker mutation/inspection'
    if ($args[0] -eq 'inspect' -or ($args[0] -eq 'image' -and $args[1] -eq 'inspect')) {
        return '[{"Config":{"Env":[]}}]'
    }
    if ($args -contains '-tAc') { return '1' }
}
function Invoke-RestMethod {
    return @{postgres=$true;migrations=$true;dapr_sidecar=$true;workflow_worker=$true}
}
try { & "$PSScriptRoot/scripts/verify-local-dev.ps1" -ProviderCredentials:$UseOverlay }
catch { Write-Output $_.Exception.Message; exit 1 }
""")
    result = subprocess.run(
        [
            POWERSHELL,
            "-NoProfile",
            "-NonInteractive",
            "-File",
            str(wrapper),
            *(["-UseOverlay"] if overlay else []),
        ],
        capture_output=True,
        text=True,
        timeout=20,
    )
    assert (result.returncode == 0) is success, result.stdout + result.stderr
    if success:
        text = calls.read_text()
        assert f"down overlay={overlay}" in text
        assert f"up overlay={overlay}" in text
    else:
        assert "requires verify-local-dev.ps1 -ProviderCredentials" in result.stdout
        assert not calls.exists()  # Guard fires before SQL, restarts or launcher calls.
