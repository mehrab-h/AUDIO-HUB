$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot

if ([string]::IsNullOrWhiteSpace($env:LOCALAPPDATA)) {
    throw 'متغیر LOCALAPPDATA در ویندوز پیدا نشد؛ اجرای برنامه متوقف شد.'
}

# Keep the virtual environment outside the extracted project folder.
# This avoids Windows MAX_PATH failures in deeply nested Qt package assets.
$VenvRoot = Join-Path $env:LOCALAPPDATA 'AHDesktopVenv'
$PythonExe = Join-Path $VenvRoot 'Scripts\python.exe'

if (-not (Test-Path $PythonExe)) {
    Write-Host 'Creating the Audio Hub Python environment...' -ForegroundColor Cyan
    $PyLauncher = Get-Command 'py' -ErrorAction SilentlyContinue
    if (-not $PyLauncher) {
        throw 'Python Launcher (py.exe) پیدا نشد. Python 3.11 یا جدیدتر را نصب کن و دوباره اجرا کن.'
    }

    New-Item -ItemType Directory -Force -Path $VenvRoot | Out-Null
    & $PyLauncher.Source -3 -m venv $VenvRoot
    if ($LASTEXITCODE -ne 0 -or -not (Test-Path $PythonExe)) {
        throw 'ساخت محیط Python ناموفق بود. خروجی بالا را بررسی کن.'
    }
}

Write-Host 'Installing/checking Audio Hub dependencies...' -ForegroundColor Cyan
& $PythonExe -m pip install --disable-pip-version-check -r (Join-Path $PSScriptRoot 'requirements.txt')
if ($LASTEXITCODE -ne 0) {
    throw 'نصب وابستگی‌ها ناموفق بود؛ برنامه اجرا نشد. متن خطا را برای بررسی نگه دار.'
}

# Optional extras (Windows audio loopback). Failure here is not fatal: the app falls back to a labelled simulated visualizer.
& $PythonExe -m pip install --disable-pip-version-check -r (Join-Path $PSScriptRoot 'requirements-optional.txt')
if ($LASTEXITCODE -ne 0) { Write-Host 'Optional loopback package not installed (simulated visualizer will be used).' -ForegroundColor Yellow }

& $PythonExe -c "from PySide6.QtWidgets import QApplication; import serial, numpy; print('Qt Widgets, pyserial, numpy: READY')"
if ($LASTEXITCODE -ne 0) {
    throw 'بررسی نصب PySide6/pyserial ناموفق بود؛ برنامه اجرا نشد.'
}

Write-Host 'Starting Audio Hub Desktop 0.3.1...' -ForegroundColor Green
& $PythonExe -m audiohub_desktop.main
$AppExitCode = $LASTEXITCODE
if ($AppExitCode -ne 0) {
    throw "Audio Hub closed with error code $AppExitCode. Keep the error output above."
}
