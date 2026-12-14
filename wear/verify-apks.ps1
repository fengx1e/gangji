param([Parameter(Mandatory=$true)][ValidatePattern('^[A-Fa-f0-9]{64}$')][string]$ExpectedSha256)
$ErrorActionPreference='Stop'
$tools=Join-Path $env:ANDROID_HOME 'build-tools/36.0.0'
function Confirm-WristPackage([string]$Apk,[string]$Package,[string]$Asset) {
    $result=& "$tools/apksigner.bat" verify --verbose --print-certs $Apk
    if($LASTEXITCODE){ throw "Invalid APK signature on $Apk" }
    $signers=[regex]::Matches(($result -join "`n"),'Signer #\d+ certificate SHA-256 digest: ([0-9a-fA-F]{64})')
    if($signers.Count -ne 1 -or $signers[0].Groups[1].Value -ne $ExpectedSha256){throw "Signer mismatch on $Apk"}
    $info=& "$tools/aapt.exe" dump badging $Apk
    if($LASTEXITCODE -or !$info[0].StartsWith("package: name='$Package' ")){throw "Unexpected ID on $Apk"}
    foreach($item in @("launchable-activity:","android.permission.BLUETOOTH_CONNECT","android.permission.BLUETOOTH'")){
        if(!($info -match [regex]::Escape($item))){throw "Missing $item on $Apk"}
    }
    if($info -match '^application-debuggable'){throw "Debug build $Apk"}
    $entries=& "$tools/aapt.exe" list $Apk
    if($LASTEXITCODE -or $entries -notcontains $Asset){throw "Missing $Asset"}
    Write-Output "PASS $($info[0])"
}
Push-Location (Split-Path $PSScriptRoot -Parent)
try {
    Confirm-WristPackage 'android/build/outputs/apk/release/android-release.apk' 'com.strengthvela.training' 'assets/phone.js'
    Confirm-WristPackage 'wear/android/watch/build/outputs/apk/release/wrist-release.apk' 'com.strengthvela.wrist' 'assets/index.html'
    Write-Output "Both APKs verified against $ExpectedSha256"
} finally { Pop-Location }
