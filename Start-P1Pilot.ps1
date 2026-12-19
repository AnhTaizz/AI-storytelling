<#!
Start-P1Pilot.ps1 — Isolated offline P1-01 Studio pilot launcher (Windows PowerShell 5.1).
Refuses real production Studio DB, refuses unsafe symlinks, checks port availability,
and records only its own PID for Stop-P1Pilot.ps1.
!#>
[CmdletBinding()]
param(
    [string]$Database = ".\.local\p1_pilot_demo\pilot_library.sqlite3",
    [string]$Python,
    [ValidateRange(1024, 65535)][int]$Port = 8776,
    [string]$PidFile = ".\.local\p1_pilot_demo\pilot_server.pid",
    [switch]$Background
)
$ErrorActionPreference = 'Stop'
$repoRoot = $PSScriptRoot
$dbFull = if ([IO.Path]::IsPathRooted($Database)) { [IO.Path]::GetFullPath($Database) } else { [IO.Path]::GetFullPath((Join-Path $repoRoot $Database)) }
$pidFull = if ([IO.Path]::IsPathRooted($PidFile)) { [IO.Path]::GetFullPath($PidFile) } else { [IO.Path]::GetFullPath((Join-Path $repoRoot $PidFile)) }

# Strictly refuse real production Studio database path
$prodDb = [IO.Path]::GetFullPath((Join-Path $repoRoot ".local\script_workspace\library.sqlite3"))
if ($dbFull.Equals($prodDb, [StringComparison]::OrdinalIgnoreCase)) {
    throw "REFUSED: Cannot launch P1 pilot against production Studio database: $prodDb"
}

# Refuse symlink/reparse-point database target
$dbDir = Split-Path -Parent $dbFull
if (-not (Test-Path -LiteralPath $dbDir)) { New-Item -ItemType Directory -Path $dbDir -Force | Out-Null }
if (Test-Path -LiteralPath $dbFull) {
    $item = Get-Item -LiteralPath $dbFull -Force
    if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) {
        throw "REFUSED: Symlink/reparse-point database is not allowed: $dbFull"
    }
}

# Check localhost port availability
$listener = $null
try {
    $listener = New-Object System.Net.Sockets.TcpListener([Net.IPAddress]::Loopback, $Port)
    $listener.Start()
} catch {
    throw "Port 127.0.0.1:$Port is already in use. Choose another -Port or run Stop-P1Pilot.ps1."
} finally {
    if ($listener) { $listener.Stop() }
}

if (-not $Python) {
    foreach ($cand in @("$repoRoot\.venv\Scripts\python.exe", "$repoRoot\.local\m7-qa-venv\Scripts\python.exe")) {
        if (Test-Path -LiteralPath $cand -PathType Leaf) { $Python = $cand; break }
    }
    if (-not $Python) { $Python = (Get-Command python -ErrorAction Stop).Source }
}

$argsList = @('-m', 'tools.script_workspace.server', '--database', $dbFull, '--port', [string]$Port)
if (-not (Test-Path -LiteralPath $dbFull -PathType Leaf)) { $argsList += '--create' }

Write-Host "AI-Storytelling P1-01 Isolated Pilot"
Write-Host "  DB : $dbFull"
Write-Host "  URL: http://127.0.0.1:$Port/"

if ($Background) {
    $pidDir = Split-Path -Parent $pidFull
    if (-not (Test-Path -LiteralPath $pidDir)) { New-Item -ItemType Directory -Path $pidDir -Force | Out-Null }
    $proc = Start-Process -FilePath $Python -ArgumentList $argsList -WorkingDirectory $repoRoot -PassThru -WindowStyle Hidden
    Set-Content -LiteralPath $pidFull -Value ([string]$proc.Id) -Encoding ASCII
    Write-Host "  PID: $($proc.Id) (saved to $pidFull)"
    exit 0
}

Push-Location -LiteralPath $repoRoot
try {
    & $Python @argsList
    $code = $LASTEXITCODE
} finally {
    Pop-Location
}
exit $code
