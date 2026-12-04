# ESP32-S3 Main Node | Audio Hub Stage 6.9.11

راهنمای کامل پروژه و وضعیت محدودیت‌های سخت‌افزاری در فایل [`../README_FA.md`](../README_FA.md) قرار دارد.

## Build و Upload

```bash
pio run -e esp32_s3_main
pio run -e esp32_s3_main -t upload
```

Platform: `espressif32@6.5.0`، Arduino-ESP32 2.0.14، TFT_eSPI 2.5.43 و TJpg_Decoder 1.1.0. ArabicGFX از شاخه `main` نسخه Persian-aware دریافت می‌شود.

پیش از اولین Build این نسخه، PlatformIO را ببندید و پوشه `.pio` همین پروژه را حذف کنید تا کتابخانه قدیمی در cache باقی نماند.

## تغییرات Stage 6.6.1

- سه خانواده فونت فارسی Noto Sans Arabic، Vazirmatn و Amiri با گلیف‌های فارسی و شکل‌های نمایشی لازم.
- اندازه متن فارسی Compact=12px و Standard=16px؛ اندازه منوی فارسی Compact=10px و Standard=12px.
- فونت منوی انگلیسی TFT Font 2/4/6 با انتخاب خودکار اندازه‌ای که در عرض و ارتفاع کارت جا شود.
- دستور سریال `fonttest` برای بررسی `گ چ پ ژ ی ک` و مشاهده کدپوینت‌های خروجی شکل‌دهی.
- GRID سه‌ستونه با کارت‌های 96×46 پیکسل و برچسب‌های محدود به محدوده کارت.
- کاور Full برابر 144×144 با resampling دقیق؛ کاور فشرده Sidebar برابر 92×92.
- گذار رنگ تأکیدی براساس رنگ غالب کاور، بدون پاک‌کردن نواحی متن زنده.

## تنظیم رنگ پنل تأییدشده

```ini
-DTFT_RGB_ORDER=0
-DTFT_INVERSION_OFF
```

`TJpgDec.setSwapBytes(true)` نیز حفظ شده است.

## بک‌لایت نمایشگر

- مدل ماژول: `XYRTM280TFT-SPI`، ورودی بک‌لایت با نام `LED`.
- GPIO1 برد ESP32-S3 به ورودی `LED` نمایشگر متصل شده است؛ کاربر عملکرد PWM واقعی را تأیید کرده است.
- `PIN_TFT_BL=1`، قطبیت `TFT_BACKLIGHT_ACTIVE_HIGH=true`، PWM با فرکانس 5kHz و رزولوشن 8-bit.
- کنترل روشنایی در `Settings > Display > Backlight` قرار دارد؛ چرخش عادی گزینه را انتخاب می‌کند و Hold+Turn راست/چپ مقدار را تغییر می‌دهد. Release پایان edit است؛ Back با انتخاب ردیف Back و یک کلیک انجام می‌شود.
- مقدار روشنایی در Preferences با کلید `bl` ذخیره می‌شود.
- گزینه مستقل Display Studio از منوهای GRID/LIST/LEFT RAIL حذف شده؛ دسته Display در تنظیمات باقی است.

## محدودیت‌های سخت‌افزاری

صفحه Bluetooth فعلاً فقط وضعیت A2DP Receiver را نشان می‌دهد؛ Scan/Pair و A2DP Source هنوز پیاده‌سازی نشده‌اند.


## Stage 6.9.3 — Encoder Navigation

- ورود به دسته Settings با یک کلیک کوتاه انجام می‌شود؛ درون هر دسته گزینه `Back` وجود دارد و با یک کلیک به فهرست دسته‌ها برمی‌گردد.
- چرخش معمولی داخل تنظیمات برای انتخاب ردیف است. نگه‌داشتن + چرخش راست/چپ مقدار ردیف انتخابی را تغییر می‌دهد؛ رهاکردن پایان edit است.
- Sidebar از هرجای Settings با نگه‌داشتن بدون چرخش به مدت 2200ms باز می‌شود. کلیک کوتاه در Settings Sidebar را باز نمی‌کند.
- در Music Player (`Page::NowPlaying`) نگه‌داشتن + چرخش راست/چپ به‌صورت مرحله‌ای AVRCP Fast Forward/Rewind را از مسیر UART `SeekControl` می‌فرستد. چرخش عادی همچنان Volume است. Home و صفحات دیگر Seek ندارند.
- برای Seek، اتصال A2DP و AVRCP لازم است؛ ارسال فرمان با فاصله حداقل 60ms انجام می‌شود.
- Firmware برد Classic و پروتکل UART تغییر نکرده‌اند.


