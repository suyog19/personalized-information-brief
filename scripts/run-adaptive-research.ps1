# Real, explicitly funded experiment in isolated PostgreSQL/Dapr. Never initializes
# or resets the aggregate ledger. Use the existing workload credential wrapper.
param(
    [ValidateSet('development', 'validation')][string]$Phase,
    [ValidateSet('empirical', 'controlled', 'comparison', 'official', 'unavailable', 'climate', 'security')][string]$Case,
    [ValidateRange(1, 3)][int]$Trial = 1,
    [switch]$ReviewFidelity
)
$ErrorActionPreference = 'Stop'
$taskRoot = Split-Path -Parent $PSScriptRoot
$sidecar = 'pii-adaptive-research-sidecar'
$ledger = Join-Path $taskRoot 'local-dev-private/research-experiment/ledger.sqlite'
if (-not (Test-Path -LiteralPath $ledger)) { throw 'Existing approved aggregate ledger required.' }
if (-not $env:EXA_API_KEY -or -not $env:OPENAI_API_KEY) { throw 'Provider credentials unavailable.' }
if (& docker ps -aq --filter "name=^/$sidecar$") { throw 'Owned experiment sidecar already exists.' }
$names = @('PIB_TEST_POSTGRES_DSN', 'PIB_DAPR_POSTGRES_DSN', 'PIB_PROBE_SUBJECT')
$old = @{}
foreach ($name in $names) { $old[$name] = [Environment]::GetEnvironmentVariable($name, 'Process') }
try {
    $password = & docker run --rm --mount 'type=volume,source=pii-local-dev-config,target=/config,readonly' busybox:1.37.0-musl cat /config/postgres-password
    if ($LASTEXITCODE -ne 0 -or $password -notmatch '^[0-9a-f]{64}$') { throw 'Database configuration unavailable.' }
    $database = 'pii_adaptive_live_tests'
    $exists = & docker exec pii-local-dev-postgres-1 psql -U pii_migrator -d pii_dev -tAc "SELECT count(*) FROM pg_database WHERE datname='$database'"
    if ($exists.Trim() -eq '0') { & docker exec pii-local-dev-postgres-1 createdb -U pii_migrator -O pii_migrator $database }
    $env:PIB_TEST_POSTGRES_DSN = "postgresql://pii_migrator:$password@postgres:5432/$database"
    $env:PIB_DAPR_POSTGRES_DSN = "host=postgres port=5432 user=pii_migrator password=$password dbname=$database sslmode=disable"
    # Read an existing authenticated owner's identity without writing it to evidence/logs.
    $env:PIB_PROBE_SUBJECT = (& docker exec pii-local-dev-postgres-1 psql -U pii_migrator -d pii_dev -tAc "SELECT record->'start'->'principal'->>'user_id' FROM pii.tracking WHERE removed_at IS NULL ORDER BY id LIMIT 1").Trim()
    if (-not $env:PIB_PROBE_SUBJECT) { throw 'Existing IAM owner unavailable.' }
    & docker run --rm -d --name $sidecar --network pii-local-dev --env 'NAMESPACE=pii-adaptive-experiment' --env PIB_DAPR_POSTGRES_DSN `
        --mount "type=bind,source=$taskRoot/infra/dapr/components,target=/components,readonly" `
        pii-dapr-sidecar:local-dev ./daprd --app-id pii-runtime --dapr-http-port 3500 `
        --dapr-grpc-port 50001 --resources-path /components --placement-host-address dapr-placement:50006 `
        --scheduler-host-address dapr-scheduler:50007 | Out-Null
    if ($LASTEXITCODE -ne 0) { throw 'Experiment sidecar failed to start.' }
    $ready = $false
    for ($attempt = 0; $attempt -lt 40; $attempt++) {
        & docker exec $sidecar /busybox wget -q -O /dev/null http://127.0.0.1:3500/v1.0/healthz/outbound 2>$null
        if ($LASTEXITCODE -eq 0) { $ready = $true; break }
        Start-Sleep -Seconds 1
    }
    if (-not $ready) { throw 'Experiment sidecar not ready.' }
    $command = "python -m pip install --quiet --root-user-action=ignore --disable-pip-version-check pytest==9.0.2 && python scripts/run_adaptive_research_experiment.py --phase $Phase --case $Case --trial $Trial --ledger local-dev-private/research-experiment/ledger.sqlite --output local-dev-private/research-$Phase-$Case-trial$Trial.json"
    if ($ReviewFidelity) {
        $command = 'python -m pip install --quiet --root-user-action=ignore --disable-pip-version-check pytest==9.0.2 && python scripts/review_research_fidelity_cases.py --ledger local-dev-private/research-experiment/ledger.sqlite --evidence local-dev-private/research-development-comparison-trial2.json --output local-dev-private/research-fidelity-validation.json'
        if ($Trial -gt 1) {
            $command = $command.Replace('research-fidelity-validation.json', "research-fidelity-validation-trial$Trial.json")
        }
    }
    & "$taskRoot/scripts/run-dev-docker.ps1" -Image pii-runtime:local-dev -DockerOptions @(
        '--user', '0', '--network', "container:$sidecar", '--env', 'PIB_TEST_POSTGRES_DSN',
        '--env', 'PIB_PROBE_SUBJECT', '--env', 'EXA_API_KEY', '--env', 'OPENAI_API_KEY',
        '--env', 'PYTHONPATH=/workspace/src:/workspace',
        '--mount', "type=bind,source=$taskRoot,target=/workspace,readonly",
        '--mount', "type=bind,source=$taskRoot/local-dev-private,target=/workspace/local-dev-private",
        '--workdir', '/workspace', '--entrypoint', '/bin/sh') -ContainerCommand @('-c', $command)
    if ($LASTEXITCODE -ne 0) { throw 'Experiment stopped; reconcile both ledgers before further calls.' }
} finally {
    foreach ($name in $names) { [Environment]::SetEnvironmentVariable($name, $old[$name], 'Process') }
    $password = $null
    & docker stop $sidecar 2>$null | Out-Null
}
