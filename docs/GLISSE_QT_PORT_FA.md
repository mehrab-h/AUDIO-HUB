# پیاده‌سازی Native مفاهیم Glisse در Audio Hub Desktop 0.3.1

## چرا بستهٔ `glisse` مستقیماً نصب نشده است؟

Glisse یک کتابخانهٔ کامپوننت React 18+ است (`npm install glisse`) و API آن بر پایهٔ JSX، CSS custom properties، DOM و رویدادهای React کار می‌کند. برنامهٔ Audio Hub Desktop در این شاخه با Python، PySide6 و Qt Widgets ساخته شده است؛ نصب npm در این معماری هیچ‌یک از کنترل‌های Qt را جایگزین نمی‌کند. بنابراین این پروژه یک **پورت Native و انتخابی از اصول، رفتارها و ریاضیات Glisse** دارد، نه خود بستهٔ React.

## متریال شیشه‌ای و افکت‌های منتقل‌شده

| مفهوم Glisse | پیاده‌سازی در Audio Hub | وضعیت |
|---|---|---|
| Glass / regular | `GlassPanel` با Backdrop نمونه‌برداری‌شده و Frost قابل تنظیم | فعال |
| Glass / clear | نمایش Backdrop شارپ با Tint سبک | فعال |
| Backdrop reading | `Backdrop` از `AmbientBackground` و کش با نسخهٔ تصویر | فعال |
| Bevel refraction | پورت numpy از `src/internal/optics.ts` و `refraction.ts` | فعال، CPU |
| Dispersion | نمونه‌برداری کانال‌های رنگی در طول مسیر شکست | فعال |
| Depth | عرض ناحیهٔ شکست، نسبت‌گرفته از ضلع کوتاه و محدودیت 36px | فعال و تنظیم‌پذیر |
| Zoom | بزرگ‌نمایی Backdrop حول مرکز سطح | فعال و تنظیم‌پذیر |
| Rim shine | خط و هالهٔ نور لبه | فعال و تنظیم‌پذیر |
| Corner shape | Round و Squircle در مسیر برش و هندسهٔ شکست | فعال |
| Press stretch | کشش در راستای drag و فشردگی عمود بر آن در IconButtonها | فعال و قابل خاموش‌کردن |
| Motion | انیمیشن Hover/Press، تغییر وضعیت Switch و انتقال Sidebar/کاور | فعال؛ با Performance Mode خاموش می‌شود |
| Tint / accent | شفافیت و Highlight سراسری به‌علاوهٔ Accent رنگی بر اساس کاور | فعال، با مدل رنگ Qt |
| RTL | جهت‌دهی Qt و Sidebar هماهنگ با فارسی/انگلیسی | فعال |

تنظیم‌ها در مسیر Desktop Settings → Glass Material قرار دارند. `regular` برای خوانایی متن روی سطح شیشه‌ای مناسب است و Frost/Blur مستقل دارد؛ `clear` برای نمایش واضح‌تر تصویر زیر سطح است و Blur را اعمال نمی‌کند.

## نگاشت کامپوننت‌ها به Qt

| Glisse برای React | معادل Native در این برنامه |
|---|---|
| `Glass` | `GlassPanel` و `SectionCard` |
| `Button` | `QPushButton` و `IconButton` با حالت اصلی/خطر/معمولی |
| `Switch` | `ToggleSwitch` سفارشی |
| `Checkbox` / `RadioGroup` | کنترل‌های استاندارد Qt در جاهایی که نیازند |
| `SegmentedControl` | `Segmented` |
| `Slider` / `Stepper` | `GlassSlider`، `SliderRow` و کنترل‌های عددی Qt |
| `Input` / `SearchField` / `Select` / `Combobox` | `QLineEdit`، `QComboBox` و کنترل‌های ورودی Qt |
| `Sidebar` | `Shell` + `NavButton` با Expanded / Compact / Auto-Hide |
| `Toolbar` | Header و نوار کنترل Player |
| `Menu` / `ContextMenu` | `QMenu` و منوهای استاندارد Qt |
| `Dialog` / `Modal` | `QDialog` / `QMessageBox` و پنل‌های Native |
| `TabBar` | `Segmented` + `QStackedWidget` |
| `ScrollArea` | `QScrollArea` با Scrollbarهای استایل‌شده |
| `Progress` / `Spinner` | Seek/progress rail، `QProgressBar` و وضعیت‌های در حال انجام Qt |
| `Sheet` | معادل یک‌به‌یک ندارد؛ پنل‌ها/دیالوگ‌های Qt استفاده می‌شوند |

