# پروتکل ارتباط ویندوز با Audio Hub | AHPC v1

## هدف

AHPC یک پروتکل متنی، خط‌محور و نسخه‌دار روی USB CDC برد ESP32-S3 است. این پروتکل جدا از پروتکل باینری UART بین دو برد است و برای نرم‌افزار ویندوز و در آینده Android استفاده می‌شود.

- Baud: `115200`
- Encoding: ASCII برای فرمان‌ها؛ UTF-8 متن آهنگ پس از تبدیل به HEX در گزارش وضعیت
- هر فرمان با `\n` پایان می‌یابد.
- پاسخ‌های این پروتکل با پیشوند `AHPC/1|` شروع می‌شوند؛ لاگ‌های عادی Firmware با پیشوندهای فعلی خود باقی می‌مانند و کلاینت باید آن‌ها را نادیده بگیرد یا در پنجره Diagnostics نشان دهد.

## درخواست‌ها

```text
AHPC/1|GET
AHPC/1|PING
AHPC/1|CMD|PLAY
AHPC/1|CMD|PAUSE
AHPC/1|CMD|TOGGLE
AHPC/1|CMD|STOP
AHPC/1|CMD|NEXT
AHPC/1|CMD|PREVIOUS
AHPC/1|CMD|SEEK_FORWARD
AHPC/1|CMD|SEEK_BACKWARD
AHPC/1|SEEK|1|1      (نگه‌داشتن Fast Forward)
AHPC/1|SEEK|1|0      (رهاکردن Fast Forward)
AHPC/1|SEEK|-1|1     (نگه‌داشتن Rewind)
AHPC/1|SEEK|-1|0     (رهاکردن Rewind)
AHPC/1|SET|VOLUME|0..150
AHPC/1|SET|BACKLIGHT|0..255
AHPC/1|SET|THEME|DARK 또는 LIGHT
AHPC/1|SET|ENGLISH_FONT|0..1
AHPC/1|SET|PERSIAN_FONT|0..2
AHPC/1|SET|ENGLISH_SIZE|0..2
AHPC/1|SET|MENU_SIZE|0..1
AHPC/1|RGB|enabled|effect|brightness|speed|hue|sensitivity
```

شماره خانواده فونت انگلیسی: `0=Original`, `1=DM Sans`. فونت فارسی: `0=Noto Sans Arabic`, `1=Vazirmatn`, `2=Amiri`. اندازه منوی انگلیسی: `0=Font2`, `1=Font4`, `2=Font6`. اندازه منو: `0=Compact`, `1=Standard`.

کد افکت RGB: `0=Static`, `1=Breathing`, `2=Rainbow`, `3=Color Cycle`, `4=Audio Pulse`, `5=Audio Meter`. Hue در بازه 0 تا 359 درجه است.

## پاسخ‌ها

```text
AHPC/1|HELLO|6.9.11|1
AHPC/1|PONG|6.9.11
AHPC/1|ACK|SET|volume
AHPC/1|NACK|RGB|value_out_of_range
AHPC/1|STATE|uptime=...|a2dp=...|avrc=...|play=...|vol=...|pos=...|dur=...|source=...|backlight=...|theme=...|english_font=...|persian_font=...|english_size=...|menu_size=...|rgb_on=...|rgb_effect=...|rgb_brightness=...|rgb_speed=...|rgb_hue=...|rgb_sensitivity=...|rgb_hw=...|rgb_leds=...|title_hex=...|artist_hex=...|album_hex=...
```

`play`: صفر Stopped، یک Playing، دو Paused و 255 Unknown. `source`: صفر Unknown، یک Bluetooth و دو AUX. فیلدهای متنی به شکل HEX از بایت‌های UTF-8 ارسال می‌شوند؛ رشته خالی مقدار خالی دارد. `rgb_hw=0` یعنی برد Classic هنوز نوار LED فیزیکی را به‌عنوان آماده گزارش نکرده است؛ تنظیم پروفایل در S3 می‌تواند ذخیره شود ولی این وضعیت به معنی اعمال نور به نوار واقعی نیست.

## محدودیت‌های نسخه 1

- کاور آلبوم هنوز در USB host stream نشده است؛ نسخه فعلی فقط عنوان، هنرمند و آلبوم را می‌دهد.
- Seek موقعیت مطلق از نوار زمانی فعلاً پشتیبانی نمی‌شود. فرمان `SEEK|direction|pressed` نگه‌داشتن و رهاکردن کلیدهای نسبی Fast Forward/Rewind را منتقل می‌کند؛ مقدار direction برابر `1` یا `-1` و pressed برابر `1` (فشردن) یا `0` (رهاکردن) است. کشیدن نوار در Desktop در همین نسخه از این فرمان پیوسته استفاده می‌کند و موقعیت دقیق نقطهٔ رهاسازی را تضمین نمی‌کند.
- انتخاب AUX فقط در صورت دریافت صریح منبع از Firmware گزارش می‌شود؛ قطع Bluetooth مساوی AUX نیست.
- پروتکل به‌صورت polling با GET استفاده می‌شود؛ تغییرات وضعیت در درخواست بعدی دیده می‌شوند.
