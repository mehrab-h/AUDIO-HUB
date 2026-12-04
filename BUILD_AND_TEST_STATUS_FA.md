# وضعیت ساخت و بررسی Audio Hub Desktop 0.4.3

## اصلاحات این نسخه

- ثابت‌شدن عرض Switchهای Glisse در تمام ردیف‌های تنظیمات؛ کنترل‌ها دیگر فضای آزاد ردیف را پر نمی‌کنند.
- حذف قانون CSS عمومی flex از کنترل‌ها و اعمال flex فقط روی Slider، SegmentedControl، Select و Combobox.
- اصلاح مسیر state در Glisse Sidebar و رفع دو بار تغییر صفحه از یک کلیک.
- اصلاح انتقال تنظیم کشسانی به `--lg-press-stretch`؛ قبلاً ریشهٔ برنامه مقدار `none` را به‌صورت ثابت تحمیل می‌کرد و انتخاب کاربر عملاً به Glassهای دیگر نمی‌رسید.
- جداسازی رفتار Press Stretch از Button/Switch/Slider برای جلوگیری از تغییر ابعاد کنترل‌ها.
- اصلاح جهت LTR نشانگر انتخاب Press Stretch در رابط RTL.
- فعال‌سازی Ambient Motion روی نور پس‌زمینهٔ پلیر.
- حذف گزینهٔ تکراری Visualizer و غیرفعال‌کردن صریح Windows Loopback تا زمان اتصال واقعی به WASAPI.
- مهاجرت تنظیمات قدیمی `visualizer_source=simulated` به حالت Preview.

## بررسی‌های انجام‌شده

- فایل `tauri.conf.json` با JSON parser بررسی شد.
- کد TypeScript با کامپایلر سراسری از نظر خطاهای Parser بررسی شد؛ اما Type-check کامل ممکن نشد، چون وابستگی‌های React، Glisse و Tauri در محیط ساخت نصب نبودند.
- تلاش برای نصب وابستگی‌ها با npm به‌دلیل timeout کامل نشد.
- تست GUI، اجرای واقعی Glisse در مرورگر، Build کامل Tauri و تست تعاملی روی Windows در این محیط انجام نشده است.

**نتیجه:** اصلاحات سورس اعمال شده‌اند، اما تا اجرای `npm install` و سپس `npm run build` و `npm run tauri:dev` روی Windows، نباید این نسخه را Build تأییدشده یا تست‌شدهٔ نهایی دانست.
