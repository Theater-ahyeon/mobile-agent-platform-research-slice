$ErrorActionPreference = "Stop"
$repo = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$sdk = $env:ANDROID_SDK_ROOT
if (-not $sdk) { $sdk = $env:ANDROID_HOME }
if (-not $sdk) { throw "ANDROID_SDK_ROOT or ANDROID_HOME is required" }
$buildTools = Join-Path $sdk "build-tools\35.0.0"
$androidJar = Join-Path $sdk "platforms\android-35\android.jar"
$fixture = Join-Path $repo "fixtures\agent-fixture"
$build = "E:\AI\Build\mobile-agent-platform\agent-fixture"
$outputs = "E:\AI\Outputs\mobile-agent-platform"
$resourceDir = Join-Path $build "resources"
$genDir = Join-Path $build "gen"
$classesDir = Join-Path $build "classes"
$dexDir = Join-Path $build "dex"
$unsigned = Join-Path $build "agent-fixture-unsigned.apk"
$aligned = Join-Path $build "agent-fixture-aligned.apk"
$apk = Join-Path $outputs "agent-fixture.apk"
$keystore = "E:\AI\Cache\mobile-agent-platform\debug.keystore"

foreach ($dir in @($build, $outputs, $resourceDir, $genDir, $classesDir, $dexDir, (Split-Path $keystore))) {
    New-Item -ItemType Directory -Force -Path $dir | Out-Null
}
if (Test-Path $build) {
    Remove-Item -LiteralPath $build -Recurse -Force
    New-Item -ItemType Directory -Force -Path $build | Out-Null
    foreach ($dir in @($resourceDir, $genDir, $classesDir, $dexDir)) { New-Item -ItemType Directory -Force -Path $dir | Out-Null }
}

& (Join-Path $buildTools "aapt2.exe") compile --dir (Join-Path $fixture "res") -o (Join-Path $resourceDir "compiled.zip")
if ($LASTEXITCODE -ne 0) { throw "aapt2 compile failed" }
& (Join-Path $buildTools "aapt2.exe") link -o $unsigned -I $androidJar --manifest (Join-Path $fixture "AndroidManifest.xml") --java $genDir --min-sdk-version 24 --target-sdk-version 35 --auto-add-overlay (Join-Path $resourceDir "compiled.zip")
if ($LASTEXITCODE -ne 0) { throw "aapt2 link failed" }

$javaFiles = Get-ChildItem -LiteralPath (Join-Path $fixture "src") -Filter *.java -Recurse | ForEach-Object FullName
$generatedFiles = Get-ChildItem -LiteralPath $genDir -Filter *.java -Recurse | ForEach-Object FullName
$javacArgs = @("-source", "8", "-target", "8", "-classpath", $androidJar, "-d", $classesDir)
$javacArgs += @($generatedFiles)
$javacArgs += @($javaFiles)
& javac @javacArgs
if ($LASTEXITCODE -ne 0) { throw "javac failed" }

$classFiles = Get-ChildItem -LiteralPath $classesDir -Filter *.class -Recurse | ForEach-Object FullName
& (Join-Path $buildTools "d8.bat") --lib $androidJar --min-api 23 --output $dexDir @classFiles
if ($LASTEXITCODE -ne 0) { throw "d8 failed" }
& jar uf $unsigned -C $dexDir classes.dex
if ($LASTEXITCODE -ne 0) { throw "jar update failed" }
& (Join-Path $buildTools "zipalign.exe") -f 4 $unsigned $aligned
if ($LASTEXITCODE -ne 0) { throw "zipalign failed" }

if (-not (Test-Path $keystore)) {
    & keytool -genkeypair -keystore $keystore -storepass android -keypass android -alias androiddebugkey -dname "CN=Android Debug,O=Android,C=US" -keyalg RSA -keysize 2048 -validity 10000 -noprompt
    if ($LASTEXITCODE -ne 0) { throw "keytool failed" }
}
& (Join-Path $buildTools "apksigner.bat") sign --ks $keystore --ks-pass pass:android --key-pass pass:android --out $apk $aligned
if ($LASTEXITCODE -ne 0) { throw "apksigner failed" }
& (Join-Path $buildTools "apksigner.bat") verify --verbose $apk
if ($LASTEXITCODE -ne 0) { throw "apksigner verify failed" }
Get-Item $apk | Select-Object FullName,Length
