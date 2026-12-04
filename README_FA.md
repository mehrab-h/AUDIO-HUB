# Audio Hub Desktop 0.3.1 – Liquid Glass / Glisse Native Port

نسخهٔ دسکتاپ Audio Hub با Python و PySide6 ساخته شده است. این نسخه بدون تغییر در Firmware و پروتکل AHPC v1، تجربهٔ دسکتاپ را گسترش می‌دهد.

## اجرا در Windows

```powershell
cd desktop_app
Set-ExecutionPolicy -Scope Process Bypass -Force
.\run_windows.ps1
```

برای اجرای بدون برد، از بالای برنامه «حالت نمایشی» را فعال کن. برای سخت‌افزار، ESP32-S3 را با USB وصل کن و پورت را انتخاب کن.

## کاور واقعی آهنگ

وقتی عنوان و هنرمند ترک از دستگاه دریافت شود، برنامه این metadata (عنوان، هنرمند و در صورت وجود نام آلبوم) را برای جستجو به کاتالوگ Apple iTunes می‌فرستد. جستجو در QThread انجام می‌شود و رابط کاربری را متوقف نمی‌کند. فقط نتیجه‌ای نمایش داده می‌شود که عنوان و هنرمند آن با metadata دریافتی به‌اندازهٔ کافی مطابقت داشته باشند. تصویر در Cache محلی ذخیره می‌شود و در Player، Home و Widget Studio قابل استفاده است.

در Desktop Settings می‌توانی دریافت خودکار را خاموش کنی، جستجو را دوباره اجرا کنی یا تصویر دستی انتخاب/پاک کنی. این قابلیت به اینترنت نیاز دارد؛ همهٔ قطعه‌ها در کاتالوگ پیدا نمی‌شوند. AHPC v1 همچنان تصویر را مستقیماً از ESP32 به Windows منتقل نمی‌کند.

## Visualizer

Visualizer می‌تواند از Windows WASAPI loopback برای تحلیل صدای خروجی سیستم استفاده کند. `run_windows.ps1` وابستگی اختیاری `PyAudioWPatch` را نصب می‌کند. اگر نصب یا ضبط Loopback در دسترس نباشد، برنامه با برچسب مشخص از حرکت نمایشی استفاده می‌کند. انتخاب `auto` بهترین منبع در دسترس را به‌کار می‌گیرد.

## Glisse / Liquid Glass

مخزن اصلی Glisse یک کتابخانهٔ React است و مستقیماً داخل برنامهٔ PySide6 قابل نصب نیست. به‌جای اضافه‌کردن یک وابستگی React بی‌استفاده، مفاهیم و ریاضیات متریال آن به معادل Native Qt منتقل شده‌اند. جزئیات و جدول نگاشت کامپوننت‌ها در `docs/GLISSE_QT_PORT_FA.md` آمده است.

ویژگی‌های متریال در Desktop Settings قابل تنظیم‌اند: `regular/clear`، Frost/Blur، `round/squircle`، شدت و عمق شکست، جدایش رنگ، بزرگ‌نمایی، Rim Shine و رفتار کشسانی هنگام فشار/کشیدن. سطح‌ها از Backdrop واقعی برنامه نمونه می‌گیرند؛ در حالت کم‌مصرف Refraction و انیمیشن‌ها خاموش می‌شوند. این پیاده‌سازی CPU/numpy است و ادعای برابری کامل با پیاده‌سازی GPU کتابخانهٔ React ندارد.

## محدودیت‌های سخت‌افزاری و قابلیت‌های بعدی

- Seek دقیق به فرمان Firmware و پشتیبانی AVRCP نیاز دارد؛ فعلاً جلو/عقب مرحله‌ای موجود است.
- Live Device Designer به گسترش AHPC و Renderer جدید در Firmware نیاز دارد؛ Preview فعلی شبیه‌سازی است.
- Runtime امن برای اجرای Widgetهای سفارشی هنوز وجود ندارد؛ ویجت‌های داخلی دسکتاپ داده‌های برنامه را نمایش می‌دهند.
- Windows EXE، WASAPI loopback و DPIهای مختلف باید روی Windows واقعی آزمایش شوند.

## ساخت EXE

```powershell
cd desktop_app
Set-ExecutionPolicy -Scope Process Bypass -Force
.\build_windows.ps1
```

فایل خروجی در `%LOCALAPPDATA%\AHDeskBuild\dist\AudioHubDesktop\AudioHubDesktop.exe` قرار می‌گیرد.

## تست

```powershell
cd desktop_app
python -m unittest discover -s tests -v
```

وضعیت تست همین بسته در `BUILD_AND_TEST_STATUS_FA.md` ثبت شده است.


## اصلاحات نسخه 0.4.3 – تثبیت کنترل‌ها و Liquid Glass

- رفع علت کش‌آمدن Switchها در ردیف تنظیمات: قانون عمومی `flex: 1` دیگر روی همه کنترل‌ها اعمال نمی‌شود؛ Switch اندازه ثابت و جمع‌وجور دارد.
- اصلاح جهت SegmentedControl مربوط به Press Stretch برای جلوگیری از جابه‌جایی اشتباه نشانگر در رابط RTL.
- رفع باگ اصلی Press Stretch: مقدار ریشه قبلاً همیشه `none` بود و انتخاب کاربر به سطح‌های Glass نمی‌رسید؛ اکنون متغیر رسمی `--lg-press-stretch` از تنظیم ذخیره‌شده تغذیه می‌شود.
- پیش‌نمایش Glass اکنون مستقل از خاموش/روشن‌بودن انیمیشن‌های عمومی، در صورت فعال‌بودن Performance Mode قابل تعامل است؛ انیمیشن عمومی خاموش، کشسانی را هم خاموش می‌کند.
- Ambient Motion اکنون روی نور پس‌زمینهٔ Player اثر واقعی دارد.
- مسیر انتخاب صفحه در Sidebar به state رسمی `Sidebar` واگذار شد؛ دکمه‌ها دیگر state صفحه را از دو مسیر هم‌زمان تغییر نمی‌دهند. خود ناوبری از قطعات رسمی `Sidebar`, `SidebarProvider`, `SidebarMenuButton` و `ScrollArea` گلیس استفاده می‌کند.
- گزینه‌های تکراری Visualizer که هر دو یک Preview را نمایش می‌دادند ادغام شدند؛ Windows Loopback تا زمان اتصال واقعی به WASAPI غیرفعال و با برچسب «در دست توسعه» مشخص است.
- تنظیم قدیمی `simulated` هنگام بارگذاری به حالت Preview فعلی مهاجرت می‌کند.

**محدودیت صادقانه:** Windows Loopback هنوز پیاده‌سازی نشده است؛ انتخاب آن در رابط غیرفعال است و به‌عنوان قابلیت آماده نمایش داده نمی‌شود.
