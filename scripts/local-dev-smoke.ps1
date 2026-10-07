# Interactive handoff: the bearer is hidden input and child-process stdin only.
param([ValidateSet('readiness', 'smoke', 'continue-smoke')][string]$Command = 'readiness')
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$python = Join-Path $root '.venv/Scripts/python.exe'
if (-not (Test-Path -LiteralPath $python)) { throw 'Install the repository dev/runtime/iam/openai extras in .venv first.' }
$secure = Read-Host 'Paste the authenticated DEV bearer session (hidden; never saved)' -AsSecureString
$pointer = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure)
try {
    $token = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($pointer)
    $token | & $python (Join-Path $PSScriptRoot 'local_dev_smoke.py') --command $Command
    if ($LASTEXITCODE -ne 0) { throw 'Deployment check failed; inspect sanitized evidence before retrying paid smoke.' }
} finally {
    [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($pointer)
    $token = $null
    $secure.Dispose()
}
