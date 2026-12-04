import { useEffect, useMemo, useState } from "react";
import { ArrowDown, ArrowUp, Blocks, Code2, Monitor, Plus, Smartphone, Trash2 } from "lucide-react";
import { Button, Input, Select } from "glisse";
import { useApp } from "../app/AppContext";
import type { LayoutElement } from "../app/types";
import { PageHeader, SectionTitle, Surface } from "../components/ui";
import { formatTime } from "../lib/protocol";

 type Target = "desktop" | "device" | "universal";
 type ComponentKind = "text" | "shape" | "image" | "visualizer" | "track" | "volume";
 interface WidgetDefinition { id: string; name: string; target: Target; components: Array<{ type: ComponentKind; text: string; color: string }>; }
 interface BoardItem { type: string; name: string; }
 const STORAGE_KEY = "audiohub.custom.widgets.v1";
 const BOARD_KEY = "audiohub.widgets.board.v1";
 const library = [
  { name: "Clock", type: "clock", target: "universal" as const, description: "نمایش ساعت محلی" },
  { name: "Track Info", type: "track", target: "universal" as const, description: "عنوان و هنرمند آهنگ" },
  { name: "Album Cover", type: "cover", target: "universal" as const, description: "تصویر کاور آلبوم" },
  { name: "Progress Rail", type: "progress", target: "universal" as const, description: "نوار پیشرفت ترک" },
  { name: "Volume", type: "volume", target: "universal" as const, description: "نمایش سطح صدا" },
  { name: "RGB Status", type: "rgb", target: "universal" as const, description: "وضعیت پروفایل RGB" },
  { name: "Connection", type: "status", target: "universal" as const, description: "وضعیت اتصال Audio Hub" },
  { name: "Visualizer", type: "visualizer", target: "universal" as const, description: "پیش‌نمایش Visualizer" },
 ];
 const componentKinds: ComponentKind[] = ["text", "shape", "image", "visualizer", "track", "volume"];
 const defaultComponents: WidgetDefinition["components"] = [{ type: "text", text: "Audio Hub", color: "#60d8ed" }];
 const defaultWidgetDefinitions = (): WidgetDefinition[] => {
  try { const data = JSON.parse(localStorage.getItem(STORAGE_KEY) || "[]"); return Array.isArray(data) ? data.filter((x) => x && typeof x.name === "string" && Array.isArray(x.components)) : []; }
  catch { return []; }
 };
 const defaultBoard = (): BoardItem[] => {
  try { const data = JSON.parse(localStorage.getItem(BOARD_KEY) || "[]"); return Array.isArray(data) ? data.filter((x) => x && typeof x.type === "string").slice(0, 24) : []; }
  catch { return []; }
 };

