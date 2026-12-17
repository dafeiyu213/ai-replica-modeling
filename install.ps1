# Install / update the AI 复刻建模 skill on Windows.
#
# Usage:
#   powershell -ExecutionPolicy Bypass -File install.ps1
#   powershell -ExecutionPolicy Bypass -File install.ps1 -Claude
#   powershell -ExecutionPolicy Bypass -File install.ps1 -Dir "D:\skills"
#
# Safe by design: never deletes anything; re-running updates in place.

param(
    [string]$Dir,
    [switch]$Claude
)

$ErrorActionPreference = "Stop"

$RepoUrl = "https://github.com/dafeiyu213/ai-replica-modeling.git"
$SkillName = "reference-image-reconstruction"

if ($Dir) {
    $Base = $Dir
} elseif ($Claude) {
    $Base = Join-Path $env:USERPROFILE ".claude\skills"
} else {
    $Base = Join-Path $env:USERPROFILE ".workbuddy\skills"
}

$Target = Join-Path $Base $SkillName

if (Test-Path (Join-Path $Target ".git")) {
    Write-Host "updating existing install: $Target"
    git -C $Target -c http.sslBackend=openssl -c http.version=HTTP/1.1 pull --ff-only
    if ($LASTEXITCODE -ne 0) {
        Write-Host "pull failed, keeping current copy (nothing deleted)" -ForegroundColor Yellow
        exit 1
    }
} elseif ((Test-Path $Target) -and ((Get-ChildItem -Force $Target | Measure-Object).Count -gt 0)) {
    Write-Host "refuse: $Target exists and is not a git checkout" -ForegroundColor Red
    Write-Host "move it away first, or use -Dir to install elsewhere"
    exit 1
} else {
    New-Item -ItemType Directory -Force -Path $Base | Out-Null
    Write-Host "cloning into $Target"
    $ok = $false
    for ($i = 1; $i -le 3; $i++) {
        git -c http.sslBackend=openssl -c http.version=HTTP/1.1 clone --depth 1 $RepoUrl $Target
        if (Test-Path (Join-Path $Target "SKILL.md")) { $ok = $true; break }
        Write-Host "clone attempt $i failed, retrying..." -ForegroundColor Yellow
        Start-Sleep -Seconds 2
    }
    if (-not $ok) {
        Write-Host "clone failed after 3 attempts" -ForegroundColor Red
        exit 1
    }
}

$SkillMd = Join-Path $Target "SKILL.md"
if (-not (Test-Path $SkillMd)) {
    Write-Host "install incomplete: SKILL.md missing" -ForegroundColor Red
    exit 1
}

$Python = $null
foreach ($candidate in @("python3", "python", "py")) {
    if (Get-Command $candidate -ErrorAction SilentlyContinue) { $Python = $candidate; break }
}
if ($Python) {
    & $Python (Join-Path $Target "scripts\validate_skill.py") $Target
    if ($LASTEXITCODE -ne 0) {
        Write-Host "validation failed: $Target" -ForegroundColor Red
        exit 1
    }
} else {
    Write-Host "python not found, skipped validation" -ForegroundColor Yellow
}

Write-Host ""
Write-Host "installed: $Target" -ForegroundColor Green
Write-Host "next:"
Write-Host "  1. restart the session (skills load at startup)"
Write-Host "  2. ask something like: 按参考图还原这个建筑"
Write-Host ""
Write-Host "workspace bootstrap:"
Write-Host "  python `"$Target\scripts\init_project.py`" .\my-project --name demo --kind building --unit m"