## Stage 6.9.4 — Renderer & Performance
S3 owns display/UI work. Recent improvements: TextCache invalidation for Player text, decoration-only accent redraw, 64×48 4:3 backdrop grid, translucent glass panels, 8-row SPI tile compositing, tile-aware JPEG resampler, and incremental CoverArt CRC receiver. The Classic Bluetooth firmware was not modified. See project-root `STAGE_6_9_4_TEXT_GLASS_PERFORMANCE_FA.md` and host test instructions.


## Stage 6.9.5 — Text/Theme/Classic offload integration
- CoverArt ready event passes current PlaybackInfo snapshot to DisplayEngine before any backdrop-triggered render.
- Dark/Light surfaces use neutral palettes; theme changes repaint the entire active page.
- Glass Grid/List overlay starts at x=0 and expands to the right.
- Backdrop uses 80×60 aspect-fit grid; workspace 15,600 bytes in persistent memory.
- Metadata arrives normalized from Classic; use prepared text drawing path on S3.
- S3 continues JPEG decode/resampling, Backdrop and TFT composition because these use S3 PSRAM/display.
- Backlight: GPIO1 -> module LED pin, 5kHz/8-bit PWM (user verified).


## Stage 6.9.6 — Left Rail Palette Fix
- Left Rail no longer exposes the vivid cover wallpaper at full strength. The rail surface uses 222/255 neutral theme tint (Dark/Light), leaving only a low-contrast trace of the wallpaper.
- Selected rail row uses 194/255 selected-surface tint and a stable theme-specific cyan/teal accent, independent of the current album-cover hue.
- RGB Lighting navigation glyph is monochrome; RGB colours remain inside the RGB Lighting feature rather than being repeated in navigation.
- Grid/List overlays and Music Player wallpaper composition are unchanged.
- Native host renderer checks the real S3 `display_engine.cpp` in Dark/Light and verifies edge colour variance plus monochrome RGB menu glyph.


## Stage 6.9.9 — Slim Rail و انتخاب خانواده فونت انگلیسی

- عرض Left Rail از 64px به 48px رسیده است؛ کارت‌ها، آیکون‌ها و فاصله ردیف‌ها متناسب با عرض جدید بازچینی شده‌اند. ابعاد Grid/List و ظاهر اصلی Music Player از این تغییر پیروی نمی‌کنند.
- فونت انگلیسی پیش‌فرض همان TFT_eSPI قبلی است. گزینه دوم DM Sans داخلی است که از فایل‌های bitmap در `include/fonts_generated/ArabicFont_SpotifyLike*.h` استفاده می‌کند.
- انتخاب خانواده فونت از `Settings > Language & Fonts > English Font` و با نگه‌داشتن انکودر و چرخاندن انجام می‌شود. انتخاب با کلید Preferences به نام `efam` ذخیره می‌شود.
- گزینه اندازه منوی انگلیسی (Font 2/4/6) همچنان مستقل است و هر دو خانواده را پشتیبانی می‌کند.
- سه خانواده فونت فارسی Noto Sans Arabic، Vazirmatn و Amiri و اندازه‌های قبلی بدون تغییر باقی مانده‌اند.
- مجوز فونت DM Sans در `licenses_DM_Sans_OFL.txt` همراه پروژه قرار دارد.
- این مرحله فقط S3 را برای ظاهر، فونت و تنظیمات تغییر می‌دهد؛ منطق RGB از Patch قبلی پروژه حفظ شده و تنظیمات پایه سخت‌افزار LED همچنان غیرفعال است تا GPIO/تعداد LED واقعی تأیید شود.

تست میزبان: `python tools\host_sim\run_tests.py` و `python tools\host_ui_sim\music_player_visual_sim.py`. Build با PlatformIO و تست روی نمایشگر واقعی باید جداگانه انجام شوند.


## Stage 6.9.11 — Windows Desktop Host API

- USB CDC `Serial` رابط AHPC v1 را می‌پذیرد؛ پروتکل مستقل از UART بین Classic/S3 است.
- فرمان‌های GET، Playback، Volume، Backlight، Theme، فونت‌ها، اندازه منو و پروفایل RGB قابل کنترل‌اند.
- پاسخ State شامل اتصال A2DP/AVRCP، پخش، Volume، موقعیت، متادیتا (UTF-8 HEX)، تنظیمات UI و وضعیت RGB است.
- S3 تنها Firmware تغییریافته در این مرحله است؛ برد Classic و قرارداد UART داخلی تغییر نکرده‌اند.
- مشخصات کامل در `../../docs/AHPC_PROTOCOL_V1_FA.md` است.
