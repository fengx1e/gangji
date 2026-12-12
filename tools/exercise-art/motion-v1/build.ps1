[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$BodyDir,
    [Parameter(Mandatory)][string]$OutDir,
    [string]$Regions,
    [string]$Blender = "blender",
    [string]$Python = "python"
)
$ErrorActionPreference = "Stop"
$BodyDir = (Resolve-Path -LiteralPath $BodyDir).Path
$OutDir = [System.IO.Path]::GetFullPath($OutDir, (Get-Location).Path)
if (-not (Test-Path -LiteralPath (Join-Path $BodyDir "body_v3_study.blend"))) {
    throw "BodyDir must contain the packed Cycles Body V3 study."
}
foreach ($tool in @($Blender, $Python, "ffmpeg", "ffprobe")) {
    Get-Command $tool -ErrorAction Stop | Out-Null
}
$extra = @()
if ($Regions) { $extra = @("--regions", (Resolve-Path -LiteralPath $Regions).Path) }
& $Blender -b --factory-startup --python-exit-code 1 --python "$PSScriptRoot/pulldown.py" -- --source $BodyDir --out $OutDir @extra
if ($LASTEXITCODE) { throw "Motion build or geometry check failed. Inspect qa-report.json." }
& $Blender -b --factory-startup --python-exit-code 1 --python "$PSScriptRoot/render_motion.py" -- --out $OutDir
if ($LASTEXITCODE) { throw "Blender rendering failed." }
& $Python "$PSScriptRoot/deliver.py" --out $OutDir
if ($LASTEXITCODE) { throw "Media export or decoding check failed." }
