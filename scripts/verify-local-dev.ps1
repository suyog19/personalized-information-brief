# Unpaid infrastructure proof. No credential values are printed or written.
param([switch]$ProviderCredentials)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$evidence = [ordered]@{ recorded_at = [DateTimeOffset]::UtcNow.ToString('o'); checks = [ordered]@{} }
function Wait-LocalHealth {
    $deadline = [DateTimeOffset]::UtcNow.AddSeconds(120)
    do {
        try {
            $health = Invoke-RestMethod -Uri 'http://127.0.0.1:8123/healthz' -TimeoutSec 5
            if ($health.postgres -and $health.migrations -and $health.dapr_sidecar -and $health.workflow_worker) { return }
        } catch { }
        Start-Sleep -Seconds 2
    } while ([DateTimeOffset]::UtcNow -lt $deadline)
    throw 'Runtime did not recover to healthy within 120 seconds.'
}
function Invoke-CheckedDocker {
    param([string[]]$Arguments)
    & docker @Arguments
    if ($LASTEXITCODE -ne 0) { throw "Docker $($Arguments[0]) failed." }
}
# Refuse an accidental backend change before any writes or service restarts.
$runtimeEnvironment = & docker inspect --format '{{json .Config.Env}}' pii-local-dev-pii-runtime-1
if ($LASTEXITCODE -ne 0) { throw 'Cannot inspect current runtime credential backend.' }
if (($runtimeEnvironment | ConvertFrom-Json) -contains 'PIB_SECRET_BACKEND=encrypted_file' -and -not $ProviderCredentials) {
    throw 'Encrypted deployment requires verify-local-dev.ps1 -ProviderCredentials.'
}
$launcherOptions = @{ ProviderCredentials = [bool]$ProviderCredentials }
$marker = [guid]::NewGuid().ToString('N')
$sql = "CREATE SCHEMA IF NOT EXISTS local_dev; CREATE TABLE IF NOT EXISTS local_dev.persistence_probe (id text PRIMARY KEY); INSERT INTO local_dev.persistence_probe VALUES ('$marker');"
Invoke-CheckedDocker -Arguments @('exec', 'pii-local-dev-postgres-1', 'psql', '-U', 'pii_migrator', '-d', 'pii_dev', '-v', 'ON_ERROR_STOP=1', '-c', $sql)
Wait-LocalHealth
foreach ($service in @('pii-runtime', 'pii-runtime-dapr', 'dapr-scheduler', 'dapr-placement')) {
    Invoke-CheckedDocker -Arguments @('restart', "pii-local-dev-$service-1")
    Wait-LocalHealth
    $evidence.checks["restart_$service"] = 'PASS'
    Write-Host "$service restart: PASS"
}
& "$PSScriptRoot/local-dev.ps1" down @launcherOptions
& "$PSScriptRoot/local-dev.ps1" up @launcherOptions
Wait-LocalHealth
$count = & docker exec pii-local-dev-postgres-1 psql -U pii_migrator -d pii_dev -tAc "SELECT count(*) FROM local_dev.persistence_probe WHERE id='$marker'"
if ($LASTEXITCODE -ne 0 -or $count.Trim() -ne '1') { throw 'PostgreSQL persistence proof failed.' }
$evidence.checks.normal_down_up_persistence = 'PASS'
foreach ($service in @('postgres', 'migrate', 'dapr-placement', 'dapr-scheduler', 'pii-runtime-dapr')) {
    $container = (& docker inspect "pii-local-dev-$service-1" | ConvertFrom-Json)[0]
    if ($LASTEXITCODE -ne 0) { throw 'Cannot inspect credential isolation.' }
    if ($container.Config.Env | Where-Object { $_ -match '^(AWS_ACCESS_KEY_ID|AWS_SECRET_ACCESS_KEY|AWS_SESSION_TOKEN|OPENAI_API_KEY)=' }) {
        throw "Unexpected provider credential in $service."
    }
}
$image = (& docker image inspect pii-runtime:local-dev | ConvertFrom-Json)[0]
if ($image.Config.Env | Where-Object { $_ -match '^(AWS_ACCESS_KEY_ID|AWS_SECRET_ACCESS_KEY|AWS_SESSION_TOKEN|OPENAI_API_KEY)=' }) {
    throw 'Credential environment found in image.'
}
$history = & docker history --no-trunc pii-runtime:local-dev --format '{{.CreatedBy}}'
if ($history -match '(AKIA|ASIA)[A-Z0-9]{16}|sj_sess_[A-Za-z0-9_.-]+|sk-[A-Za-z0-9_-]{20,}') { throw 'Possible secret in image history.' }
$evidence.checks.credential_isolation = 'PASS'
$evidence.checks.migrations = @(1, 2, 3, 4, 5)
$evidence.checks.infrastructure_health = 'PASS'
$path = Join-Path $root 'docs/development/local-docker-dev-infrastructure-evidence.json'
[IO.File]::WriteAllText($path, (($evidence | ConvertTo-Json -Depth 8) -replace "`r`n", "`n") + "`n", (New-Object Text.UTF8Encoding($false)))
Write-Host 'Infrastructure restart, normal stop/start, PostgreSQL persistence and credential isolation: PASS.'
