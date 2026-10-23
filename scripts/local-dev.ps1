param(
    [Parameter(Position = 0)]
    [ValidateSet('up', 'build', 'status', 'logs', 'restart-app', 'down', 'reset', 'readiness', 'knowledge-preflight', 'initialize-knowledge', 'invalidate-knowledge', 'research-preflight', 'install-research', 'release-research-uat', 'config')]
    [string]$Command = 'status',
    [string]$Service = '',
    [string]$ApprovalReference = '',
    [Security.SecureString]$BearerSession,
    [switch]$ProviderCredentials
)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
$repositoryRoot = Split-Path -Parent $PSScriptRoot
$composeArgs = @('compose', '--project-name', 'pii-local-dev', '--project-directory', $repositoryRoot,
    '--env-file', (Join-Path $repositoryRoot '.env.example'), '-f', (Join-Path $repositoryRoot 'compose.yaml'))
if ($ProviderCredentials) {
    $composeArgs += @('-f', (Join-Path $repositoryRoot 'compose.credentials.yaml'))
}

function Invoke-Compose {
    param([string[]]$Arguments)
    # Compose writes ordinary build/start progress to stderr. PowerShell 5.1
    # must use the native exit code to distinguish progress from failure.
    $priorErrorAction = $ErrorActionPreference
    try {
        $ErrorActionPreference = 'Continue'
        & docker @composeArgs @Arguments
        $composeExitCode = $LASTEXITCODE
    } finally { $ErrorActionPreference = $priorErrorAction }
    if ($composeExitCode -ne 0) { throw "Docker Compose $($Arguments[0]) failed." }
}

