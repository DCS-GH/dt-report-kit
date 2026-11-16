<#
.SYNOPSIS
  Bring a project to the dt-report-kit golden format (wrapper around skills/dt-report-kit/assets/scripts/dtkit.py).
.EXAMPLE
  .\adopt.ps1 init    C:\src\my-repo                          # new repo: docs root = repo root
  .\adopt.ps1 init    C:\src\my-repo\docs\architecture -Name "My project" -Author "Jane Doe"
  .\adopt.ps1 upgrade C:\src\my-repo -DryRun                  # older / hand-copied kit: see what would change
  .\adopt.ps1 verify  C:\src\my-repo                          # exit 1 if the project drifted from the golden format
.NOTES
  Step-by-step guide: ADOPTING.md.
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory, Position = 0)] [ValidateSet('init', 'upgrade', 'verify')] [string] $Command,
    [Parameter(Position = 1)] [string] $Root = (Get-Location).Path,
    [string] $Name, [string] $Subtitle, [string] $Org, [string] $Author, [string] $Classification,
    [switch] $DryRun
)
$ErrorActionPreference = 'Stop'
$py = if ($env:PYTHON) { $env:PYTHON } elseif (Get-Command python -ErrorAction SilentlyContinue) { 'python' } else { 'python3' }
$a = @($Command, $Root)
foreach ($k in 'Name', 'Subtitle', 'Org', 'Author', 'Classification') { $v = Get-Variable $k -ValueOnly; if ($v) { $a += "--$($k.ToLower())", $v } }
if ($DryRun) { $a += '--dry-run' }
& $py (Join-Path $PSScriptRoot 'skills\dt-report-kit\assets\scripts\dtkit.py') @a
exit $LASTEXITCODE
