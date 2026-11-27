param(
    [ValidateSet('up', 'status', 'demo', 'down')][string]$Command = 'status',
    [string]$ApprovalRef = '',
    [decimal]$ApprovedUsd = 0,
    [int]$ApprovedCalls = 0,
    [string]$Output = 'local-dev-private/phase8-acceptance'
)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$python = Join-Path $root '.venv/Scripts/python.exe'
$compose = @('compose', '--project-name', 'pii-phase8', '-f', (Join-Path $root 'compose.phase8.yaml'))
Push-Location $root
try {
    switch ($Command) {
        'up' { & docker @compose up --build --detach --wait --wait-timeout 180 }
        'status' { & docker @compose ps --all }
        'down' { & docker @compose down --timeout 30 } # Named volumes are preserved.
        'demo' {
            if (-not $env:OPENAI_API_KEY) { throw 'OPENAI_API_KEY must be present in this process.' }
            if (-not $ApprovalRef -or $ApprovedUsd -le 0 -or $ApprovedCalls -le 0) {
                throw 'Fresh explicit approval and both ceilings are required; prior phase approvals do not apply.'
            }
            & npm --prefix pib-app run build
            if ($LASTEXITCODE -ne 0) { throw 'Web build failed.' }
            $previousDsn = $env:PIB_TEST_POSTGRES_DSN
            try {
                $env:PIB_TEST_POSTGRES_DSN = 'postgresql://postgres:pib-local@127.0.0.1:55438/pib_phase8_tests'
                & $python -m scripts.run_phase8_acceptance --approved-usd $ApprovedUsd `
                    --approved-calls $ApprovedCalls --approval-ref $ApprovalRef --output $Output `
                    --dapr-host 127.0.0.1 --dapr-port 50038 --port 8138
            } finally { $env:PIB_TEST_POSTGRES_DSN = $previousDsn }
        }
    }
    if ($LASTEXITCODE -ne 0) { throw "Phase 8 $Command failed; preserve evidence before retry." }
} finally { Pop-Location }
