# Explicit local setup only. No key arguments, transcripts, files or API calls.
[CmdletBinding()]
param([switch]$FromClipboard)
$ErrorActionPreference = 'Stop'
$taskVariable = 'PIB_GOOGLE_ATLAS_API_KEY'
if (-not [string]::IsNullOrEmpty([Environment]::GetEnvironmentVariable($taskVariable, 'User'))) {
    throw 'Dedicated variable already exists; refusing to overwrite without separate review.'
}
$taskOriginalGemini = [Environment]::GetEnvironmentVariable('GEMINI_API_KEY', 'User')
$taskOriginalGoogle = [Environment]::GetEnvironmentVariable('GOOGLE_API_KEY', 'User')
$taskSecret = $null
$taskSecure = $null
$taskPointer = [IntPtr]::Zero
try {
    if ($FromClipboard) {
        $taskSecret = Get-Clipboard -Raw
    } else {
        $taskSecure = Read-Host 'Enter the approved Atlas API key (hidden input)' -AsSecureString
        $taskPointer = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($taskSecure)
        $taskSecret = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($taskPointer)
    }
    if ($taskSecret -notmatch '^(AIza[A-Za-z0-9_-]{30,}|AQ\.[A-Za-z0-9._-]{30,})$') {
        throw 'Expected Gemini key shape not found; no variable written.'
    }
    [Environment]::SetEnvironmentVariable($taskVariable, $taskSecret, 'User')
    if ([Environment]::GetEnvironmentVariable($taskVariable, 'User') -cne $taskSecret) {
        throw 'User-level environment verification failed.'
    }
    if ([Environment]::GetEnvironmentVariable('GEMINI_API_KEY', 'User') -cne $taskOriginalGemini -or
        [Environment]::GetEnvironmentVariable('GOOGLE_API_KEY', 'User') -cne $taskOriginalGoogle) {
        throw 'Existing default variable changed unexpectedly.'
    }
    Write-Output 'Atlas user-level variable stored; existing defaults preserved; no API test performed.'
} finally {
    if ($FromClipboard) { Set-Clipboard -Value $null }
    if ($taskPointer -ne [IntPtr]::Zero) { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($taskPointer) }
    if ($taskSecure) { $taskSecure.Dispose() }
    $taskSecret = $null
    $taskOriginalGemini = $null
    $taskOriginalGoogle = $null
}
