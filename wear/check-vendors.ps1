# Local compile check only. Do not package these AARs in the lab APK.
$ErrorActionPreference = 'Stop'
$dest = Join-Path $PSScriptRoot '../build/vendors'
$sdks = @(
    @('tasks','https://developer.huawei.com/repo/com/huawei/hmf/tasks/1.4.1.300/tasks-1.4.1.300.aar','18897351D42589EEE826530B0BCFB7DDD2E5FC4121EE1D0400CFD9D2E6CF6A06'),
    @('huawei','https://developer.huawei.com/repo/com/huawei/hms/wearengine/5.0.2.306/wearengine-5.0.2.306.aar','EDF977458C9D454EDC6491A21492CA89D866557DFDA11A6F637CA150A8B01AAB'),
    @('honor','https://developer.hihonor.com/repo/com/hihonor/mcs/fitness-wear/1.0.0.304/fitness-wear-1.0.0.304.aar','75AF691C5AF38C2980230ECE81E6A364D8FB526071223A14F6386879C4FA9822')
)
$classpath = @("$env:ANDROID_HOME/platforms/android-36/android.jar")
foreach ($sdk in $sdks) {
    $folder = Join-Path $dest $sdk[0]
    New-Item -ItemType Directory -Force -Path $folder | Out-Null
    $aar = "$folder.aar"
    if (!(Test-Path -LiteralPath $aar)) { Invoke-WebRequest -Uri $sdk[1] -OutFile $aar }
    if ((Get-FileHash -LiteralPath $aar).Hash -ne $sdk[2]) { throw "Wrong checksum $aar" }
    tar.exe -xf $aar -C $folder classes.jar
    if ($LASTEXITCODE) { throw "Extraction failed" }
    $classpath += "$folder/classes.jar"
}
$template = Get-Content "$PSScriptRoot/vendor/Port.java.in" -Raw -Encoding utf8
foreach ($vendor in @('Huawei','Honor')) {
    $api = 'com.huawei.wearengine'
    $kit = "$api.HiWear"
    $description = 'else if (msg.getDescription() != null && msg.getDescription().length() <= 4096) receive.accept(msg.getDescription());'
    $type = ''
    if ($vendor -eq 'Honor') {
        $api = 'com.hihonor.mcs.fitness.wear.api'
        $kit = 'com.hihonor.mcs.fitness.wear.WearKit'
        $type = 'builder.setMessageType(Message.TYPE_DATA);'
        $description = ''
    }
    $java = "$dest/${vendor}Port.java"
    $src = $template.Replace('@API@',$api).Replace('@KIT@',$kit).Replace('@CLASS@',"${vendor}Port")
    [IO.File]::WriteAllText($java,$src.Replace('@NAME@',$kit.Split('.')[-1]).Replace('@TYPE@',$type).Replace('@DESCRIPTION@',$description))
    javac -encoding UTF-8 -proc:none -classpath ($classpath -join ';') -d "$dest/compiled" $java
    if ($LASTEXITCODE) { throw "$vendor compile failed" }
    Write-Output "$vendor port compiled"
}
