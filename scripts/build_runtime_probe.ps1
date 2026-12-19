$ErrorActionPreference = "Stop"
$repo = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$sdk = $env:ANDROID_SDK_ROOT
if (-not $sdk) { $sdk = $env:ANDROID_HOME }
if (-not $sdk) { throw "ANDROID_SDK_ROOT or ANDROID_HOME is required" }
$buildTools = Join-Path $sdk "build-tools\35.0.0"
$androidJar = Join-Path $sdk "platforms\android-35\android.jar"
$source = Join-Path $repo "experiments\runtime_probe"
$build = "E:\AI\Build\mobile-agent-platform\runtime-probe"
$apk = "E:\AI\Outputs\mobile-agent-platform\runtime-probe.apk"
$keystore = "E:\AI\Cache\mobile-agent-platform\debug.keystore"
$compiled = Join-Path $build "resources\compiled.zip"
$unsigned = Join-Path $build "runtime-probe-unsigned.apk"
$aligned = Join-Path $build "runtime-probe-aligned.apk"
$gen = Join-Path $build "gen"
$classes = Join-Path $build "classes"
$dex = Join-Path $build "dex"
if (Test-Path $build) { Remove-Item -LiteralPath $build -Recurse -Force }
foreach ($dir in @($build, (Split-Path $apk), (Split-Path $keystore), (Split-Path $compiled), $gen, $classes, $dex)) { New-Item -ItemType Directory -Force -Path $dir | Out-Null }
& (Join-Path $buildTools "aapt2.exe") compile --dir (Join-Path $source "res") -o $compiled
if ($LASTEXITCODE -ne 0) { throw "aapt2 compile failed" }
& (Join-Path $buildTools "aapt2.exe") link -o $unsigned -I $androidJar --manifest (Join-Path $source "AndroidManifest.xml") --java $gen --min-sdk-version 24 --target-sdk-version 35 --auto-add-overlay $compiled
if ($LASTEXITCODE -ne 0) { throw "aapt2 link failed" }
$javaFiles = Get-ChildItem -LiteralPath (Join-Path $source "src") -Filter *.java -Recurse | ForEach-Object FullName
$generated = Get-ChildItem -LiteralPath $gen -Filter *.java -Recurse | ForEach-Object FullName
$javacArgs = @("-source", "8", "-target", "8", "-classpath", $androidJar, "-d", $classes) + @($generated) + @($javaFiles)
& javac @javacArgs
if ($LASTEXITCODE -ne 0) { throw "javac failed" }
$classFiles = Get-ChildItem -LiteralPath $classes -Filter *.class -Recurse | ForEach-Object FullName
& (Join-Path $buildTools "d8.bat") --lib $androidJar --min-api 24 --output $dex @classFiles
if ($LASTEXITCODE -ne 0) { throw "d8 failed" }
& jar uf $unsigned -C $dex classes.dex
if ($LASTEXITCODE -ne 0) { throw "jar update failed" }
& (Join-Path $buildTools "zipalign.exe") -f 4 $unsigned $aligned
if ($LASTEXITCODE -ne 0) { throw "zipalign failed" }
& (Join-Path $buildTools "apksigner.bat") sign --ks $keystore --ks-pass pass:android --key-pass pass:android --out $apk $aligned
if ($LASTEXITCODE -ne 0) { throw "apksigner sign failed" }
& (Join-Path $buildTools "apksigner.bat") verify --verbose $apk
if ($LASTEXITCODE -ne 0) { throw "apksigner verify failed" }
