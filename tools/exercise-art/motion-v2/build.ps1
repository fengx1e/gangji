[CmdletBinding(DefaultParameterSetName = "Single")]
param(
    [Parameter(Mandatory, ParameterSetName = "Single")][string]$Key,
    [Parameter(Mandatory, ParameterSetName = "Batch")][int]$Batch,
    [Parameter(Mandatory)][string]$DataDir,
    [Parameter(Mandatory)][string]$BodyDir,
    [Parameter(Mandatory)][string]$OutDir,
    [string]$Blender = "blender",
    [string]$Python = "python",
    [switch]$CheckOnly
)

$ErrorActionPreference = "Stop"
$DataDir = (Resolve-Path -LiteralPath $DataDir).Path
$BodyDir = (Resolve-Path -LiteralPath $BodyDir).Path
$OutDir = [System.IO.Path]::GetFullPath($OutDir, (Get-Location).Path)
$selectors = if ($PSCmdlet.ParameterSetName -eq "Batch") { @("--batch", "$Batch") } else { @("--key", $Key) }
[string[]]$flag = if ($CheckOnly) { @("--check-only") } else { @() }

& $Python -I "$PSScriptRoot/build.py" @selectors --data $DataDir --body $BodyDir --out $OutDir --blender $Blender @flag
if ($LASTEXITCODE -ne 0) { throw "Motion build ended with errors. See the output reports." }
