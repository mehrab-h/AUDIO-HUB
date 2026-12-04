# Audio Hub | Stage 6.9.10 — RGB Preview, Encoder Gesture & Glass Text Fixes

مبنای این نسخه همان پروژه‌ی تأییدشده‌ی Stage 6.9.9 است؛ شاخه Cloud/6.10 و بسته‌ی 6.11 وارد این نسخه نشده‌اند. همه‌ی ویژگی‌های قبلی، از جمله Music Player، Cover Art، Blur، فونت اصلی و DM Sans، سایدبار 48px، کنترل RGB و تقسیم وظایف دو برد حفظ شده‌اند.

## تغییرات Stage 6.9.10
- صفحه RGB یک نوار Preview در بالای کنترل‌ها دارد. شش حالت Static، Breathing، Rainbow، Color Cycle، Audio Pulse و Audio Meter با نمونه‌ی تصویری 24 سگمنتی نمایش داده می‌شوند؛ برای افکت‌های متحرک نوار هر 70ms بدون redraw کل صفحه به‌روزرسانی می‌شود.
- Preview رنگ انتخاب‌شده، روشنایی، سرعت، وضعیت روشن/خاموش و افکت جاری را منعکس می‌کند. Audio Pulse و Audio Meter در Preview نمایشی/زمان‌محورند؛ این تصویر نمونه، تحلیل زنده‌ی PCM نیست.
- اصلاح انکودر: هر حرکت quadrature هنگام فشرده‌بودن کلید، حتی اگر هنوز به detent کامل نرسیده باشد، به‌عنوان Hold+Turn ثبت می‌شود. در نتیجه چرخش آرام در Settings و RGB دیگر نباید با فشار یک‌ثانیه‌ایِ بازکردن Sidebar اشتباه شود.
- اصلاح Glass Text: در رندر متن فارسی و انگلیسی، پس‌زمینه‌ی جداگانه‌ی زیر هر جمله حذف شده است. متن روی همان سطح شیشه‌ای والد رسم می‌شود؛ فیلدهای متحرک فقط در صورت نیاز با opacity دقیق سطح والد پاک‌سازی می‌شوند.
- Music Player و Compact Player نشانگر منبع صدا در پایین سمت راست دارند: Bluetooth با نماد آبی و برچسب BT، و AUX با برچسب برجسته‌تر. تشخیص Bluetooth از اتصال واقعی A2DP می‌آید.
- کد UI برای دریافت وضعیت صریح `AudioSource::Aux` آماده است؛ اما سخت‌افزار/فریمور فعلی AUX Analog Input یا تشخیص ورودی AUX ندارد و Classic هنوز رویداد AUX نمی‌فرستد. بنابراین نشانگر AUX تا پیاده‌سازی مسیر واقعی ورودی فعال نمی‌شود و قطع Bluetooth به‌اشتباه AUX نمایش داده نخواهد شد.

## حفظ مبنای قبلی
- Left Rail همان 48px باقی مانده و هر دو خانواده فونت انگلیسی (Original و DM Sans) و فونت‌های فارسی قبلی از تنظیمات قابل انتخاب‌اند.
- رفتارهای قبلی Seek/AVRCP، Cover Art، Backdrop Stack، Settings، Backlight، پروتکل UART و RGB driver حفظ شده‌اند.
- خروجی فیزیکی WS2812 همچنان غیرفعال است تا GPIO دیتا و تعداد LEDهای واقعی تأیید شوند (`ENABLE_RGB=false`, `PIN_RGB_DATA=-1`).

## وضعیت تست این نسخه
- Protocol/CoverArt: 319 assertions.
- JPEG resampler: 12 assertions.
- Backdrop stack regression: موفق؛ workspace و golden checksum بدون تغییر.
- Controls behavior: 39 assertions، شامل چرخش زیر یک detent در حالت فشار و جلوگیری از بازشدن Sidebar.
- RGB driver: 27 assertions.
- Metadata normalizer: 9 cases.
- Host UI renderer: 103 بررسی، شامل شش افکت RGB، انیمیشن Preview، Bluetooth/AUX UI، شیشه‌ی متن، فونت‌ها و ریل باریک.
- Build PlatformIO/Xtensa و تست فیزیکی هنوز اجرا نشده‌اند.

