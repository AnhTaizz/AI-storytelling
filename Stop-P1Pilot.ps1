<#!
Stop-P1Pilot.ps1 — Cleanly stop only the P1-02 pilot server started by Start-P1Pilot.ps1.
Verifies BOTH PID and process StartTime ticks before terminating; never deletes the DB.
!#>
[CmdletBinding()]
param(
    [string]$PidFile
)
$ErrorActionPreference = 'Stop'
$repoRoot = [IO.Path]::GetFullPath($PSScriptRoot)

if (-not $PidFile) {
    $localApp = if ($env:LOCALAPPDATA) { $env:LOCALAPPDATA } else { [IO.Path]::GetTempPath() }
    $PidFile = Join-Path $localApp "AI-Storytelling-P1-Pilot\user_pilot\pilot_server.pid.json"
}
$pidFull = if ([IO.Path]::IsPathRooted($PidFile)) { [IO.Path]::GetFullPath($PidFile) } else { [IO.Path]::GetFullPath((Join-Path $repoRoot $PidFile)) }

if (-not (Test-Path -LiteralPath $pidFull -PathType Leaf)) {
    Write-Host "No active P1 pilot PID file found at $pidFull."
    exit 0
}

$raw = (Get-Content -LiteralPath $pidFull -Raw).Trim()
$pidInt = 0
$expectedTicks = $null
try {
    $meta = $raw | ConvertFrom-Json
    $pidInt = [int]$meta.pid
    $expectedTicks = [long]$meta.start_time_ticks
} catch {
    Remove-Item -LiteralPath $pidFull -Force
    throw "Invalid JSON PID metadata file: $pidFull"
}

if ($pidInt -le 0) {
    Remove-Item -LiteralPath $pidFull -Force
    throw "Invalid PID value in $pidFull"
}

$proc = Get-Process -Id $pidInt -ErrorAction SilentlyContinue
if ($proc -and $proc.ProcessName -match '^python') {
    $actualTicks = $proc.StartTime.ToUniversalTime().Ticks
    if ($null -ne $expectedTicks -and $actualTicks -ne $expectedTicks) {
        Write-Host "PID $pidInt start time mismatch (process reused); refusing to kill and cleaning PID file only."
    } else {
        Stop-Process -Id $pidInt -Force
        Write-Host "Stopped P1 pilot server PID $pidInt."
    }
} else {
    Write-Host "Process $pidInt is not a running Python pilot server; cleaning PID file only."
}
Remove-Item -LiteralPath $pidFull -Force
exit 0
