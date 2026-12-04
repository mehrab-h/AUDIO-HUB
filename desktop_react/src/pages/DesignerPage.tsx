import { useMemo, useRef, useState, type PointerEvent } from "react";
import { ArrowDown, ArrowUp, Copy, Grid3X3, Redo2, Save, Trash2, Undo2 } from "lucide-react";
import { Button, Input, Select,  Switch } from "glisse";
import { useApp } from "../app/AppContext";
import type { LayoutElement } from "../app/types";
import { initialLayout } from "../app/types";
import { AppSlider, PageHeader, SettingLine, Surface } from "../components/ui";

const SCREEN_W = 320; const SCREEN_H = 240; const GRID_OPTIONS = [4, 8, 10, 16];
const RESIZE_HANDLES = ["tl", "t", "tr", "l", "r", "bl", "b", "br"] as const;
type ResizeHandle = typeof RESIZE_HANDLES[number];
const widgetSizes: Record<LayoutElement["kind"], [number, number]> = {
  cover: [96, 96], title: [190, 26], artist: [190, 20], progress: [280, 10], clock: [90, 28], volume: [80, 20],
  visualizer: [140, 44], status: [96, 20], rgb: [70, 16], custom: [100, 28], shape: [80, 40],
};
const newId = () => `el-${Date.now()}-${Math.floor(Math.random() * 100000)}`;
const clone = (items: LayoutElement[]) => items.map((item) => ({ ...item }));
function clampElement(item: LayoutElement): LayoutElement {
  const width = Math.max(12, Math.min(SCREEN_W, item.width));
  const height = Math.max(8, Math.min(SCREEN_H, item.height));
  return { ...item, width, height, x: Math.max(0, Math.min(SCREEN_W - width, item.x)), y: Math.max(0, Math.min(SCREEN_H - height, item.y)), z: Math.max(-1000, Math.min(1000, item.z)), opacity: Math.max(0, Math.min(100, item.opacity)), font_size: Math.max(5, Math.min(48, item.font_size)), rotation: Math.max(-180, Math.min(180, item.rotation)), border_radius: Math.max(0, Math.min(40, item.border_radius)) };
}

