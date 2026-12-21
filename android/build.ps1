$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
$sdk=if($env:ANDROID_HOME){$env:ANDROID_HOME}else{"$env:LOCALAPPDATA\Android\Sdk"}
$bt="$sdk\build-tools\36.0.0"
$jar="$sdk\platforms\android-35\android.jar"
if(!$env:JAVA_HOME){$env:JAVA_HOME="C:\Program Files\Android\Android Studio\jbr"}
$env:Path="$env:JAVA_HOME\bin;$env:Path"
function Invoke-BuildTool([string]$tool){ & $tool @args; if($LASTEXITCODE){throw "$tool failed"} }
New-Item -Force -ItemType Directory build/classes,build/dex,dist | Out-Null
New-Item -Force -ItemType Directory build/packedAssets | Out-Null
Copy-Item -LiteralPath ../cities.json -Destination build/packedAssets/cities.json -Force
foreach($name in 'brush','happy','pen'){
 Copy-Item -LiteralPath "../fonts/$name.ttf","../fonts/$name-OFL.txt" -Destination build/packedAssets -Force
}
Invoke-BuildTool "$bt\aapt2.exe" compile --dir res -o build/res.zip
Invoke-BuildTool "$bt\aapt2.exe" link -A build/packedAssets -I $jar --manifest AndroidManifest.xml -o build/base.apk build/res.zip
$files=(Get-ChildItem src -Filter *.java).FullName
Invoke-BuildTool javac -encoding UTF-8 -source 8 -target 8 -bootclasspath $jar -classpath "$bt\core-lambda-stubs.jar" -d build/classes @files
Invoke-BuildTool jar cf build/app.jar -C build/classes .
Invoke-BuildTool "$bt\d8.bat" --lib $jar --min-api 26 --output build/dex build/app.jar
Copy-Item build/base.apk build/raw.apk -Force
Invoke-BuildTool jar uf build/raw.apk -C build/dex classes.dex
Invoke-BuildTool "$bt\zipalign.exe" -f -p 4 build/raw.apk build/aligned.apk
$keys=if($env:SHIGUANG_KEYS){$env:SHIGUANG_KEYS}elseif(Test-Path -LiteralPath (Join-Path $PSScriptRoot '../../.shiguang-android-keys/release.p12')){Join-Path $PSScriptRoot '../../.shiguang-android-keys'}else{Join-Path $PSScriptRoot '.signing'}
New-Item -ItemType Directory -Force $keys | Out-Null
if(!(Test-Path "$keys/release.p12")){
  $env:SGPASS=[Guid]::NewGuid().ToString('N')+[Guid]::NewGuid().ToString('N')
  Set-Content "$keys/pass" $env:SGPASS -Encoding ascii
  Invoke-BuildTool keytool -genkeypair -keystore "$keys/release.p12" '-storepass:env' SGPASS -keyalg RSA -keysize 3072 -validity 20000 -alias shiguang -dname "CN=Shiguang PhotoWall"
}
$env:SGPASS=(Get-Content "$keys/pass" -Raw).Trim()
try{
Invoke-BuildTool "$bt\apksigner.bat" sign --ks "$keys/release.p12" --ks-pass env:SGPASS --out dist/Shiguang-PhotoWall.apk build/aligned.apk
Invoke-BuildTool "$bt\apksigner.bat" verify --verbose dist/Shiguang-PhotoWall.apk
}finally{Remove-Item Env:SGPASS}
