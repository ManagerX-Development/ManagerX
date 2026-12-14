import React, { useEffect, useMemo, useRef, useState } from "react";
import { Calendar, ExternalLink, Eye, Hourglass, Music2, Pin } from "lucide-react";

/* ────────────────────────────────────────────────────────────
   Datenmodell
   ──────────────────────────────────────────────────────────── */

export const STATUS_MODES = [
  { id: "none", label: "Kein Status", color: "transparent" },
  { id: "online", label: "Online", color: "#22c55e" },
  { id: "idle", label: "Abwesend", color: "#f59e0b" },
  { id: "dnd", label: "Bitte nicht stören", color: "#ef4444" },
  { id: "streaming", label: "Live", color: "#a855f7" },
  { id: "offline", label: "Offline", color: "#6b7280" },
] as const;

export const BORDER_STYLES = [
  { id: "none", label: "Kein Rahmen" },
  { id: "solid", label: "Einfarbig" },
  { id: "gradient", label: "Verlauf" },
  { id: "neon", label: "Neon" },
  { id: "animated", label: "Animiert" },
] as const;

export const ENTRANCES = [
  { id: "none", label: "Keine" },
  { id: "fade", label: "Einblenden" },
  { id: "slide", label: "Hochgleiten" },
  { id: "zoom", label: "Zoom" },
  { id: "pop", label: "Pop" },
] as const;

export type StatusMode = (typeof STATUS_MODES)[number]["id"];
export type BorderStyle = (typeof BORDER_STYLES)[number]["id"];
export type Entrance = (typeof ENTRANCES)[number]["id"];

export type ExtrasData = {
  status: { mode: StatusMode; emoji: string; text: string };
  taglines: string[];
  now_playing: { enabled: boolean; title: string; artist: string; url: string };
  pinned: { enabled: boolean; title: string; text: string };
  countdown: { enabled: boolean; label: string; date: string };
  stats: { label: string; value: string }[];
  frame: { border: BorderStyle; glow: number; radius: number; blur: number; tilt: boolean };
  entrance: Entrance;
  show_views: boolean;
  show_since: boolean;
};

export const DEFAULT_EXTRAS: ExtrasData = {
  status: { mode: "none", emoji: "", text: "" },
  taglines: [],
  now_playing: { enabled: false, title: "", artist: "", url: "" },
  pinned: { enabled: false, title: "", text: "" },
  countdown: { enabled: false, label: "", date: "" },
  stats: [],
  frame: { border: "none", glow: 0, radius: 24, blur: 0, tilt: false },
  entrance: "fade",
  show_views: true,
  show_since: false,
};

const clamp = (n: unknown, lo: number, hi: number, d: number) => {
  const v = Number(n);
  return Number.isFinite(v) ? Math.min(hi, Math.max(lo, Math.round(v))) : d;
};
const str = (v: unknown, n: number) => (typeof v === "string" ? v : "").slice(0, n);
const oneOf = <T extends string>(v: unknown, list: readonly { id: T }[], d: T): T =>
  list.some((x) => x.id === v) ? (v as T) : d;
const httpUrl = (v: unknown) => {
  const s = str(v, 300).trim();
  return /^https?:\/\/\S+$/i.test(s) ? s : "";
};

/** Macht aus beliebigen (auch alten/leeren) Daten ein vollständiges, sicheres Objekt. */
export function normalizeExtras(raw: any): ExtrasData {
  const r = raw && typeof raw === "object" ? raw : {};
  const d = DEFAULT_EXTRAS;
  return {
    status: {
      mode: oneOf(r.status?.mode, STATUS_MODES, d.status.mode),
      emoji: str(r.status?.emoji, 4),
      text: str(r.status?.text, 60),
    },
    taglines: (Array.isArray(r.taglines) ? r.taglines : [])
      .map((t: unknown) => str(t, 60))
      .filter(Boolean)
      .slice(0, 5),
    now_playing: {
      enabled: Boolean(r.now_playing?.enabled),
      title: str(r.now_playing?.title, 80),
      artist: str(r.now_playing?.artist, 80),
      url: httpUrl(r.now_playing?.url),
    },
    pinned: {
      enabled: Boolean(r.pinned?.enabled),
      title: str(r.pinned?.title, 40),
      text: str(r.pinned?.text, 280),
    },
    countdown: {
      enabled: Boolean(r.countdown?.enabled),
      label: str(r.countdown?.label, 40),
      date: /^\d{4}-\d{2}-\d{2}$/.test(r.countdown?.date ?? "") ? r.countdown.date : "",
    },
    stats: (Array.isArray(r.stats) ? r.stats : [])
      .map((s: any) => ({ label: str(s?.label, 20), value: str(s?.value, 14) }))
      .filter((s: { label: string; value: string }) => s.label || s.value)
      .slice(0, 4),
    frame: {
      border: oneOf(r.frame?.border, BORDER_STYLES, d.frame.border),
      glow: clamp(r.frame?.glow, 0, 100, d.frame.glow),
      radius: clamp(r.frame?.radius, 8, 48, d.frame.radius),
      blur: clamp(r.frame?.blur, 0, 24, d.frame.blur),
      tilt: Boolean(r.frame?.tilt),
    },
    entrance: oneOf(r.entrance, ENTRANCES, d.entrance),
    show_views: r.show_views === undefined ? d.show_views : Boolean(r.show_views),
    show_since: Boolean(r.show_since),
  };
}

