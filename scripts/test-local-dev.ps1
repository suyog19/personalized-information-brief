# Isolated real PostgreSQL/Dapr boundary tests; no model/API credentials supplied.
param(
    [switch]$FullRuntime, [switch]$Workbench, [switch]$IntegratedResearch, [switch]$FinalBriefing,
    [switch]$WorldKnowledge, [switch]$Attention,
    [ValidatePattern('^pii_[a-z0-9_]+_tests(?:_[a-z0-9]+)?$')]
    [string]$TestDatabase = 'pii_local_tests',
    [string]$TestImage = 'pii-runtime:local-dev'
)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
& docker run --rm --entrypoint python $TestImage -c 'import sys; assert sys.version_info[:2] == (3, 11)'
if ($LASTEXITCODE -ne 0) { throw 'Python 3.11 test image is required.' }
$sidecar = 'pii-local-dev-test-sidecar'
$runner = 'pii-local-dev-test-runner'
foreach ($name in @($sidecar, $runner)) {
    if (& docker ps -aq --filter "name=^/$name$") { throw 'Test container already exists; inspect it before retrying.' }
}
$password = & docker run --rm --mount 'type=volume,source=pii-local-dev-config,target=/config,readonly' busybox:1.37.0-musl cat /config/postgres-password
if ($LASTEXITCODE -ne 0 -or $password -notmatch '^[0-9a-f]{64}$') { throw 'Cannot read local database configuration.' }
$databaseExists = & docker exec pii-local-dev-postgres-1 psql -U pii_migrator -d pii_dev -tAc "SELECT count(*) FROM pg_database WHERE datname='$TestDatabase'"
if ($LASTEXITCODE -ne 0) { throw 'Cannot check disposable test database.' }
if ($databaseExists.Trim() -eq '0') {
    & docker exec pii-local-dev-postgres-1 createdb -U pii_migrator -O pii_migrator $TestDatabase
    if ($LASTEXITCODE -ne 0) { throw 'Cannot create isolated test database.' }
}
$previousDsn = $env:PIB_TEST_POSTGRES_DSN
$previousDaprDsn = $env:PIB_DAPR_POSTGRES_DSN
try {
    $env:PIB_TEST_POSTGRES_DSN = "postgresql://pii_migrator:$password@postgres:5432/$TestDatabase"
    $env:PIB_DAPR_POSTGRES_DSN = "host=postgres port=5432 user=pii_migrator password=$password dbname=$TestDatabase sslmode=disable"
    & docker run --rm -d --name $sidecar --label 'com.docker.compose.project=pii-local-dev' `
        --network pii-local-dev --env 'NAMESPACE=pii-local-tests' --env PIB_DAPR_POSTGRES_DSN `
        --mount "type=bind,source=$root/infra/dapr/components,target=/components,readonly" `
        pii-dapr-sidecar:local-dev ./daprd --app-id pii-runtime --dapr-http-port 3500 `
        --dapr-grpc-port 50001 --resources-path /components --placement-host-address dapr-placement:50006 `
        --scheduler-host-address dapr-scheduler:50007 | Out-Null
    if ($LASTEXITCODE -ne 0) { throw 'Test sidecar did not start.' }
    $ready = $false
    for ($attempt = 0; $attempt -lt 60; $attempt++) {
        # Windows PowerShell treats native stderr as an error under Stop, even
        # during an expected startup probe. Only a successful exit means ready.
        $previousErrorAction = $ErrorActionPreference
        try {
            $ErrorActionPreference = 'Continue'
            & docker exec $sidecar /busybox wget -q -O /dev/null http://127.0.0.1:3500/v1.0/healthz/outbound 2>$null
            $probeSucceeded = $LASTEXITCODE -eq 0
        } finally { $ErrorActionPreference = $previousErrorAction }
        if ($probeSucceeded) { $ready = $true; break }
        Start-Sleep -Seconds 1
    }
    if (-not $ready) { throw 'Test sidecar did not become ready.' }
    $testCommand = if ($Attention) {
        'python -m pip install --quiet pytest==9.0.2 jsonschema==4.26.0 && python -m pytest tests/integration/test_attention.py tests/runtime/test_final_brief_workflow.py -q -p no:cacheprovider'
    } elseif ($WorldKnowledge) {
        'python -m pip install --quiet pytest==9.0.2 jsonschema==4.26.0 && python -m pytest tests/integration/test_world_knowledge.py tests/integration/test_final_briefs.py tests/integration/test_integrated_research_storage.py tests/integration/test_research_budget_freeze.py tests/integration/test_research_storage.py tests/runtime/test_final_brief_workflow.py tests/runtime/test_recurring_fulfilment_workflow.py -q -p no:cacheprovider'
    } elseif ($FinalBriefing) {
        'python -m pip install --quiet pytest==9.0.2 jsonschema==4.26.0 && python -m pytest tests/integration/test_final_briefs.py tests/runtime/test_final_brief_workflow.py -q -p no:cacheprovider'
    } elseif ($IntegratedResearch) {
        'python -m pip install --quiet pytest==9.0.2 jsonschema==4.26.0 && python -m pytest tests/integration/test_integrated_research_storage.py tests/integration/test_research_budget_freeze.py tests/integration/test_research_migration_compatibility.py tests/integration/test_research_financial_status.py tests/runtime/test_integrated_research_workflow.py -q -p no:cacheprovider'
    } elseif ($Workbench) {
        'python -m pip install --quiet pytest==9.0.2 jsonschema==4.26.0 && python -m pytest tests/integration/test_workbench_history.py tests/integration/test_postgres_tracking.py tests/runtime/test_product_workflow.py -q -p no:cacheprovider'
    } elseif ($FullRuntime) {
        'python -m pip install --quiet pytest==9.0.2 jsonschema==4.26.0 && python -m pytest tests/integration tests/runtime -q -p no:cacheprovider'
    } else {
        'python -m pip install --quiet pytest==9.0.2 jsonschema==4.26.0 && python -m pytest tests/integration tests/runtime/test_product_workflow.py tests/runtime/test_dapr_runtime.py::test_dapr_one_shot_reaches_postgres_canonical tests/runtime/test_dapr_runtime.py::test_authenticated_http_to_real_workflow_canonical_completion -q -p no:cacheprovider'
    }
    # Native stderr can contain successful pip warnings on Windows PowerShell 5.1.
    # The process exit code, rather than the output stream, determines success.
    $previousErrorAction = $ErrorActionPreference
    try {
        $ErrorActionPreference = 'Continue'
        & docker run --rm --name $runner --user 0 --network "container:$sidecar" --env PIB_TEST_POSTGRES_DSN `
            --env 'PIB_TEST_DAPR=1' --env 'AWS_EC2_METADATA_DISABLED=true' `
            --env 'PYTHONPATH=/workspace/src' `
            --mount "type=bind,source=$root,target=/workspace,readonly" --workdir /workspace `
            --entrypoint /bin/sh $TestImage -c `
            $testCommand
        $testExitCode = $LASTEXITCODE
    } finally { $ErrorActionPreference = $previousErrorAction }
    if ($testExitCode -ne 0) { throw 'Real PostgreSQL/Dapr integration tests failed.' }
} finally {
    $env:PIB_TEST_POSTGRES_DSN = $previousDsn
    $env:PIB_DAPR_POSTGRES_DSN = $previousDaprDsn
    $password = $null
    $previousErrorAction = $ErrorActionPreference
    try {
        $ErrorActionPreference = 'Continue'
        & docker stop $runner 2>$null | Out-Null
        & docker stop $sidecar 2>$null | Out-Null
    } finally { $ErrorActionPreference = $previousErrorAction }
}
# The --rm runner may already be gone during best-effort cleanup. Its native exit
# status must not replace the successful pytest result; failures above still throw.
exit 0
