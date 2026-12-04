import { useEffect, useState } from "react";
import { Disc3, Music2 } from "lucide-react";
import { Glass, Spinner } from "glisse";
import { useApp } from "../app/AppContext";

function normalizeText(value: string) {
  return value.normalize("NFKC").toLocaleLowerCase().replace(/[يى]/g, "ی").replace(/ك/g, "ک").replace(/[^\p{L}\p{N}\s]/gu, " ").replace(/\s+/g, " ").trim();
}
function similarity(a: string, b: string) {
  const left = normalizeText(a); const right = normalizeText(b);
  if (!left || !right) return 0;
  if (left === right) return 1;
  const aWords = new Set(left.split(" ")); const bWords = new Set(right.split(" "));
  const intersection = [...aWords].filter((word) => bWords.has(word)).length;
  const union = new Set([...aWords, ...bWords]).size;
  return Math.max(intersection / Math.max(1, union), left.includes(right) || right.includes(left) ? 0.72 : 0);
}

export function Artwork({ className = "", compact = false }: { className?: string; compact?: boolean }) {
  const { device, artworkUrl, artworkStatus, settings, setArtworkUrl, setArtworkStatus } = useApp();
  const [failed, setFailed] = useState(false);
  const trackKey = `${device.title}|${device.artist}|${device.album}`;
  useEffect(() => {
    let saved = "";
    try {
      if (trackKey !== "||") {
        saved = localStorage.getItem(`audiohub.manual.cover:${trackKey}`) || localStorage.getItem(`audiohub.auto.cover:${trackKey}`) || "";
      }
    } catch { /* storage may be disabled */ }
    setFailed(false);
    setArtworkUrl(saved);
    setArtworkStatus(saved ? "found" : "idle");
  }, [trackKey, setArtworkUrl, setArtworkStatus]);
  useEffect(() => {
    if (!settings.auto_artwork_lookup || !device.title || artworkUrl) return;
    const controller = new AbortController();
    setArtworkStatus("searching");
    const timer = window.setTimeout(async () => {
      try {
        const term = encodeURIComponent([device.title, device.artist, device.album].filter(Boolean).join(" "));
        const response = await fetch(`https://itunes.apple.com/search?term=${term}&media=music&entity=song&limit=25`, { signal: controller.signal });
        if (!response.ok) throw new Error(`iTunes lookup returned ${response.status}`);
        const data = await response.json() as { results?: Array<{ trackName?: string; artistName?: string; collectionName?: string; artworkUrl600?: string; artworkUrl100?: string }> };
        const candidates = (data.results ?? []).map((item) => {
          const score = 0.70 * similarity(device.title, item.trackName || "") + 0.25 * (device.artist ? similarity(device.artist, item.artistName || "") : 0.7) + 0.05 * (device.album ? similarity(device.album, item.collectionName || "") : 0.6);
          return { item, score, titleScore: similarity(device.title, item.trackName || ""), artistScore: device.artist ? similarity(device.artist, item.artistName || "") : 1 };
        }).sort((a, b) => b.score - a.score);
        const best = candidates[0];
        if (best && best.titleScore >= 0.5 && best.score >= (device.artist ? 0.55 : 0.68) && best.artistScore >= 0.25) {
          const rawUrl = best.item.artworkUrl600 || best.item.artworkUrl100 || "";
          if (rawUrl.startsWith("https://")) {
            const cover = rawUrl.replace(/\/\d+x\d+bb(?=\.)/, "/600x600bb");
            try { localStorage.setItem(`audiohub.auto.cover:${trackKey}`, cover); } catch { /* cache is optional */ }
            setArtworkUrl(cover);
            setArtworkStatus("found");
            return;
          }
        }
        setArtworkStatus("missing");
      } catch (error) {
        if (!(error instanceof DOMException && error.name === "AbortError")) {
          console.warn("Artwork lookup unavailable", error);
          setArtworkStatus("missing");
        }
      }
    }, 350);
    return () => { window.clearTimeout(timer); controller.abort(); };
  }, [device.title, device.artist, device.album, trackKey, settings.auto_artwork_lookup, artworkUrl, setArtworkUrl, setArtworkStatus]);
  useEffect(() => { setFailed(false); }, [artworkUrl]);
  return <div className={`artwork ${compact ? "artwork-compact" : ""} ${className}`}>
    {artworkUrl && !failed ? <img src={artworkUrl} alt={`${device.title || "Track"} album artwork`} crossOrigin="anonymous" data-glisse-backdrop="" onError={() => setFailed(true)} /> :
      <div className="artwork-placeholder"><Disc3 size={compact ? 36 : 74} strokeWidth={1.1} /><Music2 size={compact ? 14 : 22} /></div>}
    {!compact && <Glass className="artwork-caption-glass" variant="clear">{artworkUrl && !failed ? "Album artwork" : artworkStatus === "searching" ? <><Spinner size="sm" aria-label="Searching album artwork"/><span>Searching artwork</span></> : artworkStatus === "missing" ? "Artwork not found" : "Audio Hub"}</Glass>}
  </div>;
}
