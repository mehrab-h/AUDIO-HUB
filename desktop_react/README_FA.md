# Audio Hub Desktop · React + Glisse

نسخهٔ رابط React/Tauri در این بسته: **0.4.2**.

این شاخه، بازنویسی دسکتاپ Audio Hub از Qt/PySide6 به React/TypeScript و Tauri 2 است. نسخهٔ Qt در پوشهٔ `../desktop_app` دست‌نخورده باقی مانده و تا زمان تأیید کامل نسخهٔ جدید نقش نسخهٔ مرجع و بازگشت امن را دارد.

## فناوری‌ها

- React 19 + TypeScript + Vite
- Glisse 1.0.2 به‌عنوان کتابخانهٔ واقعی کنترل‌های Liquid Glass
- Tauri 2 برای پوستهٔ دسکتاپ ویندوز
- Rust + `serialport` برای USB CDC و خواندن/نوشتن سریال خارج از Thread رابط
- `lucide-react` برای آیکن‌ها

Glisse از پکیج `glisse` نصب و Import می‌شود. دکمه، اسلایدر، Switch، Select، Segmented Control، Toolbar، Sidebar، Progress و Glass از خود کتابخانه هستند. CSS پروژه فقط چیدمان و زمینهٔ برنامه را کنترل می‌کند و متریال Glisse را با `backdrop-filter` یا border/shadow دست‌ساز بازسازی نمی‌کند.

## پیش‌نیازهای ویندوز

- Windows 10 یا 11 با WebView2 Runtime
- Node.js نسخهٔ 20 یا جدیدتر
- Rust stable با MSVC toolchain
- Visual Studio Build Tools با C++ Desktop workload

## اجرای برنامه

در PowerShell از همین پوشه:

```powershell
npm install
npm run tauri:dev
```

برای اجرای نسخهٔ وب/پیش‌نمایش (بدون دسترسی سخت‌افزاری COM):

```powershell
npm run dev
```

در مرورگر، دکمهٔ **Demo mode** شبیه‌ساز محلی AHPC را فعال می‌کند. ارتباط واقعی USB Serial فقط در پوستهٔ Tauri دسکتاپ در دسترس است.

## ساخت Installer

```powershell
npm run tauri:build
```

خروجی‌های NSIS/MSI در `src-tauri/target/release/bundle/` ساخته می‌شوند.

## انتقال تنظیمات Qt قدیمی

برای حفظ تنظیمات نصب قبلی:

1. PowerShell را در ریشهٔ پروژهٔ قدیمی باز کن.
2. اسکریپت Export را با همان محیط Python که PySide6 در آن نصب است اجرا کن:

```powershell
python .\desktop_react\scripts\export_qsettings.py -o .\audiohub-qt-migration.json
```

3. در برنامهٔ React وارد **Desktop Settings** شو و **Import Qt settings** را بزن.
4. فایل `audiohub-qt-migration.json` را انتخاب کن.

این انتقال تنظیمات دسکتاپ، پروفایل‌های Designer، ویجت‌های سفارشی و Widget Board را منتقل می‌کند. فایل QSettings قدیمی تغییر داده نمی‌شود.

## پروتکل و سخت‌افزار

- قرارداد ارتباطی: AHPC v1، خط‌محور UTF-8/ASCII و 115200 baud
- درخواست دوره‌ای `AHPC/1|GET` هر 850ms
- فرمان‌های پخش، Seek نسبی press/release، تنظیمات دستگاه و RGB مطابق parser فعلی Firmware
- پورت سریال در Rust با timeout کوتاه خوانده می‌شود تا UI قفل نشود
- فرمان نگه‌داشتن/رهاکردن Seek در پروتکل میزبان ESP32-S3 اضافه شده است؛ پردازش AVRCP سمت ESP32 کلاسیک از قبل payload دو‌بایتی Seek را پشتیبانی می‌کرد.

محدودیت‌های واقعی Firmware حفظ شده‌اند: AHPC v1 فرمانی برای Seek مطلق، انتقال چیدمان Designer یا اجرای Widget سفارشی روی نمایشگر ندارد. بنابراین Designer فقط Preview/پروفایل محلی است و Add to Device صرفاً عنصر را به ویرایشگر اضافه می‌کند؛ Live Sync ادعا نمی‌شود.