کنترل‌های تکمیلی Glisse نیز به معادل‌های Native Qt نگاشت می‌شوند: `Checkbox` به `QCheckBox`، `RadioGroup` به `QButtonGroup`/`QRadioButton`، `Stepper` به `QSpinBox`، `Combobox` به `QComboBox`، `Tooltip` به `QToolTip`، `Popover` و `ContextMenu` به popup/`QMenu`، `Dialog` و `Modal` به `QDialog`، و `Sheet` به پنل یا دیالوگ Native (بدون رفتار drag/snap همسان). این‌ها APIهای React نیستند و تنها در جاهایی که جریان فعلی برنامه به آن‌ها نیاز دارد باید به‌کار روند.

این نگاشت به معنی آن نیست که تمام APIهای React یا تمام رفتارهای وب در Qt پیاده شده‌اند. در این نسخه همهٔ خانواده‌های اصلی متریال و کنترل‌های متداول معادل Native دارند، اما یک‌به‌یک بودن API، DOM و رفتارهای اختصاصی مرورگر تضمین نمی‌شود؛ هرجا Qt معادل رفتاری نداشته، از کنترل Native استفاده شده یا محدودیت صریحاً ثبت شده است.

## دسترس‌پذیری و تعامل

- کنترل‌های Icon-only نام دسترس‌پذیر را از Tooltip می‌گیرند؛ تنظیمات برای کنترل‌ها نام و توضیح مرتبط ثبت می‌کند.
- کنترل‌های قابل فوکوس با Tab در دسترس‌اند و برای فوکوس کیبورد نشانگر بصری دارند.
- تنظیمات فارسی/انگلیسی هم جهت Layout و هم Sidebar را کنترل می‌کند.
- Performance Mode انیمیشن‌ها و Refraction را خاموش می‌کند؛ گزینهٔ `press-stretch=none` تغییرشکل کشسان دکمه را غیرفعال می‌کند.
- Contrast و خوانایی با متن روشن روی سطوح تیره و `regular glass` حفظ می‌شود؛ انتخاب `clear` روی پس‌زمینهٔ شلوغ برای متن ریز توصیه نمی‌شود.

## محدودیت‌های واقعی

1. پورت فعلی GPU shader نیست؛ numpy روی CPU اجرا می‌شود و فقط نوار bevel پنل محاسبه می‌شود.
2. Backdrop از تصویر محیطی خود برنامه نمونه‌برداری می‌کند؛ این سیستم معادل خواندن دلخواه همهٔ پنجره‌ها و محتوای خارج از برنامه نیست.
3. `Glass` و controls در React از DOM و CSS خودشان استفاده می‌کنند؛ اینجا ظاهر/رفتارهای قابل انتقال با Qt بازسازی شده‌اند، نه کد React.
4. `Sheet` قابل کشیدن، پورتال‌های DOM، Router links، CSS variables و سیاست‌های browser/CORS در این معماری معنا یا معادل مستقیم ندارند.
5. پشتیبانی خودکار سیستم‌عامل برای reduced-transparency و prefers-contrast دقیقاً مثل وب Glisse پیاده نشده است؛ کاربر می‌تواند Performance Mode، شفافیت و Highlight را تنظیم کند.
6. اجرای Windows، DPI 125/150 درصد، کیفیت بصری روی GPUهای مختلف و تست طولانی باید در محیط Windows واقعی انجام شود.

## مرجع و مجوز

- پروژهٔ اصلی: https://github.com/0kzh/glisse
- دستورالعمل Skill: `skills/glisse/SKILL.md` در مخزن Glisse
- ریاضیات Refraction در این پروژه: `desktop_app/audiohub_desktop/refraction.py`
- مجوز MIT و متن کپی‌رایت: `THIRD_PARTY_NOTICES.md`
