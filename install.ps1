<#
.SYNOPSIS
  Install (copy) the dt-report-kit skill into one or more agent skill folders.
.PARAMETER Target
  vscode  -> $HOME\.agents\skills\dt-report-kit       (VS Code Copilot, Copilot CLI, most agents)
  claude  -> $HOME\.claude\skills\dt-report-kit       (Claude Code)
  codex   -> $HOME\.codex\skills\dt-report-kit        (OpenAI Codex CLI)
  repo    -> .\.github\skills\dt-report-kit           (repo-scoped, current directory)
  all     -> vscode + claude + codex
.PARAMETER Link
  Create a directory junction to this checkout instead of copying (for kit development).
.EXAMPLE
  .\install.ps1                      # vscode
  .\install.ps1 -Target all
  .\install.ps1 -Target repo -Path C:\src\my-project
#>
[CmdletBinding()]
param(
    [ValidateSet('vscode', 'claude', 'codex', 'repo', 'all')] [string[]] $Target = @('vscode'),
    [string] $Path = (Get-Location).Path,
    [switch] $Link,
    [switch] $Uninstall
)
$ErrorActionPreference = 'Stop'
$src = Join-Path $PSScriptRoot 'skills\dt-report-kit'
if (-not (Test-Path (Join-Path $src 'SKILL.md'))) { throw "skill source not found at $src" }

$map = @{
    vscode = Join-Path $HOME '.agents\skills\dt-report-kit'
    claude = Join-Path $HOME '.claude\skills\dt-report-kit'
    codex  = Join-Path $HOME '.codex\skills\dt-report-kit'
    repo   = Join-Path $Path '.github\skills\dt-report-kit'
}
if ($Target -contains 'all') { $Target = 'vscode', 'claude', 'codex' }

foreach ($t in $Target) {
    $dest = $map[$t]
    if (Test-Path $dest) { Remove-Item -LiteralPath $dest -Recurse -Force }
    if ($Uninstall) { Write-Host "removed  $dest"; continue }
    New-Item -ItemType Directory -Force (Split-Path $dest) | Out-Null
    if ($Link) { New-Item -ItemType Junction -Path $dest -Target $src | Out-Null; Write-Host "linked   $dest -> $src" }
    else {
        Copy-Item -LiteralPath $src -Destination $dest -Recurse
        Get-ChildItem $dest -Recurse -Directory -Filter __pycache__ | Remove-Item -Recurse -Force
        Write-Host "installed $dest"
    }
}
if (-not $Uninstall) { Write-Host "`nNext: open your agent and ask e.g. 'adopt the DT report kit golden format in this repo'. Step-by-step: ADOPTING.md" }
