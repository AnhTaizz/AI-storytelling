<#!
Start-P1Pilot.ps1 — Isolated offline P1-02 Studio pilot launcher (Windows PowerShell 5.1).
Defaults DB outside repo worktrees, verifies pilot ownership marker, refuses production DB,
refuses repo-worktree DB paths and symlink/reparse ancestors, passes --pilot, checks live
HTTP readiness (/api/studio_info -> pilot_enabled=true), and writes JSON PID metadata.
!#>
[CmdletBinding()]
param(
    [string]$Database,
    [string]$Python,
    [ValidateRange(1024, 65535)][int]$Port = 8776,
    [string]$PidFile,
    [switch]$Background,
    [int]$ReadinessTimeoutSec = 15
)
$ErrorActionPreference = 'Stop'
$repoRoot = [IO.Path]::GetFullPath($PSScriptRoot)

if (-not $Database) {
    $localApp = if ($env:LOCALAPPDATA) { $env:LOCALAPPDATA } else { [IO.Path]::GetTempPath() }
    $Database = Join-Path $localApp "AI-Storytelling-P1-Pilot\user_pilot\pilot_library.sqlite3"
}
$dbFull = if ([IO.Path]::IsPathRooted($Database)) { [IO.Path]::GetFullPath($Database) } else { [IO.Path]::GetFullPath((Join-Path $repoRoot $Database)) }
$dbDir = Split-Path -Parent $dbFull

if (-not $PidFile) {
    $PidFile = Join-Path $dbDir "pilot_server.pid.json"
}
$pidFull = if ([IO.Path]::IsPathRooted($PidFile)) { [IO.Path]::GetFullPath($PidFile) } else { [IO.Path]::GetFullPath((Join-Path $repoRoot $PidFile)) }

# 1. Strictly refuse real production Studio database path
$prodDb = [IO.Path]::GetFullPath((Join-Path $repoRoot ".local\script_workspace\library.sqlite3"))
if ($dbFull.Equals($prodDb, [StringComparison]::OrdinalIgnoreCase)) {
    throw "REFUSED: Cannot launch P1 pilot against production Studio database: $prodDb"
}

# 2. Strictly refuse database inside repository worktree
$repoPrefix = $repoRoot.TrimEnd('\') + '\'
if ($dbFull.StartsWith($repoPrefix, [StringComparison]::OrdinalIgnoreCase)) {
    throw "REFUSED: Pilot database must live outside repository worktree ($repoRoot): $dbFull"
}

# 3. Refuse symlink/reparse-point on DB file or any existing ancestor directory
$cursor = $dbFull
while ($cursor) {
    if (Test-Path -LiteralPath $cursor) {
        $item = Get-Item -LiteralPath $cursor -Force
        if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) {
            throw "REFUSED: Symlink/reparse-point path is not allowed: $cursor"
        }
    }
    $parent = Split-Path -Parent $cursor
    if (-not $parent -or $parent -eq $cursor) { break }
    $cursor = $parent
}

# 4. Pilot ownership marker check (refuse opening an existing non-pilot DB)
$markerPath = Join-Path $dbDir ".p1_pilot_marker.json"
if (-not (Test-Path -LiteralPath $dbDir)) {
    New-Item -ItemType Directory -Path $dbDir -Force | Out-Null
}
if (Test-Path -LiteralPath $dbFull -PathType Leaf) {
    if (-not (Test-Path -LiteralPath $markerPath -PathType Leaf)) {
        throw "REFUSED: Existing database lacks .p1_pilot_marker.json ownership marker: $dbFull"
    }
    $markerObj = Get-Content -LiteralPath $markerPath -Raw | ConvertFrom-Json
    if ($markerObj.owner -ne 'p1_pilot') {
        throw "REFUSED: Invalid pilot marker owner in $markerPath"
    }
} else {
    $markerPayload = @{
        owner = 'p1_pilot'
        created_at = (Get-Date).ToUniversalTime().ToString('o')
        database = $dbFull
    } | ConvertTo-Json -Depth 3
    Set-Content -LiteralPath $markerPath -Value $markerPayload -Encoding UTF8
}

# 5. Check localhost port availability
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

$argsList = @('-m', 'tools.script_workspace.server', '--database', $dbFull, '--port', [string]$Port, '--pilot')
if (-not (Test-Path -LiteralPath $dbFull -PathType Leaf)) { $argsList += '--create' }

Write-Host "AI-Storytelling P1-02 Isolated Studio Pilot"
Write-Host "  DB : $dbFull"
Write-Host "  URL: http://127.0.0.1:$Port/"

if ($Background) {
    $pidDir = Split-Path -Parent $pidFull
    if (-not (Test-Path -LiteralPath $pidDir)) { New-Item -ItemType Directory -Path $pidDir -Force | Out-Null }
    $proc = Start-Process -FilePath $Python -ArgumentList $argsList -WorkingDirectory $repoRoot -PassThru -WindowStyle Hidden
    $startTicks = $proc.StartTime.ToUniversalTime().Ticks
    $instanceId = [guid]::NewGuid().ToString('N')

    # Wait for live HTTP readiness confirming pilot_enabled=true
    $ready = $false
    $deadline = (Get-Date).AddSeconds($ReadinessTimeoutSec)
    while ((Get-Date) -lt $deadline) {
        if ($proc.HasExited) {
            throw "Pilot server exited prematurely with code $($proc.ExitCode)."
        }
        try {
            $resp = Invoke-RestMethod -Uri "http://127.0.0.1:$Port/api/studio_info" -TimeoutSec 2
            if ($resp.pilot_enabled -eq $true) {
                $ready = $true
                break
            }
        } catch {
            Start-Sleep -Milliseconds 250
        }
    }
    if (-not $ready) {
        try { Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue } catch {}
        throw "Pilot server did not become ready at http://127.0.0.1:$Port/api/studio_info within ${ReadinessTimeoutSec}s."
    }

    $pidPayload = @{
        pid = $proc.Id
        start_time_ticks = $startTicks
        port = $Port
        database = $dbFull
        instance_id = $instanceId
    } | ConvertTo-Json -Depth 3
    Set-Content -LiteralPath $pidFull -Value $pidPayload -Encoding UTF8
    Write-Host "  PID: $($proc.Id) (ready; metadata saved to $pidFull)"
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
