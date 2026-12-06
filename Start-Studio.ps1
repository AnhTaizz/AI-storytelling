<#! Run from any directory. Database creation is always explicit. #>
[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][string]$Database,
    [string]$Python,
    [ValidateRange(1,65535)][int]$Port = 8766,
    [switch]$Create
)
$ErrorActionPreference = 'Stop'
$studioRoot = $PSScriptRoot
$studioDatabase = [IO.Path]::GetFullPath($Database)
if ($Create -and (Test-Path -LiteralPath $studioDatabase)) { throw 'Thư viện đã tồn tại. Bỏ -Create để mở; không ghi đè.' }
if (-not $Create -and -not (Test-Path -LiteralPath $studioDatabase -PathType Leaf)) {
    throw 'Không tìm thấy thư viện. Kiểm tra -Database hoặc dùng -Create để tạo thư viện mới.'
}
if (-not $Python) {
    $Python = $env:WORKSPACE_PYTHON
    if (-not $Python) {
        foreach ($studioCandidate in @("$studioRoot/.venv/Scripts/python.exe", "$studioRoot/.local/m7-qa-venv/Scripts/python.exe")) {
            if (Test-Path -LiteralPath $studioCandidate -PathType Leaf) { $Python = $studioCandidate; break }
        }
    }
    if (-not $Python) { $Python = (Get-Command python -ErrorAction Stop).Source }
}
$studioArgs = @('-m','tools.script_workspace.server','--database',$studioDatabase,'--port',[string]$Port)
if ($Create) { $studioArgs += '--create' }
Write-Host "AI Storytelling Studio · $studioDatabase"
Write-Host "Mở http://127.0.0.1:$Port/ · Ctrl+C để dừng. Không tự nâng cấp thư viện."
Push-Location -LiteralPath $studioRoot
try { & $Python @studioArgs; $studioExit = $LASTEXITCODE }
finally { Pop-Location }
exit $studioExit
