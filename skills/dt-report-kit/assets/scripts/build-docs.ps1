<#
.SYNOPSIS
  dt-report-kit entry point (native PowerShell, no WSL): build every .md -> .html + .docx triplet, the plain-language
  guide and the portal, then run the consistency checks.
.EXAMPLE
  .\scripts\build-docs.ps1                       full build + checks
  .\scripts\build-docs.ps1 reports\x.md          rebuild the given files only (no checks)
  .\scripts\build-docs.ps1 -Check                checks only
.NOTES
  Requires: pandoc >= 3 on PATH (or $env:PANDOC_DIR), python (3.9+) + pyyaml. Design system vendored by scripts/fetch_scale.py.
  Reports with ```mermaid fences additionally need mermaid-cli (npm i -g @mermaid-js/mermaid-cli, or set $env:MMDC).
#>
[CmdletBinding()]
param(
    [Parameter(ValueFromRemainingArguments)] [string[]] $Files,
    [switch] $Check
)
$ErrorActionPreference = 'Stop'
Set-Location (Join-Path $PSScriptRoot '..')
if ($env:PANDOC_DIR) { $env:PATH = "$env:PANDOC_DIR$([IO.Path]::PathSeparator)$env:PATH" }

$py = if ($env:PYTHON) { $env:PYTHON } elseif (Get-Command python -ErrorAction SilentlyContinue) { 'python' } elseif (Get-Command python3 -ErrorAction SilentlyContinue) { 'python3' } else { throw 'python not found on PATH' }
if (-not (Get-Command pandoc -ErrorAction SilentlyContinue)) { throw 'pandoc not on PATH (set PANDOC_DIR or install pandoc >= 3: winget install JohnMacFarlane.Pandoc)' }

$assets = & $py -c 'import yaml; print(yaml.safe_load(open("reports/publish.yaml"))["reports"].get("assets_dir","reports/assets"))'
if ($LASTEXITCODE) { throw 'cannot read reports/publish.yaml (is pyyaml installed? pip install pyyaml)' }
if (-not (Test-Path "$assets/scale/dist/scale-components.css")) { throw "Scale assets missing - run: $py scripts/fetch_scale.py" }
if (-not (Test-Path "$assets/dt-reference.docx")) { throw "$assets/dt-reference.docx missing - copy report-assets/ from the dt-report-kit skill" }
if (-not (Test-Path "$assets/brand/favicon")) { throw "$assets/brand/ missing - copy report-assets/brand/ from the dt-report-kit skill" }
if (-not (Test-Path 'scripts/filters/mermaid.lua')) { throw 'scripts/filters/mermaid.lua missing - copy scripts/ from the dt-report-kit skill' }
if (-not $env:MMDC -and -not (Get-Command mmdc -ErrorAction SilentlyContinue) -and (Get-Command npx -ErrorAction SilentlyContinue)) { $env:MMDC = 'npx -y @mermaid-js/mermaid-cli' }

if ($Check) { & $py scripts/publish.py --check }
elseif ($Files) { & $py scripts/publish.py --only @($Files | ForEach-Object { $_ -replace '\\', '/' }) }
else { & $py scripts/publish.py }
exit $LASTEXITCODE
