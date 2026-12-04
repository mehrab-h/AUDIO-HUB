import { useEffect, useMemo, useState, type CSSProperties, type MouseEvent } from "react";
import {
  Activity, Bluetooth, Blocks, Cable, Home, MonitorCog,
  Music2, Palette, Settings2, SlidersHorizontal, Sparkles, Wrench,
} from "lucide-react";
import {
  Sidebar, SidebarContent, SidebarFooter, SidebarGroup, SidebarGroupContent,
  SidebarGroupLabel, SidebarHeader, SidebarInset, SidebarMenu, SidebarMenuButton,
  ScrollArea, SidebarMenuItem, SidebarProvider, SidebarSeparator, SidebarTrigger, Toolbar, ToolbarTitle,
} from "glisse";
import { AppProvider, useApp } from "./app/AppContext";
import type { PageKey } from "./app/types";
import { HomePage } from "./pages/HomePage";
import { PlayerPage } from "./pages/PlayerPage";
import { DesignerPage } from "./pages/DesignerPage";
import { WidgetsPage } from "./pages/WidgetsPage";
import { RgbPage } from "./pages/RgbPage";
import { DesktopSettingsPage } from "./pages/DesktopSettingsPage";
import { DeviceSettingsPage } from "./pages/DeviceSettingsPage";
import { DiagnosticsPage } from "./pages/DiagnosticsPage";

const navigation: Array<{ key: PageKey; label: string; english: string; icon: typeof Home; group: "workspace" | "settings" }> = [
  { key: "home", label: "خانه", english: "Home", icon: Home, group: "workspace" },
  { key: "player", label: "پخش موسیقی", english: "Music Player", icon: Music2, group: "workspace" },
  { key: "designer", label: "طراحی نمایشگر", english: "Display Designer", icon: MonitorCog, group: "workspace" },
  { key: "widgets", label: "استودیو ویجت", english: "Widget Studio", icon: Blocks, group: "workspace" },
  { key: "rgb", label: "استودیو RGB", english: "RGB Studio", icon: Palette, group: "workspace" },
  { key: "desktop", label: "تنظیمات دسکتاپ", english: "Desktop Settings", icon: Settings2, group: "settings" },
  { key: "device", label: "تنظیمات دستگاه", english: "Device Settings", icon: SlidersHorizontal, group: "settings" },
  { key: "diagnostics", label: "عیب‌یابی", english: "Diagnostics", icon: Activity, group: "settings" },
];

function hexToRgba(hex: string, alpha: number) {
  const value = hex.replace("#", "");
  const red = Number.parseInt(value.slice(0, 2), 16);
  const green = Number.parseInt(value.slice(2, 4), 16);
  const blue = Number.parseInt(value.slice(4, 6), 16);
  return `rgba(${red}, ${green}, ${blue}, ${Math.max(0, Math.min(1, alpha)).toFixed(3)})`;
}

const pageTitles: Record<PageKey, string> = {
  home: "Audio Hub", player: "Music Player", designer: "Device Display Designer", widgets: "Widget Studio",
  rgb: "RGB Studio", desktop: "Desktop Settings", device: "Audio Hub Settings", diagnostics: "Diagnostics",
};

