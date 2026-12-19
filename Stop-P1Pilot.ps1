<#!
Stop-P1Pilot.ps1 — Cleanly stop only the P1-01 pilot server started by Start-P1Pilot.ps1.
Never kills unrelated processes.
!#>
[CmdletBinding()]
param(
    [string]$PidFile = ".\.local\p1_pilot_demo\pilot_server.pid"
)
$ErrorActionPreference = 'Stop'
$repoRoot = $PSScriptRoot
$pidFull = if ([IO.Path]::IsPathRooted($PidFile)) { [IO.Path]::GetFullPath($PidFile) } else { [IO.Path]::GetFullPath((Join-Path $repoRoot $PidFile)) }

if (-not (Test-Path -LiteralPath $pidFull -PathType Leaf)) {
    Write-Host "No active P1 pilot PID file found at $pidFull."
    exit 0
}

$rawPid = (Get-Content -LiteralPath $pidFull -Raw).Trim()
$pidInt = 0
if (-not [int]::TryParse($rawPid, [ref]$pidInt) -or $pidInt -le 0) {
    Remove-Item -LiteralPath $pidFull -Force
    throw "Invalid PID file content: $rawPid"
}

$proc = Get-Process -Id $pidInt -ErrorAction SilentlyContinue
if ($proc -and $proc.ProcessName -match '^python') {
    Stop-Process -Id $pidInt -Force
    Write-Host "Stopped P1 pilot server PID $pidInt."
} else {
    Write-Host "Process $pidInt is not a running Python pilot server; cleaning PID file only."
}
Remove-Item -LiteralPath $pidFull -Force
exit 0
