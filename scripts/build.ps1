param([string]$OpenSsl = 'openssl', [string]$NpmCli, [string]$NodeExe = 'node')
$ErrorActionPreference = 'Stop'
$project = Split-Path $PSScriptRoot -Parent
& "$PSScriptRoot/setup-sdk.ps1"
& "$PSScriptRoot/setup-signing.ps1" -OpenSsl $OpenSsl
& "$project/gradlew.bat" -p $project :android:assembleRelease
if ($LASTEXITCODE) { throw 'Android build failed.' }

function Invoke-Npm {
    if ($NpmCli) { & $NodeExe $NpmCli @args }
    else { & npm.cmd @args }
    if ($LASTEXITCODE) { throw "npm failed: $args" }
}

if (!(Test-Path "$project/vela/node_modules/aiot-toolkit")) {
    Push-Location "$project/vela"
    try { Invoke-Npm ci --no-audit --no-fund } finally { Pop-Location }
}

$sdkRoot = $env:ANDROID_HOME
if (!$sdkRoot) { $sdkRoot = $env:ANDROID_SDK_ROOT }
if (!$sdkRoot) { $sdkRoot = "$env:LOCALAPPDATA/Android/Sdk" }
$signer = Join-Path $sdkRoot 'build-tools/36.0.0/apksigner.bat'
$apkFolder = "$project/android/build/outputs/apk/release"
$apkMetadata = Get-Content -Raw -Encoding UTF8 -LiteralPath "$apkFolder/output-metadata.json" | ConvertFrom-Json
$apkVersion = $apkMetadata.elements[0].versionName
$apk = Join-Path $apkFolder $apkMetadata.elements[0].outputFile
$apkInfo = & $signer verify --print-certs $apk
if ($LASTEXITCODE) { throw 'APK signature verification failed.' }
$apkMatch = [regex]::Match(($apkInfo -join [Environment]::NewLine), 'certificate SHA-256 digest: ([a-fA-F0-9]{64})')
if (!$apkMatch.Success) { throw 'No APK signer fingerprint was found.' }
$fingerprint = $apkMatch.Groups[1].Value.ToLowerInvariant()

# Single universal Vela RPK (auto-adapts across round, rect, compact, pill screens); must match APK cert.
& $NodeExe "$PSScriptRoot/build-watch.mjs" --expect $fingerprint
if ($LASTEXITCODE) { throw 'The watch build failed or an RPK signer does not match the APK.' }

$manifest = Get-Content -Raw -Encoding UTF8 -LiteralPath "$project/vela/src/manifest.json" | ConvertFrom-Json
$version = $manifest.versionName
$out = Join-Path $project 'deliverables'
New-Item -ItemType Directory -Force $out | Out-Null
$apkName = "LaiYingDe-Android-$apkVersion.apk"
Copy-Item -LiteralPath $apk -Destination "$out/$apkName"
$rpks = Get-ChildItem "$project/vela/dist/LaiYingDe-Vela-$version-*.rpk"
$rpks | Copy-Item -Destination $out
$hashes = Get-FileHash (@("$out/$apkName") + ($rpks | ForEach-Object { Join-Path $out $_.Name }))
$lines = $hashes | ForEach-Object { $_.Hash.ToLowerInvariant() + '  ' + (Split-Path $_.Path -Leaf) }
$lines | Set-Content -Encoding ascii "$out/SHA256SUMS.txt"
Write-Output "Shared certificate SHA-256: $fingerprint"
Get-Content "$out/SHA256SUMS.txt"
