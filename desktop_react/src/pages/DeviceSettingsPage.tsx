import { AlertTriangle, MonitorCog } from "lucide-react";
import { Select, SegmentedControl } from "glisse";
import { useApp } from "../app/AppContext";
import { useEffect, useRef, useState } from "react";
import { AppSlider, PageHeader, SettingLine, Surface } from "../components/ui";

export function DeviceSettingsPage() {
  const { device, connected, sendSetting } = useApp();
  const [backlight, setBacklight] = useState(device.backlight);
  const dirty = useRef(false);
  const enabled = connected;
  useEffect(() => { if (!dirty.current) setBacklight(device.backlight); }, [device.backlight]);
  useEffect(() => {
    if (!dirty.current) return;
    const timer = window.setTimeout(() => { dirty.current = false; void sendSetting("backlight", backlight); }, 160);
    return () => window.clearTimeout(timer);
  }, [backlight, sendSetting]);
  return <div className="page-stack">
    <PageHeader title="Audio Hub Settings" description="این تنظیمات مستقیماً از طریق AHPC v1 به ESP32-S3 ارسال می‌شوند." />
    {!enabled && <div className="warning-banner"><AlertTriangle size={17}/> برای تغییر تنظیمات سخت‌افزار، ابتدا به دستگاه وصل شو یا Demo mode را برای آزمایش انتخاب کن.</div>}
    <div className="two-column-grid">
      <Surface><div className="side-card-icon"><MonitorCog size={20}/></div><h2>Display settings</h2><p className="subtle-note">Backlight و تم نمایشگر ST7789</p>
        <SettingLine label="Backlight brightness"><AppSlider aria-label="Backlight brightness" min={0} max={255} value={Math.max(0, backlight)} disabled={!enabled} onValueChange={(value) => { dirty.current = true; setBacklight(value); }} /><b className="value-label">{backlight}/255</b></SettingLine>
        <SettingLine label="Display theme"><SegmentedControl aria-label="Display theme" value={device.theme ? "dark" : "light"} disabled={!enabled} onValueChange={(value) => void sendSetting("theme", value)} items={[{ value: "dark", label: "Dark" }, { value: "light", label: "Light" }]} /></SettingLine>
      </Surface>
      <Surface><div className="side-card-icon"><MonitorCog size={20}/></div><h2>Fonts & menu</h2><p className="subtle-note">مقادیر دقیق مطابق فهرست Firmware فعلی</p>
        <SettingLine label="English font"><Select aria-label="English font" disabled={!enabled} value={String(device.english_font)} onValueChange={(v) => void sendSetting("english_font", Number(v))} items={[{ value: "0", label: "Original" }, { value: "1", label: "DM Sans" }]} /></SettingLine>
        <SettingLine label="Persian font"><Select aria-label="Persian font" disabled={!enabled} value={String(device.persian_font)} onValueChange={(v) => void sendSetting("persian_font", Number(v))} items={[{ value: "0", label: "Noto Sans Arabic" }, { value: "1", label: "Vazirmatn" }, { value: "2", label: "Amiri" }]} /></SettingLine>
        <SettingLine label="English menu size"><Select aria-label="English menu size" disabled={!enabled} value={String(device.english_size)} onValueChange={(v) => void sendSetting("english_size", Number(v))} items={[{ value: "0", label: "Font 2" }, { value: "1", label: "Font 4" }, { value: "2", label: "Font 6" }]} /></SettingLine>
        <SettingLine label="Menu size"><Select aria-label="Menu size" disabled={!enabled} value={String(device.menu_size)} onValueChange={(v) => void sendSetting("menu_size", Number(v))} items={[{ value: "0", label: "Compact" }, { value: "1", label: "Standard" }]} /></SettingLine>
      </Surface>
    </div>
    <Surface interactive><h3>Device report</h3><div className="device-facts"><div><span>Firmware</span><strong>{device.firmware}</strong></div><div><span>Uptime</span><strong>{Math.floor(device.uptime_ms / 1000).toLocaleString()} s</strong></div><div><span>Backlight</span><strong>{device.backlight}</strong></div><div><span>Bluetooth AVRCP</span><strong>{device.avrc ? "Available" : "Unavailable"}</strong></div></div><p className="subtle-note">تنظیمات دسکتاپ در بخش قبل کاملاً مستقل از این صفحه‌اند و از اینجا فرمانی برای تغییر آن‌ها ارسال نمی‌شود.</p></Surface>
  </div>;
}
