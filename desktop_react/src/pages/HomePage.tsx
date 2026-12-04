import { Activity, Bluetooth, Cable, Check, ChevronRight, MonitorCog, Palette, RadioTower, RefreshCw, Sparkles } from "lucide-react";
import { Button, Combobox } from "glisse";
import { useApp } from "../app/AppContext";
import { ConnectionBadge, Metric, PageHeader, SectionTitle, Surface } from "../components/ui";
import { formatTime } from "../lib/protocol";

export function HomePage() {
  const { device, connected, connectionMode, connectionDetail, ports, selectedPort, setSelectedPort, scanPorts, connectSerial, startDemo, disconnect, setPage } = useApp();
  const trackName = device.title || "Nothing is playing";
  return <div className="page-stack">
    <PageHeader title="Audio Hub" description="کنترلر دسکتاپ، پلیر موسیقی و ابزارهای مدیریت دستگاه" actions={<ConnectionBadge />} />
    <Surface className="welcome-panel">
      <div className="welcome-copy"><span className="eyebrow">AUDIO HUB DESKTOP · 0.4.2</span><h2>همه‌چیز در یک فضای یکپارچه</h2><p>پخش موسیقی، تنظیمات دستگاه و طراحی نمایشگر را از همین‌جا مدیریت کن.</p>
        <div className="welcome-actions"><Button variant="filled" onClick={() => setPage("player")}>باز کردن پلیر</Button><Button onClick={() => setPage("designer")}>طراحی نمایشگر</Button></div>
      </div>
      <div className="welcome-orbit"><div className="orbit-ring orbit-ring-one"/><div className="orbit-ring orbit-ring-two"/><div className="orbit-core"><Sparkles size={32}/></div></div>
    </Surface>
    <div className="metric-grid">
      <Metric label="وضعیت اتصال" value={connected ? "متصل" : "قطع"} note={connectionDetail} icon={<Cable/>} />
      <Metric label="Bluetooth" value={device.a2dp && device.avrc ? "آماده" : "غیرفعال"} note={`A2DP ${device.a2dp ? "ON" : "OFF"} · AVRCP ${device.avrc ? "ON" : "OFF"}`} icon={<Bluetooth/>} />
      <Metric label="پخش" value={device.playback === 1 ? "در حال پخش" : device.playback === 2 ? "متوقف موقت" : "متوقف"} note={`${formatTime(device.position_ms)} / ${formatTime(device.duration_ms)}`} icon={<Activity/>} />
      <Metric label="Firmware" value={device.firmware} note={connectionMode === "demo" ? "شبیه‌ساز محلی" : "پروتکل AHPC v1"} icon={<RadioTower/>} />
    </div>
    <div className="two-column-grid">
      <Surface>
        <SectionTitle title="اتصال به دستگاه" hint="USB CDC · 115200 baud" action={<Button size="sm" icon={<RefreshCw/>} onClick={() => void scanPorts()}>اسکن پورت‌ها</Button>} />
        <div className="connection-form">
          <Combobox aria-label="Serial port" placeholder="Search COM port…" value={selectedPort || null} onValueChange={(value) => setSelectedPort(value || "")} items={ports.map((port) => ({ value: port, label: port }))} empty="No serial ports found" />
          <Button variant="filled" disabled={!selectedPort || connected} onClick={() => void connectSerial()}>اتصال</Button>
          <Button disabled={!connected} onClick={() => void disconnect()}>قطع اتصال</Button>
          <Button onClick={startDemo}>حالت Demo</Button>
        </div>
        <p className="subtle-note">برای اتصال USB، برنامهٔ دسکتاپ Windows را اجرا کن. پیش‌نمایش مرورگر فقط حالت Demo را پشتیبانی می‌کند.</p>
        <div className="connection-foot"><span className={connected ? "status-dot on" : "status-dot"}/>{connectionDetail}</div>
      </Surface>
      <Surface>
        <SectionTitle title="در حال پخش" hint="وضعیت دریافتی از AHPC v1" action={<Button size="sm" onClick={() => setPage("player")}>پلیر <ChevronRight size={14}/></Button>} />
        <div className="now-playing-row"><div className="mini-art"><span>♪</span></div><div className="now-playing-meta"><strong>{trackName}</strong><span>{device.artist || "هنوز اطلاعاتی دریافت نشده"}</span><small>{device.album || ""}</small></div><span className="now-playing-time">{formatTime(device.position_ms)}</span></div>
        <div className="now-playing-progress"><div style={{ width: `${device.duration_ms ? Math.min(100, device.position_ms / device.duration_ms * 100) : 0}%` }}/></div>
      </Surface>
    </div>
    <Surface>
      <SectionTitle title="فضاهای کاری" hint="هر بخش مستقل و قابل شخصی‌سازی است" />
      <div className="quick-grid">
        {[
          { title: "Music Player", description: "کنترل پخش و تجربهٔ موسیقی", icon: <Activity/>, page: "player" as const },
          { title: "Display Designer", description: "طراحی Preview نمایشگر 320×240", icon: <MonitorCog/>, page: "designer" as const },
          { title: "Widget Studio", description: "ساخت ویجت‌های دسکتاپ و دستگاه", icon: <Sparkles/>, page: "widgets" as const },
          { title: "RGB Studio", description: "پیکربندی افکت‌های RGB دستگاه", icon: <Palette/>, page: "rgb" as const },
        ].map((item) => <button className="quick-card" key={item.page} onClick={() => setPage(item.page)}><span className="quick-card-icon">{item.icon}</span><strong>{item.title}</strong><small>{item.description}</small><ChevronRight size={16}/></button>)}
      </div>
    </Surface>
    {!connected && <div className="info-banner"><Check size={16}/> می‌توانی قبل از اتصال سخت‌افزار، رابط و ابزارها را با Demo بررسی کنی. داده‌های Demo روی دستگاه واقعی اعمال نمی‌شوند.</div>}
  </div>;
}