function AppFrame() {
  const { page, setPage, settings, connected, connectionMode, device, startDemo, disconnect } = useApp();
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [autoOpen, setAutoOpen] = useState(false);
  const rtl = settings.language === "fa";
  const collapseMode = settings.sidebar_mode === "compact" ? "icon" : settings.sidebar_mode === "expanded" ? "none" : "offcanvas";
  const sidebarVisible = settings.sidebar_mode === "auto" ? autoOpen : sidebarOpen;
  const currentPage = useMemo(() => navigation.find((item) => item.key === page), [page]);
  const rootStyle: CSSProperties = {
    "--lg-fill": settings.glass_accent_color,
    "--lg-on": settings.glass_switch_on_color,
    "--lg-off": settings.glass_switch_off_color,
    "--lg-glass": hexToRgba(settings.glass_tint_color, Math.max(0.05, 1 - settings.glass_transparency / 100)),
    "--lg-blur": `${settings.glass_blur}px`,
    "--lg-glass-bend": String(settings.refraction_strength / 100),
    "--lg-glass-depth": String(settings.glass_depth / 50),
    "--lg-glass-dispersion": String(settings.glass_dispersion / 100),
    "--lg-glass-zoom": String(settings.glass_zoom / 100),
    "--lg-rim-shine": String((settings.glass_rim_shine / 150) * (settings.edge_highlight / 100)),
    "--lg-corner-shape": settings.glass_corner_shape,
    // Stretch is a Glass-surface behaviour; Glisse controls are kept stable by CSS below.
    "--lg-press-stretch": settings.glass_press_stretch,
    "--lg-sidebar-width": "254px",
    "--lg-sidebar-width-icon": "64px",
    "--transition-ms": `${settings.transition_ms}ms`,
  } as CSSProperties;
  useEffect(() => {
    // Keep theme tokens on <html> as well as .app-root. Glisse Combobox menus
    // are portaled to document.body, so they would otherwise lose the user's
    // tint, accent and glass settings while the rest of the app has them.
    const html = document.documentElement;
    Object.entries(rootStyle).forEach(([name, value]) => html.style.setProperty(name, String(value)));
  }, [settings]);

  useEffect(() => {
    document.documentElement.lang = settings.language;
    document.documentElement.dir = rtl ? "rtl" : "ltr";
    document.documentElement.dataset.theme = "dark";
    document.documentElement.dataset.glisseRefraction = settings.refraction && !settings.performance_mode ? "on" : "off";
  }, [settings.language, settings.refraction, settings.performance_mode, rtl]);
  const handleEdge = (event: MouseEvent<HTMLDivElement>) => {
    if (settings.sidebar_mode !== "auto") return;
    const nearEdge = rtl ? event.clientX > window.innerWidth - 10 : event.clientX < 10;
    if (nearEdge) setAutoOpen(true);
  };
  const pageContent = {
    home: <HomePage/>, player: <PlayerPage/>, designer: <DesignerPage/>, widgets: <WidgetsPage/>,
    rgb: <RgbPage/>, desktop: <DesktopSettingsPage/>, device: <DeviceSettingsPage/>, diagnostics: <DiagnosticsPage/>,
  }[page];
  return <div className={`app-root ${settings.animations && !settings.performance_mode ? "motion-enabled" : "motion-disabled"} ${settings.ambient_motion && !settings.performance_mode ? "ambient-enabled" : "ambient-disabled"}`} style={rootStyle} data-theme="dark" data-glisse-refraction={settings.refraction && !settings.performance_mode ? "on" : "off"} onMouseMove={handleEdge} onMouseLeave={() => { if (settings.sidebar_mode === "auto") setAutoOpen(false); }}>
    <div className="app-backdrop" data-glisse-backdrop="" aria-hidden="true"/>
    <SidebarProvider open={sidebarVisible} onOpenChange={(open) => settings.sidebar_mode === "auto" ? setAutoOpen(open) : setSidebarOpen(open)}>
      <Sidebar onMouseEnter={() => { if (settings.sidebar_mode === "auto") setAutoOpen(true); }} onMouseLeave={() => { if (settings.sidebar_mode === "auto") setAutoOpen(false); }} aria-label="Audio Hub navigation" value={page} onValueChange={(value) => { if (value) setPage(value as PageKey); }} collapsible={collapseMode}>
        <SidebarHeader>
          <div className="brand-row"><div className="brand-mark">M</div><div className="brand-name"><strong>Audio Hub</strong><small>Desktop Control</small></div><SidebarTrigger/></div>
        </SidebarHeader>
        <ScrollArea bar={54} foot={58}><SidebarContent>
          <SidebarGroup><SidebarGroupLabel>{rtl ? "فضای کاری" : "WORKSPACE"}</SidebarGroupLabel><SidebarGroupContent><SidebarMenu>
            {navigation.filter((item) => item.group === "workspace").map(({ key, label, english, icon: Icon }) => <SidebarMenuItem key={key}><SidebarMenuButton value={key} tooltip={rtl ? label : english}><Icon/><span>{rtl ? label : english}</span></SidebarMenuButton></SidebarMenuItem>)}
          </SidebarMenu></SidebarGroupContent></SidebarGroup>
          <SidebarSeparator/>
          <SidebarGroup><SidebarGroupLabel>{rtl ? "سیستم" : "SYSTEM"}</SidebarGroupLabel><SidebarGroupContent><SidebarMenu>
            {navigation.filter((item) => item.group === "settings").map(({ key, label, english, icon: Icon }) => <SidebarMenuItem key={key}><SidebarMenuButton value={key} tooltip={rtl ? label : english}><Icon/><span>{rtl ? label : english}</span></SidebarMenuButton></SidebarMenuItem>)}
          </SidebarMenu></SidebarGroupContent></SidebarGroup>
        </SidebarContent></ScrollArea>
        <SidebarFooter>
          <div className="sidebar-connection"><span className={connected ? "status-dot on" : "status-dot"}/><div><strong>{connected ? (connectionMode === "demo" ? "Demo link" : "Device online") : "Offline"}</strong><small>{connected ? device.firmware : "AHPC v1"}</small></div></div>
        </SidebarFooter>
      </Sidebar>
      <SidebarInset>
        <div className="main-shell">
          <Toolbar aria-label="Audio Hub toolbar" items={[
            <ToolbarTitle title={currentPage?.english || pageTitles[page]} subtitle={rtl ? "کنترل و شخصی‌سازی دستگاه" : "Device control and customization"}/>,
            "spacer",
            [{ label: connected ? "Disconnect" : "Start demo", icon: connected ? <Cable/> : <Sparkles/>, onSelect: () => connected ? void disconnect() : startDemo() }],
            [{ label: "Bluetooth", icon: <Bluetooth/>, disabled: !device.a2dp }],
          ]}/>
          <main className={`main-content transition-${settings.transition_style}`} key={page}>{pageContent}</main>
          <footer className="app-footer"><span><span className={connected ? "status-dot on" : "status-dot"}/>{connected ? connectionMode === "demo" ? "Demo simulator" : "Audio Hub connected" : "Not connected"}</span><span>AHPC v1 · Audio Hub Desktop 0.4.3</span></footer>
        </div>
      </SidebarInset>
    </SidebarProvider>
    {settings.sidebar_mode === "auto" && !autoOpen && <button className={`sidebar-edge-handle ${rtl ? "edge-right" : "edge-left"}`} aria-label="Reveal sidebar" onMouseEnter={() => setAutoOpen(true)}><Wrench size={14}/></button>}
  </div>;
}

export default function App() {
  return <AppProvider><AppFrame/></AppProvider>;
}
