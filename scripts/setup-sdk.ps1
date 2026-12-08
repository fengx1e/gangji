$ErrorActionPreference = 'Stop'
$project = Split-Path $PSScriptRoot -Parent
$url = 'https://cdn.cnbj3-fusion.fds.api.mi-img.com/quickapp-vela/interconnect_dev_test_demo.zip'
$expected = '9C40FD1C5409BB948523D503AF71E2978AE522C35636AFE7D64F474C0F6BC195'
$sdk = Join-Path $project 'android/libs/xms-wearable-lib_1.4_release.aar'
if ((Test-Path $sdk) -and (Get-FileHash $sdk).Hash -eq $expected) { Get-FileHash $sdk; return }
$temp = New-TemporaryFile
try {
    Invoke-WebRequest -Uri $url -OutFile $temp.FullName
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    $archive = [IO.Compression.ZipFile]::OpenRead($temp.FullName)
    try {
        $entry = $archive.GetEntry('interconnect_dev_test_demo/libs/xms-wearable-lib_1.4_release.aar')
        if (!$entry) { throw 'The official archive does not contain XMS Wearable 1.4.' }
        New-Item -ItemType Directory -Force (Split-Path $sdk) | Out-Null
        [IO.Compression.ZipFileExtensions]::ExtractToFile($entry, $sdk, $true)
    } finally { $archive.Dispose() }
    if ((Get-FileHash $sdk).Hash -ne $expected) {
        Remove-Item -LiteralPath $sdk
        throw 'The SDK hash does not match the pinned Xiaomi Wearable 1.4 SDK.'
    }
    Get-FileHash $sdk
} finally { Remove-Item -LiteralPath $temp.FullName }
