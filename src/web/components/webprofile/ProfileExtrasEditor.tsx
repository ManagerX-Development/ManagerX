import React from "react";
import { Plus, Trash2 } from "lucide-react";
import { Input } from "../ui/input";
import { Label } from "../ui/label";
import { Switch } from "../ui/switch";
import {
  BORDER_STYLES,
  ENTRANCES,
  ExtrasData,
  STATUS_MODES,
} from "./ProfileExtras";

const chip = (active: boolean) =>
  `px-3.5 py-2 rounded-xl text-xs font-semibold border transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-white/60 ${
    active
      ? "sa-soft sa-border text-white"
      : "bg-white/[0.03] border-white/10 text-white/60 hover:text-white hover:border-white/25"
  }`;

const panel = "p-4 rounded-2xl bg-white/[0.035] border border-white/10 space-y-4";
const inputCls = "bg-[#0e0f16] border-white/10 h-10";

function Section({ title, hint, children }: { title: string; hint?: string; children: React.ReactNode }) {
  return (
    <section className={panel}>
      <div>
        <h3 className="text-sm font-bold text-white">{title}</h3>
        {hint && <p className="text-[11px] text-white/45 mt-0.5">{hint}</p>}
      </div>
      {children}
    </section>
  );
}

function Row({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div className="min-w-0">
      <Label className="text-xs font-medium text-white/70 mb-1.5 block">{label}</Label>
      {children}
    </div>
  );
}

function Toggle({
  label,
  checked,
  onChange,
}: {
  label: string;
  checked: boolean;
  onChange: (v: boolean) => void;
}) {
  return (
    <div className="flex items-center justify-between gap-4">
      <span className="text-sm text-white/85">{label}</span>
      <Switch aria-label={label} checked={checked} onCheckedChange={onChange} />
    </div>
  );
}

function Slider({
  label,
  value,
  min,
  max,
  unit,
  onChange,
}: {
  label: string;
  value: number;
  min: number;
  max: number;
  unit: string;
  onChange: (n: number) => void;
}) {
  return (
    <div>
      <div className="flex justify-between text-xs mb-2">
        <span className="text-white/75 font-medium">{label}</span>
        <span className="sa-text font-mono tabular-nums">
          {value}
          {unit}
        </span>
      </div>
      <input
        type="range"
        min={min}
        max={max}
        value={value}
        aria-label={label}
        onChange={(e) => onChange(Number(e.target.value))}
        className="w-full sa-accent cursor-pointer"
      />
    </div>
  );
}