برای جزئیات به `STAGE_6_9_10_BUGFIX_FA.md` و `BUILD_AND_TEST_STATUS_FA.md` مراجعه کنید.

---

## سابقه‌ی تغییرات نسخه‌های پایه (Stage 6.9.5 و 6.9.6)

بخش‌های بعدی خلاصه‌ی تغییرات تاریخی را ثبت می‌کنند؛ مبنای فعلی بسته Stage 6.9.10 است.

## Stage 6.9.6 — اصلاح رنگ‌بندی منوی کناری
- پس‌زمینه Left Rail در حالت Dark/Light از سطح خنثی و تقریباً مات استفاده می‌کند؛ فقط مقدار کمی از Wallpaper زیر آن دیده می‌شود.
- Accent منوی کناری ثابت و مستقل از رنگ کاور است: Dark=`0x36BF` و Light=`0x1D7A`.
- سطح آیتم انتخاب‌شده مات‌تر شده تا رنگ تصویر پس‌زمینه باعث ظاهر رنگین‌کمانی نشود.
- آیکون RGB Lighting در خود منو تک‌رنگ شده؛ رنگ‌های RGB فقط در صفحه/عملکرد نورپردازی معنا دارند، نه در ناوبری.
- منوهای Grid/List و Glass Music Player دست‌نخورده باقی مانده‌اند؛ اصلاح فقط مخصوص Left Rail است.
- فقط Firmware برد S3 تغییر کرده؛ کد Classic و پروتکل UART بدون تغییرند.
- Host UI Renderer: 70 بررسی بصری در Dark/Light و حالت‌های Rail؛ تست‌های Protocol/CoverArt و Backdrop نیز دوباره اجرا شده‌اند.


## معماری فعلی
- `ESP32_S3_Main_Node`: نمایشگر ST7789، منو و UI، فونت فارسی/انگلیسی، کنترل انکودر، PWM بک‌لایت GPIO1، JPEG resampling، Backdrop و Glass composition.
- `ESP32_Classic_Node`: Bluetooth A2DP Sink/AVRCP، دریافت و نگهداری Cover Art، نرمال‌سازی یک‌باره metadata و ارسال chunkهای کاور به S3.
- لینک بین بردها: UART1 با 115200 baud و پروتکل داخلی v1.

## تغییرات Stage 6.9.5
- Snapshot جاری PlaybackInfo هنگام آماده‌شدن CoverArt به S3 داده می‌شود تا Title/Artist در render ناشی از کاور کهنه نشوند.
- پالت ساختاری منو در Dark/Light خنثی شده، شفافیت Glass تنظیم شده و تغییر تم کل صفحه را repaint می‌کند.
- Grid/List از چپ به راست باز و از راست به چپ بسته می‌شوند.
- Classic metadataهای AVRCP را یک‌بار normalize می‌کند؛ S3 مسیر آماده `drawPersianPrepared()` را مصرف می‌کند.
- CoverArt با chunkهای 224-byte و فاصله 26ms از Classic به S3 ارسال می‌شود؛ CRC سمت S3 برای بررسی انتهابه‌انتها حفظ شده است.
- Backdrop روی S3 با شبکه 80×60، حفظ نسبت تصویر و workspace پایدار ساخته می‌شود؛ stack frame تابع render در Host GCC برابر 144 بایت است.
- GPIO1 به پایه LED نمایشگر متصل است و عملکرد PWM بک‌لایت توسط کاربر تأیید شده است.

## تقسیم کار پردازشی
کارهای metadata و بسته‌بندی/زمان‌بندی chunkها که در مبدأ بلوتوث قابل انجام‌اند به Classic سپرده شده‌اند. پردازش JPEG، Blur، Glass، فونت و TFT روی S3 باقی می‌ماند چون به PSRAM و نمایشگر وابسته است و نباید با وظایف زمان‌حساس A2DP تداخل کند. توضیح کامل در `STAGE_6_9_5_BALANCED_THEME_CLASSIC_OFFLOAD_FA.md` است.