/* ────────────────────────────────────────────────────────────
   Hilfen
   ──────────────────────────────────────────────────────────── */

function usePrefersReducedMotion() {
  const [reduce, setReduce] = useState(false);
  useEffect(() => {
    const mq = window.matchMedia?.("(prefers-reduced-motion: reduce)");
    if (!mq) return;
    setReduce(mq.matches);
    const on = (e: MediaQueryListEvent) => setReduce(e.matches);
    mq.addEventListener?.("change", on);
    return () => mq.removeEventListener?.("change", on);
  }, []);
  return reduce;
}

const EXTRAS_CSS = `
@keyframes ex-fade{from{opacity:0}to{opacity:1}}
@keyframes ex-slide{from{opacity:0;transform:translateY(26px)}to{opacity:1;transform:none}}
@keyframes ex-zoom{from{opacity:0;transform:scale(.9)}to{opacity:1;transform:none}}
@keyframes ex-pop{0%{opacity:0;transform:scale(.85)}60%{opacity:1;transform:scale(1.03)}100%{transform:none}}
@keyframes ex-shift{0%{background-position:0% 50%}100%{background-position:300% 50%}}
@keyframes ex-bar{0%,100%{transform:scaleY(.25)}50%{transform:scaleY(1)}}
@keyframes ex-blink{50%{opacity:0}}
@keyframes ex-ping{0%{transform:scale(1);opacity:.7}100%{transform:scale(2.4);opacity:0}}
.ex-in-fade{animation:ex-fade .6s ease-out both}
.ex-in-slide{animation:ex-slide .6s cubic-bezier(.2,.8,.2,1) both}
.ex-in-zoom{animation:ex-zoom .55s ease-out both}
.ex-in-pop{animation:ex-pop .6s cubic-bezier(.2,.9,.3,1.2) both}
.ex-border-anim{background-size:300% 300%;animation:ex-shift 7s linear infinite}
.ex-bar{transform-origin:bottom;animation:ex-bar 1s ease-in-out infinite}
.ex-caret{display:inline-block;width:2px;height:1em;margin-left:2px;vertical-align:-2px;background:currentColor;animation:ex-blink 1s steps(1) infinite}
.ex-ping{animation:ex-ping 1.8s ease-out infinite}
@media (prefers-reduced-motion:reduce){
  .ex-in-fade,.ex-in-slide,.ex-in-zoom,.ex-in-pop,.ex-border-anim,.ex-bar,.ex-caret,.ex-ping{animation:none!important}
}
`;

const box =
  "w-full rounded-2xl bg-black/40 border border-white/10 backdrop-blur-md text-white";

/* ────────────────────────────────────────────────────────────
   Rahmen um die Profilkarte (Rahmenstil, Glow, Rundung, Glas, Tilt, Einblenden)
   ──────────────────────────────────────────────────────────── */