function Get-LocalDatabasePassword {
    & docker volume create --label 'com.docker.compose.project=pii-local-dev' pii-local-dev-config | Out-Null
    if ($LASTEXITCODE -ne 0) { throw 'Cannot create local configuration volume.' }
    $code = "import os,secrets,pathlib; p=pathlib.Path('/config/postgres-password'); p.write_text(secrets.token_hex(32)) if not p.exists() else None; os.chmod(p,0o600); print(p.read_text(),end='')"
    $value = & docker run --rm --mount 'type=volume,source=pii-local-dev-config,target=/config' `
        --entrypoint python python:3.11-slim-bookworm@sha256:8a00ecb83ed9d0864dfd102a1bdb2067fda907ceb30bb86d09da9ee558b19590 -c $code
    if ($LASTEXITCODE -ne 0 -or $value -notmatch '^[0-9a-f]{64}$') {
        throw 'Local PostgreSQL password initialization failed.'
    }
    return $value
}

$previous = @{}
function Set-ProcessValue {
    param([string]$Name, [AllowNull()][string]$Value)
    if (-not $previous.ContainsKey($Name)) {
        $previous[$Name] = [Environment]::GetEnvironmentVariable($Name, 'Process')
    }
    [Environment]::SetEnvironmentVariable($Name, $Value, 'Process')
}

try {
    & docker info --format '{{.OSType}}' | Out-Null
    if ($LASTEXITCODE -ne 0) { throw 'Start Docker Desktop with the Linux container engine.' }
    if ($Command -eq 'reset') {
        Write-Warning 'DESTROYS only pii-local-dev PostgreSQL, workflow/scheduler and local configuration data.'
        if ((Read-Host 'Type RESET pii-local-dev to confirm') -cne 'RESET pii-local-dev') {
            throw 'Reset cancelled.'
        }
    }
    Set-ProcessValue 'PIB_LOCAL_POSTGRES_PASSWORD' (Get-LocalDatabasePassword)
    New-Item -ItemType Directory -Force -Path (Join-Path $repositoryRoot 'local-dev-private/knowledge-authority') | Out-Null
    New-Item -ItemType Directory -Force -Path (Join-Path $repositoryRoot 'local-dev-private/acceptance') | Out-Null
    New-Item -ItemType Directory -Force -Path (Join-Path $repositoryRoot 'local-dev-private/research') | Out-Null
    if (-not $env:PIB_LOCAL_ACCEPTANCE_LEDGER -and
        (Test-Path -LiteralPath (Join-Path $repositoryRoot 'local-dev-private/acceptance/active-budget.json'))) {
        Set-ProcessValue 'PIB_LOCAL_ACCEPTANCE_LEDGER' '/acceptance/active-budget.json'
    }
    if ($Command -in @('up', 'restart-app')) {
        $identity = (& aws sts get-caller-identity --profile pii-dev-workload --output json | ConvertFrom-Json)
        if ($LASTEXITCODE -ne 0 -or $identity.Account -ne '533267271027' -or
            $identity.Arn -notlike 'arn:aws:sts::533267271027:assumed-role/PiiDevWorkloadRole/*') {
            throw 'Expected PiiDevWorkloadRole. Run: aws sso login --profile platform-dev-sso'
        }
        $temporary = (& aws configure export-credentials --profile pii-dev-workload --format process | ConvertFrom-Json)
        if ($LASTEXITCODE -ne 0 -or -not $temporary.SessionToken -or -not $temporary.Expiration -or
            ([DateTimeOffset]::Parse($temporary.Expiration) -le [DateTimeOffset]::UtcNow.AddMinutes(2))) {
            throw 'Fresh temporary workload credentials are required.'
        }
        Set-ProcessValue 'AWS_ACCESS_KEY_ID' $temporary.AccessKeyId
        Set-ProcessValue 'AWS_SECRET_ACCESS_KEY' $temporary.SecretAccessKey
        Set-ProcessValue 'AWS_SESSION_TOKEN' $temporary.SessionToken
        Set-ProcessValue 'AWS_PROFILE' $null
        Set-ProcessValue 'PIB_AWS_CREDENTIAL_EXPIRATION' $temporary.Expiration
        Write-Host "Workload credentials expire at $($temporary.Expiration). Use restart-app to refresh."
    }
    switch ($Command) {
        'build' { Invoke-Compose -Arguments @('build', '--pull') }
        'up' {
            # Resolve shared runtime image only after building it. Combined up
            # --build can retain a prior app image while recreating the migrator.
            Invoke-Compose -Arguments @('build')
            Invoke-Compose -Arguments @('up', '--detach', '--wait', '--wait-timeout', '180')
        }
        'restart-app' {
            Invoke-Compose -Arguments @('up', '--detach', '--no-deps', '--force-recreate', '--wait', '--wait-timeout', '120', 'pii-runtime')
        }
        'status' { Invoke-Compose -Arguments @('ps', '--all') }
        'logs' {
            $arguments = @('logs', '--tail', '100')
            if ($Service) {
                if ($Service -notin @('postgres', 'migrate', 'pii-runtime', 'pii-runtime-dapr', 'dapr-placement', 'dapr-scheduler')) {
                    throw 'Unknown PII service.'
                }
                $arguments += $Service
            }
            Invoke-Compose -Arguments $arguments
        }
        'down' { Invoke-Compose -Arguments @('down', '--timeout', '30') }
        'reset' {
            Invoke-Compose -Arguments @('down', '--volumes', '--timeout', '30')
        }
        'config' {
            # Never render interpolated secrets. Validate and print service names only.
            Invoke-Compose -Arguments @('config', '--quiet', '--no-env-resolution')
            Invoke-Compose -Arguments @('config', '--services', '--no-env-resolution')
        }
        'knowledge-preflight' {
            Invoke-Compose -Arguments @('exec', '-T', 'pii-runtime', 'python', '-m', 'pib.bootstrap.local_dev', 'knowledge-preflight')
        }
        'initialize-knowledge' {
            Invoke-Compose -Arguments @('run', '--rm', '--no-deps', '-T', 'knowledge-setup', 'initialize')
        }
        'invalidate-knowledge' {
            Invoke-Compose -Arguments @('run', '--rm', '--no-deps', '-T', 'knowledge-setup', 'invalidate')
        }
        'install-research' {
            Invoke-Compose -Arguments @('run', '--rm', '--no-deps', '-T', 'research-setup', '/research-configuration/program.json')
        }
        'release-research-uat' {
            if (-not $ApprovalReference.Trim()) { throw 'Explicit owner UAT phase-release reference required.' }
            Invoke-Compose -Arguments @('run', '--rm', '--no-deps', '-T', 'research-setup', '/research-configuration/program.json', '--release-uat', $ApprovalReference)
        }
        'research-preflight' {
            if ($null -eq $BearerSession) { $BearerSession = Read-Host 'DEV owner bearer session (hidden; stdin only)' -AsSecureString }
            $pointer = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($BearerSession)
            try {
                $token = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($pointer)
                $token | & docker @composeArgs exec -T pii-runtime python -m pib.bootstrap.research_preflight /research-configuration/program.json
                if ($LASTEXITCODE -ne 0) { throw 'Signed research preflight failed; no live research admission.' }
            } finally {
                [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($pointer)
                $token = $null
            }
        }
        'readiness' {
            Invoke-Compose -Arguments @('ps', '--all')
            if ($null -eq $BearerSession) { $BearerSession = Read-Host 'DEV bearer session (hidden; stdin only)' -AsSecureString }
            $pointer = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($BearerSession)
            try {
                $token = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($pointer)
                $token | & docker @composeArgs exec -T pii-runtime python -m pib.bootstrap.local_dev readiness
                if ($LASTEXITCODE -ne 0) { throw 'Local readiness failed.' }
            } finally {
                [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($pointer)
                $token = $null
            }
        }
    }
} finally {
    foreach ($name in $previous.Keys) {
        [Environment]::SetEnvironmentVariable($name, $previous[$name], 'Process')
    }
    $temporary = $null
}
