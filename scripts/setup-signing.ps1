param([string]$OpenSsl = 'openssl')
$ErrorActionPreference = 'Stop'
$project = Split-Path $PSScriptRoot -Parent
$keys = Join-Path $project '.keys'
$password = $env:STRENGTH_VELA_KEY_PASSWORD
if (!$password) { $password = 'strength-vela-local-test' }
$env:STRENGTH_VELA_SIGNING_EXPORT = $password
try {
    New-Item -ItemType Directory -Force $keys | Out-Null
    $p12 = Join-Path $keys 'training.p12'
    $cert = Join-Path $keys 'certificate.pem'
    $key = Join-Path $keys 'private.pem'
    if (!(Test-Path $p12)) {
        & $OpenSsl req -new -newkey rsa:2048 -x509 -sha256 -nodes -days 3650 -subj '/CN=Strength Vela Local Test' -keyout $key -out $cert
        if ($LASTEXITCODE) { throw 'Certificate generation failed.' }
        & $OpenSsl pkcs12 -export -name training -inkey $key -in $cert -out $p12 -passout env:STRENGTH_VELA_SIGNING_EXPORT
        if ($LASTEXITCODE) { throw 'PKCS12 export failed.' }
    }
    & $OpenSsl pkcs12 -in $p12 -clcerts -nokeys -passin env:STRENGTH_VELA_SIGNING_EXPORT -out "$keys/cert-export.pem"
    if ($LASTEXITCODE) { throw 'Could not read the signing certificate.' }
    & $OpenSsl x509 -in "$keys/cert-export.pem" -out $cert
    if ($LASTEXITCODE) { throw 'Could not export certificate.pem.' }
    & $OpenSsl pkcs12 -in $p12 -nocerts -nodes -passin env:STRENGTH_VELA_SIGNING_EXPORT -out "$keys/key-export.pem"
    if ($LASTEXITCODE) { throw 'Could not read the signing key.' }
    & $OpenSsl pkey -in "$keys/key-export.pem" -out $key
    if ($LASTEXITCODE) { throw 'Could not export private.pem.' }
    foreach ($variant in 'debug','release') {
        $sign = Join-Path $project "vela/sign/$variant"
        New-Item -ItemType Directory -Force $sign | Out-Null
        Copy-Item -LiteralPath $key,$cert -Destination $sign
    }
    & $OpenSsl x509 -in $cert -noout -fingerprint -sha256
} finally {
    Remove-Item -LiteralPath "$keys/key-export.pem","$keys/cert-export.pem" -ErrorAction SilentlyContinue
    Remove-Item Env:STRENGTH_VELA_SIGNING_EXPORT -ErrorAction SilentlyContinue
}
