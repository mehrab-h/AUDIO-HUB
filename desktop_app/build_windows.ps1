$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot

if ([string]::IsNullOrWhiteSpace($env:LOCALAPPDATA)) {
    throw 'متغیر LOCALAPPDATA در ویندوز پیدا نشد؛ ساخت EXE متوقف شد.'
}

# Share the short-path environment used by run_windows.ps1.
$VenvRoot = Join-Path $env:LOCALAPPDATA 'AHDesktopVenv'
$PythonExe = Join-Path $VenvRoot 'Scripts\python.exe'
$PyInstallerExe = Join-Path $VenvRoot 'Scripts\pyinstaller.exe'

if (-not (Test-Path $PythonExe)) {
    $PyLauncher = Get-Command 'py' -ErrorAction SilentlyContinue
    if (-not $PyLauncher) {
        throw 'Python Launcher (py.exe) پیدا نشد. Python 3.11 یا جدیدتر را نصب کن.'
    }
    New-Item -ItemType Directory -Force -Path $VenvRoot | Out-Null
    & $PyLauncher.Source -3 -m venv $VenvRoot
    if ($LASTEXITCODE -ne 0 -or -not (Test-Path $PythonExe)) {
        throw 'ساخت محیط Python ناموفق بود.'
    }
}

Write-Host 'Installing runtime and packaging dependencies...' -ForegroundColor Cyan
& $PythonExe -m pip install --disable-pip-version-check -r (Join-Path $PSScriptRoot 'requirements-build.txt')
if ($LASTEXITCODE -ne 0) {
    throw 'نصب وابستگی‌های ساخت ناموفق بود؛ EXE ساخته نشد.'
}

$BuildRoot = Join-Path $env:LOCALAPPDATA 'AHDeskBuild'
$DistPath = Join-Path $BuildRoot 'dist'
$WorkPath = Join-Path $BuildRoot 'work'
New-Item -ItemType Directory -Force -Path $BuildRoot | Out-Null

if (Test-Path $DistPath) { Remove-Item -Recurse -Force $DistPath }
if (Test-Path $WorkPath) { Remove-Item -Recurse -Force $WorkPath }

& $PyInstallerExe --noconfirm --clean --windowed --name AudioHubDesktop --collect-all PySide6 --hidden-import serial.tools.list_ports --hidden-import pyaudiowpatch --collect-all pyaudiowpatch --distpath $DistPath --workpath $WorkPath .\run_app.py
if ($LASTEXITCODE -ne 0) {
    throw 'PyInstaller ناموفق بود؛ گزارش خطا در خروجی بالا است.'
}

$ExePath = Join-Path $DistPath 'AudioHubDesktop\AudioHubDesktop.exe'
if (-not (Test-Path $ExePath)) {
    throw 'فرآیند ساخت تمام شد، اما فایل EXE مورد انتظار پیدا نشد.'
}
Write-Host "Build complete: $ExePath" -ForegroundColor Green