## تست و اعتبارسنجی
- Host protocol/CoverArt: 319 assertions.
- JPEG resampler: 12 assertions.
- Metadata normalizer: 9 cases.
- Controls: 33 assertions.
- Visual renderer: 70 checks (including the Stage 6.9.6 Left Rail palette regression).
- PlatformIO/Xtensa Build و تست فیزیکی این نسخه هنوز انجام نشده‌اند. در Stage 6.9.6 فقط S3 تغییر کرده؛ برای آزمایش این اصلاح فقط Firmware برد S3 باید Build/Upload شود و Classic نیاز به آپدیت ندارد.

## راهنمای Build
در Stage 6.9.6 فقط برد S3 تغییر کرده است؛ برای تست اصلاح Left Rail، فقط `esp32_s3_main` را Build/Upload کنید.

- S3: `pio run -e esp32_s3_main`
- Classic: `pio run -e esp32dev`

گزارش‌ها و وضعیت کامل در `PROJECT_STATE_STAGE_6_9_5_FA.md`، `BUILD_AND_TEST_STATUS_FA.md` و `HOST_SIMULATION_REPORT_FA.md` قرار دارند.

---

## اصلاحات Stage 6.6.1

- سه خانواده فونت فارسی داخلی: Noto Sans Arabic، Vazirmatn و Amiri، در اندازه‌های واقعی 10، 12 و 16 پیکسل.
- اندازه متن فارسی رابط: Compact برابر 12px و Standard برابر 16px. در کادرهای کم‌ارتفاع، فقط به اندازه‌ای کوچک‌تر می‌شود که متن بریده نشود.
- اندازه برچسب منوی فارسی مستقل است: Compact برابر 10px و Standard برابر 12px.
- نرمال‌سازی Arabic Yeh/Kaf به Persian Yeh/Keheh و پشتیبانی گلیف‌های پایه و شکل‌های نمایشی `گ چ پ ژ ی ک`.
- وابستگی ArabicGFX روی شاخه Persian-aware به‌روزرسانی شده است. در اولین Build پوشه محلی `.pio` در `ESP32_S3_Main_Node` را حذف کنید تا نسخه قدیمی کتابخانه استفاده نشود.
- دستور سریال `fonttest` برای نمایش هر سه خانواده فونت و ثبت کدپوینت‌های خروجی شکل‌دهی متن اضافه/تکمیل شده است.
- منوی GRID به سه ستون با کارت‌های عریض‌تر 96×46 تغییر کرده تا نام گزینه‌ها از قاب بیرون نزند. متن منو در محدوده کارت clip می‌شود و فونت انگلیسی با توجه به عرض و ارتفاع واقعی انتخاب می‌شود.
- منوی فهرستی و نوار کناری نیز از محدودسازی محدوده رسم و فونت متناسب با فضای کارت استفاده می‌کنند.
- کاور Full به 144×144 افزایش یافته و کارت مشخصات به 152×144 در کنار آن بازچینی شده است. کاور با resampling دقیق به اندازه مقصد تبدیل می‌شود، نه فقط scaleهای 1/2/4/8 رمزگشا.
- کاور فشرده در حالت Sidebar برابر 92×92 باقی می‌ماند تا فضا برای متن و نوار کناری کافی باشد.
- رنگ غالب کاور، رنگ تأکیدی قاب‌ها، خط‌ها و نوارهای محیطی را با گذار نرم حدود 1.1 ثانیه تغییر می‌دهد. نواحی نوشته زنده در حین انیمیشن پاک یا دوباره پر نمی‌شوند.
- About Device سازنده را Mehrab و نقش ChatGPT را AI Engineering Assistant معرفی می‌کند.

## تنظیم رنگ پنل تأییدشده

این تنظیم‌ها با تست واقعی پنل توسط کاربر تأیید شده‌اند و در این نسخه بدون تغییر مانده‌اند:

