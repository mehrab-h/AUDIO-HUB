import { useRef, useState, type ChangeEvent, type CSSProperties } from "react";
import {
  Brush, Check, LayoutPanelLeft,
  Palette, RotateCcw, Settings2, Sparkles, Upload, WandSparkles,
} from "lucide-react";
import { Button, Combobox, Dialog, Glass, Menu, SegmentedControl, Select, Switch, TabBar } from "glisse";
import { useApp } from "../app/AppContext";
import type { DesktopSettings } from "../app/types";
import { AppSlider, PageHeader, SectionTitle, SettingLine, Surface } from "../components/ui";
import { GlisseLabSheet } from "../components/GlisseLabSheet";

type SettingsTab = "general" | "ambient" | "glass" | "motion";

const settingsTabs = [
  { value: "general", label: "چیدمان", icon: <LayoutPanelLeft /> },
  { value: "ambient", label: "پس‌زمینه", icon: <Brush /> },
  { value: "glass", label: "Liquid Glass", icon: <Sparkles /> },
  { value: "motion", label: "حرکت و کارایی", icon: <Settings2 /> },
];

export function DesktopSettingsPage() {
  const { settings, updateSetting, resetSettings, importLegacy } = useApp();
  const importRef = useRef<HTMLInputElement>(null);
  const [activeTab, setActiveTab] = useState<SettingsTab>("general");
  const [importMessage, setImportMessage] = useState("");
  const [resetOpen, setResetOpen] = useState(false);
  const [labOpen, setLabOpen] = useState(false);
  const set = <K extends keyof DesktopSettings>(key: K, value: DesktopSettings[K]) => updateSetting(key, value);

  const handleImport = async (event: ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (!file) return;
    try {
      importLegacy(JSON.parse(await file.text()));
      setImportMessage(`تنظیمات ${file.name} وارد شد.`);
    } catch (error) {
      setImportMessage(`ورود فایل ناموفق بود: ${String(error)}`);
    }
  };

  const confirmReset = () => {
    resetSettings();
    setResetOpen(false);
    setImportMessage("تنظیمات دسکتاپ به مقادیر پیش‌فرض برگشت.");
  };

  return <div className="page-stack desktop-settings-page">
    <PageHeader
      title="Desktop Settings"
      description="تنظیمات ظاهر، رفتار و متریال برنامهٔ ویندوز. تغییرات به‌صورت خودکار ذخیره می‌شوند."
      actions={<>
        <input ref={importRef} className="visually-hidden" type="file" accept="application/json,.json" onChange={(event) => void handleImport(event)} />
        <Button size="sm" icon={<Sparkles />} onClick={() => setLabOpen(true)}>Glisse Playground</Button>
        <Menu aria-label="Settings actions" icon={<Settings2 />} items={[
          { label: "Import Qt settings", icon: <Upload />, onSelect: () => importRef.current?.click() },
          "separator",
          { label: "Reset desktop settings", icon: <RotateCcw />, destructive: true, onSelect: () => setResetOpen(true) },
        ]} />
      </>}
    />

    {importMessage && <div className="info-banner"><Check size={16} />{importMessage}</div>}

    <TabBar
      className="desktop-settings-tabs"
      aria-label="Desktop settings sections"
      value={activeTab}
      onValueChange={(value) => setActiveTab(value as SettingsTab)}
      items={settingsTabs}
    />

    {activeTab === "general" && <div className="settings-tab-columns">
      <Surface>
        <SectionTitle title="زبان و ساختار رابط" hint="جهت صفحه با زبان فارسی و انگلیسی هماهنگ می‌شود." />
        <SettingLine label="زبان برنامه" description="زبان و جهت پیش‌فرض رابط دسکتاپ.">
          <SegmentedControl aria-label="Interface language" value={settings.language} onValueChange={(value) => set("language", value as DesktopSettings["language"])} items={[
            { value: "fa", label: "فارسی" }, { value: "en", label: "English" },
          ]} />
        </SettingLine>
        <SettingLine label="حالت سایدبار" description="نمایش کامل، فقط آیکن یا بازشدن هنگام نزدیک‌شدن به لبه.">
          <SegmentedControl aria-label="Sidebar mode" value={settings.sidebar_mode} onValueChange={(value) => set("sidebar_mode", value as DesktopSettings["sidebar_mode"])} items={[
            { value: "expanded", label: "کامل" }, { value: "compact", label: "فشرده" }, { value: "auto", label: "خودکار" },
          ]} />
        </SettingLine>
        <SettingLine label="چیدمان پلیر" description="ساختار صفحهٔ پخش موسیقی.">
          <SegmentedControl aria-label="Player layout" value={settings.player_layout} onValueChange={(value) => set("player_layout", value as DesktopSettings["player_layout"])} items={[
            { value: "center", label: "مرکزی" }, { value: "split", label: "دو بخشی" }, { value: "floating", label: "شناور" },
          ]} />
        </SettingLine>
        <SettingLine label="سبک پس‌زمینهٔ پلیر">
          <Select aria-label="Backdrop mode" value={settings.backdrop_mode} onValueChange={(value) => set("backdrop_mode", value as DesktopSettings["backdrop_mode"])} items={[
            { value: "album", label: "Album Art Blur" }, { value: "signature", label: "Signature Dark" }, { value: "hybrid", label: "Adaptive Hybrid" },
          ]} />
        </SettingLine>
      </Surface>

      <Surface interactive>
        <div className="settings-feature-icon"><LayoutPanelLeft size={22} /></div>
        <h3>Navigation system</h3>
        <p className="subtle-note">ناوبری اصلی برنامه با Sidebar خود Glisse ساخته شده است. جمع‌شدن به حالت آیکن، حالت بازشونده و ScrollArea برای فهرست بلند صفحات فعال هستند.</p>
        <div className="settings-feature-list">
          <span><Check size={15} /> Glisse Sidebar و SidebarProvider</span>
          <span><Check size={15} /> Toolbar سراسری با عنوان و عملیات</span>
          <span><Check size={15} /> کنترل جهت صفحه بر اساس زبان</span>
        </div>
      </Surface>
    </div>}

    {activeTab === "ambient" && <div className="settings-tab-columns">
      <Surface>
        <SectionTitle title="Ambient backdrop" hint="پس‌زمینهٔ پویا و هماهنگ با تصویر آلبوم در Music Player." />
        <SettingLine label="نمایش پس‌زمینهٔ آلبوم" description="تصویر جلد آهنگ به‌عنوان زمینهٔ محو پلیر استفاده می‌شود.">
          <Switch aria-label="Album artwork backdrop" checked={settings.album_backdrop} onCheckedChange={(value) => set("album_backdrop", value)} />
        </SettingLine>
        <SettingLine label="شدت محوشدگی">
          <AppSlider aria-label="Album blur strength" min={0} max={100} value={settings.blur} onValueChange={(value) => set("blur", value)} />
          <b className="value-label">{settings.blur}%</b>
        </SettingLine>
        <SettingLine label="تیرگی لایهٔ رویی">
          <AppSlider aria-label="Backdrop darkness" min={0} max={100} value={settings.darkness} onValueChange={(value) => set("darkness", value)} />
          <b className="value-label">{settings.darkness}%</b>
        </SettingLine>
        <SettingLine label="اشباع رنگ">
          <AppSlider aria-label="Backdrop saturation" min={0} max={100} value={settings.saturation} onValueChange={(value) => set("saturation", value)} />
          <b className="value-label">{settings.saturation}%</b>
        </SettingLine>
        <SettingLine label="شدت Ambient glow">
          <AppSlider aria-label="Ambient glow" min={0} max={100} value={settings.glow} onValueChange={(value) => set("glow", value)} />
          <b className="value-label">{settings.glow}%</b>
        </SettingLine>
      </Surface>

      <Surface interactive className="ambient-preview-card">
        <div className="settings-feature-icon"><Palette size={22} /></div>
        <h3>Artwork-driven atmosphere</h3>
        <div className="ambient-preview-art"><div className="ambient-preview-disc">♪</div><div><strong>Album ambience</strong><small>Blur · Saturation · Glow</small></div></div>
        <p className="subtle-note">وقتی تصویر آلبوم در دسترس باشد، پس‌زمینهٔ پلیر از همان تصویر تغذیه می‌شود. در غیر این صورت، زمینهٔ جایگزین استفاده می‌شود.</p>
      </Surface>
    </div>}

    {activeTab === "glass" && <div className="settings-tab-columns glass-settings-columns">
      <div className="settings-stack">
        <Surface>
          <SectionTitle title="Liquid Glass material" hint="مقادیر زیر به متغیرهای رسمی --lg-* در Glisse متصل هستند." />
          <SettingLine label="نوع متریال" description="Regular برای خوانایی بیشتر، Clear برای نمایش زمینهٔ تصویری.">
            <SegmentedControl aria-label="Glass variant" value={settings.glass_variant} onValueChange={(value) => set("glass_variant", value as DesktopSettings["glass_variant"])} items={[
              { value: "regular", label: "Regular" }, { value: "clear", label: "Clear" },
            ]} />
          </SettingLine>
          <SettingLine label="شفافیت شیشه">
            <AppSlider aria-label="Glass transparency" min={0} max={100} value={settings.glass_transparency} onValueChange={(value) => set("glass_transparency", value)} />
            <b className="value-label">{settings.glass_transparency}%</b>
          </SettingLine>
          <SettingLine label="میزان Blur متریال">
            <AppSlider aria-label="Glass blur" min={0} max={100} value={settings.glass_blur} onValueChange={(value) => set("glass_blur", value)} />
            <b className="value-label">{settings.glass_blur}px</b>
          </SettingLine>
          <SettingLine label="Edge highlight">
            <AppSlider aria-label="Glass edge highlight" min={0} max={100} value={settings.edge_highlight} onValueChange={(value) => set("edge_highlight", value)} />
            <b className="value-label">{settings.edge_highlight}%</b>
          </SettingLine>
          <SettingLine label="Refraction" description="شکست نور و خم‌شدن تصویر پشت لبه‌های شیشه.">
            <Switch aria-label="Refraction" checked={settings.refraction} onCheckedChange={(value) => set("refraction", value)} />
          </SettingLine>
          <SettingLine label="قدرت شکست نور">
            <AppSlider aria-label="Refraction intensity" disabled={!settings.refraction} min={0} max={100} value={settings.refraction_strength} onValueChange={(value) => set("refraction_strength", value)} />
            <b className="value-label">{settings.refraction_strength}%</b>
          </SettingLine>
          <SettingLine label="Dispersion">
            <AppSlider aria-label="Glass dispersion" min={0} max={100} value={settings.glass_dispersion} onValueChange={(value) => set("glass_dispersion", value)} />
            <b className="value-label">{settings.glass_dispersion}%</b>
          </SettingLine>
          <SettingLine label="Depth">
            <AppSlider aria-label="Glass depth" min={5} max={50} value={settings.glass_depth} onValueChange={(value) => set("glass_depth", value)} />
            <b className="value-label">{settings.glass_depth}</b>
          </SettingLine>
          <SettingLine label="Zoom">
            <AppSlider aria-label="Glass zoom" min={80} max={140} value={settings.glass_zoom} onValueChange={(value) => set("glass_zoom", value)} />
            <b className="value-label">{settings.glass_zoom}%</b>
          </SettingLine>
          <SettingLine label="Rim shine">
            <AppSlider aria-label="Rim shine" min={0} max={150} value={settings.glass_rim_shine} onValueChange={(value) => set("glass_rim_shine", value)} />
            <b className="value-label">{settings.glass_rim_shine}%</b>
          </SettingLine>
        </Surface>

        <Surface>
          <SectionTitle title="شکل و رفتار سطح" hint="این گزینه فقط روی سطح شیشه‌ای قابل کشیدن اثر دارد؛ دکمه‌ها و Switchها اندازهٔ ثابت دارند." />
          <SettingLine label="شکل گوشه‌ها">
            <SegmentedControl aria-label="Glass corner shape" value={settings.glass_corner_shape} onValueChange={(value) => set("glass_corner_shape", value as DesktopSettings["glass_corner_shape"])} items={[
              { value: "round", label: "Round" }, { value: "squircle", label: "Squircle" },
            ]} />
          </SettingLine>
          <SettingLine label="کشسانی هنگام Drag" description="سطح پیش‌نمایش پایین را با ماوس بکش؛ در حالت فعال کش می‌آید و در حالت خاموش شکلش ثابت می‌ماند.">
            <SegmentedControl className="press-stretch-choice" dir="ltr" aria-label="Glass press stretch" value={settings.glass_press_stretch} onValueChange={(value) => set("glass_press_stretch", value as DesktopSettings["glass_press_stretch"])} items={[
              { value: "normal", label: "فعال" }, { value: "none", label: "خاموش" },
            ]} />
          </SettingLine>
          <SettingLine label="رنگ Tint شیشه">
            <input aria-label="Glass tint color" className="settings-color-input" type="color" value={settings.glass_tint_color} onChange={(event) => set("glass_tint_color", event.target.value.toUpperCase())} />
          </SettingLine>
          <SettingLine label="رنگ Accent دکمه و Slider">
            <input aria-label="Glisse accent color" className="settings-color-input" type="color" value={settings.glass_accent_color} onChange={(event) => set("glass_accent_color", event.target.value.toUpperCase())} />
          </SettingLine>
          <SettingLine label="رنگ Switch روشن">
            <input aria-label="Switch on color" className="settings-color-input" type="color" value={settings.glass_switch_on_color} onChange={(event) => set("glass_switch_on_color", event.target.value.toUpperCase())} />
          </SettingLine>
          <SettingLine label="رنگ Switch خاموش">
            <input aria-label="Switch off color" className="settings-color-input" type="color" value={settings.glass_switch_off_color} onChange={(event) => set("glass_switch_off_color", event.target.value.toUpperCase())} />
          </SettingLine>
          <p className="subtle-note">رنگ Switch مستقل از Accent است. پیش‌فرض روشن سبز و خاموش خاکستری است؛ هر دو را می‌توانی از این قسمت تغییر بدهی.</p>
        </Surface>
      </div>

      <div className="settings-stack">
        <Surface className="glass-preview-surface">
          <SectionTitle title="پیش‌نمایش زندهٔ Glass" hint="خود سطح شیشه‌ای را بگیر و بکش؛ تغییرات همین‌جا فوراً اعمال می‌شوند." />
          <div className="glass-preview-stage">
            <div className="glass-preview-backdrop" data-glisse-backdrop="">
              <span className="glass-preview-light light-one" />
              <span className="glass-preview-light light-two" />
              <span className="glass-preview-light light-three" />
            </div>
            <Glass
              className="glass-preview-lens"
              interactive={!settings.performance_mode}
              variant={settings.glass_variant}
              style={{ borderRadius: 26, padding: 22, "--lg-press-stretch": settings.animations ? settings.glass_press_stretch : "none" } as CSSProperties}
            >
              <div className="glass-preview-brand"><Sparkles size={25} /><span>Audio Hub</span></div>
              <strong>Liquid Glass</strong>
              <small>Interactive surface · {settings.glass_variant}</small>
              <div className="glass-preview-mini-line" />
            </Glass>
          </div>
          <p className="subtle-note">Glisse برای شکست تصویر به یک backdrop واقعی نیاز دارد. این پیش‌نمایش از زمینهٔ رنگی مشخص‌شده با data-glisse-backdrop استفاده می‌کند.</p>
        </Surface>

        <Surface>
          <SectionTitle title="وضعیت رنگ کنترل‌ها" />
          <div className="switch-color-preview">
            <div><span>خاموش</span><Switch aria-label="Off-state example" checked={false} onCheckedChange={() => undefined} /></div>
            <div><span>روشن</span><Switch aria-label="On-state example" checked={true} onCheckedChange={() => undefined} /></div>
          </div>
          <p className="subtle-note">متغیرهای رسمی Glisse: <code>--lg-on</code> و <code>--lg-off</code>.</p>
        </Surface>
      </div>
    </div>}

    {activeTab === "motion" && <div className="settings-tab-columns">
      <Surface>
        <SectionTitle title="Motion & performance" hint="برای سیستم‌های ضعیف‌تر می‌توانی جلوه‌های متحرک را کاهش بدهی." />
        <SettingLine label="Animations" description="حرکت‌های تعاملی و انتقال صفحه.">
          <Switch aria-label="Animations" checked={settings.animations} onCheckedChange={(value) => set("animations", value)} />
        </SettingLine>
        <SettingLine label="Ambient motion" description="نورهای متحرک و جلوه‌های محیطی پس‌زمینه.">
          <Switch aria-label="Ambient motion" checked={settings.ambient_motion} onCheckedChange={(value) => set("ambient_motion", value)} />
        </SettingLine>
        <SettingLine label="Performance mode" description="حرکت و افکت‌های سنگین را محدود می‌کند.">
          <Switch aria-label="Performance mode" checked={settings.performance_mode} onCheckedChange={(value) => set("performance_mode", value)} />
        </SettingLine>
        <SettingLine label="سبک انتقال صفحه">
          <SegmentedControl aria-label="Transition style" value={settings.transition_style} onValueChange={(value) => set("transition_style", value as DesktopSettings["transition_style"])} items={[
            { value: "fade", label: "Fade" }, { value: "slide", label: "Slide" }, { value: "scale", label: "Scale" },
          ]} />
        </SettingLine>
        <SettingLine label="مدت انتقال">
          <AppSlider aria-label="Transition duration" min={100} max={1200} step={25} value={settings.transition_ms} onValueChange={(value) => set("transition_ms", value)} />
          <b className="value-label">{settings.transition_ms}ms</b>
        </SettingLine>
      </Surface>

      <Surface>
        <div className="settings-feature-icon"><WandSparkles size={22} /></div>
        <h3>Artwork & visualizer</h3>
        <SettingLine label="Automatic artwork lookup" description="جست‌وجوی خودکار جلد آهنگ از iTunes.">
          <Switch aria-label="Automatic artwork lookup" checked={settings.auto_artwork_lookup} onCheckedChange={(value) => set("auto_artwork_lookup", value)} />
        </SettingLine>
        <SettingLine label="منبع Visualizer">
          <Combobox aria-label="Visualizer source" value={settings.visualizer_source} onValueChange={(value) => value && set("visualizer_source", value as DesktopSettings["visualizer_source"])} items={[
            { value: "auto", label: "Preview animation" }, { value: "loopback", label: "Windows loopback (در دست توسعه)", disabled: true },
          ]} />
        </SettingLine>
        <p className="subtle-note">منبع Loopback ویندوز هنوز به WASAPI متصل نیست؛ این گزینه فقط برای نمایش وضعیت توسعه نگه داشته شده و فعلاً خروجی واقعی صدا تولید نمی‌کند.</p>
      </Surface>
    </div>}

    <Dialog
      open={resetOpen}
      onOpenChange={setResetOpen}
      title="Reset desktop settings?"
      description="تمام تنظیمات ظاهری دسکتاپ، از جمله Liquid Glass، به مقادیر پیش‌فرض برمی‌گردند. چیدمان نمایشگر دستگاه و Firmware تغییری نمی‌کنند."
      actions={<><Button onClick={() => setResetOpen(false)}>Cancel</Button><Button destructive variant="filled" onClick={confirmReset}>Reset settings</Button></>}
    />

    <GlisseLabSheet open={labOpen} onOpenChange={setLabOpen} />
  </div>;
}
