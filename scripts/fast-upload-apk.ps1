param(
    [Parameter(Mandatory = $true)][string]$BaseApk,
    [Parameter(Mandatory = $true)][string]$TargetApk,
    [Parameter(Mandatory = $true)][string]$ReleaseId,
    [Parameter(Mandatory = $true)][string]$BaseTag,
    [string]$BaseAsset,
    [string]$Repo = 'fengx1e/laiyingde',
    [string]$Proxy = ''
)
$ErrorActionPreference = 'Stop'
$project = Split-Path $PSScriptRoot -Parent
$BaseApk = (Resolve-Path -LiteralPath $BaseApk).Path
$TargetApk = (Resolve-Path -LiteralPath $TargetApk).Path
$targetName = Split-Path $TargetApk -Leaf
if (-not $BaseAsset) { $BaseAsset = Split-Path $BaseApk -Leaf }

$targetSize = (Get-Item -LiteralPath $TargetApk).Length
$targetSha = (Get-FileHash -Algorithm SHA256 -LiteralPath $TargetApk).Hash.ToLowerInvariant()
Write-Output "Target: $targetName ($targetSize bytes) sha256:$targetSha"

$tmpDir = Join-Path ([System.IO.Path]::GetTempPath()) ("lyd-fast-upload-" + [guid]::NewGuid().ToString("N"))
New-Item -ItemType Directory -Force $tmpDir | Out-Null
try {
    Write-Output "Building LYD1 delta from $BaseApk..."
    & python "$project\scripts\apk_delta.py" $TargetApk $BaseApk --out $tmpDir
    if ($LASTEXITCODE) { throw "apk_delta.py failed" }
    $patchFile = Get-ChildItem -LiteralPath $tmpDir -Filter "*.lyd" | Select-Object -First 1
    if (-not $patchFile) { throw "No .lyd patch generated" }
    Write-Output ("Patch ready: {0} ({1:n2} MiB / {2} bytes)" -f $patchFile.Name, ($patchFile.Length / 1MB), $patchFile.Length)

    if ($Proxy) {
        $env:HTTP_PROXY = $Proxy
        $env:HTTPS_PROXY = $Proxy
    }
    $cred = ("protocol=https`nhost=github.com`n" | git credential fill) -join "`n"
    if (-not ($cred -match "password=([^\r\n]+)")) { throw "No GitHub token from git credential manager" }
    $tok = $matches[1]
    $headers = @{
        "Authorization" = "Bearer $tok"
        "Accept"        = "application/vnd.github+json"
        "User-Agent"    = "laiyingde-fast-upload"
    }

    $draft = Invoke-RestMethod -Uri "https://api.github.com/repos/$Repo/releases/$ReleaseId" -Headers $headers
    if (-not $draft.draft) { throw "Refusing to upload to non-draft release $ReleaseId" }
    foreach ($a in $draft.assets) {
        if ($a.name -eq $patchFile.Name) {
            Invoke-RestMethod -Method Delete -Uri "https://api.github.com/repos/$Repo/releases/assets/$($a.id)" -Headers $headers | Out-Null
        }
    }

    $uploadBase = ($draft.upload_url -replace '\{\?name,label\}$', '')
    $uploadUrl = "${uploadBase}?name=$([uri]::EscapeDataString($patchFile.Name))"
    Write-Output "Uploading tiny delta patch ($($patchFile.Length) bytes)..."
    $curlArgs = @("-sS", "--http1.1", "--fail-with-body", "-X", "POST",
        "-H", "Authorization: Bearer $tok",
        "-H", "Accept: application/vnd.github+json",
        "-H", "Content-Type: application/octet-stream",
        "--data-binary", "@$($patchFile.FullName)",
        $uploadUrl)
    if ($Proxy) { $curlArgs = @("-x", $Proxy) + $curlArgs }
    $resp = & curl.exe @curlArgs
    if ($LASTEXITCODE) { throw "Patch upload failed: $resp" }
    Write-Output "Patch uploaded. Dispatching GitHub Actions workflow upload-apk-from-delta.yml..."

    $dispatchBody = @{
        ref    = "main"
        inputs = @{
            release_id      = "$ReleaseId"
            base_tag        = $BaseTag
            base_asset      = $BaseAsset
            target_asset    = $targetName
            patch_asset     = $patchFile.Name
            expected_sha256 = $targetSha
            expected_size   = "$targetSize"
        }
    } | ConvertTo-Json -Depth 4
    $beforeTime = (Get-Date).ToUniversalTime().AddSeconds(-5)
    Invoke-RestMethod -Method Post `
        -Uri "https://api.github.com/repos/$Repo/actions/workflows/upload-apk-from-delta.yml/dispatches" `
        -Headers $headers -ContentType "application/json; charset=utf-8" `
        -Body ([System.Text.Encoding]::UTF8.GetBytes($dispatchBody)) | Out-Null

    Write-Output "Waiting for workflow run..."
    $runId = $null
    for ($i = 0; $i -lt 30; $i++) {
        Start-Sleep -Seconds 3
        $runs = Invoke-RestMethod -Uri "https://api.github.com/repos/$Repo/actions/workflows/upload-apk-from-delta.yml/runs?event=workflow_dispatch&per_page=5" -Headers $headers
        $cand = $runs.workflow_runs | Where-Object { ([DateTime]::Parse($_.created_at).ToUniversalTime()) -ge $beforeTime } | Select-Object -First 1
        if ($cand) { $runId = $cand.id; Write-Output "Run started: $($cand.html_url)"; break }
    }
    if (-not $runId) { throw "Workflow run did not appear within 90s" }

    while ($true) {
        Start-Sleep -Seconds 5
        $run = Invoke-RestMethod -Uri "https://api.github.com/repos/$Repo/actions/runs/$runId" -Headers $headers
        Write-Output "  status=$($run.status) conclusion=$($run.conclusion)"
        if ($run.status -eq "completed") {
            if ($run.conclusion -ne "success") { throw "Workflow failed: $($run.html_url)" }
            break
        }
    }

    $final = Invoke-RestMethod -Uri "https://api.github.com/repos/$Repo/releases/$ReleaseId" -Headers $headers
    $asset = $final.assets | Where-Object { $_.name -eq $targetName } | Select-Object -First 1
    if (-not $asset -or $asset.state -ne "uploaded" -or $asset.size -ne $targetSize -or $asset.digest.ToLowerInvariant() -ne "sha256:$targetSha") {
        throw "Final asset verification failed!"
    }
    Write-Output "SUCCESS: $targetName verified on draft release $ReleaseId (sha256:$targetSha)"
} finally {
    Remove-Item -LiteralPath $tmpDir -Recurse -Force -ErrorAction SilentlyContinue
}