export function DesignerPage() {
  const { layout, setLayout, layoutProfiles, saveProfile, loadProfile, deleteProfile } = useApp();
  const [selectedId, setSelectedId] = useState(layout[0]?.id || "");
  const [gridEnabled, setGridEnabled] = useState(true);
  const [gridSize, setGridSize] = useState(8);
  const [profileName, setProfileName] = useState("Default");
  const [newProfileName, setNewProfileName] = useState("My layout");
  const [undoStack, setUndoStack] = useState<LayoutElement[][]>([]);
  const [redoStack, setRedoStack] = useState<LayoutElement[][]>([]);
  const canvasRef = useRef<HTMLDivElement>(null);
  const dragRef = useRef<{ id: string; mode: "move" | "resize"; handle?: ResizeHandle; startX: number; startY: number; original: LayoutElement } | null>(null);
  const propertyTimer = useRef<number | null>(null);
  const propertyEditOpen = useRef(false);
  const selected = layout.find((item) => item.id === selectedId) || null;
  const profiles = useMemo(() => Object.keys(layoutProfiles).sort((a, b) => a.localeCompare(b)), [layoutProfiles]);

  const checkpoint = () => { setUndoStack((history) => [...history.slice(-99), clone(layout)]); setRedoStack([]); };
  const updateOne = (id: string, changes: Partial<LayoutElement>) => setLayout(layout.map((item) => item.id === id ? clampElement({ ...item, ...changes }) : item));
  const updateProperty = (id: string, changes: Partial<LayoutElement>) => {
    if (!propertyEditOpen.current) { checkpoint(); propertyEditOpen.current = true; }
    if (propertyTimer.current !== null) window.clearTimeout(propertyTimer.current);
    propertyTimer.current = window.setTimeout(() => { propertyEditOpen.current = false; propertyTimer.current = null; }, 450);
    updateOne(id, changes);
  };
  const addElement = (kind: LayoutElement["kind"]) => {
    if (layout.length >= 48) return;
    checkpoint();
    const [width, height] = widgetSizes[kind];
    const n = layout.length;
    const item: LayoutElement = { id: newId(), kind, title: kind.charAt(0).toUpperCase() + kind.slice(1), x: 20 + (n * 12) % 120, y: 20 + (n * 10) % 100, width, height, color: kind === "shape" ? "#24516a" : "#2c8eac", visible: true, z: n + 1, opacity: 100, font_size: kind === "title" ? 16 : 10, rotation: 0, border_radius: 5, text_color: "#f0fbff", align: "center", text: "" };
    setLayout([...layout, clampElement(item)]); setSelectedId(item.id);
  };
  const removeSelected = () => { if (!selected) return; checkpoint(); setLayout(layout.filter((item) => item.id !== selected.id)); setSelectedId(layout.find((item) => item.id !== selected.id)?.id || ""); };
  const duplicateSelected = () => { if (!selected || layout.length >= 48) return; checkpoint(); const copy = clampElement({ ...selected, id: newId(), title: `${selected.title} copy`, x: selected.x + 10, y: selected.y + 10, z: layout.length }); setLayout([...layout, copy]); setSelectedId(copy.id); };
  const moveLayer = (delta: number) => {
    if (!selected) return; const index = layout.findIndex((item) => item.id === selected.id); const next = index + delta;
    if (next < 0 || next >= layout.length) return;
    checkpoint(); const copy = clone(layout); [copy[index], copy[next]] = [copy[next], copy[index]]; setLayout(copy.map((item, i) => ({ ...item, z: i })));
  };
  const undo = () => { if (!undoStack.length) return; setRedoStack((stack) => [...stack, clone(layout)]); setLayout(clone(undoStack[undoStack.length - 1])); setUndoStack((stack) => stack.slice(0, -1)); };
  const redo = () => { if (!redoStack.length) return; setUndoStack((stack) => [...stack, clone(layout)]); setLayout(clone(redoStack[redoStack.length - 1])); setRedoStack((stack) => stack.slice(0, -1)); };
  const coordinate = (event: PointerEvent<HTMLElement>) => {
    const bounds = canvasRef.current?.getBoundingClientRect();
    if (!bounds) return { x: 0, y: 0 };
    return { x: (event.clientX - bounds.left) * SCREEN_W / bounds.width, y: (event.clientY - bounds.top) * SCREEN_H / bounds.height };
  };
  const startDrag = (event: PointerEvent<HTMLElement>, item: LayoutElement, mode: "move" | "resize", handle?: ResizeHandle) => {
    event.stopPropagation(); event.preventDefault();
    setSelectedId(item.id); checkpoint();
    const point = coordinate(event);
    dragRef.current = { id: item.id, mode, handle, startX: point.x, startY: point.y, original: { ...item } };
    event.currentTarget.setPointerCapture(event.pointerId);
  };
  const moveDrag = (event: PointerEvent<HTMLDivElement>) => {
    if (!dragRef.current) return;
    const drag = dragRef.current; const point = coordinate(event);
    const dx = point.x - drag.startX; const dy = point.y - drag.startY;
    const snap = (value: number) => gridEnabled ? Math.round(value / gridSize) * gridSize : Math.round(value);
    if (drag.mode === "move") {
      updateOne(drag.id, { x: snap(drag.original.x + dx), y: snap(drag.original.y + dy) });
    } else {
      const handle = drag.handle || "br";
      let left = drag.original.x; let top = drag.original.y;
      let right = drag.original.x + drag.original.width; let bottom = drag.original.y + drag.original.height;
      if (handle.includes("l")) left = Math.max(0, Math.min(right - 12, snap(drag.original.x + dx)));
      if (handle.includes("r")) right = Math.min(SCREEN_W, Math.max(left + 12, snap(drag.original.x + drag.original.width + dx)));
      if (handle.includes("t")) top = Math.max(0, Math.min(bottom - 8, snap(drag.original.y + dy)));
      if (handle.includes("b")) bottom = Math.min(SCREEN_H, Math.max(top + 8, snap(drag.original.y + drag.original.height + dy)));
      updateOne(drag.id, { x: left, y: top, width: right - left, height: bottom - top });
    }
  };
  const stopDrag = () => { dragRef.current = null; };
  const saveNamedProfile = () => { const name = newProfileName.trim(); if (!name) return; saveProfile(name, layout); setProfileName(name); };

  return <div className="page-stack designer-page">
    <PageHeader title="Device Display Designer" description="طراحی محلی و Preview برای نمایشگر ST7789 با رزولوشن 320×240" actions={<div className="toolbar-actions"><Button icon={<Undo2/>} aria-label="Undo" disabled={!undoStack.length} onClick={undo}/><Button icon={<Redo2/>} aria-label="Redo" disabled={!redoStack.length} onClick={redo}/><Button icon={<Save/>} onClick={saveNamedProfile}>ذخیره پروفایل</Button></div>} />
    <div className="designer-grid">
      <Surface className="designer-canvas-panel"><div className="designer-topbar"><div><strong>Device preview</strong><small>320 × 240 · Landscape · Preview only</small></div><div className="canvas-tools"><label><Switch aria-label="Show grid" checked={gridEnabled} onCheckedChange={setGridEnabled}/> Grid</label><Select aria-label="Grid size" value={String(gridSize)} onValueChange={(v) => setGridSize(Number(v))} items={GRID_OPTIONS.map((value) => ({ value: String(value), label: `${value} px` }))}/></div></div>
        <div className="device-canvas-wrap"><div className="device-canvas" ref={canvasRef} onPointerMove={moveDrag} onPointerUp={stopDrag} onPointerCancel={stopDrag} onClick={() => setSelectedId("")}>
          {gridEnabled && <div className="canvas-grid" style={{ backgroundSize: `${gridSize / SCREEN_W * 100}% ${gridSize / SCREEN_H * 100}%` }} />}
          {layout.filter((item) => item.visible).sort((a, b) => a.z - b.z).map((item) => <div key={item.id} className={`device-element ${selectedId === item.id ? "is-selected" : ""}`} style={{ left: `${item.x / SCREEN_W * 100}%`, top: `${item.y / SCREEN_H * 100}%`, width: `${item.width / SCREEN_W * 100}%`, height: `${item.height / SCREEN_H * 100}%`, zIndex: item.z + 2, backgroundColor: item.color, color: item.text_color, opacity: item.opacity / 100, borderRadius: item.border_radius, fontSize: `${item.font_size / SCREEN_W * 100}cqw`, transform: `rotate(${item.rotation}deg)`, textAlign: item.align }} onPointerDown={(event) => startDrag(event, item, "move")} onClick={(event) => { event.stopPropagation(); setSelectedId(item.id); }}>
            {item.kind === "cover" ? <div className="element-cover-placeholder">♪</div> : item.kind === "progress" ? <div className="element-progress"><span/></div> : item.kind === "visualizer" ? <div className="element-bars">{Array.from({ length: 11 }, (_, i) => <i key={i} style={{ height: `${25 + (i * 17 % 70)}%` }}/>)}</div> : item.kind === "clock" ? "12:45" : item.kind === "volume" ? "VOL 72" : item.kind === "status" ? "BT CONNECTED" : item.kind === "rgb" ? "RGB ON" : item.text || item.title}
            {selectedId === item.id && Math.abs(item.rotation) < 0.01 && RESIZE_HANDLES.map((handle) => <button key={handle} className={`resize-handle resize-${handle}`} aria-label={`Resize ${item.title} ${handle}`} onPointerDown={(event) => startDrag(event, item, "resize", handle)} onClick={(event) => event.stopPropagation()}/>)}
          </div>)}
        </div></div>
        <div className="designer-footer"><span>{layout.length} / 48 elements</span><span>Grid snap: {gridEnabled ? `${gridSize}px horizontal + vertical` : "Off"}</span><span>Preview does not write to device</span></div>
      </Surface>
      <div className="designer-tools-column">
        <Surface><h3>Add element</h3><div className="add-element-grid">{(Object.keys(widgetSizes) as LayoutElement["kind"][]).map((kind) => <Button key={kind} size="sm" onClick={() => addElement(kind)}>{kind}</Button>)}</div></Surface>
        <Surface><h3>Layers</h3><div className="layers-list">{[...layout].sort((a, b) => b.z - a.z).map((item) => <button key={item.id} className={selectedId === item.id ? "layer-row active" : "layer-row"} onClick={() => setSelectedId(item.id)}><span className="layer-color" style={{ background: item.color }}/><span>{item.title}</span><small>{item.kind}</small></button>)}</div><div className="layer-actions"><Button size="sm" icon={<ArrowUp/>} aria-label="Move layer up" disabled={!selected} onClick={() => moveLayer(1)}/><Button size="sm" icon={<ArrowDown/>} aria-label="Move layer down" disabled={!selected} onClick={() => moveLayer(-1)}/><Button size="sm" icon={<Copy/>} aria-label="Duplicate" disabled={!selected} onClick={duplicateSelected}/><Button size="sm" destructive icon={<Trash2/>} aria-label="Delete" disabled={!selected} onClick={removeSelected}/></div></Surface>
        {selected && <Surface><h3>Selected element</h3><div className="property-form">
          <label>Title<Input aria-label="Element title" value={selected.title} onValueChange={(value) => updateProperty(selected.id, { title: value })}/></label>
          <label>Text<Input aria-label="Element text" value={selected.text} onValueChange={(value) => updateProperty(selected.id, { text: value })}/></label>
          <SettingLine label="X position"><AppSlider aria-label="X position" min={0} max={Math.max(0, SCREEN_W - selected.width)} value={selected.x} onValueChange={(value) => updateProperty(selected.id, { x: gridEnabled ? Math.round(value / gridSize) * gridSize : value })}/><b className="value-label">{Math.round(selected.x)}</b></SettingLine>
          <SettingLine label="Y position"><AppSlider aria-label="Y position" min={0} max={Math.max(0, SCREEN_H - selected.height)} value={selected.y} onValueChange={(value) => updateProperty(selected.id, { y: gridEnabled ? Math.round(value / gridSize) * gridSize : value })}/><b className="value-label">{Math.round(selected.y)}</b></SettingLine>
          <SettingLine label="Width"><AppSlider aria-label="Element width" min={12} max={SCREEN_W} value={selected.width} onValueChange={(value) => updateProperty(selected.id, { width: value })}/><b className="value-label">{Math.round(selected.width)}</b></SettingLine>
          <SettingLine label="Height"><AppSlider aria-label="Element height" min={8} max={SCREEN_H} value={selected.height} onValueChange={(value) => updateProperty(selected.id, { height: value })}/><b className="value-label">{Math.round(selected.height)}</b></SettingLine>
          <SettingLine label="Opacity"><AppSlider aria-label="Element opacity" min={0} max={100} value={selected.opacity} onValueChange={(value) => updateProperty(selected.id, { opacity: value })}/><b className="value-label">{selected.opacity}%</b></SettingLine>
          <SettingLine label="Font size"><AppSlider aria-label="Element font size" min={5} max={48} value={selected.font_size} onValueChange={(value) => updateProperty(selected.id, { font_size: value })}/><b className="value-label">{selected.font_size}px</b></SettingLine>
          <SettingLine label="Rotation"><AppSlider aria-label="Element rotation" min={-180} max={180} value={selected.rotation} onValueChange={(value) => updateProperty(selected.id, { rotation: value })}/><b className="value-label">{selected.rotation}°</b></SettingLine>
          <SettingLine label="Corner radius"><AppSlider aria-label="Element corner radius" min={0} max={40} value={selected.border_radius} onValueChange={(value) => updateProperty(selected.id, { border_radius: value })}/><b className="value-label">{selected.border_radius}</b></SettingLine>
          <SettingLine label="Text alignment"><Select aria-label="Text alignment" value={selected.align} onValueChange={(value) => updateProperty(selected.id, { align: value as LayoutElement["align"] })} items={[{ value: "left", label: "Left" }, { value: "center", label: "Center" }, { value: "right", label: "Right" }]}/></SettingLine>
          <SettingLine label="Visible"><Switch aria-label="Element visible" checked={selected.visible} onCheckedChange={(value) => updateProperty(selected.id, { visible: value })}/></SettingLine>
          <SettingLine label="Background"><input aria-label="Background color" type="color" value={selected.color.slice(0, 7)} onChange={(event) => updateProperty(selected.id, { color: event.target.value })}/></SettingLine>
          <SettingLine label="Text color"><input aria-label="Text color" type="color" value={selected.text_color.slice(0, 7)} onChange={(event) => updateProperty(selected.id, { text_color: event.target.value })}/></SettingLine>
        </div></Surface>}
        <Surface><h3>Layout profiles</h3><Select aria-label="Layout profile" value={profileName} onValueChange={(name) => { checkpoint(); setProfileName(name); loadProfile(name); setSelectedId(""); }} items={profiles.map((name) => ({ value: name, label: name }))}/><div className="profile-save-row"><Input aria-label="New profile name" value={newProfileName} onValueChange={setNewProfileName}/><Button size="sm" onClick={saveNamedProfile}>Save</Button></div><div className="profile-actions"><Button size="sm" onClick={() => { checkpoint(); setLayout(clone(initialLayout)); }}>Reset layout</Button><Button size="sm" destructive disabled={profileName === "Default"} onClick={() => deleteProfile(profileName)}>Delete</Button></div></Surface>
      </div>
    </div>
    <div className="warning-banner"><Grid3X3 size={17}/> Live Device Mode و Save to Device غیرفعال‌اند: AHPC v1 فرمان انتقال Layout یا اجرای Widget روی Firmware فعلی را ندارد. پروفایل‌ها فقط روی دسکتاپ ذخیره می‌شوند.</div>
  </div>;
}
