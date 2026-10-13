param(
    [ValidateSet('baseline', 'retest', 'validation')]
    [string]$Mode = 'baseline',
    [switch]$Dispatch,
    [switch]$Resume,
    [string]$Email = '',
    [switch]$OtpAlreadyRequested,
    [string]$BaselineJournal = '',
    [Security.SecureString]$BearerSession
)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
$repositoryRoot = Split-Path -Parent $PSScriptRoot
$python = Join-Path $repositoryRoot '.venv/Scripts/python.exe'
$output = Join-Path $repositoryRoot "local-dev-private/research-study/$Mode"
$arguments = @('-m', 'pib.evaluation.research_live_study', '--mode', $Mode, '--output', $output)
if ($Email.Trim()) {
    $arguments = @('-m', 'pib.evaluation.research_study_login', '--email', $Email,
        '--mode', $Mode, '--output', $output)
    if ($Dispatch) { $arguments += '--dispatch' }
    if ($Resume) { $arguments += '--resume' }
    if ($OtpAlreadyRequested) { $arguments += '--otp-already-requested' }
    if ($BaselineJournal.Trim()) { $arguments += @('--baseline', $BaselineJournal) }
    & $python @arguments
    if ($LASTEXITCODE -ne 0) { throw 'Owner login/study stopped; review private journal.' }
    return
}
if (-not $Dispatch) {
    & $python @arguments
    if ($LASTEXITCODE -ne 0) { throw 'Study plan failed.' }
    return
}
if ($Mode -eq 'retest' -and -not $BaselineJournal.Trim()) {
    throw 'Retest requires -BaselineJournal for the exact settled baseline.'
}
if ($null -eq $BearerSession) {
    $BearerSession = Read-Host 'DEV owner bearer (hidden; stdin only)' -AsSecureString
}
$proofDirectory = Join-Path $repositoryRoot 'local-dev-private/acceptance'
New-Item -ItemType Directory -Force -Path $proofDirectory | Out-Null
$proofPath = Join-Path $proofDirectory 'integrated-study-preflight.json'
# The proof is content-free authorization/configuration evidence, never the bearer.
$proofLines = & (Join-Path $PSScriptRoot 'local-dev.ps1') research-preflight -BearerSession $BearerSession
if ($LASTEXITCODE -ne 0) { throw 'Signed preflight failed; study not dispatched.' }
$proofText = $proofLines -join [Environment]::NewLine
$proof = $proofText | ConvertFrom-Json
if ($proof.passed -ne $true) { throw 'Signed preflight did not pass; study not dispatched.' }
[System.IO.File]::WriteAllText($proofPath, $proofText, [System.Text.UTF8Encoding]::new($false))
$arguments += @('--dispatch', '--preflight', $proofPath)
if ($Resume) { $arguments += '--resume' }
if ($BaselineJournal.Trim()) { $arguments += @('--baseline', $BaselineJournal) }
$pointer = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($BearerSession)
try {
    $token = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($pointer)
    $token | & $python @arguments
    if ($LASTEXITCODE -ne 0) {
        throw 'Study stopped. Review its private journal and owner browser before explicit resume.'
    }
} finally {
    [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($pointer)
    $token = $null
    $BearerSession = $null
}
