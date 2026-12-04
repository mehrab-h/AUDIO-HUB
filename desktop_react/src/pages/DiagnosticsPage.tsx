import { useMemo, useState } from "react";
import { Activity, CircleAlert, Copy, Download, RefreshCw, Wifi, WifiOff } from "lucide-react";
import { Button, Combobox, Input, SearchField } from "glisse";
import { useApp } from "../app/AppContext";
import { commandGet, commandPing } from "../lib/protocol";
import { PageHeader, SectionTitle, Surface } from "../components/ui";

export function DiagnosticsPage() {
  const { connected, connectionMode, connectionDetail, ports, selectedPort, setSelectedPort, scanPorts, connectSerial, disconnect, startDemo, sendLine, logs, clearLogs, device, lastProtocolMessage } = useApp();
  const [filter, setFilter] = useState("");
  const [rawCommand, setRawCommand] = useState("AHPC/1|PING");
  const filtered = useMemo(() => logs.filter((log) => `${log.direction} ${log.text}`.toLowerCase().includes(filter.toLowerCase())), [logs, filter]);
  const exportLogs = () => {
    const content = logs.map((log) => `${log.time}\t${log.direction}\t${log.text}`).join("\n");
    const blob = new Blob([content], { type: "text/plain;charset=utf-8" }); const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a"); anchor.href = url; anchor.download = `audiohub-diagnostics-${new Date().toISOString().replaceAll(":", "-")}.log`; anchor.click(); URL.revokeObjectURL(url);
  };
  const copyLogs = async () => { await navigator.clipboard?.writeText(logs.map((log) => `${log.time} ${log.direction} ${log.text}`).join("\n")); };
  return <div className="page-stack">
    <PageHeader title="Diagnostics" description="وضعیت اتصال، ترافیک AHPC v1 و لاگ‌های Firmware." actions={<Button icon={<Download/>} onClick={exportLogs}>Export log</Button>}/>
    <div className="two-column-grid">
      <Surface><SectionTitle title="Connection" hint="USB CDC / Serial"/><div className="diagnostic-connection"><span className={connected ? "connection-pulse active" : "connection-pulse"}>{connected ? <Wifi size={21}/> : <WifiOff size={21}/>}</span><div><strong>{connectionDetail}</strong><small>{connectionMode === "serial" ? "Physical serial connection" : connectionMode === "demo" ? "Local protocol simulator" : "No active session"}</small></div></div>
        <div className="connection-form"><Combobox aria-label="COM port" placeholder="Search COM port…" value={selectedPort || null} onValueChange={(value) => setSelectedPort(value || "")} items={ports.map((port) => ({ value: port, label: port }))} empty="No serial ports found"/><Button size="sm" icon={<RefreshCw/>} onClick={() => void scanPorts()}>Scan</Button><Button size="sm" variant="filled" disabled={!selectedPort || connected} onClick={() => void connectSerial()}>Connect</Button><Button size="sm" disabled={!connected} onClick={() => void disconnect()}>Disconnect</Button><Button size="sm" onClick={startDemo}>Demo</Button></div>
      </Surface>
      <Surface interactive><SectionTitle title="Device telemetry" hint="آخرین STATE دریافتی"/><div className="device-facts"><div><span>Firmware</span><strong>{device.firmware}</strong></div><div><span>A2DP / AVRCP</span><strong>{device.a2dp ? "A2DP" : "-"} / {device.avrc ? "AVRCP" : "-"}</strong></div><div><span>Playback</span><strong>{device.playback}</strong></div><div><span>Volume</span><strong>{device.volume}</strong></div><div><span>Source</span><strong>{device.source === 1 ? "Bluetooth" : device.source === 2 ? "AUX" : "Unknown"}</strong></div><div><span>RGB hardware</span><strong>{device.rgb_hw ? `Ready · ${device.rgb_leds} LEDs` : "Not ready"}</strong></div></div></Surface>
    </div>
    <Surface><SectionTitle title="Protocol tools" hint="دستورهای مستند AHPC v1"/><div className="protocol-tool-row"><Button size="sm" onClick={() => void sendLine(commandGet())}>GET state</Button><Button size="sm" onClick={() => void sendLine(commandPing())}>PING</Button><div className="raw-command"><Input aria-label="Raw AHPC command" value={rawCommand} onValueChange={setRawCommand}/><Button size="sm" variant="filled" onClick={() => void sendLine(rawCommand)}>Send</Button></div></div><div className="last-protocol-message"><Activity size={15}/><span>{lastProtocolMessage}</span></div></Surface>
    <Surface className="log-surface"><SectionTitle title="Serial monitor" hint={`${filtered.length} visible · ${logs.length} total`} action={<div className="toolbar-actions"><Button size="sm" icon={<Copy/>} onClick={() => void copyLogs()}>Copy</Button><Button size="sm" destructive onClick={clearLogs}>Clear</Button></div>}/><SearchField aria-label="Filter logs" placeholder="Search log lines…" value={filter} onValueChange={setFilter}/><div className="log-console">{filtered.length ? filtered.map((entry, index) => <div className={`log-line log-${entry.direction.toLowerCase()}`} key={`${entry.time}-${index}`}><time>{entry.time}</time><b>{entry.direction}</b><code>{entry.text}</code></div>) : <div className="log-empty"><CircleAlert size={18}/> No matching log lines</div>}</div></Surface>
  </div>;
}
