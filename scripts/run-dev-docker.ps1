param(
    [Parameter(Mandatory = $true)][string]$Image,
    [string[]]$DockerOptions = @(),
    [string[]]$ContainerCommand = @()
)
$ErrorActionPreference = 'Stop'
$profileName = 'pii-dev-workload'
$identity = (& aws sts get-caller-identity --profile $profileName --output json | ConvertFrom-Json)
if ($LASTEXITCODE -ne 0 -or $identity.Account -ne '533267271027' -or
    $identity.Arn -notlike 'arn:aws:sts::533267271027:assumed-role/PiiDevWorkloadRole/*') {
    throw 'Expected the PII DEV workload identity. Run AWS SSO login and retry.'
}
$temporary = (& aws configure export-credentials --profile $profileName --format process | ConvertFrom-Json)
if ($LASTEXITCODE -ne 0 -or -not $temporary.SessionToken -or -not $temporary.Expiration) {
    throw 'Temporary session credentials are required.'
}
$values = @{
    AWS_ACCESS_KEY_ID = $temporary.AccessKeyId
    AWS_SECRET_ACCESS_KEY = $temporary.SecretAccessKey
    AWS_SESSION_TOKEN = $temporary.SessionToken
    AWS_REGION = 'ap-south-1'
    AWS_DEFAULT_REGION = 'ap-south-1'
    AWS_PROFILE = $null
    AWS_EC2_METADATA_DISABLED = 'true'
    PIB_IAM_BASE_URL = 'https://api-dev.suyogjoshi.com'
}
$previous = @{}
try {
    foreach ($name in $values.Keys) {
        $previous[$name] = [Environment]::GetEnvironmentVariable($name, 'Process')
        [Environment]::SetEnvironmentVariable($name, $values[$name], 'Process')
    }
    $environmentArgs = @()
    foreach ($name in $values.Keys) {
        if ($null -ne $values[$name]) { $environmentArgs += @('--env', $name) }
    }
    Write-Host "Workload credentials expire at $($temporary.Expiration). Recreate container to refresh."
    & docker run --rm @DockerOptions @environmentArgs $Image @ContainerCommand
    if ($LASTEXITCODE -ne 0) { throw 'Docker exited unsuccessfully.' }
} finally {
    foreach ($name in $previous.Keys) {
        [Environment]::SetEnvironmentVariable($name, $previous[$name], 'Process')
    }
    $temporary = $null
    $values = $null
}
