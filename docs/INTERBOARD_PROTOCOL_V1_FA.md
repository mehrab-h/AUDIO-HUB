# قرارداد UART بین ESP32 Classic و ESP32-S3 | Protocol v1

## قاب‌بندی

| فیلد | اندازه | توضیح |
|---|---:|---|
| Start | 1 | مقدار ثابت `0xA5` |
| Version | 1 | `0x01` |
| Type | 1 | Request=1، Response=2، Event=3، Ack=4، Nack=5 |
| Message ID | 1 | شناسه پیام |
| Sequence | 1 | شماره توالی |
| Length | 2 | اندازه Payload به صورت Big Endian |
| Payload | 0..256 | داده پیام |
| CRC | 2 | CRC-16/CCITT، از Version تا انتهای Payload، init `0xFFFF`, poly `0x1021` |

حداکثر طول فریم 265 بایت است. تمام فیلدهای چندبایتی عددی Big Endian هستند، مگر اینکه توضیح داده شود.

## پیام‌های اصلی

| ID | نام | Type/جهت | Payload |
|---:|---|---|---|
| `0x03` | DeviceStatus | Request S3 → Classic / Response | Request خالی؛ پاسخ 12 بایت: uptime seconds، free heap، CPU MHz، هرکدام uint32 |
| `0x04` | Heartbeat | Event Classic → S3 | uptime ms به صورت uint32 |
| `0x10` | PlaybackStatus | Event Classic → S3 | 4 بایت: status، A2DP connected، AVRCP connected، volume؛ 0xFF یعنی Volume نامعلوم |
| `0x11` | TrackMetadata | Event Classic → S3 | سه رشته طول‌دار: Title، Artist، Album؛ برای سازگاری عقب‌رو |
| `0x12` | PlaybackControl | Request S3 → Classic | یک بایت: 1 Play، 2 Pause، 3 Toggle، 4 Stop، 5 Next، 6 Previous |
| `0x13` | PlaybackPosition | Event Classic → S3 | دو uint32: position_ms، duration_ms |
| `0x14` | VolumeControl | Request S3 → Classic | یک بایت 0..150 (مقیاس داخلی Audio Hub؛ در Classic به AVRCP 0..127 نگاشت می‌شود) |
| `0x18` | SeekControl | Request S3 → Classic | یک بایت signed: +1 forward، -1 backward |
| `0x19` | TrackMetadataExtended | Event Classic → S3 | چهار رشته طول‌دار Title/Artist/Album/Genre، سپس trackNumber و totalTracks به‌صورت دو uint16 |
| `0xF0` | Ping | Request S3 → Classic | خالی |
| `0xF1` | Pong | Response Classic → S3 | خالی؛ Sequence درخواست echo می‌شود |

### قالب رشته طول‌دار

هر فیلد با یک بایت طول بدون علامت آغاز می‌شود و سپس همان تعداد بایت UTF-8 می‌آید. رشته Null terminator ندارد. حداکثر اندازه بافرهای متادیتا در Firmware رعایت می‌شود.

## Album Art messages

فریم‌های Album Art از مسیر صف RX عمومی S3 عبور نمی‌کنند.

### AlbumArtStart `0x20` و AlbumArtEnd `0x22`

Payload دقیقاً 10 بایت:

| Offset | Length | توضیح |
|---:|---:|---|
| 0 | 2 | transferId uint16 |
| 2 | 4 | totalSize uint32 |
| 6 | 4 | image CRC32 |

CRC32 با init `0xFFFFFFFF`، reflected polynomial `0xEDB88320` و خروجی نهایی bitwise-not محاسبه می‌شود.

### AlbumArtChunk `0x21`

Payload:

| Offset | Length | توضیح |
|---:|---:|---|
| 0 | 2 | transferId uint16 |
| 2 | 4 | offset uint32 |
| 6 | 1..250 | داده تصویر |

در Stage 6.0 فرستنده 192 بایت داده در هر chunk می‌فرستد. receiver فقط offset دقیق مورد انتظار را می‌پذیرد و تصویر نهایی را پس از تطبیق transferId، totalSize و CRC32 معتبر می‌کند. حداکثر تصویر 48 KiB است.

## خطاها و محدودیت

- Sequence در Ping/Pong برای وضعیت لینک استفاده می‌شود؛ تمام رویدادهای دیگر هنوز درخواست تأیید جداگانه ندارند.
- Cover Art transfer در این Stage ACK/Retry ندارد؛ CRC32 و اندازه/offset ناسازگار، تصویر را رد می‌کند.
- لینک روی UART سخت‌افزاری هر برد با 115200 baud و قالب 8N1 است: در Classic از `Serial2` و در S3 از `Serial1` استفاده می‌شود.
- هرگونه تغییر به این قرارداد باید به‌صورت هم‌زمان در هر دو پروژه اعمال شود.


## مقیاس صدا در Stage 6.5

رابط کاربری و پیام‌های UART از مقیاس داخلی 0 تا 150 استفاده می‌کنند. پروتکل AVRCP برای Absolute Volume مقدار 0 تا 127 دارد؛ بنابراین ESP32 Classic هنگام ارسال به AVRCP مقدار 0..150 را به 0..127 نگاشت می‌کند و گزارش دریافتی AVRCP را دوباره به 0..150 تبدیل می‌کند. در نتیجه کنترل انکودر تک‌پله‌ای است، اما به دلیل رزولوشن 7 بیتی AVRCP، همه 151 مقدار داخلی لزوماً سطح مستقل و قابل‌ارسال در بلوتوث نیستند.
