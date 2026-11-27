# Isolated unpaid browser/API/Dapr/PostgreSQL plumbing. No provider credentials.
param(
    [ValidateSet('supported', 'partial', 'source-only')][string]$Case = 'supported',
    [ValidatePattern('^pii_[a-z0-9_]+_tests(?:_[a-z0-9]+)?$')]
    [string]$TestDatabase = 'pii_research_browser_tests_20261013'
)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$sidecar = 'pii-research-browser-sidecar'
$server = 'pii-research-browser-server'
foreach ($name in @($sidecar, $server)) {
    if (& docker ps -aq --filter "name=^/$name$") { throw 'Browser fixture container already exists; inspect it before retrying.' }
}
$password = & docker run --rm --mount 'type=volume,source=pii-local-dev-config,target=/config,readonly' busybox:1.37.0-musl cat /config/postgres-password
if ($LASTEXITCODE -ne 0 -or $password -notmatch '^[0-9a-f]{64}$') { throw 'Cannot read local database configuration.' }
$exists = & docker exec pii-local-dev-postgres-1 psql -U pii_migrator -d pii_dev -tAc "SELECT count(*) FROM pg_database WHERE datname='$testDatabase'"
if ($LASTEXITCODE -ne 0) { throw 'Cannot inspect isolated browser database.' }
if ($exists.Trim() -eq '0') {
    & docker exec pii-local-dev-postgres-1 createdb -U pii_migrator -O pii_migrator $testDatabase
    if ($LASTEXITCODE -ne 0) { throw 'Cannot create isolated browser database.' }
}
$names = @('PIB_TEST_POSTGRES_DSN', 'PIB_DAPR_POSTGRES_DSN', 'PIB_TEST_RESEARCH_CASE', 'PIB_RESEARCH_LOCAL_URL')
$previous = @{}
foreach ($name in $names) { $previous[$name] = [Environment]::GetEnvironmentVariable($name, 'Process') }
try {
    $env:PIB_TEST_POSTGRES_DSN = "postgresql://pii_migrator:$password@postgres:5432/$testDatabase"
    $env:PIB_DAPR_POSTGRES_DSN = "host=postgres port=5432 user=pii_migrator password=$password dbname=$testDatabase sslmode=disable"
    $env:PIB_TEST_RESEARCH_CASE = $Case
    $env:PIB_RESEARCH_LOCAL_URL = 'http://127.0.0.1:18146'
    & docker run --rm -d --name $sidecar --label 'com.docker.compose.project=pii-local-dev' `
        --network pii-local-dev --publish '127.0.0.1:18146:18146' --env 'NAMESPACE=pii-research-browser-tests' --env PIB_DAPR_POSTGRES_DSN `
        --mount "type=bind,source=$root/infra/dapr/components,target=/components,readonly" `
        pii-dapr-sidecar:local-dev ./daprd --app-id pii-runtime --dapr-http-port 3500 `
        --dapr-grpc-port 50001 --resources-path /components --placement-host-address dapr-placement:50006 `
        --scheduler-host-address dapr-scheduler:50007 | Out-Null
    if ($LASTEXITCODE -ne 0) { throw 'Browser Dapr sidecar failed to start.' }
    & docker run --rm -d --name $server --user 0 --network "container:$sidecar" `
        --env PIB_TEST_POSTGRES_DSN --env PIB_TEST_RESEARCH_CASE --env 'AWS_EC2_METADATA_DISABLED=true' `
        --env 'PYTHONPATH=/workspace/src:/workspace' `
        --mount "type=bind,source=$root,target=/workspace,readonly" --workdir /workspace `
        --entrypoint python pii-runtime:local-dev -m tests.research_local_server | Out-Null
    if ($LASTEXITCODE -ne 0) { throw 'Unpaid browser boundary server failed to start.' }
    $ready = $false
    for ($attempt = 0; $attempt -lt 60; $attempt++) {
        try {
            $response = Invoke-WebRequest -UseBasicParsing -Uri $env:PIB_RESEARCH_LOCAL_URL -TimeoutSec 2
            if ($response.StatusCode -eq 200) { $ready = $true; break }
        } catch { }
        Start-Sleep -Seconds 1
    }
    if (-not $ready) { throw 'Unpaid browser boundary did not become ready. Inspect fixture container logs.' }
    Push-Location (Join-Path $root 'pib-app')
    try {
        $priorErrorAction = $ErrorActionPreference
        try {
            $ErrorActionPreference = 'Continue'
            & npm run test:browser -- research-local.spec.ts
            $testExitCode = $LASTEXITCODE
        } finally { $ErrorActionPreference = $priorErrorAction }
        if ($testExitCode -ne 0) { throw 'Unpaid real API browser checks failed.' }
    } finally { Pop-Location }
} finally {
    foreach ($name in $names) { [Environment]::SetEnvironmentVariable($name, $previous[$name], 'Process') }
    $password = $null
    $priorErrorAction = $ErrorActionPreference
    try {
        $ErrorActionPreference = 'Continue'
        & docker stop $server 2>$null | Out-Null
        & docker stop $sidecar 2>$null | Out-Null
    } finally { $ErrorActionPreference = $priorErrorAction }
}
