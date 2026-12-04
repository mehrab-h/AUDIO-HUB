# اجرای Audio Hub Desktop 0.3.1

## اجرا

در PowerShell همین پوشه:

```powershell
Set-ExecutionPolicy -Scope Process Bypass -Force
.\run_windows.ps1
```

محیط Python در `%LOCALAPPDATA%\AHDesktopVenv` ساخته می‌شود. این اسکریپت وابستگی‌های اصلی و افزونهٔ اختیاری WASAPI loopback را نصب می‌کند؛ نبود افزونهٔ اختیاری مانع اجرای برنامه نیست و Visualizer به حالت نمایشی برمی‌گردد.

## ساخت EXE

```powershell
Set-ExecutionPolicy -Scope Process Bypass -Force
.\build_windows.ps1
```

فایل اجرایی در `%LOCALAPPDATA%\AHDeskBuild\dist\AudioHubDesktop\AudioHubDesktop.exe` قرار می‌گیرد.

## تست‌ها

```powershell
py -3 -m unittest discover -s tests -v
```

## اسناد

- ریشهٔ پروژه: `../AUDIO_HUB_DESKTOP_MASTER_SPEC_FA.md`
- نگاشت Glisse به PySide6: `../docs/GLISSE_QT_PORT_FA.md`
- پروتکل ارتباط دسکتاپ و ESP32: `../docs/AHPC_PROTOCOL_V1_FA.md`
