# Builds the Windows release: one self-contained exe plus the Python engine, docs and firmware, zipped into dist\.
$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
$build=Join-Path $PSScriptRoot "publish\$([guid]::NewGuid().ToString('N'))"
dotnet publish .\src\AIProstheticsLab.csproj -r win-x64 -c Release --self-contained true -p:PublishSingleFile=true -p:IncludeNativeLibrariesForSelfExtract=true -p:IncludeAllContentForSelfExtract=true -p:EnableCompressionInSingleFile=true -p:DebugType=none -o $build
if($LASTEXITCODE -ne 0){throw 'Build failed'}
if(!(Test-Path "$build\engine\hand_lab.py")){throw 'Missing Python engine'}
if(!(Test-Path "$build\boards.json")){throw 'Missing boards.json'}
foreach($name in 'README.md','TESTING.md','LICENSE','NOTICE','THIRD-PARTY-LICENSE.txt','docs','firmware','vision'){
 Copy-Item -LiteralPath (Join-Path $PSScriptRoot $name) -Destination $build -Recurse
}
Get-ChildItem $build -Recurse -Directory -Filter __pycache__ | Remove-Item -Recurse -Force
New-Item -ItemType Directory dist -Force | Out-Null
$version=([xml](Get-Content .\src\AIProstheticsLab.csproj)).Project.PropertyGroup.Version | Where-Object {$_} | Select-Object -First 1
if(!$version){throw 'Missing version in AIProstheticsLab.csproj'}
$zip="dist\DOrlos-AI-Prosthetics-Lab-v$version-win-x64.zip"
Compress-Archive -Path "$build\*" -DestinationPath $zip -Force
Get-FileHash $zip
Write-Output $build
