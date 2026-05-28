# report.md 已写好 → build-tex → build-pdf
param(
    [Parameter(Mandatory = $true)]
    [string]$PackageDir
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
Set-Location $root
$pkg = Resolve-Path $PackageDir
python -m article_scholar.cli build-tex $pkg
python -m article_scholar.cli build-pdf $pkg