```ini
-DTFT_RGB_ORDER=0
-DTFT_INVERSION_OFF
```

همچنین `TJpgDec.setSwapBytes(true)` حفظ شده است.

## مواردی که هنوز فعال نیستند

### Bluetooth Scan / خروجی صدا

Firmware فعلی برد Classic همچنان A2DP Sink است و صدای گوشی را دریافت می‌کند. اسکن، Pair و ارسال صدای Audio Hub به هدفون/اسپیکر Bluetooth هنوز پیاده‌سازی نشده‌اند؛ صفحه تنظیمات صرفاً وضعیت گیرنده را نشان می‌دهد و Scan/Pair/Output را صریحاً غیرفعال اعلام می‌کند.

### Backlight

- ماژول `XYRTM280TFT-SPI` ورودی کنترل بک‌لایت با نام `LED` دارد.
- طبق تست فیزیکی کاربر، ورودی `LED` به GPIO1 برد ESP32-S3 متصل شده و PWM واقعاً روشنایی را کنترل می‌کند.
- پیکربندی فعلی: `PIN_TFT_BL=1` و `TFT_BACKLIGHT_ACTIVE_HIGH=true`؛ فرکانس PWM برابر 5kHz و دقت آن 8 بیت است.
- اسلایدر روشنایی در `Settings > Display` قرار دارد. چرخش عادی گزینه‌ها را انتخاب می‌کند؛ نگه‌داشتن انکودر و چرخاندن راست/چپ مقدار گزینه انتخاب‌شده را تغییر می‌دهد. رهاکردن انکودر پایان ویرایش است.
- مقدار روشنایی با debounce در Preferences ذخیره می‌شود.
- گزینه مستقل Display از منوهای GRID/LIST/LEFT RAIL حذف شده، اما دسته Display در Settings حفظ شده است.

## Build و Upload

برای دریافت نسخه Persian-aware کتابخانه، پیش از اولین Build، PlatformIO را ببندید و فقط پوشه `.pio` داخل `ESP32_S3_Main_Node` را حذف کنید. سپس:

```bash
cd ESP32_S3_Main_Node
pio run -e esp32_s3_main
pio run -e esp32_s3_main -t upload
```

در این اصلاح پروتکل UART و Firmware برد Classic تغییر نکرده است؛ اگر هر دو برد قبلاً از نسخه‌ای با Volume 0..150 استفاده می‌کنند، فقط S3 نیاز به آپدیت دارد. اگر Classic هنوز نسخه قدیمی‌تر از تغییر Volume را اجرا می‌کند، باید از بسته Stage 6.5/6.6 معتبر برای هر دو برد استفاده شود.

## وضعیت اعتبارسنجی

در محیط تهیه این بسته PlatformIO نصب‌شده نیست؛ بنابراین Build کامل PlatformIO بعد از ادغام بک‌لایت و تست نهایی این Firmware انجام نشده است. کاربر پیش‌تر PWM مستقل GPIO1 را روی نمایشگر واقعی تأیید کرده است؛ تست رابط و ذخیره‌سازی پس از ادغام باید روی S3 انجام شود. فایل `BUILD_AND_TEST_STATUS_FA.md` وضعیت و تست‌های لازم را ثبت می‌کند.


## Stage 6.8.2 — Music Player Visual Polish
- Menu/page label: Music Player / موزیک پلیر.
- Cover palette animates glass surfaces and accents selectively; neutral canvas/header prevent full-screen tint snap and logo colour cast.
- JPEG art is corner-masked to match its rounded frame in full and compact layouts.
- Host visual checks: `python tools\host_ui_sim\music_player_visual_sim.py`.


## Stage 6.9.1 — Backdrop render stack overflow fix
- بافرهای موقت `tinted`, `xi`, `xf` و `rowC` دیگر متغیر محلی `Backdrop::render()` نیستند.
- `Backdrop::RenderWorkspace` با اندازه 2328 بایت یک بار در فضای static/global برد S3 نگهداری می‌شود.
- `Backdrop::render()` اکنون Workspace را با reference دریافت می‌کند و فریم Stack آن در Host GCC برابر 144 بایت اندازه‌گیری شد.
- خروجی RGB565 با golden checksum تولیدشده از پیاده‌سازی قبلی مقایسه شد و بدون تغییر باقی ماند.
- تست جدید: `python tools\host_sim\run_backdrop_stack_test.py`.


