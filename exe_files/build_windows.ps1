$ErrorActionPreference = "Stop"

$ProjectDir = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$BuildRoot = Join-Path $PSScriptRoot "windows-build"
$Environment = Join-Path $BuildRoot "venv"
$Python = Join-Path $Environment "Scripts\python.exe"
$OutputDir = Join-Path $PSScriptRoot "dist\windows-x64"
$WorkDir = Join-Path $BuildRoot "pyinstaller"
$PackageName = "APM-windows-x64"
$PackageDir = Join-Path $OutputDir $PackageName
$ZipPath = Join-Path $OutputDir "$PackageName.zip"

if (-not (Get-Command py -ErrorAction SilentlyContinue)) {
    throw "Install 64-bit Python for Windows, then run this script again."
}

New-Item -ItemType Directory -Force -Path $BuildRoot, $OutputDir | Out-Null
if (-not (Test-Path $Python)) {
    & py -3 -m venv $Environment
}
& $Python -m pip install --upgrade pip
& $Python -m pip install -r (Join-Path $ProjectDir "requirements.txt") pyinstaller pillow
& $Python (Join-Path $PSScriptRoot "make_windows_icon.py")

$IconPath = Join-Path $ProjectDir "static\assets\apm-icon.ico"
& $Python -m PyInstaller `
    --noconfirm `
    --clean `
    --onefile `
    --name APM `
    --icon $IconPath `
    --distpath $OutputDir `
    --workpath $WorkDir `
    --specpath $BuildRoot `
    --add-data "$(Join-Path $ProjectDir 'templates');templates" `
    --add-data "$(Join-Path $ProjectDir 'static');static" `
    --hidden-import hardware.coin_monitor `
    (Join-Path $ProjectDir "app.py")
if ($LASTEXITCODE -ne 0) {
    throw "PyInstaller failed with exit code $LASTEXITCODE."
}

if (Test-Path $PackageDir) {
    Remove-Item -Recurse -Force $PackageDir
}
New-Item -ItemType Directory -Force -Path $PackageDir | Out-Null
Copy-Item (Join-Path $OutputDir "APM.exe") (Join-Path $PackageDir "APM.exe")
Copy-Item (Join-Path $PSScriptRoot "README-windows-x64.txt") (Join-Path $PackageDir "README.txt")
Copy-Item (Join-Path $ProjectDir "static\assets\apm-icon.svg") (Join-Path $PackageDir "apm-icon.svg")
if (Test-Path $ZipPath) {
    Remove-Item -Force $ZipPath
}
Compress-Archive -Path (Join-Path $PackageDir "*") -DestinationPath $ZipPath
Write-Host "Created $ZipPath"
