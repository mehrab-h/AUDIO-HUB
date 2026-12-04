import { useEffect, useState, type CSSProperties } from "react";
import { AlertTriangle, Lightbulb, RadioTower } from "lucide-react";
import { Button, Select,  Switch } from "glisse";
import { useApp } from "../app/AppContext";
import { AppSlider, PageHeader, SettingLine, Surface } from "../components/ui";

const effectNames = ["Static", "Breathing", "Rainbow", "Color Cycle", "Audio Pulse", "Audio Meter"];
export function RgbPage() {
  const { device, connected, sendRgb } = useApp();
  const [enabled, setEnabled] = useState(device.rgb_on);
  const [effect, setEffect] = useState(device.rgb_effect);
  const [brightness, setBrightness] = useState(device.rgb_brightness);
  const [speed, setSpeed] = useState(device.rgb_speed);
  const [hue, setHue] = useState(device.rgb_hue);
  const [sensitivity, setSensitivity] = useState(device.rgb_sensitivity);
  const [saving, setSaving] = useState(false);
  useEffect(() => {
    setEnabled(device.rgb_on); setEffect(device.rgb_effect); setBrightness(device.rgb_brightness);
    setSpeed(device.rgb_speed); setHue(device.rgb_hue); setSensitivity(device.rgb_sensitivity);
  }, [device.rgb_on, device.rgb_effect, device.rgb_brightness, device.rgb_speed, device.rgb_hue, device.rgb_sensitivity]);
  const apply = async () => { setSaving(true); try { await sendRgb(enabled, effect, brightness, speed, hue, sensitivity); } finally { window.setTimeout(() => setSaving(false), 350); } };
  return <div className="page-stack">
    <PageHeader title="RGB Studio" description="پروفایل نورپردازی قابل ارسال با فرمان RGB در AHPC v1." actions={<Button variant="filled" disabled={!connected || saving} loading={saving} onClick={() => void apply()}>اعمال پروفایل</Button>} />
    {!device.rgb_hw && <div className="warning-banner"><AlertTriangle size={17}/> Firmware فعلی گزارش می‌دهد RGB سخت‌افزاری آماده نیست. می‌توان پروفایل را ذخیره کرد، اما این وضعیت به معنی روشن‌شدن نوار LED واقعی نیست.</div>}
    <div className="rgb-layout">
      <Surface interactive className="rgb-preview-card"><div className="rgb-preview-orb" style={{ "--hue": hue } as CSSProperties}><span><Lightbulb size={30}/></span></div><div className="rgb-preview-title">{enabled ? effectNames[effect] : "Lighting disabled"}</div><p>{enabled ? `Hue ${hue}° · ${brightness}% brightness` : "برای پیش‌نمایش، نورپردازی را فعال کن."}</p><div className="rgb-hardware-line"><RadioTower size={16}/><span>{device.rgb_hw ? `Hardware ready · ${device.rgb_leds} LEDs` : "Hardware not detected"}</span></div></Surface>
      <Surface><SettingLine label="RGB lighting"><Switch aria-label="RGB lighting" checked={enabled} onCheckedChange={setEnabled}/></SettingLine>
        <SettingLine label="Effect"><Select aria-label="RGB effect" value={String(effect)} onValueChange={(v) => setEffect(Number(v))} items={effectNames.map((name, i) => ({ value: String(i), label: name }))}/></SettingLine>
        <SettingLine label="Brightness"><AppSlider aria-label="RGB brightness" min={0} max={100} value={brightness} onValueChange={setBrightness}/><b className="value-label">{brightness}%</b></SettingLine>
        <SettingLine label="Speed"><AppSlider aria-label="RGB speed" min={1} max={10} value={speed} onValueChange={setSpeed}/><b className="value-label">{speed}/10</b></SettingLine>
        <SettingLine label="Hue"><AppSlider aria-label="RGB hue" min={0} max={359} value={hue} onValueChange={setHue}/><b className="value-label">{hue}°</b></SettingLine>
        <SettingLine label="Audio sensitivity"><AppSlider aria-label="Audio sensitivity" min={1} max={10} value={sensitivity} onValueChange={setSensitivity}/><b className="value-label">{sensitivity}/10</b></SettingLine>
      </Surface>
    </div>
    <p className="subtle-note">افکت‌های Audio Pulse و Audio Meter فقط در صورت پشتیبانی Firmware/مسیر صوتی واقعی روی نوار LED رفتار صوتی خواهند داشت. این صفحه دادهٔ صوتی تولید یا ارسال نمی‌کند.</p>
  </div>;
}