## Stage 6.9.2 — Backlight Settings Integration
- GPIO1 PWM به ورودی LED ماژول XYRTM280TFT-SPI متصل است و عملکرد آن توسط کاربر تأیید شده است.
- اسلایدر Backlight در Settings > Display قرار دارد؛ کنترل با نگه‌داشتن انکودر و چرخش راست/چپ انجام می‌شود.
- گزینه مستقل Display از منوی اصلی حذف شده؛ دسته Display زیر Settings باقی مانده است.
- NVS persistence با debounce 700ms و host visual checks برای اسلایدر اضافه شده است.


## Stage 6.9.3 — Encoder Settings Navigation + Music Player Seek (مرحله قبلی)

- رفتار عادی انکودر خارج از Settings حفظ شده است: چرخش عادی Volume را تغییر می‌دهد و کلیک کوتاه Sidebar را باز می‌کند.
- در Sidebar، چرخش گزینه را انتخاب و کلیک کوتاه آن را فعال می‌کند؛ رفتار قبلی Sidebar حفظ شده است.
- در ریشه Settings، چرخش دسته را انتخاب و کلیک کوتاه (یک ضربه) وارد دسته انتخاب‌شده می‌شود.
- درون هر دسته Settings، چرخش عادی بین گزینه‌ها حرکت می‌کند؛ همه دسته‌ها یک ردیف صریح `Back` دارند که با کلیک کوتاه فعال می‌شود.
- درون Settings، نگه‌داشتن انکودر و چرخاندن راست/چپ مقدار گزینه انتخاب‌شده را تغییر می‌دهد؛ رهاکردن انکودر حالت ویرایش را تمام می‌کند. چرخاندن چپ هنگام نگه‌داشتن هرگز به معنی Back نیست.
- برای بازکردن Sidebar از هرجای Settings، انکودر باید ۲٫۲ ثانیه بدون چرخش نگه داشته شود.
- در صفحه `Music Player` (`Page::NowPlaying`) نگه‌داشتن و چرخاندن به راست/چپ به‌ترتیب فرمان AVRCP Fast Forward / Rewind می‌فرستد. چرخش عادی همچنان Volume است. در صفحه Home و سایر صفحات این Seek فعال نیست.
- فرمان‌های Seek هر ۶۰ms حداکثر یک‌بار به UART صف می‌شوند؛ در صورت قطع A2DP یا AVRCP درخواست‌های معوق حذف می‌شوند. کد Classic برای این تغییر دست‌نخورده مانده و از مسیر موجود `SeekControl` استفاده می‌شود.
- تست میزبان جدید `controls_behavior_tests.cpp` رفتار انکودر را با GPIO/Arduino stubs آزمایش می‌کند.


## Stage 6.9.4 — Text Reliability, Glass UI & S3 Performance
- جلوگیری از ناپدیدشدن Title/Artist با invalidate صحیح TextCache هنگام بازسازی سطح Player.
- محدودشدن Accent animation به decorationهای سبک تا متن در فریم‌های میانی پاک نشود.
- Backdrop Grid با وضوح 64×48 و crop مرکزی 4:3؛ smoothing ملایم‌تر و بدون zoom اضافی.
- Glass compositor برای کارت پخش، Now Bar، Status، Grid/List و Left Rail با tile batching.
- JPEG callback tile-aware و CRC32 کاور incremental در receiver.
- هیچ وظیفه تصویری به Classic منتقل نشده؛ Bluetooth/AVRCP/CoverArt/CRC/UART آن برد حفظ شده است. Host tests و visual checks موفق‌اند؛ PlatformIO/Xtensa Build و تست فیزیکی هنوز باز هستند. جزئیات در `STAGE_6_9_4_TEXT_GLASS_PERFORMANCE_FA.md`.
