# Firmware همراه نسخه Windows Desktop 0.1

- مبنای هر دو Firmware: Stage 6.9.10 Bugfix.
- تغییر Host Protocol فقط در `ESP32_S3_Main_Node` و شماره Stage 6.9.11 اعمال شده است.
- پروژه `ESP32_Classic_Node` عمداً دست‌نخورده باقی مانده است.
- برای ارتباط Desktop، فقط S3 را با `platformio.ini` داخل همین پوشه Build/Upload کن.
- پروتکل USB PC↔S3 در `../docs/AHPC_PROTOCOL_V1_FA.md` است؛ پروتکل UART بین بردها تغییری نکرده.
