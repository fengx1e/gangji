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

Push-Location "$project/vela"
try {
    if (!(Test-Path "$project/vela/node_modules/.bin/aiot")) {
        Invoke-Npm ci --no-audit --no-fund
    }
    Invoke-Npm run build
} finally { Pop-Location }

$sdkRoot = $env:ANDROID_HOME
if (!$sdkRoot) { $sdkRoot = $env:ANDROID_SDK_ROOT }
if (!$sdkRoot) { $sdkRoot = "$env:LOCALAPPDATA/Android/Sdk" }
$signer = Join-Path $sdkRoot 'build-tools/36.0.0/apksigner.bat'
$apkFolder = "$project/android/build/outputs/apk/release"
$apkMetadata = Get-Content -Raw -LiteralPath "$apkFolder/output-metadata.json" | ConvertFrom-Json
$apkVersion = $apkMetadata.elements[0].versionName
$apk = Join-Path $apkFolder $apkMetadata.elements[0].outputFile
$manifest = Get-Content -Raw -LiteralPath "$project/vela/src/manifest.json" | ConvertFrom-Json
$version = $manifest.versionName
$rpk = "$project/vela/dist/$($manifest.package).release.$version.rpk"
$apkInfo = & $signer verify --print-certs $apk
if ($LASTEXITCODE) { throw 'APK signature verification failed.' }
$apkMatch = [regex]::Match(($apkInfo -join [Environment]::NewLine), 'certificate SHA-256 digest: ([a-fA-F0-9]{64})')
if (!$apkMatch.Success) { throw 'No APK signer fingerprint was found.' }
$rpkFingerprint = & $NodeExe "$PSScriptRoot/check-rpk.mjs" $rpk
if ($LASTEXITCODE -or $apkMatch.Groups[1].Value -ne $rpkFingerprint) {
    throw 'The RPK signature is invalid or the signer does not match the APK.'
}
$out = Join-Path $project 'deliverables'
New-Item -ItemType Directory -Force $out | Out-Null
$apkName = "StrengthVela-$apkVersion.apk"
Copy-Item -LiteralPath $apk -Destination "$out/$apkName"
Copy-Item -LiteralPath $rpk -Destination "$out/StrengthVela-$version.rpk"
$hashes = Get-FileHash "$out/$apkName","$out/StrengthVela-$version.rpk"
$lines = $hashes | ForEach-Object { $_.Hash.ToLowerInvariant() + '  ' + (Split-Path $_.Path -Leaf) }
$lines | Set-Content -Encoding ascii "$out/SHA256SUMS.txt"
Write-Output "Shared certificate SHA-256: $rpkFingerprint"
Get-Content "$out/SHA256SUMS.txt"