export function WidgetsPage() {
  const { device, connected, artworkUrl, layout, setLayout, setPage } = useApp();
  const [widgets, setWidgets] = useState<WidgetDefinition[]>(defaultWidgetDefinitions);
  const [board, setBoard] = useState<BoardItem[]>(defaultBoard);
  const [name, setName] = useState("My Widget");
  const [target, setTarget] = useState<Target>("desktop");
  const [components, setComponents] = useState<WidgetDefinition["components"]>(defaultComponents);
  const [componentType, setComponentType] = useState<ComponentKind>("text");
  const [selectedSaved, setSelectedSaved] = useState("");
  const [clock, setClock] = useState(new Date());
  const [notice, setNotice] = useState("");

  useEffect(() => localStorage.setItem(STORAGE_KEY, JSON.stringify(widgets)), [widgets]);
  useEffect(() => localStorage.setItem(BOARD_KEY, JSON.stringify(board)), [board]);
  useEffect(() => {
    const timer = window.setInterval(() => setClock(new Date()), 1000);
    return () => window.clearInterval(timer);
  }, []);
  useEffect(() => {
    const onImport = (event: Event) => {
      const detail = (event as CustomEvent<{ customWidgets?: WidgetDefinition[]; widgetBoard?: BoardItem[] }>).detail;
      if (Array.isArray(detail?.customWidgets)) setWidgets(detail.customWidgets);
      if (Array.isArray(detail?.widgetBoard)) setBoard(detail.widgetBoard.slice(0, 24));
      setNotice("Qt widget definitions and board imported.");
    };
    window.addEventListener("audiohub:legacy-imported", onImport);
    return () => window.removeEventListener("audiohub:legacy-imported", onImport);
  }, []);

  const addComponent = () => { if (components.length < 24) setComponents((list) => [...list, { type: componentType, text: componentType === "text" ? "New text" : "", color: "#60d8ed" }]); };
  const moveComponent = (index: number, step: number) => {
    const next = index + step; if (next < 0 || next >= components.length) return;
    setComponents((list) => { const copy = [...list]; [copy[index], copy[next]] = [copy[next], copy[index]]; return copy; });
  };
  const createWidget = () => {
    const clean = name.trim().slice(0, 48); if (!clean || !components.length) return;
    const definition = { id: `${Date.now()}`, name: clean, target, components: components.slice(0, 24) };
    setWidgets((list) => [...list.filter((item) => item.name !== clean), definition]);
    setSelectedSaved(definition.id); setNotice(`Saved ${clean}.`);
    setName("My Widget"); setComponents(defaultComponents.map((item) => ({ ...item })));
  };
  const removeWidget = (id: string) => {
    const item = widgets.find((widget) => widget.id === id);
    setWidgets((list) => list.filter((widget) => widget.id !== id));
    setBoard((list) => list.filter((entry) => entry.type !== "custom" || entry.name !== item?.name));
    if (selectedSaved === id) setSelectedSaved("");
  };
  const addToBoard = (type: string, customName = "") => {
    if (board.length >= 24) { setNotice("Widget Board is limited to 24 items."); return; }
    setBoard((list) => [...list, { type, name: customName }]);
    setNotice(`${customName || type} added to Desktop Widget Board.`);
  };
  const addToDevice = (type: string, title: string, text = "") => {
    if (layout.length >= 48) { setNotice("Device layout is limited to 48 elements."); return; }
    const map: Record<string, LayoutElement["kind"]> = { clock: "clock", track: "title", cover: "cover", image: "cover", progress: "progress", volume: "volume", rgb: "rgb", status: "status", connection: "status", visualizer: "visualizer", text: "custom", shape: "shape", custom: "custom" };
    const kind = map[type] || "custom";
    const defaults: Record<LayoutElement["kind"], [number, number]> = { cover: [96, 96], title: [190, 26], artist: [190, 20], progress: [280, 10], clock: [90, 28], volume: [80, 20], visualizer: [140, 44], status: [96, 20], rgb: [70, 16], custom: [110, 28], shape: [80, 40] };
    const [width, height] = defaults[kind];
    const n = layout.length;
    const element: LayoutElement = { id: `widget-${Date.now()}-${n}`, kind, title: title || type, x: 20 + (n * 12) % 120, y: 20 + (n * 10) % 100, width, height, color: "#2c8eac", visible: true, z: n, opacity: 100, font_size: 10, rotation: 0, border_radius: 5, text_color: "#f0fbff", align: "center", text: text.slice(0, 64) };
    setLayout([...layout, element]); setPage("designer");
    setNotice(`${title || type} added to Device Display Designer. It has not been sent to the ESP32.`);
  };

  const selectedWidget = widgets.find((item) => item.id === selectedSaved) || null;
  const boardCards = useMemo(() => board.map((item, index) => {
    const custom = item.type === "custom" ? widgets.find((widget) => widget.name === item.name) || null : null;
    return { item, index, custom };
  }), [board, widgets]);

  return <div className="page-stack">
    <PageHeader title="Widget Studio" description="کتابخانهٔ ویجت‌ها، Desktop Widget Board و Visual Builder." />
    {notice && <div className="info-banner">{notice}</div>}
    <Surface><SectionTitle title="Widget Library" hint="ویجت‌های آماده را به Board دسکتاپ اضافه کن یا برای Designer انتخاب کن."/><div className="widget-library-grid">{library.map((item) => <div className="widget-library-card" key={item.name}><span className="widget-kind-icon"><Blocks size={18}/></span><strong>{item.name}</strong><small>{item.description}</small><span className="target-tag">{item.target}</span><div className="widget-card-actions"><Button size="sm" onClick={() => addToBoard(item.type)}>Add to Board</Button><Button size="sm" onClick={() => addToDevice(item.type, item.name)}>To Designer</Button></div></div>)}</div></Surface>
    <Surface><SectionTitle title="Desktop Widget Board" hint={`${board.length}/24 · ذخیره‌شده روی همین سیستم`} /><div className="live-widget-board">{boardCards.length ? boardCards.map(({ item, index, custom }) => <LiveWidgetCard key={`${item.type}-${item.name}-${index}`} item={item} custom={custom} clock={clock} onRemove={() => setBoard((list) => list.filter((_, i) => i !== index))}/> ) : <div className="board-empty"><Blocks size={24}/><strong>Board is empty</strong><span>از Widget Library یا ویجت‌های سفارشی، مواردی را اضافه کن.</span></div>}</div><p className="subtle-note">این Board در رابط دسکتاپ زنده است. آیتم‌های Device فقط در Designer به‌صورت عنصر محلی اضافه می‌شوند؛ Firmware فعلی فرمان همگام‌سازی Widget Board ندارد.</p></Surface>
    <div className="two-column-grid">
      <Surface><div className="widget-create-heading"><div className="side-card-icon"><Code2 size={20}/></div><div><h2>Custom Widget Creator</h2><p className="subtle-note">Visual schema builder · بدون اجرای Script</p></div></div>
        <label className="field-label">Widget name<Input aria-label="Widget name" value={name} onValueChange={setName}/></label>
        <label className="field-label">Target<Select aria-label="Widget target" value={target} onValueChange={(v) => setTarget(v as Target)} items={[{ value: "desktop", label: "Desktop" }, { value: "device", label: "Device" }, { value: "universal", label: "Universal" }]}/></label>
        <div className="component-builder-head"><strong>Components ({components.length}/24)</strong><div><Select aria-label="Component type" value={componentType} onValueChange={(v) => setComponentType(v as ComponentKind)} items={componentKinds.map((value) => ({ value, label: value }))}/><Button size="sm" icon={<Plus/>} onClick={addComponent}>Add</Button></div></div>
        <div className="component-list">{components.map((component, index) => <div className="component-row" key={`${component.type}-${index}`}><span className="component-index">{index + 1}</span><strong>{component.type}</strong><Input aria-label={`Component ${index + 1} text`} value={component.text} onValueChange={(text) => setComponents((list) => list.map((item, i) => i === index ? { ...item, text } : item))}/><input aria-label="Component color" type="color" value={component.color} onChange={(event) => setComponents((list) => list.map((item, i) => i === index ? { ...item, color: event.target.value } : item))}/><div className="component-order"><Button size="sm" icon={<ArrowUp/>} aria-label="Move component up" disabled={index === 0} onClick={() => moveComponent(index, -1)}/><Button size="sm" icon={<ArrowDown/>} aria-label="Move component down" disabled={index === components.length - 1} onClick={() => moveComponent(index, 1)}/></div><Button size="sm" destructive icon={<Trash2/>} aria-label="Remove component" onClick={() => setComponents((list) => list.filter((_, i) => i !== index))}/></div>)}</div>
        <Button variant="filled" style={{ width: "100%" }} onClick={createWidget} disabled={!name.trim() || !components.length}>Save widget definition</Button>
      </Surface>
      <Surface><SectionTitle title="Custom widget preview" hint="پیش‌نمایش براساس اجزای فعلی"/><div className="widget-preview"><div className="widget-preview-head"><Monitor size={15}/> {name || "Untitled widget"}</div><div className="widget-preview-content">{components.map((component, index) => <CustomComponent key={index} component={component}/>)}</div></div><div className="widget-target-grid"><span><Monitor size={15}/> Desktop</span><span><Smartphone size={15}/> Device preview</span></div><p className="subtle-note">این نسخه ساخت، مرتب‌سازی و ذخیرهٔ Schema را انجام می‌دهد. Runtime قابل اسکریپت و Data Binding دلخواه هنوز در این پورت پیاده‌سازی نشده است.</p></Surface>
    </div>
    <Surface><SectionTitle title="Saved custom widgets" hint="تعریف‌های محلی و قابلیت افزودن به Board یا Designer."/><div className="saved-widget-list">{widgets.length ? widgets.map((widget) => <div className={`saved-widget-row ${selectedSaved === widget.id ? "saved-selected" : ""}`} key={widget.id} onClick={() => setSelectedSaved(widget.id)}><div><strong>{widget.name}</strong><span>{widget.components.length} components · {widget.target}</span></div><div className="saved-widget-actions"><Button size="sm" disabled={widget.target === "device"} onClick={(event) => { event.stopPropagation(); addToBoard("custom", widget.name); }}>Add to Board</Button><Button size="sm" disabled={widget.target === "desktop"} onClick={(event) => { event.stopPropagation(); const text = widget.components.find((part) => part.type === "text" && part.text)?.text || widget.name; addToDevice("custom", widget.name, text); }}>Add to Device</Button><Button size="sm" destructive icon={<Trash2/>} aria-label={`Delete ${widget.name}`} onClick={(event) => { event.stopPropagation(); removeWidget(widget.id); }}/></div></div>) : <div className="subtle-note">هنوز ویجت سفارشی ذخیره نشده است.</div>}</div>{selectedWidget && <p className="subtle-note">Selected: {selectedWidget.name} · {selectedWidget.components.length} components</p>}</Surface>
  </div>;
}