export function ExtrasFrame({
  extras,
  accent,
  secondary,
  children,
}: {
  extras: ExtrasData;
  accent: string;
  secondary: string;
  children: React.ReactNode;
}) {
  const f = extras.frame;
  const reduce = usePrefersReducedMotion();
  const ref = useRef<HTMLDivElement | null>(null);
  const [tilt, setTilt] = useState({ x: 0, y: 0 });
  const canTilt = f.tilt && !reduce;

  const pad = f.border === "none" ? 0 : 2;
  const background =
    f.border === "gradient" || f.border === "animated"
      ? `linear-gradient(135deg, ${accent}, ${secondary}, ${accent})`
      : f.border === "solid" || f.border === "neon"
        ? accent
        : "transparent";

  const glowPx = Math.round(f.glow * 0.9);
  const shadows: string[] = [];
  if (f.glow > 0)
    shadows.push(`0 0 ${glowPx}px ${Math.round(f.glow * 0.1)}px color-mix(in srgb, ${accent} ${Math.max(25, f.glow)}%, transparent)`);
  if (f.border === "neon")
    shadows.push(`0 0 14px color-mix(in srgb, ${accent} 80%, transparent)`, `inset 0 0 10px color-mix(in srgb, ${accent} 40%, transparent)`);

  const onMove = (e: React.MouseEvent) => {
    if (!canTilt || !ref.current) return;
    const r = ref.current.getBoundingClientRect();
    const px = (e.clientX - r.left) / r.width - 0.5;
    const py = (e.clientY - r.top) / r.height - 0.5;
    setTilt({ x: -py * 10, y: px * 12 });
  };

  return (
    <>
      <style>{EXTRAS_CSS}</style>
      <div
        ref={ref}
        onMouseMove={onMove}
        onMouseLeave={() => setTilt({ x: 0, y: 0 })}
        className={`w-fit max-w-full ${extras.entrance !== "none" ? `ex-in-${extras.entrance}` : ""}`}
        style={{ perspective: 900 }}
      >
        <div
          className={f.border === "animated" ? "ex-border-anim" : ""}
          style={{
            padding: pad,
            borderRadius: f.radius,
            background,
            boxShadow: shadows.join(", ") || undefined,
            transform: canTilt ? `rotateX(${tilt.x}deg) rotateY(${tilt.y}deg)` : undefined,
            transition: tilt.x || tilt.y ? "transform .08s linear" : "transform .35s ease-out",
            willChange: canTilt ? "transform" : undefined,
          }}
        >
          <div
            style={{
              borderRadius: Math.max(0, f.radius - pad),
              overflow: "hidden",
              backdropFilter: f.blur ? `blur(${f.blur}px)` : undefined,
              WebkitBackdropFilter: f.blur ? `blur(${f.blur}px)` : undefined,
            }}
          >
            {children}
          </div>
        </div>
      </div>
    </>
  );
}

/* ────────────────────────────────────────────────────────────
   Bausteine unter der Karte
   ──────────────────────────────────────────────────────────── */

export function StatusPill({ status }: { status: ExtrasData["status"] }) {
  const mode = STATUS_MODES.find((m) => m.id === status.mode) ?? STATUS_MODES[0];
  if (status.mode === "none" && !status.text && !status.emoji) return null;
  return (
    <div className={`${box} px-4 py-2.5 flex items-center gap-2.5 text-sm`}>
      {status.mode !== "none" && (
        <span className="relative flex w-2.5 h-2.5 shrink-0" aria-label={mode.label}>
          {status.mode !== "offline" && (
            <span className="ex-ping absolute inset-0 rounded-full" style={{ background: mode.color }} />
          )}
          <span className="relative w-2.5 h-2.5 rounded-full" style={{ background: mode.color }} />
        </span>
      )}
      {status.emoji && <span aria-hidden>{status.emoji}</span>}
      <span className="truncate text-white/90">{status.text || mode.label}</span>
    </div>
  );
}

export function Tagline({ lines, color }: { lines: string[]; color: string }) {
  const reduce = usePrefersReducedMotion();
  const key = lines.join("\n");
  const list = useMemo(() => key.split("\n").filter(Boolean), [key]);
  const [i, setI] = useState(0);
  const [n, setN] = useState(0);
  const [erasing, setErasing] = useState(false);

  useEffect(() => {
    if (!list.length || reduce) return;
    const cur = list[i % list.length];
    let t: number;
    if (!erasing && n < cur.length) t = window.setTimeout(() => setN(n + 1), 55);
    else if (!erasing) t = window.setTimeout(() => setErasing(true), 1700);
    else if (n > 0) t = window.setTimeout(() => setN(n - 1), 26);
    else {
      t = window.setTimeout(() => {
        setErasing(false);
        setI((i + 1) % list.length);
      }, 200);
    }
    return () => window.clearTimeout(t);
  }, [n, erasing, i, list, reduce]);

  if (!list.length) return null;
  const text = reduce ? list[0] : list[i % list.length].slice(0, n);
  return (
    <p className="font-mono text-sm text-center min-h-[1.5em]" style={{ color }} aria-label={list.join(", ")}>
      {text}
      {!reduce && <span className="ex-caret" aria-hidden />}
    </p>
  );
}

function NowPlaying({ data, accent }: { data: ExtrasData["now_playing"]; accent: string }) {
  if (!data.enabled || !data.title) return null;
  const inner = (
    <div className={`${box} px-4 py-3 flex items-center gap-3`}>
      <div className="flex items-end gap-[3px] h-5 shrink-0" aria-hidden>
        {[0, 0.25, 0.1, 0.4].map((d, k) => (
          <span key={k} className="ex-bar w-[3px] h-full rounded-full" style={{ background: accent, animationDelay: `${d}s` }} />
        ))}
      </div>
      <div className="min-w-0 flex-1">
        <p className="text-[10px] font-medium text-white/50 flex items-center gap-1">
          <Music2 className="w-3 h-3" /> Hört gerade
        </p>
        <p className="text-sm font-semibold truncate">{data.title}</p>
        {data.artist && <p className="text-xs text-white/60 truncate">{data.artist}</p>}
      </div>
      {data.url && <ExternalLink className="w-3.5 h-3.5 text-white/50 shrink-0" />}
    </div>
  );
  return data.url ? (
    <a href={data.url} target="_blank" rel="noopener noreferrer nofollow" className="block w-full hover:opacity-90 transition-opacity">
      {inner}
    </a>
  ) : (
    inner
  );
}