## وضعیت انتقال

### منتقل‌شده در این شاخه

- پوستهٔ React، Navigation، Toolbar و Sidebar با اجزای واقعی Glisse
- تنظیمات دسکتاپ با نگهداری محلی و Import/Reset
- Music Player، کنترل‌های پخش، حجم، متادیتا، کاور خودکار iTunes و انتخاب دستی کاور برای هر ترک
- ارتباط COM در Tauri/Rust و parser رویدادهای AHPC v1
- شبیه‌ساز محلی Demo
- Device Settings برای backlight، theme و فونت‌ها
- RGB Studio و کنترل پروفایل RGB
- Designer نمایشگر 320×240 با Grid snapping در هر دو محور، 8 دستگیرهٔ Resize، ترتیب لایه‌ها، Duplicate/Delete، Undo/Redo و پروفایل‌ها
- Widget Library، Custom Widget Schema و Widget Board زندهٔ دسکتاپ
- Diagnostics، اسکن پورت، PING/GET، لاگ و Export لاگ
- تست‌های واحد برای parser پروتکل، نرمال‌سازی Layout و Settings

### هنوز نیازمند تکمیل/تأیید روی ویندوز

- اجرای واقعی `npm install`, TypeScript build و Tauri packaging در محیط ویندوز
- تست سخت‌افزاری COM روی ESP32-S3 واقعی و سنجش رفتار reconnect / unplug
- پورت کامل Windows WASAPI loopback analyzer؛ Visualizer فعلی پیش‌نمایش است
- Runtime اجرایی برای Widgetهای سفارشی؛ فعلاً Schema، Preview و Board داریم
- کش دیسکی کاور و بررسی کامل fallbackهای Artwork در شبکه‌های مختلف
- بازبینی نهایی تمام رشته‌های UI برای Localization صددرصدی فارسی/انگلیسی

هیچ‌کدام از موارد بخش آخر به‌عنوان قابلیت تست‌شده یا کامل‌شده معرفی نمی‌شوند.

## تغییرات رابط Glisse در نسخهٔ 0.4.2

- تمام اسلایدرهای Glisse از `AppSlider` مشترک استفاده می‌کنند؛ جهت ورودی داخلی آن صریحاً LTR است تا صفحهٔ فارسی نگاشت مقدار را برعکس نکند.
- صفحهٔ Desktop Settings به چهار بخش چیدمان، پس‌زمینه، Liquid Glass و حرکت/کارایی تقسیم شده است.
- تنظیمات متریال به متغیرهای رسمی `--lg-*` متصل‌اند؛ Tint، Accent، Blur، شکست نور، عمق، Zoom، Dispersion، Rim Shine و کشسانی Glass قابل تنظیم‌اند.
- رنگ Switch روشن/خاموش جدا از Accent قابل تنظیم است؛ پیش‌فرض سبز و خاکستری.
- Glisse Sidebar، Toolbar، TabBar، SegmentedControl، Menu، ContextMenu، Dialog، Modal، Sheet، SearchField، Combobox، Select، Progress و Spinner در رابط و Playground قابل استفاده‌اند.
- دکمه‌ها و کنترل‌های ورودی کشسانی مستقل ندارند تا هنگام فشردن جابه‌جا نشوند؛ کشسانی برای سطوح Glass تعاملی باقی می‌ماند.
- انیمیشن Scale داخلی Button و Toolbar نیز برای جلوگیری از پرش هندسی خنثی شده، درحالی‌که بازخورد رنگی حالت Press حفظ شده است.
- متغیرهای Theme روی `document.documentElement` هم تنظیم می‌شوند تا منوهای Portaled مثل فهرست Combobox از تنظیمات رنگ و شیشه پیروی کنند.
- نوار Seek پلیر قابل کشیدن است، اما به دلیل محدودیت AHPC v1 از فرمان نسبی FF/REW استفاده می‌کند و Seek مطلق نیست. برای این فرمان جدید، Firmware جدید ESP32-S3 لازم است.
