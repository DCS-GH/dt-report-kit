<#
Smoke test (PowerShell, no WSL): scaffold a throw-away project from the skill, build with build-docs.ps1, assert markup,
assert an orphan report fails.
  pwsh tests/smoke-test.ps1 [-Scale <existing reports/assets/scale dir>] [-Keep]
#>
[CmdletBinding()]
param([string] $Scale, [switch] $Keep)
$ErrorActionPreference = 'Stop'
$py = if ($env:PYTHON) { $env:PYTHON } elseif (Get-Command python -ErrorAction SilentlyContinue) { 'python' } else { 'python3' }
$out = Join-Path $PSScriptRoot '.out\pwsh'
$args_ = @($out); if ($Scale) { $args_ += '--scale', (Resolve-Path $Scale).Path }
& $py (Join-Path $PSScriptRoot 'smoke_fixture.py') @args_; if ($LASTEXITCODE) { throw 'fixture failed' }
Push-Location $out
try {
    if (-not (Test-Path 'reports/assets/scale')) { & $py scripts/fetch_scale.py; if ($LASTEXITCODE) { throw 'fetch_scale failed' } }
    elseif (-not (Test-Path 'reports/assets/mermaid/mermaid.min.js')) { & $py scripts/fetch_scale.py --mermaid-only; if ($LASTEXITCODE) { throw 'fetch_scale --mermaid-only failed' } }
    $log = & .\scripts\build-docs.ps1 2>&1 | Out-String
    if ($LASTEXITCODE) { Write-Host $log; throw 'SMOKE FAIL: build exited non-zero' }
    ($log -split "`n" | Select-Object -Last 6) -join "`n" | Write-Host
    if ($log -notmatch '(?m)^build OK\s*$') { throw "SMOKE FAIL: no 'build OK'" }
    & $py (Join-Path $PSScriptRoot 'smoke_assert.py'); if ($LASTEXITCODE) { throw 'markup assertions failed' }
    & $py (Join-Path $PSScriptRoot 'golden.py'); if ($LASTEXITCODE) { throw 'golden look check failed' }
    $dtkit = Join-Path $PSScriptRoot '..\skills\dt-report-kit\assets\scripts\dtkit.py'
    & $py $dtkit manifest --check; if ($LASTEXITCODE) { throw 'kit manifest stale' }
    & $py $dtkit verify .; if ($LASTEXITCODE) { throw 'dtkit verify failed on a fresh project' }
    Add-Content reports/assets/portal.css '/* local drift */'
    $null = & $py scripts/dtkit.py verify .; if (-not $LASTEXITCODE) { throw 'SMOKE FAIL: verify passed with a drifted kit file' }
    & $py $dtkit upgrade .; if ($LASTEXITCODE) { throw 'dtkit upgrade failed' }
    & $py $dtkit verify .; if ($LASTEXITCODE) { throw 'verify failed after upgrade' }
    Write-Host 'drifted kit file detected and repaired by upgrade'
    Set-Content -NoNewline -Encoding utf8 reports/orphan.md "---`ntitle: `"x`"`ndate: 2026-01-15`nauthor: `"a`"`nclassification: `"Internal`"`n---`n`n# x`n"
    $null = & .\scripts\build-docs.ps1 2>&1
    if (-not $LASTEXITCODE) { throw 'SMOKE FAIL: build passed with an orphan report' }
    Write-Host 'orphan report correctly fails the build'
}
finally { Pop-Location }
if (-not $Keep) { Remove-Item -LiteralPath $out -Recurse -Force }
Write-Host 'SMOKE OK'
