# نقشه راه Audio Hub Desktop

نسخه فعلی: **0.2.1 – Design Foundation**

منبع اصلی و الزام‌آور تصمیم‌ها: `AUDIO_HUB_DESKTOP_MASTER_SPEC_FA.md`.

## 0.2.1 – Design Foundation (این بسته)
- پایه Immersive Player با سه Layout قابل انتخاب.
- سه مدل پس‌زمینه و تنظیمات Ambient/Glass.
- سه حالت Sidebar با جهت وابسته به زبان.
- جداسازی کامل Desktop Settings و Audio Hub Settings.
- Device Preview و Display Designer با ویرایش محلی و پروفایل‌ها.
- Widget Library و Custom Widget Creator پایه با هدف Desktop/Device/Universal.

## 0.2.1 – Windows Visual QA
- اجرای GUI روی Windows کاربر و بررسی RTL/LTR، اندازه پنجره و همه صفحات.
- اصلاح ایرادهای بصری و تعاملات Designer/Widget Studio.
- تکمیل انیمیشن Sidebar و تعامل Hover/Focus.
- بررسی QSettings پس از بستن/بازکردن برنامه.
- بررسی مصرف CPU/RAM و اضافه‌کردن Performance Mode.

## 0.3 – Music Player Data & Effects
- انتقال Album Art واقعی به دسکتاپ با chunking و checksum.
- Blur واقعی تصویر کاور و استخراج پالت رنگ از تصویر.
- Transition حرفه‌ای تعویض آهنگ.
- Visualizer واقعی با Windows Audio Loopback/WASAPI و/یا stream صوتی مناسب.
- Seek دقیق روی نوار زمان در همکاری با Firmware/AVRCP.

## 0.4 – Live Device Designer
- طراحی AHPC Layout/Widget commands.
- اعتبارسنجی مختصات، ابعاد، فونت، رنگ، Rotation، لایه‌ها و محدودیت‌های حافظه.
- اجرای Renderer در S3 برای Layout قابل تغییر.
- Live Sync، ACK/NACK، Save to Device و Rollback.
- مدیریت چند Layout Profile روی دستگاه.

## 0.5 – Widget Runtime
- تکمیل Visual Builder و Data Binding.
- Desktop Widget Runtime با داده واقعی.
- Device Widget Runtime بهینه برای 320×240.
- کنترل امنیت و sandbox برای منطق سفارشی؛ بدون اجرای Script ناامن.

## 0.6 – Advanced Liquid Glass
- توسعه متریال واقعی‌تر با Qt Quick/QML و ShaderEffect/GPU.
- Refraction/Distortion پویا، Specular Highlights و لایه‌بندی بهتر.
- حالت سبک و Performance fallback.

## 0.7 – Desktop Polish
- Localization کامل فارسی/انگلیسی.
- Hotkeys، Presets و Desktop Layout Profiles.
- Export/Import تنظیمات و بکاپ.
- تست پایداری اتصال و اجرای طولانی.

## 0.8 – Windows Release
- ساخت و تست EXE/Installer روی Windows.
- آیکون، Start Menu، راه‌اندازی اولیه، تشخیص دستگاه و گزارش خطا.
- نسخه انتشار پایدار و راهنمای کاربر.

## بعد از انتشار Windows – Android
- شروع اپ اندروید فقط پس از تکمیل و تثبیت نسخه ویندوز.
- استفاده مجدد از مدل داده و قراردادهای مشترک، با طراحی UI مستقل Android.

## محدودیت‌های شناخته‌شده در 0.2.1
- Live Device Mode هنوز در Firmware/پروتکل وجود ندارد.
- Album Art واقعی به Desktop انتقال پیدا نمی‌کند.
- Visualizer فعلی نمایشی است.
- Liquid Glass فعلی Refraction فیزیکی/Shader-level ندارد.
- Custom Widget Creator تعریف و ذخیره می‌کند اما Runtime کامل ندارد.
- GUI و EXE هنوز باید روی ویندوز کاربر آزمایش شوند.