function CustomComponent({ component }: { component: WidgetDefinition["components"][number] }) {
  if (component.type === "shape") return <div className="custom-shape" style={{ background: component.color }} />;
  if (component.type === "image") return <div className="custom-image">Image placeholder</div>;
  if (component.type === "visualizer") return <div className="custom-mini-bars">{Array.from({ length: 10 }, (_, i) => <i key={i} style={{ background: component.color, height: `${25 + i * 6 % 65}%` }}/>)}</div>;
  if (component.type === "track") return <div style={{ color: component.color }}>Track title · Artist</div>;
  if (component.type === "volume") return <div className="custom-volume" style={{ borderColor: component.color }}>Volume 72%</div>;
  return <div style={{ color: component.color }}>{component.text || "Text component"}</div>;
}

function LiveWidgetCard({ item, custom, clock, onRemove }: { item: BoardItem; custom: WidgetDefinition | null; clock: Date; onRemove: () => void }) {
  const { device, connected, artworkUrl } = useApp();
  const percent = device.duration_ms > 0 ? Math.min(100, device.position_ms / device.duration_ms * 100) : 0;
  let content;
  if (item.type === "clock") content = <><strong className="live-clock">{clock.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}</strong><small>{clock.toLocaleDateString()}</small></>;
  else if (item.type === "track") content = <><strong>{device.title || "No track"}</strong><small>{device.artist || "Waiting for metadata"}</small></>;
  else if (item.type === "cover") content = artworkUrl ? <img className="live-cover" src={artworkUrl} alt="Album cover"/> : <div className="live-cover-empty">♪</div>;
  else if (item.type === "progress") content = <><strong>{formatTime(device.position_ms)} / {formatTime(device.duration_ms)}</strong><div className="board-progress"><span style={{ width: `${percent}%` }}/></div></>;
  else if (item.type === "volume") content = <><strong>{device.volume < 0 ? "--" : `${device.volume}%`}</strong><small>Device volume</small></>;
  else if (item.type === "rgb") content = <><strong>{device.rgb_on ? "RGB On" : "RGB Off"}</strong><small>{device.rgb_hw ? `${device.rgb_leds} LEDs detected` : "Hardware not detected"}</small></>;
  else if (item.type === "status" || item.type === "connection") content = <><strong>{connected ? "Connected" : "Offline"}</strong><small>{device.a2dp ? "Bluetooth audio ready" : "A2DP unavailable"}</small></>;
  else if (item.type === "visualizer") content = <div className="custom-mini-bars">{Array.from({ length: 16 }, (_, i) => <i key={i}/>)}</div>;
  else if (item.type === "custom" && custom) content = <><strong>{custom.name}</strong><div className="custom-board-components">{custom.components.map((component, index) => <CustomComponent key={index} component={component}/>)}</div></>;
  else content = <><strong>{item.name || item.type}</strong><small>Custom item could not be resolved</small></>;
  return <div className="live-widget-card"><div className="live-widget-top"><span>{custom?.name || item.name || item.type}</span><Button size="sm" destructive icon={<Trash2/>} aria-label="Remove from board" onClick={onRemove}/></div><div className="live-widget-content">{content}</div></div>;
}