function Pinned({ data, accent }: { data: ExtrasData["pinned"]; accent: string }) {
  if (!data.enabled || !(data.title || data.text)) return null;
  return (
    <div className={`${box} px-4 py-3`} style={{ borderLeft: `3px solid ${accent}` }}>
      <p className="text-[11px] font-medium text-white/55 flex items-center gap-1.5 mb-1">
        <Pin className="w-3 h-3" /> {data.title || "Angepinnt"}
      </p>
      {data.text && <p className="text-sm text-white/90 whitespace-pre-line break-words">{data.text}</p>}
    </div>
  );
}

function Countdown({ data }: { data: ExtrasData["countdown"] }) {
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => {
    const t = window.setInterval(() => setNow(Date.now()), 60_000);
    return () => window.clearInterval(t);
  }, []);
  if (!data.enabled || !data.date) return null;

  const target = new Date(`${data.date}T00:00:00`).getTime();
  if (Number.isNaN(target)) return null;
  const diff = target - now;
  let label: string;
  if (diff <= -86_400_000) return null; // Termin ist vorbei
  else if (diff <= 0) label = "Heute!";
  else {
    const d = Math.floor(diff / 86_400_000);
    const h = Math.floor((diff % 86_400_000) / 3_600_000);
    label = d > 0 ? `noch ${d} ${d === 1 ? "Tag" : "Tage"}` : `noch ${h} Std.`;
  }
  return (
    <div className={`${box} px-4 py-3 flex items-center justify-between gap-3`}>
      <span className="flex items-center gap-2 text-sm min-w-0">
        <Hourglass className="w-4 h-4 text-white/60 shrink-0" />
        <span className="truncate">{data.label || "Countdown"}</span>
      </span>
      <span className="text-sm font-bold tabular-nums shrink-0">{label}</span>
    </div>
  );
}

function StatTiles({
  extras,
  views,
  since,
}: {
  extras: ExtrasData;
  views?: number;
  since?: string;
}) {
  const tiles: { label: string; value: string; icon?: React.ReactNode }[] = [];
  if (extras.show_views && typeof views === "number")
    tiles.push({ label: "Aufrufe", value: views.toLocaleString("de-DE"), icon: <Eye className="w-3 h-3" /> });
  if (extras.show_since && since) {
    const dt = new Date(since);
    if (!Number.isNaN(dt.getTime()))
      tiles.push({
        label: "Dabei seit",
        value: dt.toLocaleDateString("de-DE", { month: "short", year: "numeric" }),
        icon: <Calendar className="w-3 h-3" />,
      });
  }
  extras.stats.forEach((s) => tiles.push({ label: s.label, value: s.value }));
  if (!tiles.length) return null;
  return (
    <div className={`grid gap-2 w-full ${tiles.length >= 3 ? "grid-cols-3" : "grid-cols-2"}`}>
      {tiles.slice(0, 6).map((t, k) => (
        <div key={k} className="rounded-2xl bg-black/40 border border-white/10 backdrop-blur-md px-3 py-2.5 text-center text-white min-w-0">
          <p className="text-base font-bold tabular-nums truncate">{t.value || "–"}</p>
          <p className="text-[10px] text-white/55 flex items-center justify-center gap-1 truncate">
            {t.icon}
            {t.label}
          </p>
        </div>
      ))}
    </div>
  );
}

/** Alle Zusatz-Elemente, die unter der Profilkarte erscheinen. */
export function ExtrasStack({
  extras,
  accent,
  views,
  since,
}: {
  extras: ExtrasData;
  accent: string;
  views?: number;
  since?: string;
}) {
  return (
    <div className="w-full max-w-[520px] flex flex-col items-stretch gap-2.5">
      <style>{EXTRAS_CSS}</style>
      <Tagline lines={extras.taglines} color={accent} />
      <StatusPill status={extras.status} />
      <Pinned data={extras.pinned} accent={accent} />
      <NowPlaying data={extras.now_playing} accent={accent} />
      <Countdown data={extras.countdown} />
      <StatTiles extras={extras} views={views} since={since} />
    </div>
  );
}