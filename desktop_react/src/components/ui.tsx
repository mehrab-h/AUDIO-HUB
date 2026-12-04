import type { CSSProperties, PropsWithChildren, ReactNode } from "react";
import { Glass, Progress, Slider, type SliderProps } from "glisse";
import { CheckCircle2, CircleAlert, RadioTower } from "lucide-react";
import { useApp } from "../app/AppContext";

export function PageHeader({ title, description, actions }: { title: string; description?: string; actions?: ReactNode }) {
  return <div className="page-header"><div><h1>{title}</h1>{description && <p>{description}</p>}</div>{actions && <div className="page-actions">{actions}</div>}</div>;
}

export function Surface({ children, className = "", style, interactive = false }: PropsWithChildren<{ className?: string; style?: CSSProperties; interactive?: boolean }>) {
  const { settings } = useApp();
  const respondsToPress = interactive && settings.animations && !settings.performance_mode;
  const glassStyle = {
    borderRadius: 22,
    padding: 20,
    "--lg-press-stretch": respondsToPress ? settings.glass_press_stretch : "none",
    ...style,
  } as CSSProperties;
  // Most panels contain buttons, sliders or fields. They must not receive the
  // parent Glass pointer gesture, or a child press would stretch the whole card.
  return <Glass variant={settings.glass_variant} interactive={respondsToPress} className={`surface ${className}`} style={glassStyle}>{children}</Glass>;
}

export function GlassSurface({ children, className = "", style, interactive = true }: PropsWithChildren<{ className?: string; style?: CSSProperties; interactive?: boolean }>) {
  const { settings } = useApp();
  const respondsToPress = interactive && settings.animations && !settings.performance_mode;
  return <Glass variant={settings.glass_variant} interactive={respondsToPress} className={`glass-surface ${className}`} style={{ borderRadius: 22, padding: 18, "--lg-press-stretch": respondsToPress ? settings.glass_press_stretch : "none", ...style } as CSSProperties}>{children}</Glass>;
}

/** Glisse's Slider is an input nested inside its own visual shell. Set dir on the input itself,
 * not only on its parent, so RTL pages still drag from left to right on every platform. */
export function AppSlider({ className = "", ...props }: SliderProps) {
  return <Slider {...props} dir="ltr" className={`ah-glisse-slider ${className}`} />;
}

export function SectionTitle({ title, hint, action }: { title: string; hint?: string; action?: ReactNode }) {
  return <div className="section-title"><div><h2>{title}</h2>{hint && <p>{hint}</p>}</div>{action}</div>;
}

export function Metric({ label, value, note, icon }: { label: string; value: ReactNode; note?: string; icon: ReactNode }) {
  return <GlassSurface className="metric-card"><div className="metric-icon">{icon}</div><div className="metric-label">{label}</div><div className="metric-value">{value}</div>{note && <div className="metric-note">{note}</div>}</GlassSurface>;
}

export function ConnectionBadge() {
  const { connected, connectionMode } = useApp();
  const Icon = connected ? CheckCircle2 : CircleAlert;
  return <span className={`connection-badge ${connected ? "is-connected" : "is-disconnected"}`}><Icon size={15} />{connected ? connectionMode === "demo" ? "Demo connected" : "Audio Hub connected" : "Not connected"}</span>;
}

export function EmptyState({ title, detail, action }: { title: string; detail: string; action?: ReactNode }) {
  return <div className="empty-state"><RadioTower size={30} /><h3>{title}</h3><p>{detail}</p>{action}</div>;
}

export function LabeledValue({ label, value }: { label: string; value: ReactNode }) {
  return <div className="labeled-value"><span>{label}</span><strong>{value}</strong></div>;
}

export function InlineProgress({ value, label }: { value: number; label: string }) {
  return <div className="inline-progress"><div><span>{label}</span><b>{Math.round(value)}%</b></div><Progress aria-label={label} value={value} max={100} /></div>;
}

export function SettingLine({ label, description, children }: PropsWithChildren<{ label: string; description?: string }>) {
  return <div className="setting-line"><div className="setting-copy"><strong>{label}</strong>{description && <span>{description}</span>}</div><div className="setting-control">{children}</div></div>;
}
