param([switch]$Install)
$ErrorActionPreference = 'Stop'
$webRoot = Join-Path (Split-Path -Parent $PSScriptRoot) 'web'
Push-Location -LiteralPath $webRoot
try {
    if ($Install -or -not (Test-Path -LiteralPath 'node_modules')) {
        & npm ci
        if ($LASTEXITCODE -ne 0) { throw 'Frontend dependency installation failed.' }
    }
    & npm run dev
    if ($LASTEXITCODE -ne 0) { throw 'Frontend dev server failed.' }
} finally { Pop-Location }