export default function ProfileExtrasEditor({
  extras,
  onChange,
}: {
  extras: ExtrasData;
  onChange: (next: ExtrasData) => void;
}) {
  const set = (patch: Partial<ExtrasData>) => onChange({ ...extras, ...patch });

  return (
    <div className="space-y-5">
      {/* Karten-Look */}
      <Section title="Karten-Look" hint="Rahmen, Leuchten und Bewegung der Profilkarte.">
        <div>
          <Label className="text-xs font-medium text-white/70 mb-2 block">Rahmen</Label>
          <div className="flex flex-wrap gap-2">
            {BORDER_STYLES.map((b) => (
              <button
                key={b.id}
                type="button"
                aria-pressed={extras.frame.border === b.id}
                onClick={() => set({ frame: { ...extras.frame, border: b.id } })}
                className={chip(extras.frame.border === b.id)}
              >
                {b.label}
              </button>
            ))}
          </div>
        </div>
        <div className="grid sm:grid-cols-3 gap-5">
          <Slider label="Leuchten" value={extras.frame.glow} min={0} max={100} unit="%" onChange={(n) => set({ frame: { ...extras.frame, glow: n } })} />
          <Slider label="Rundung" value={extras.frame.radius} min={8} max={48} unit="px" onChange={(n) => set({ frame: { ...extras.frame, radius: n } })} />
          <Slider label="Milchglas" value={extras.frame.blur} min={0} max={24} unit="px" onChange={(n) => set({ frame: { ...extras.frame, blur: n } })} />
        </div>
        <Toggle label="3D-Neigung bei Mausbewegung" checked={extras.frame.tilt} onChange={(v) => set({ frame: { ...extras.frame, tilt: v } })} />
        <div>
          <Label className="text-xs font-medium text-white/70 mb-2 block">Auftritt der Karte</Label>
          <div className="flex flex-wrap gap-2">
            {ENTRANCES.map((e) => (
              <button
                key={e.id}
                type="button"
                aria-pressed={extras.entrance === e.id}
                onClick={() => set({ entrance: e.id })}
                className={chip(extras.entrance === e.id)}
              >
                {e.label}
              </button>
            ))}
          </div>
        </div>
      </Section>

      {/* Status */}
      <Section title="Status" hint="Zeigt einen pulsierenden Punkt und deinen Text unter der Karte.">
        <div className="flex flex-wrap gap-2">
          {STATUS_MODES.map((m) => (
            <button
              key={m.id}
              type="button"
              aria-pressed={extras.status.mode === m.id}
              onClick={() => set({ status: { ...extras.status, mode: m.id } })}
              className={`${chip(extras.status.mode === m.id)} inline-flex items-center gap-2`}
            >
              {m.id !== "none" && <span className="w-2 h-2 rounded-full" style={{ background: m.color }} />}
              {m.label}
            </button>
          ))}
        </div>
        <div className="grid grid-cols-[72px_1fr] gap-3">
          <Row label="Emoji">
            <Input value={extras.status.emoji} maxLength={4} onChange={(e) => set({ status: { ...extras.status, emoji: e.target.value } })} placeholder="🎧" className={`${inputCls} text-center`} />
          </Row>
          <Row label="Status-Text">
            <Input value={extras.status.text} maxLength={60} onChange={(e) => set({ status: { ...extras.status, text: e.target.value } })} placeholder="Arbeite an etwas Neuem" className={inputCls} />
          </Row>
        </div>
      </Section>

      {/* Tagline */}
      <Section title="Schreibmaschinen-Zeilen" hint="Bis zu 5 Sätze, die nacheinander getippt werden.">
        <div className="space-y-2">
          {extras.taglines.map((t, i) => (
            <div key={i} className="flex gap-2">
              <Input
                value={t}
                maxLength={60}
                aria-label={`Zeile ${i + 1}`}
                onChange={(e) => set({ taglines: extras.taglines.map((x, k) => (k === i ? e.target.value : x)) })}
                placeholder="Zum Beispiel: Designer, Gamer, Kaffee-Fan"
                className={inputCls}
              />
              <button
                type="button"
                aria-label="Zeile entfernen"
                onClick={() => set({ taglines: extras.taglines.filter((_, k) => k !== i) })}
                className="h-10 w-10 shrink-0 rounded-xl text-rose-400 hover:text-rose-300 hover:bg-rose-500/15 flex items-center justify-center"
              >
                <Trash2 className="w-4 h-4" />
              </button>
            </div>
          ))}
          {extras.taglines.length < 5 && (
            <button
              type="button"
              onClick={() => set({ taglines: [...extras.taglines, ""] })}
              className="inline-flex items-center gap-2 px-3 py-2 rounded-xl border border-dashed border-white/20 text-xs font-semibold text-white/70 hover:text-white hover:border-white/40"
            >
              <Plus className="w-3.5 h-3.5" /> Zeile hinzufügen
            </button>
          )}
        </div>
      </Section>

      {/* Musik */}
      <Section title="Hört gerade" hint="Ein Song mit animiertem Equalizer. Die URL ist optional.">
        <Toggle label="Anzeigen" checked={extras.now_playing.enabled} onChange={(v) => set({ now_playing: { ...extras.now_playing, enabled: v } })} />
        {extras.now_playing.enabled && (
          <div className="grid sm:grid-cols-2 gap-3">
            <Row label="Titel">
              <Input value={extras.now_playing.title} maxLength={80} onChange={(e) => set({ now_playing: { ...extras.now_playing, title: e.target.value } })} placeholder="Songtitel" className={inputCls} />
            </Row>
            <Row label="Künstler">
              <Input value={extras.now_playing.artist} maxLength={80} onChange={(e) => set({ now_playing: { ...extras.now_playing, artist: e.target.value } })} placeholder="Name" className={inputCls} />
            </Row>
            <div className="sm:col-span-2">
              <Row label="Link (optional)">
                <Input value={extras.now_playing.url} maxLength={300} onChange={(e) => set({ now_playing: { ...extras.now_playing, url: e.target.value } })} placeholder="https://…" className={inputCls} />
              </Row>
            </div>
          </div>
        )}
      </Section>

      {/* Angepinnt */}
      <Section title="Angepinnte Nachricht" hint="Eine Notiz oder Ankündigung, die auffällt.">
        <Toggle label="Anzeigen" checked={extras.pinned.enabled} onChange={(v) => set({ pinned: { ...extras.pinned, enabled: v } })} />
        {extras.pinned.enabled && (
          <div className="space-y-3">
            <Row label="Überschrift">
              <Input value={extras.pinned.title} maxLength={40} onChange={(e) => set({ pinned: { ...extras.pinned, title: e.target.value } })} placeholder="Neuigkeit" className={inputCls} />
            </Row>
            <Row label="Text">
              <textarea
                rows={3}
                maxLength={280}
                value={extras.pinned.text}
                onChange={(e) => set({ pinned: { ...extras.pinned, text: e.target.value } })}
                placeholder="Was soll jeder sofort sehen?"
                className="w-full rounded-xl bg-[#0e0f16] border border-white/10 p-3 text-sm text-white outline-none focus-visible:ring-2 focus-visible:ring-white/60"
              />
            </Row>
          </div>
        )}
      </Section>

      {/* Countdown */}
      <Section title="Countdown" hint="Zählt bis zu einem Datum herunter und verschwindet danach.">
        <Toggle label="Anzeigen" checked={extras.countdown.enabled} onChange={(v) => set({ countdown: { ...extras.countdown, enabled: v } })} />
        {extras.countdown.enabled && (
          <div className="grid sm:grid-cols-2 gap-3">
            <Row label="Name">
              <Input value={extras.countdown.label} maxLength={40} onChange={(e) => set({ countdown: { ...extras.countdown, label: e.target.value } })} placeholder="Server-Launch" className={inputCls} />
            </Row>
            <Row label="Datum">
              <Input type="date" value={extras.countdown.date} onChange={(e) => set({ countdown: { ...extras.countdown, date: e.target.value } })} className={`${inputCls} [color-scheme:dark]`} />
            </Row>
          </div>
        )}
      </Section>

      {/* Statistiken */}
      <Section title="Statistik-Kacheln" hint="Eigene Zahlen, bis zu 4 Stück.">
        <Toggle label="Profil-Aufrufe zeigen" checked={extras.show_views} onChange={(v) => set({ show_views: v })} />
        <Toggle label="„Dabei seit“ zeigen" checked={extras.show_since} onChange={(v) => set({ show_since: v })} />
        <div className="space-y-2">
          {extras.stats.map((s, i) => (
            <div key={i} className="grid grid-cols-[1fr_110px_40px] gap-2">
              <Input
                value={s.label}
                maxLength={20}
                aria-label={`Kachel ${i + 1} Name`}
                onChange={(e) => set({ stats: extras.stats.map((x, k) => (k === i ? { ...x, label: e.target.value } : x)) })}
                placeholder="Projekte"
                className={inputCls}
              />
              <Input
                value={s.value}
                maxLength={14}
                aria-label={`Kachel ${i + 1} Wert`}
                onChange={(e) => set({ stats: extras.stats.map((x, k) => (k === i ? { ...x, value: e.target.value } : x)) })}
                placeholder="12"
                className={inputCls}
              />
              <button
                type="button"
                aria-label="Kachel entfernen"
                onClick={() => set({ stats: extras.stats.filter((_, k) => k !== i) })}
                className="h-10 w-10 rounded-xl text-rose-400 hover:text-rose-300 hover:bg-rose-500/15 flex items-center justify-center"
              >
                <Trash2 className="w-4 h-4" />
              </button>
            </div>
          ))}
          {extras.stats.length < 4 && (
            <button
              type="button"
              onClick={() => set({ stats: [...extras.stats, { label: "", value: "" }] })}
              className="inline-flex items-center gap-2 px-3 py-2 rounded-xl border border-dashed border-white/20 text-xs font-semibold text-white/70 hover:text-white hover:border-white/40"
            >
              <Plus className="w-3.5 h-3.5" /> Kachel hinzufügen
            </button>
          )}
        </div>
      </Section>
    </div>
  );
}