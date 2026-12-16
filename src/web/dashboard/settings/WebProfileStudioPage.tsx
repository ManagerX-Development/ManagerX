import React, { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  AlertCircle,
  ArrowDown,
  ArrowLeft,
  ArrowUp,
  Check,
  ChevronLeft,
  Copy,
  ExternalLink,
  Eye,
  Image as ImageIcon,
  Layers,
  Link2,
  Lock,
  Monitor,
  Palette,
  Pencil,
  Plus,
  RotateCcw,
  Save,
  Server,
  Zap,
  Smartphone,
  Sparkles,
  Trash2,
  Upload,
  User,
  X,
} from "lucide-react";
import { toast } from "sonner";
import { useAuth } from "../../components/core/AuthProvider";
import { API_URL } from "../../lib/api";
import { Button } from "../../components/ui/button";
import { Input } from "../../components/ui/input";
import { Label } from "../../components/ui/label";
import { Switch } from "../../components/ui/switch";
import { ProfileBackground } from "../../components/webprofile/ProfileBackground";
import DashboardHeaderActions from "../../components/layout/DashboardHeaderActions";
import {
  ServerProfileCard,
  UserProfileCard,
} from "../../components/webprofile/ProfileCards";
import { BadgeGlyph } from "../../components/webprofile/ProfileBadgesRow";
import { PlatformIcon } from "../../components/webprofile/PlatformIcon";
import {
  AVATAR_FRAMES,
  BACKGROUND_PRESETS,
  LINK_PLATFORMS,
  PROFILE_BADGE_CATALOG,
  SERVER_BADGE_CATALOG,
  WebProfileData,
  WebProfileLink,
  WebServerCardData,
} from "../../components/webprofile/webProfileCatalog";
import ProfileExtrasEditor from "../../components/webprofile/ProfileExtrasEditor";
import {
  DEFAULT_EXTRAS,
  ExtrasData,
  ExtrasFrame,
  ExtrasStack,
  normalizeExtras,
} from "../../components/webprofile/ProfileExtras";

/* ────────────────────────────────────────────────────────────
   Konstanten & Defaults
   ──────────────────────────────────────────────────────────── */

type FeaturedPosition = "top" | "bottom" | "left" | "right";
/** WebProfileData + Position der Showcase-Server-Karte */
type StudioProfile = WebProfileData & {
  featured_server_position?: FeaturedPosition;
  extras?: ExtrasData;
};

const POSITIONS: { id: FeaturedPosition; label: string }[] = [
  { id: "top", label: "Oben" },
  { id: "bottom", label: "Unten" },
  { id: "left", label: "Links" },
  { id: "right", label: "Rechts" },
];

type StudioTab = "profile" | "background" | "extras" | "badges" | "links" | "servers";
type BgEffect = "none" | "sparkles" | "snow" | "grid" | "ember";

const MAX_BADGES = 8;
const MAX_LINKS = 10;
const MAX_UPLOAD_MB = 5;
const ALLOWED_IMAGE_TYPES = ["image/jpeg", "image/png", "image/webp", "image/gif"];
const RESERVED_HANDLES = ["admin", "api", "dash", "login", "settings", "u", "s", "me", "support"];
const HEX_RE = /^#[0-9a-f]{6}$/i;

const FIRST_PRESET = BACKGROUND_PRESETS[0];

const DEFAULT_PROFILE: StudioProfile = {
  featured_server_position: "bottom",
  extras: DEFAULT_EXTRAS,
  user_id: "",
  handle: "",
  display_name: "",
  avatar_url: "",
  avatar_frame: AVATAR_FRAMES[0]?.id ?? "cosmic",
  name_color_mode: "gradient",
  name_color_primary: "#a78bfa",
  name_color_secondary: "#67e8f9",
  location: "",
  bio: "",
  card_color: FIRST_PRESET?.previewCardColor ?? "#14111f",
  card_opacity: 72,
  accent_color: "#8b5cf6",
  bg_type: "preset",
  bg_value: FIRST_PRESET?.id ?? "crimson-night",
  bg_blur: 16,
  bg_darken: 55,
  bg_effect: "sparkles",
  badges: [],
  granted_badges: [],
  links: [],
  featured_server_slug: "",
  is_public: true,
  views: 0,
  exists: false,
};

const EMPTY_SERVER: WebServerCardData = {
  slug: "",
  guild_id: "",
  name: "",
  subtitle: "",
  description: "",
  icon_url: "",
  invite_url: "",
  accent_color: "#8b5cf6",
  card_color: FIRST_PRESET?.previewCardColor ?? "#14111f",
  card_opacity: 72,
  bg_type: "preset",
  bg_value: FIRST_PRESET?.id ?? "crimson-night",
  bg_blur: 16,
  bg_darken: 55,
  bg_effect: "sparkles",
  badges: [],
  granted_badges: [],
  links: [],
  is_public: true,
  views: 0,
};

/** Schnellstart-Looks: setzen mehrere Stilwerte auf einmal. */
const STYLE_KITS: {
  id: string;
  name: string;
  swatch: string;
  patch: Partial<StudioProfile>;
}[] = [
  {
    id: "aurora",
    name: "Aurora",
    swatch: "linear-gradient(135deg,#8b5cf6,#22d3ee)",
    patch: {
      accent_color: "#8b5cf6",
      name_color_mode: "gradient",
      name_color_primary: "#a78bfa",
      name_color_secondary: "#67e8f9",
      card_color: "#120f1f",
      card_opacity: 70,
      bg_effect: "sparkles",
    },
  },
  {
    id: "sunset",
    name: "Sunset",
    swatch: "linear-gradient(135deg,#fb7185,#fbbf24)",
    patch: {
      accent_color: "#fb7185",
      name_color_mode: "gradient",
      name_color_primary: "#fb7185",
      name_color_secondary: "#fbbf24",
      card_color: "#1f0f14",
      card_opacity: 72,
      bg_effect: "ember",
    },
  },
  {
    id: "mint",
    name: "Mint",
    swatch: "linear-gradient(135deg,#34d399,#38bdf8)",
    patch: {
      accent_color: "#34d399",
      name_color_mode: "glow",
      name_color_primary: "#6ee7b7",
      name_color_secondary: "#38bdf8",
      card_color: "#0b1815",
      card_opacity: 76,
      bg_effect: "grid",
    },
  },
  {
    id: "frost",
    name: "Frost",
    swatch: "linear-gradient(135deg,#e0f2fe,#818cf8)",
    patch: {
      accent_color: "#818cf8",
      name_color_mode: "solid",
      name_color_primary: "#e0f2fe",
      name_color_secondary: "#818cf8",
      card_color: "#0f1424",
      card_opacity: 68,
      bg_effect: "snow",
    },
  },
];

/* ────────────────────────────────────────────────────────────
   Helfer
   ──────────────────────────────────────────────────────────── */

const luminance = (hex: string) => {
  if (!HEX_RE.test(hex)) return 0;
  const [r, g, b] = [1, 3, 5].map((i) => {
    const c = parseInt(hex.slice(i, i + 2), 16) / 255;
    return c <= 0.03928 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4);
  });
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
};

const contrastRatio = (a: string, b: string) => {
  const [hi, lo] = [luminance(a), luminance(b)].sort((x, y) => y - x);
  return (hi + 0.05) / (lo + 0.05);
};


const STUDIO_CSS = `
.sa-solid{background:var(--sa) !important;color:var(--sa-fg) !important;border-color:transparent}
.sa-solid:hover:not(:disabled){background:var(--sa) !important;color:var(--sa-fg) !important;filter:brightness(1.12)}
.sa-solid:disabled{opacity:.55}
.sa-soft{background:color-mix(in srgb,var(--sa) 20%,transparent)}
.sa-border{border-color:var(--sa-t)}
.sa-text{color:var(--sa-t)}
.sa-accent{accent-color:var(--sa)}
`;

const mixWithWhite = (hex: string, amount: number) => {
  if (!HEX_RE.test(hex)) return "#ffffff";
  const c = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16));
  return (
    "#" +
    c
      .map((v) => Math.round(v + (255 - v) * amount).toString(16).padStart(2, "0"))
      .join("")
  );
};

/** Gut lesbarer Text auf der Akzentfarbe (schwarz oder weiß). */
const readableOn = (hex: string) => (luminance(hex) > 0.4 ? "#0b0b10" : "#ffffff");

/** Akzentfarbe für Text/Rahmen auf dunklem Grund: dunkle Töne werden aufgehellt. */
const accentForDark = (hex: string) => (luminance(hex) < 0.25 ? mixWithWhite(hex, 0.55) : hex);

const slugify = (value: string) =>
  value
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-|-$/g, "")
    .slice(0, 24);

const isHttpUrl = (v: string) => /^https?:\/\/[^\s]+\.[^\s]+/i.test(v.trim());

const chip = (active: boolean) =>
  `px-3.5 py-2 rounded-xl text-xs font-semibold border transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-white/60 ${
    active
      ? "sa-soft sa-border text-white"
      : "bg-white/[0.03] border-white/10 text-white/60 hover:text-white hover:border-white/25"
  }`;

const panel = "p-4 rounded-2xl bg-white/[0.035] border border-white/10";

/* ────────────────────────────────────────────────────────────
   Kleine UI-Bausteine
   ──────────────────────────────────────────────────────────── */

function Field({
  label,
  hint,
  error,
  htmlFor,
  children,
}: {
  label: string;
  hint?: string;
  error?: string;
  htmlFor?: string;
  children: React.ReactNode;
}) {
  return (
    <div className="min-w-0">
      <Label htmlFor={htmlFor} className="text-xs font-medium text-white/70 mb-1.5 block">
        {label}
      </Label>
      {children}
      {error ? (
        <p role="alert" className="mt-1.5 flex items-center gap-1 text-[11px] text-rose-400">
          <AlertCircle className="w-3 h-3 shrink-0" />
          {error}
        </p>
      ) : hint ? (
        <p className="mt-1.5 text-[11px] text-white/40">{hint}</p>
      ) : null}
    </div>
  );
}

function ColorField({
  label,
  value,
  onChange,
}: {
  label: string;
  value: string;
  onChange: (hex: string) => void;
}) {
  const [draft, setDraft] = useState(value);
  useEffect(() => setDraft(value), [value]);
  const valid = HEX_RE.test(draft);

  return (
    <Field label={label} error={valid ? undefined : "Hex-Farbe wie #8b5cf6"}>
      <div className="flex items-center gap-2">
        <input
          type="color"
          aria-label={`${label} wählen`}
          value={HEX_RE.test(value) ? value : "#000000"}
          onChange={(e) => onChange(e.target.value)}
          className="w-10 h-10 shrink-0 rounded-lg cursor-pointer bg-transparent border border-white/10 p-0.5"
        />
        <Input
          value={draft}
          aria-label={`${label} als Hex`}
          onChange={(e) => {
            const v = e.target.value.startsWith("#") ? e.target.value : `#${e.target.value}`;
            setDraft(v.slice(0, 7));
            if (HEX_RE.test(v)) onChange(v.toLowerCase());
          }}
          className={`bg-[#0e0f16] font-mono text-xs h-10 ${
            valid ? "border-white/10" : "border-rose-500/60"
          }`}
        />
      </div>
    </Field>
  );
}

function Range({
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

/** Zweistufiger Lösch-Button: erster Klick fragt nach, zweiter löscht. */
function ConfirmDelete({ onConfirm, label }: { onConfirm: () => void; label: string }) {
  const [armed, setArmed] = useState(false);
  useEffect(() => {
    if (!armed) return;
    const t = setTimeout(() => setArmed(false), 3000);
    return () => clearTimeout(t);
  }, [armed]);

  return (
    <Button
      type="button"
      variant="ghost"
      size={armed ? "sm" : "icon"}
      aria-label={armed ? `${label} endgültig löschen` : `${label} löschen`}
      onClick={() => (armed ? onConfirm() : setArmed(true))}
      className={
        armed
          ? "h-8 px-3 text-xs bg-rose-500/20 text-rose-200 hover:bg-rose-500/30 hover:text-rose-100"
          : "h-8 w-8 text-rose-400 hover:text-rose-300 hover:bg-rose-500/15"
      }
    >
      {armed ? "Wirklich löschen?" : <Trash2 className="w-3.5 h-3.5" />}
    </Button>
  );
}

function UploadButton({
  uploading,
  onFile,
  label = "Hochladen",
}: {
  uploading: boolean;
  onFile: (f: File) => void;
  label?: string;
}) {
  const ref = useRef<HTMLInputElement | null>(null);
  return (
    <>
      <input
        ref={ref}
        type="file"
        accept={ALLOWED_IMAGE_TYPES.join(",")}
        className="hidden"
        onChange={(e) => {
          const f = e.target.files?.[0];
          if (f) onFile(f);
          e.target.value = ""; // gleiche Datei erneut wählbar
        }}
      />
      <Button
        type="button"
        variant="outline"
        disabled={uploading}
        onClick={() => ref.current?.click()}
        className="shrink-0 h-10 border-white/15 bg-white/5 hover:bg-white/10 text-white hover:text-white gap-2"
      >
        <Upload className="w-4 h-4" />
        <span>{uploading ? "Lädt…" : label}</span>
      </Button>
    </>
  );
}

/* ────────────────────────────────────────────────────────────
   Link-Editor (mit Bearbeiten, Duplikat- & URL-Prüfung)
   ──────────────────────────────────────────────────────────── */

function LinksEditor({
  links,
  onChange,
}: {
  links: WebProfileLink[];
  onChange: (next: WebProfileLink[]) => void;
}) {
  const [platform, setPlatform] = useState(LINK_PLATFORMS[0]?.id ?? "youtube");
  const [label, setLabel] = useState("");
  const [url, setUrl] = useState("");
  const [urlError, setUrlError] = useState("");
  const [editingId, setEditingId] = useState<string | null>(null);

  const platformLabel = LINK_PLATFORMS.find((p) => p.id === platform)?.label || "Link";

  const submit = () => {
    const trimmed = url.trim();
    if (!isHttpUrl(trimmed)) {
      setUrlError("Bitte eine vollständige URL mit https:// eingeben.");
      return;
    }
    if (links.some((l) => l.url === trimmed && l.id !== editingId)) {
      setUrlError("Dieser Link ist schon in der Liste.");
      return;
    }
    if (editingId) {
      onChange(
        links.map((l) =>
          l.id === editingId
            ? { ...l, platform, label: label.trim() || platformLabel, url: trimmed }
            : l
        )
      );
      setEditingId(null);
    } else {
      if (links.length >= MAX_LINKS) {
        toast.error(`Maximal ${MAX_LINKS} Links möglich.`);
        return;
      }
      onChange([
        ...links,
        {
          id: `lnk-${Date.now()}`,
          platform,
          label: label.trim() || platformLabel,
          url: trimmed,
        },
      ]);
    }
    setLabel("");
    setUrl("");
    setUrlError("");
  };

  const startEdit = (l: WebProfileLink) => {
    setEditingId(l.id ?? null);
    setPlatform(l.platform);
    setLabel(l.label);
    setUrl(l.url);
    setUrlError("");
  };

  const cancelEdit = () => {
    setEditingId(null);
    setLabel("");
    setUrl("");
    setUrlError("");
  };

  const move = (idx: number, delta: -1 | 1) => {
    const target = idx + delta;
    if (target < 0 || target >= links.length) return;
    const copy = [...links];
    [copy[idx], copy[target]] = [copy[target], copy[idx]];
    onChange(copy);
  };

  return (
    <div className="space-y-4">
      <div className={`grid grid-cols-1 sm:grid-cols-12 gap-3 ${panel}`}>
        <div className="sm:col-span-3">
          <Field label="Plattform" htmlFor="lnk-platform">
            <select
              id="lnk-platform"
              value={platform}
              onChange={(e) => setPlatform(e.target.value)}
              className="w-full h-10 px-3 rounded-xl bg-[#0e0f16] border border-white/10 text-sm text-white outline-none focus-visible:ring-2 focus-visible:ring-white/60"
            >
              {LINK_PLATFORMS.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.label}
                </option>
              ))}
            </select>
          </Field>
        </div>
        <div className="sm:col-span-3">
          <Field label="Anzeigename" htmlFor="lnk-label">
            <Input
              id="lnk-label"
              value={label}
              onChange={(e) => setLabel(e.target.value.slice(0, 32))}
              placeholder={platformLabel}
              className="bg-[#0e0f16] border-white/10 h-10"
            />
          </Field>
        </div>
        <div className="sm:col-span-6">
          <Field label="URL" htmlFor="lnk-url" error={urlError}>
            <div className="flex gap-2">
              <Input
                id="lnk-url"
                value={url}
                onChange={(e) => {
                  setUrl(e.target.value);
                  setUrlError("");
                }}
                onKeyDown={(e) => e.key === "Enter" && (e.preventDefault(), submit())}
                placeholder="https://beispiel.de/dein-profil"
                className="bg-[#0e0f16] border-white/10 h-10"
              />
              <Button
                type="button"
                onClick={submit}
                size="icon"
                aria-label={editingId ? "Link übernehmen" : "Link hinzufügen"}
                className="h-10 w-10 shrink-0 rounded-xl sa-solid"
              >
                {editingId ? <Check className="w-4 h-4" /> : <Plus className="w-4 h-4" />}
              </Button>
              {editingId && (
                <Button
                  type="button"
                  size="icon"
                  variant="outline"
                  aria-label="Bearbeiten abbrechen"
                  onClick={cancelEdit}
                  className="h-10 w-10 shrink-0 rounded-xl border-white/15 bg-white/5 hover:bg-white/10 text-white hover:text-white"
                >
                  <X className="w-4 h-4" />
                </Button>
              )}
            </div>
          </Field>
        </div>
      </div>

      {links.length === 0 ? (
        <div className="text-center py-8 border border-dashed border-white/10 rounded-2xl">
          <Link2 className="w-5 h-5 mx-auto mb-2 text-white/30" />
          <p className="text-sm text-white/60">Noch keine Links</p>
          <p className="text-xs text-white/40 mt-0.5">
            Füge oben deine Social-Profile oder Webseiten hinzu.
          </p>
        </div>
      ) : (
        <ul className="space-y-2">
          {links.map((lnk, idx) => (
            <li
              key={lnk.id || idx}
              className={`flex items-center justify-between gap-3 p-3 rounded-xl border ${
                editingId === lnk.id
                  ? "sa-soft sa-border"
                  : "bg-white/[0.04] border-white/10"
              }`}
            >
              <div className="flex items-center gap-3 min-w-0">
                <div className="w-8 h-8 rounded-lg bg-white/10 flex items-center justify-center shrink-0">
                  <PlatformIcon platform={lnk.platform} className="w-4 h-4" />
                </div>
                <div className="min-w-0">
                  <p className="text-sm font-semibold text-white truncate">{lnk.label}</p>
                  <p className="text-[11px] text-white/45 truncate">{lnk.url}</p>
                </div>
              </div>
              <div className="flex items-center gap-0.5 shrink-0">
                <Button
                  type="button"
                  variant="ghost"
                  size="icon"
                  aria-label="Link bearbeiten"
                  className="h-8 w-8 text-white/60 hover:text-white hover:bg-white/10"
                  onClick={() => startEdit(lnk)}
                >
                  <Pencil className="w-3.5 h-3.5" />
                </Button>
                <Button
                  type="button"
                  variant="ghost"
                  size="icon"
                  aria-label="Nach oben"
                  className="h-8 w-8 text-white/60 hover:text-white hover:bg-white/10"
                  onClick={() => move(idx, -1)}
                  disabled={idx === 0}
                >
                  <ArrowUp className="w-3.5 h-3.5" />
                </Button>
                <Button
                  type="button"
                  variant="ghost"
                  size="icon"
                  aria-label="Nach unten"
                  className="h-8 w-8 text-white/60 hover:text-white hover:bg-white/10"
                  onClick={() => move(idx, 1)}
                  disabled={idx === links.length - 1}
                >
                  <ArrowDown className="w-3.5 h-3.5" />
                </Button>
                <ConfirmDelete
                  label="Link"
                  onConfirm={() => onChange(links.filter((_, i) => i !== idx))}
                />
              </div>
            </li>
          ))}
        </ul>
      )}
      <p className="text-[11px] text-white/40 text-right tabular-nums">
        {links.length}/{MAX_LINKS} Links
      </p>
    </div>
  );
}

/* ────────────────────────────────────────────────────────────
   Hintergrund-Editor
   ──────────────────────────────────────────────────────────── */

const EFFECTS: { id: BgEffect; label: string }[] = [
  { id: "sparkles", label: "Funken" },
  { id: "ember", label: "Glut" },
  { id: "snow", label: "Schnee" },
  { id: "grid", label: "Cyber-Grid" },
  { id: "none", label: "Kein Effekt" },
];

function BackgroundCustomizer({
  bgType,
  bgValue,
  bgBlur,
  bgDarken,
  bgEffect,
  onChange,
  onUploadFile,
  uploading,
}: {
  bgType: "preset" | "gradient" | "image";
  bgValue: string;
  bgBlur: number;
  bgDarken: number;
  bgEffect: BgEffect;
  onChange: (patch: Record<string, any>) => void;
  onUploadFile: (file: File, onUrl: (url: string) => void) => void;
  uploading: boolean;
}) {
  const [gradA, gradB] =
    bgType === "gradient" && bgValue.includes(",")
      ? bgValue.split(",").map((s) => s.trim())
      : ["#4c1d95", "#0e7490"];

  const modes = [
    { id: "preset", label: "Presets" },
    { id: "gradient", label: "Verlauf" },
    { id: "image", label: "Eigenes Bild" },
  ] as const;

  return (
    <div className="space-y-6">
      <div role="tablist" aria-label="Hintergrund-Art" className="grid grid-cols-3 gap-2">
        {modes.map((m) => (
          <button
            key={m.id}
            type="button"
            role="tab"
            aria-selected={bgType === m.id}
            onClick={() =>
              onChange({
                bg_type: m.id,
                bg_value:
                  m.id === "preset"
                    ? BACKGROUND_PRESETS[0].id
                    : m.id === "gradient"
                      ? `${gradA},${gradB}`
                      : bgType === "image"
                        ? bgValue
                        : "",
              })
            }
            className={chip(bgType === m.id)}
          >
            {m.label}
          </button>
        ))}
      </div>

      {bgType === "preset" && (
        <div className="grid grid-cols-2 sm:grid-cols-3 gap-3">
          {BACKGROUND_PRESETS.map((preset) => {
            const active = bgValue === preset.id;
            return (
              <button
                key={preset.id}
                type="button"
                aria-pressed={active}
                onClick={() =>
                  onChange({
                    bg_type: "preset",
                    bg_value: preset.id,
                    card_color: preset.previewCardColor,
                  })
                }
                className={`rounded-2xl p-2 border text-left transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-white/60 ${
                  active
                    ? "sa-soft sa-border"
                    : "border-white/10 bg-white/[0.03] hover:border-white/25"
                }`}
              >
                <div
                  className="h-16 rounded-xl mb-2 border border-white/10"
                  style={{ background: preset.css }}
                />
                <p className="text-xs font-semibold text-white px-1">{preset.name}</p>
              </button>
            );
          })}
        </div>
      )}

      {bgType === "gradient" && (
        <div className={`${panel} space-y-4`}>
          <div
            className="h-14 rounded-xl border border-white/10"
            style={{ background: `linear-gradient(135deg, ${gradA}, ${gradB})` }}
            aria-hidden
          />
          <div className="grid sm:grid-cols-2 gap-4">
            <ColorField
              label="Farbe 1"
              value={gradA}
              onChange={(v) => onChange({ bg_type: "gradient", bg_value: `${v},${gradB}` })}
            />
            <ColorField
              label="Farbe 2"
              value={gradB}
              onChange={(v) => onChange({ bg_type: "gradient", bg_value: `${gradA},${v}` })}
            />
          </div>
        </div>
      )}

      {bgType === "image" && (
        <div className={`${panel} space-y-3`}>
          <Field
            label="Bild-URL oder Upload"
            hint={`JPG, PNG, WebP oder GIF, höchstens ${MAX_UPLOAD_MB} MB`}
            htmlFor="bg-image"
          >
            <div className="flex gap-2">
              <Input
                id="bg-image"
                value={bgValue}
                onChange={(e) => onChange({ bg_type: "image", bg_value: e.target.value })}
                placeholder="https://beispiel.de/bild.jpg"
                className="bg-[#0e0f16] border-white/10 h-10"
              />
              <UploadButton
                uploading={uploading}
                onFile={(f) =>
                  onUploadFile(f, (url) => onChange({ bg_type: "image", bg_value: url }))
                }
              />
            </div>
          </Field>
        </div>
      )}

      <div className={`grid sm:grid-cols-2 gap-5 ${panel}`}>
        <Range
          label="Unschärfe"
          value={bgBlur}
          min={0}
          max={32}
          unit="px"
          onChange={(n) => onChange({ bg_blur: n })}
        />
        <Range
          label="Abdunkelung"
          value={bgDarken}
          min={0}
          max={90}
          unit="%"
          onChange={(n) => onChange({ bg_darken: n })}
        />
      </div>

      <div>
        <Label className="text-xs font-medium text-white/70 mb-2 block">Partikel-Effekt</Label>
        <div className="flex flex-wrap gap-2">
          {EFFECTS.map((eff) => (
            <button
              key={eff.id}
              type="button"
              aria-pressed={bgEffect === eff.id}
              onClick={() => onChange({ bg_effect: eff.id })}
              className={chip(bgEffect === eff.id)}
            >
              {eff.label}
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}

/* ────────────────────────────────────────────────────────────
   Live-Vorschau
   ──────────────────────────────────────────────────────────── */

function StudioPreview({
  previewIsServer,
  editingServer,
  profile,
  servers,
  featuredServer,
}: {
  previewIsServer: boolean;
  editingServer: WebServerCardData | null;
  profile: StudioProfile;
  servers: WebServerCardData[];
  featuredServer: WebServerCardData | null;
}) {
  const [device, setDevice] = useState<"desktop" | "mobile">("desktop");
  const src = previewIsServer && editingServer ? editingServer : profile;

  return (
    <div className="rounded-[1.75rem] border border-white/10 overflow-hidden shadow-2xl shadow-black/50 bg-[#07060a]">
      <div className="px-4 py-2.5 border-b border-white/10 bg-white/[0.03] flex items-center justify-between gap-3 text-xs">
        <span className="inline-flex items-center gap-2 font-semibold text-white/80">
          <Palette className="w-3.5 h-3.5 sa-text" />
          Live-Vorschau
        </span>
        <span className="hidden sm:block text-white/40 font-mono truncate">
          {previewIsServer
            ? `/s/${editingServer?.slug || "slug"}`
            : `/u/${profile.handle || "handle"}`}
        </span>
        <div className="flex rounded-lg bg-white/5 hover:bg-white/10 text-white hover:text-white p-0.5" role="group" aria-label="Vorschau-Größe">
          {(
            [
              { id: "desktop", icon: Monitor, label: "Desktop" },
              { id: "mobile", icon: Smartphone, label: "Smartphone" },
            ] as const
          ).map((d) => (
            <button
              key={d.id}
              type="button"
              aria-label={d.label}
              aria-pressed={device === d.id}
              onClick={() => setDevice(d.id)}
              className={`p-1.5 rounded-md transition-colors ${
                device === d.id ? "sa-solid" : "text-white/50 hover:text-white"
              }`}
            >
              <d.icon className="w-3.5 h-3.5" />
            </button>
          ))}
        </div>
      </div>

      <div className="relative min-h-[580px] p-5 sm:p-7 flex flex-col items-center justify-center overflow-hidden">
        <ProfileBackground
          contained
          bgType={src.bg_type}
          bgValue={src.bg_value}
          bgBlur={src.bg_blur}
          bgDarken={src.bg_darken}
          bgEffect={src.bg_effect}
        />
        <div
          className={`relative z-10 w-full flex flex-col items-center gap-5 transition-[max-width] duration-300 ${
            device === "mobile" ? "max-w-[340px]" : "max-w-full"
          }`}
        >
          {previewIsServer && editingServer ? (
            <ServerProfileCard server={editingServer} interactive={false} />
          ) : (
            (() => {
              const pos: FeaturedPosition = (profile as StudioProfile).featured_server_position ?? "bottom";
              const horizontal = (pos === "left" || pos === "right") && device === "desktop";
              const before = pos === "top" || pos === "left";
              const featuredBlock = featuredServer && (
                <div className="flex flex-col items-center gap-2 min-w-0">
                  <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-black/50 border border-white/10 text-[11px] font-medium text-white/60">
                    <Layers className="w-3 h-3" />
                    Showcase-Karte
                  </span>
                  <ServerProfileCard server={featuredServer} interactive={false} />
                </div>
              );
              return (
                <div
                  className={`w-full flex items-center justify-center gap-5 ${
                    horizontal ? "flex-row flex-wrap" : "flex-col"
                  }`}
                >
                  {before && featuredBlock}
                  <div className="flex flex-col items-center gap-4 min-w-0 max-w-full">
                    <ExtrasFrame
                      extras={profile.extras ?? DEFAULT_EXTRAS}
                      accent={profile.accent_color}
                      secondary={profile.name_color_secondary}
                    >
                  <UserProfileCard
                    profile={profile}
                    myServers={servers.filter((s) => s.is_public)}
                    interactive={false}
                  />
                    </ExtrasFrame>
                    <ExtrasStack
                      extras={profile.extras ?? DEFAULT_EXTRAS}
                      accent={profile.accent_color}
                      views={profile.views}
                      since={(profile as any).created_at}
                    />
                  </div>
                  {!before && featuredBlock}
                </div>
              );
            })()
          )}
        </div>
      </div>
    </div>
  );
}

/* ────────────────────────────────────────────────────────────
   Hauptseite
   ──────────────────────────────────────────────────────────── */

const TABS = [
  { id: "profile", label: "Profil & Stil", icon: User },
  { id: "background", label: "Hintergrund", icon: ImageIcon },
  { id: "badges", label: "Badges", icon: Sparkles },
  { id: "links", label: "Links", icon: Link2 },
  { id: "extras", label: "Extras", icon: Zap },
  { id: "servers", label: "Meine Server", icon: Server },
] as const;

export default function WebProfileStudioPage() {
  const { token, user, guilds, isAuthenticated } = useAuth();
  const navigate = useNavigate();

  const [tab, setTab] = useState<StudioTab>("profile");
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [previewOpen, setPreviewOpen] = useState(false);

  const [profile, setProfile] = useState<StudioProfile>(DEFAULT_PROFILE);
  const [savedSnapshot, setSavedSnapshot] = useState<string>(JSON.stringify(DEFAULT_PROFILE));
  const [earnedBadges, setEarnedBadges] = useState<string[]>([]);
  const [servers, setServers] = useState<WebServerCardData[]>([]);
  const [showAllGuilds, setShowAllGuilds] = useState(false);
  const [touched, setTouched] = useState(false);

  const [editingServer, setEditingServer] = useState<WebServerCardData | null>(null);
  const [savingServer, setSavingServer] = useState(false);

  const patchProfile = useCallback(
    (patch: Partial<StudioProfile>) => setProfile((p) => ({ ...p, ...patch })),
    []
  );
  const patchServer = useCallback(
    (patch: Partial<WebServerCardData>) => setEditingServer((s) => (s ? { ...s, ...patch } : s)),
    []
  );

  const dirty = useMemo(() => JSON.stringify(profile) !== savedSnapshot, [profile, savedSnapshot]);

  /* ── Laden ── */
  useEffect(() => {
    if (!isAuthenticated) {
      navigate("/dash/login");
      return;
    }
    if (!token) return;
    const ctrl = new AbortController();
    (async () => {
      setLoading(true);
      try {
        const res = await fetch(`${API_URL}/dashboard/web-profile`, {
          headers: { Authorization: `Bearer ${token}` },
          credentials: "include",
          signal: ctrl.signal,
        });
        if (!res.ok) throw new Error("Load failed");
        const json = await res.json();
        if (json.success) {
          {
            const loaded = { ...json.profile, extras: normalizeExtras(json.profile.extras) };
            setProfile(loaded);
            setSavedSnapshot(JSON.stringify(loaded));
          }
          setServers(json.servers || []);
          setEarnedBadges(json.earned_badges || []);
        }
      } catch (err: any) {
        if (err?.name !== "AbortError") toast.error("Das Web-Profil konnte nicht geladen werden.");
      } finally {
        if (!ctrl.signal.aborted) setLoading(false);
      }
    })();
    return () => ctrl.abort();
  }, [token, isAuthenticated, navigate]);

  /* ── Warnung bei ungespeicherten Änderungen ── */
  useEffect(() => {
    if (!dirty) return;
    const handler = (e: BeforeUnloadEvent) => {
      e.preventDefault();
      e.returnValue = "";
    };
    window.addEventListener("beforeunload", handler);
    return () => window.removeEventListener("beforeunload", handler);
  }, [dirty]);

  /* ── Validierung ── */
  const errors = useMemo(() => {
    const e: Record<string, string> = {};
    const h = profile.handle;
    if (profile.is_public || h) {
      if (h.length < 3) e.handle = "Mindestens 3 Zeichen.";
      else if (h.length > 24) e.handle = "Höchstens 24 Zeichen.";
      else if (RESERVED_HANDLES.includes(h)) e.handle = "Dieser Handle ist reserviert.";
    }
    if (!profile.display_name.trim()) e.display_name = "Bitte einen Anzeigenamen eingeben.";
    if (profile.avatar_url && !isHttpUrl(profile.avatar_url))
      e.avatar_url = "Bitte eine URL mit https:// eingeben.";
    return e;
  }, [profile]);

  const serverErrors = useMemo(() => {
    const e: Record<string, string> = {};
    if (!editingServer) return e;
    if (editingServer.slug.length < 2) e.slug = "Mindestens 2 Zeichen.";
    else if (servers.some((s) => s.slug === editingServer.slug && s.id !== editingServer.id))
      e.slug = "Diesen Slug nutzt schon eine deiner Karten.";
    if (!editingServer.name.trim()) e.name = "Bitte einen Namen eingeben.";
    if (editingServer.invite_url && !isHttpUrl(editingServer.invite_url))
      e.invite_url = "Bitte eine URL mit https:// eingeben.";
    if (editingServer.icon_url && !isHttpUrl(editingServer.icon_url))
      e.icon_url = "Bitte eine URL mit https:// eingeben.";
    return e;
  }, [editingServer, servers]);

  const contrast = useMemo(
    () => contrastRatio(profile.name_color_primary, profile.card_color),
    [profile.name_color_primary, profile.card_color]
  );

  /* ── Upload ── */
  const uploadImage = async (file: File, onUrl: (url: string) => void) => {
    if (!token) return;
    if (!ALLOWED_IMAGE_TYPES.includes(file.type)) {
      toast.error("Dieses Format wird nicht unterstützt. Nutze JPG, PNG, WebP oder GIF.");
      return;
    }
    if (file.size > MAX_UPLOAD_MB * 1024 * 1024) {
      toast.error(`Die Datei ist zu groß. Maximal ${MAX_UPLOAD_MB} MB erlaubt.`);
      return;
    }
    setUploading(true);
    try {
      const form = new FormData();
      form.append("file", file);
      const res = await fetch(`${API_URL}/dashboard/web-profile/upload`, {
        method: "POST",
        headers: { Authorization: `Bearer ${token}` },
        credentials: "include",
        body: form,
      });
      const json = await res.json();
      if (!res.ok || !json.success) throw new Error(json.detail || "Upload fehlgeschlagen");
      onUrl(json.url);
      toast.success("Bild hochgeladen");
    } catch (err: any) {
      toast.error(err.message || "Beim Hochladen ist ein Fehler aufgetreten.");
    } finally {
      setUploading(false);
    }
  };

  /* ── Profil speichern ── */
  const handleSaveProfile = useCallback(async () => {
    if (!token || saving) return;
    setTouched(true);
    const first = Object.values(errors)[0];
    if (first) {
      toast.error(first);
      setTab("profile");
      return;
    }
    const payload = {
      ...profile,
      featured_server_slug: servers.some((s) => s.slug === profile.featured_server_slug)
        ? profile.featured_server_slug
        : "",
    };
    setSaving(true);
    try {
      const res = await fetch(`${API_URL}/dashboard/web-profile`, {
        method: "PUT",
        headers: { Authorization: `Bearer ${token}`, "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify(payload),
      });
      const json = await res.json();
      if (!res.ok || !json.success) throw new Error(json.detail || "Speichern fehlgeschlagen");
      {
        const saved = { ...json.profile, extras: normalizeExtras(json.profile.extras) };
        setProfile(saved);
        setSavedSnapshot(JSON.stringify(saved));
      }
      setEarnedBadges(json.earned_badges || earnedBadges);
      toast.success("Profil gespeichert");
    } catch (err: any) {
      toast.error(err.message || "Beim Speichern ist ein Fehler aufgetreten.");
    } finally {
      setSaving(false);
    }
  }, [token, saving, errors, profile, servers, earnedBadges]);

  const discardChanges = () => {
    try {
      setProfile(JSON.parse(savedSnapshot));
      setTouched(false);
      toast("Änderungen verworfen");
    } catch {
      /* ignore */
    }
  };

  /* ── Server speichern / löschen ── */
  const handleSaveServer = useCallback(async () => {
    if (!token || !editingServer || savingServer) return;
    setTouched(true);
    const first = Object.values(serverErrors)[0];
    if (first) {
      toast.error(first);
      return;
    }
    setSavingServer(true);
    try {
      const isEdit = Boolean(editingServer.id);
      const endpoint = isEdit
        ? `${API_URL}/dashboard/web-profile/servers/${editingServer.id}`
        : `${API_URL}/dashboard/web-profile/servers`;
      const res = await fetch(endpoint, {
        method: isEdit ? "PUT" : "POST",
        headers: { Authorization: `Bearer ${token}`, "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify(editingServer),
      });
      const json = await res.json();
      if (!res.ok || !json.success)
        throw new Error(json.detail || "Die Server-Karte konnte nicht gespeichert werden");
      const saved: WebServerCardData = json.server;
      setServers((prev) =>
        isEdit ? prev.map((s) => (s.id === saved.id ? saved : s)) : [saved, ...prev]
      );
      setEditingServer(null);
      setTouched(false);
      toast.success("Server-Karte gespeichert");
    } catch (err: any) {
      toast.error(err.message || "Beim Speichern der Server-Karte ist ein Fehler aufgetreten.");
    } finally {
      setSavingServer(false);
    }
  }, [token, editingServer, savingServer, serverErrors]);

  const handleDeleteServer = async (srv: WebServerCardData) => {
    if (!token || !srv.id) return;
    try {
      const res = await fetch(`${API_URL}/dashboard/web-profile/servers/${srv.id}`, {
        method: "DELETE",
        headers: { Authorization: `Bearer ${token}` },
        credentials: "include",
      });
      if (!res.ok) throw new Error("Löschen fehlgeschlagen");
      setServers((prev) => prev.filter((s) => s.id !== srv.id));
      if (profile.featured_server_slug === srv.slug) {
        // Showcase zurücksetzen, sonst zeigt das Profil auf eine gelöschte Karte
        setProfile((p) => ({ ...p, featured_server_slug: "" }));
        setSavedSnapshot((snap) => {
          try {
            return JSON.stringify({ ...JSON.parse(snap), featured_server_slug: "" });
          } catch {
            return snap;
          }
        });
      }
      toast.success("Server-Karte gelöscht");
    } catch {
      toast.error("Die Server-Karte konnte nicht gelöscht werden.");
    }
  };

  /* ── Strg/Cmd + S ── */
  const saveRef = useRef<() => void>(() => {});
  saveRef.current = () => {
    if (tab === "servers" && editingServer) handleSaveServer();
    else handleSaveProfile();
  };
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "s") {
        e.preventDefault();
        saveRef.current();
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  /* ── Badges ── */
  const toggleProfileBadge = (badgeId: string) => {
    if (profile.badges.includes(badgeId)) {
      patchProfile({ badges: profile.badges.filter((b) => b !== badgeId) });
      return;
    }
    if (profile.badges.length >= MAX_BADGES) {
      toast.error(`Maximal ${MAX_BADGES} Badges gleichzeitig möglich.`);
      return;
    }
    patchProfile({ badges: [...profile.badges, badgeId] });
  };

  const moveProfileBadge = (idx: number, delta: -1 | 1) => {
    const target = idx + delta;
    if (target < 0 || target >= profile.badges.length) return;
    const copy = [...profile.badges];
    [copy[idx], copy[target]] = [copy[target], copy[idx]];
    patchProfile({ badges: copy });
  };

  const copyProfileLink = async () => {
    try {
      await navigator.clipboard.writeText(`${window.location.origin}/u/${profile.handle}`);
      toast.success("Link kopiert");
    } catch {
      toast.error("Der Link konnte nicht kopiert werden.");
    }
  };

  /* ── Render ── */
  if (loading) {
    return (
      <div className="min-h-screen bg-[#07070b] flex items-center justify-center">
        <div className="w-12 h-12 border-4 border-white border-t-transparent rounded-full animate-spin motion-reduce:animate-none" />
      </div>
    );
  }

  const featuredServer = servers.find((s) => s.slug === profile.featured_server_slug) || null;
  const previewIsServer = tab === "servers" && editingServer !== null;
  const showErr = (k: string) => (touched ? errors[k] : undefined);
  const showSrvErr = (k: string) => (touched ? serverErrors[k] : undefined);
  const availableGuilds = (guilds || []).filter(
    (g: any) => !servers.some((s) => s.guild_id === String(g.id))
  );
  const visibleGuilds = showAllGuilds ? availableGuilds : availableGuilds.slice(0, 6);

  const preview = (
    <StudioPreview
      previewIsServer={previewIsServer}
      editingServer={editingServer}
      profile={profile}
      servers={servers}
      featuredServer={featuredServer}
    />
  );

  return (
    <div
      className="relative min-h-screen bg-[#07070b] text-white p-4 md:p-8 pb-28 overflow-x-hidden"
      style={
        {
          "--sa": HEX_RE.test(profile.accent_color) ? profile.accent_color : "#8b5cf6",
          "--sa-fg": readableOn(HEX_RE.test(profile.accent_color) ? profile.accent_color : "#8b5cf6"),
          "--sa-t": accentForDark(HEX_RE.test(profile.accent_color) ? profile.accent_color : "#8b5cf6"),
        } as React.CSSProperties
      }
    >
      <style>{STUDIO_CSS}</style>
      {/* Ambiente: Glow folgt der Akzentfarbe des Profils */}
      <div
        aria-hidden
        className="pointer-events-none absolute inset-x-0 top-0 h-[520px] opacity-30 transition-colors duration-700"
        style={{
          background: `radial-gradient(60% 100% at 20% 0%, ${profile.accent_color}55, transparent 70%), radial-gradient(50% 80% at 90% 0%, ${profile.name_color_secondary}33, transparent 70%)`,
        }}
      />

      <div className="relative max-w-7xl mx-auto space-y-6">
        {/* Kopfzeile */}
        <header className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-5 border-b border-white/10">
          <div className="flex items-center gap-4">
            <Link to="/dash/user/settings" aria-label="Zurück zu den Einstellungen">
              <Button
                variant="outline"
                size="icon"
                className="rounded-xl w-11 h-11 border-white/10 bg-white/5 hover:bg-white/10 text-white hover:text-white"
              >
                <ChevronLeft className="w-5 h-5" />
              </Button>
            </Link>
            <div>
              <h1 className="text-2xl md:text-4xl font-black tracking-tight leading-tight">
                Gestalte dein{" "}
                <span
                  className="bg-clip-text text-transparent"
                  style={{
                    backgroundImage: `linear-gradient(90deg, ${profile.name_color_primary}, ${profile.name_color_secondary})`,
                  }}
                >
                  Web-Profil
                </span>
              </h1>
              <p className="text-sm text-white/50 mt-1">
                Hintergrund, Badges, Links und Server-Karten an einem Ort.
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <DashboardHeaderActions showServers={false} />
            {profile.exists && profile.handle && (
              <>
              <Link
                to={`/u/${profile.handle}`}
                className="inline-flex items-center gap-2 px-4 h-11 rounded-xl bg-white/5 hover:bg-white/10 text-white hover:text-white border border-white/10 text-xs font-semibold transition-colors"
              >
                <Eye className="w-4 h-4 sa-text" />
                <span>/u/{profile.handle}</span>
                <ExternalLink className="w-3.5 h-3.5 opacity-60" />
              </Link>
              <Button
                type="button"
                variant="outline"
                size="icon"
                aria-label="Profil-Link kopieren"
                onClick={copyProfileLink}
                className="rounded-xl w-11 h-11 border-white/10 bg-white/5 hover:bg-white/10 text-white hover:text-white"
              >
                <Copy className="w-4 h-4" />
              </Button>
              </>
            )}
          </div>
        </header>

        <div className="grid grid-cols-1 xl:grid-cols-12 gap-8 items-start">
          {/* Editor */}
          <div className="xl:col-span-7 space-y-6 min-w-0">
            <div
              role="tablist"
              aria-label="Bereiche"
              className="flex gap-1 p-1.5 rounded-2xl bg-white/[0.04] border border-white/10 overflow-x-auto"
            >
              {TABS.map((t) => (
                <button
                  key={t.id}
                  type="button"
                  role="tab"
                  aria-selected={tab === t.id}
                  onClick={() => setTab(t.id)}
                  className={`inline-flex items-center gap-2 px-4 py-2.5 rounded-xl text-xs font-semibold whitespace-nowrap transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-white/60 ${
                    tab === t.id
                      ? "sa-solid shadow-md"
                      : "text-white/60 hover:text-white hover:bg-white/5 hover:bg-white/10 text-white hover:text-white"
                  }`}
                >
                  <t.icon className="w-3.5 h-3.5" />
                  <span>{t.label}</span>
                </button>
              ))}
            </div>

            <div className="rounded-[1.75rem] bg-white/[0.03] border border-white/10 p-5 sm:p-6 space-y-6">
              {/* ───── Profil ───── */}
              {tab === "profile" && (
                <>
                  <div>
                    <Label className="text-xs font-medium text-white/70 mb-2 block">
                      Schnellstart-Looks
                    </Label>
                    <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5">
                      {STYLE_KITS.map((k) => (
                        <button
                          key={k.id}
                          type="button"
                          onClick={() => {
                            patchProfile(k.patch);
                            toast.success(`Look „${k.name}“ angewendet`);
                          }}
                          className="group rounded-xl p-2 border border-white/10 bg-white/[0.03] hover:border-white/30 transition-colors text-left focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-white/60"
                        >
                          <div
                            className="h-9 rounded-lg mb-1.5"
                            style={{ background: k.swatch }}
                          />
                          <p className="text-xs font-semibold px-0.5">{k.name}</p>
                        </button>
                      ))}
                    </div>
                  </div>

                  <div className="grid sm:grid-cols-2 gap-4">
                    <Field
                      label="Handle"
                      htmlFor="handle"
                      error={showErr("handle")}
                      hint="Deine Adresse: /u/dein-handle"
                    >
                      <div
                        className={`flex items-center rounded-xl bg-[#0e0f16] border px-3 focus-within:ring-2 focus-within:ring-white/60 ${
                          showErr("handle") ? "border-rose-500/60" : "border-white/10"
                        }`}
                      >
                        <span className="text-white/40 text-sm mr-1">@</span>
                        <input
                          id="handle"
                          value={profile.handle}
                          maxLength={24}
                          onChange={(e) =>
                            patchProfile({
                              handle: e.target.value.toLowerCase().replace(/[^a-z0-9_-]/g, ""),
                            })
                          }
                          placeholder="dein-handle"
                          className="w-full h-10 bg-transparent text-sm text-white outline-none"
                        />
                      </div>
                    </Field>
                    <Field label="Anzeigename" htmlFor="display-name" error={showErr("display_name")}>
                      <Input
                        id="display-name"
                        value={profile.display_name}
                        maxLength={32}
                        onChange={(e) => patchProfile({ display_name: e.target.value })}
                        placeholder="Dein Name"
                        className={`bg-[#0e0f16] h-10 ${
                          showErr("display_name") ? "border-rose-500/60" : "border-white/10"
                        }`}
                      />
                    </Field>
                  </div>

                  <div className={`${panel} space-y-4`}>
                    <Field
                      label="Profilbild"
                      htmlFor="avatar"
                      error={showErr("avatar_url")}
                      hint="Leer lassen, um dein Discord-Avatar zu nutzen."
                    >
                      <div className="flex gap-2">
                        <Input
                          id="avatar"
                          value={profile.avatar_url}
                          onChange={(e) => patchProfile({ avatar_url: e.target.value })}
                          placeholder="https://beispiel.de/avatar.png"
                          className="bg-[#0e0f16] border-white/10 h-10"
                        />
                        <UploadButton
                          uploading={uploading}
                          onFile={(f) => uploadImage(f, (url) => patchProfile({ avatar_url: url }))}
                        />
                      </div>
                    </Field>

                    <div>
                      <Label className="text-xs font-medium text-white/70 mb-2 block">
                        Avatar-Rahmen
                      </Label>
                      <div className="flex flex-wrap gap-2">
                        {AVATAR_FRAMES.map((fr) => (
                          <button
                            key={fr.id}
                            type="button"
                            aria-pressed={profile.avatar_frame === fr.id}
                            onClick={() => patchProfile({ avatar_frame: fr.id })}
                            className={chip(profile.avatar_frame === fr.id)}
                          >
                            {fr.name}
                          </button>
                        ))}
                      </div>
                    </div>
                  </div>

                  <div className={`${panel} space-y-4`}>
                    <Label className="text-xs font-medium text-white/70 block">
                      Namens-Effekt und Farben
                    </Label>
                    <div className="flex flex-wrap gap-2">
                      {(
                        [
                          { id: "gradient", label: "Farbverlauf" },
                          { id: "glow", label: "Neon-Glow" },
                          { id: "solid", label: "Einfarbig" },
                        ] as const
                      ).map((m) => (
                        <button
                          key={m.id}
                          type="button"
                          aria-pressed={profile.name_color_mode === m.id}
                          onClick={() => patchProfile({ name_color_mode: m.id })}
                          className={chip(profile.name_color_mode === m.id)}
                        >
                          {m.label}
                        </button>
                      ))}
                    </div>
                    <div className="grid sm:grid-cols-2 gap-4">
                      <ColorField
                        label="Hauptfarbe"
                        value={profile.name_color_primary}
                        onChange={(v) => patchProfile({ name_color_primary: v })}
                      />
                      {profile.name_color_mode === "gradient" && (
                        <ColorField
                          label="Zweite Farbe"
                          value={profile.name_color_secondary}
                          onChange={(v) => patchProfile({ name_color_secondary: v })}
                        />
                      )}
                    </div>
                    {contrast < 3 && (
                      <p className="flex items-start gap-2 text-[11px] text-amber-300/90 bg-amber-400/10 border border-amber-400/20 rounded-lg px-3 py-2">
                        <AlertCircle className="w-3.5 h-3.5 shrink-0 mt-px" />
                        Name und Karte haben kaum Kontrast. Wähle eine hellere oder dunklere
                        Namensfarbe, damit er lesbar bleibt.
                      </p>
                    )}
                  </div>

                  <div className="space-y-4">
                    <Field label="Standort (optional)" htmlFor="location">
                      <Input
                        id="location"
                        value={profile.location}
                        maxLength={48}
                        onChange={(e) => patchProfile({ location: e.target.value })}
                        placeholder="Stadt, Land"
                        className="bg-[#0e0f16] border-white/10"
                      />
                    </Field>
                    <Field
                      label="Bio"
                      htmlFor="bio"
                      hint={`${profile.bio.length}/300 · Zeilenumbrüche sind möglich`}
                    >
                      <textarea
                        id="bio"
                        rows={4}
                        maxLength={300}
                        value={profile.bio}
                        onChange={(e) => patchProfile({ bio: e.target.value })}
                        placeholder={"Erzähl kurz, was du machst.\nZum Beispiel: Gründer:in, Streamer:in oder Community-Mod."}
                        className="w-full rounded-xl bg-[#0e0f16] border border-white/10 p-3 text-sm text-white outline-none focus-visible:ring-2 focus-visible:ring-white/60"
                      />
                    </Field>
                  </div>

                  <div className={`grid sm:grid-cols-3 gap-4 ${panel}`}>
                    <ColorField
                      label="Kartenfarbe"
                      value={profile.card_color}
                      onChange={(v) => patchProfile({ card_color: v })}
                    />
                    <ColorField
                      label="Akzentfarbe"
                      value={profile.accent_color}
                      onChange={(v) => patchProfile({ accent_color: v })}
                    />
                    <div className="sm:pt-1">
                      <Range
                        label="Deckkraft (0 % = durchsichtig)"
                        value={profile.card_opacity}
                        min={0}
                        max={100}
                        unit="%"
                        onChange={(n) => patchProfile({ card_opacity: n })}
                      />
                    </div>
                  </div>

                  <div className={`grid sm:grid-cols-2 gap-4 items-center ${panel}`}>
                    <Field
                      label="Showcase-Server neben dem Profil"
                      htmlFor="featured"
                      hint={servers.length === 0 ? "Lege zuerst eine Server-Karte an." : undefined}
                    >
                      <select
                        id="featured"
                        value={profile.featured_server_slug || ""}
                        onChange={(e) => patchProfile({ featured_server_slug: e.target.value })}
                        className="w-full h-10 px-3 rounded-xl bg-[#0e0f16] border border-white/10 text-sm text-white outline-none focus-visible:ring-2 focus-visible:ring-white/60"
                      >
                        <option value="">Keiner, nur die Profilkarte</option>
                        {servers.map((srv) => (
                          <option key={srv.slug} value={srv.slug}>
                            {srv.name} (/s/{srv.slug})
                          </option>
                        ))}
                      </select>
                      {profile.featured_server_slug && (
                        <div className="mt-3">
                          <p className="text-[11px] text-white/50 mb-1.5">Position der Karte</p>
                          <div className="flex flex-wrap gap-2" role="group" aria-label="Position der Server-Karte">
                            {POSITIONS.map((o) => {
                              const active = (profile.featured_server_position ?? "bottom") === o.id;
                              return (
                                <button
                                  key={o.id}
                                  type="button"
                                  aria-pressed={active}
                                  onClick={() => patchProfile({ featured_server_position: o.id })}
                                  className={chip(active)}
                                >
                                  {o.label}
                                </button>
                              );
                            })}
                          </div>
                        </div>
                      )}
                    </Field>
                    <div className="flex items-center justify-between gap-4">
                      <div>
                        <p className="text-sm font-semibold text-white">Öffentlich sichtbar</p>
                        <p className="text-[11px] text-white/50">
                          Erreichbar unter /u/{profile.handle || "dein-handle"}
                        </p>
                      </div>
                      <Switch
                        aria-label="Profil öffentlich sichtbar"
                        checked={profile.is_public}
                        onCheckedChange={(v) => patchProfile({ is_public: v })}
                      />
                    </div>
                  </div>
                </>
              )}

              {/* ───── Hintergrund ───── */}
              {tab === "background" && (
                <BackgroundCustomizer
                  bgType={profile.bg_type}
                  bgValue={profile.bg_value}
                  bgBlur={profile.bg_blur}
                  bgDarken={profile.bg_darken}
                  bgEffect={profile.bg_effect}
                  onChange={(patch) => patchProfile(patch as Partial<StudioProfile>)}
                  onUploadFile={uploadImage}
                  uploading={uploading}
                />
              )}

              {/* ───── Badges ───── */}
              {tab === "badges" && (
                <div className="space-y-6">
                  <div className={`${panel} space-y-2.5`}>
                    <Label className="text-xs font-medium text-white/70 block">
                      Aktive Badges ({profile.badges.length}/{MAX_BADGES})
                    </Label>
                    {profile.badges.length === 0 ? (
                      <p className="text-xs text-white/45">
                        Wähle unten Badges aus. Sie erscheinen in dieser Reihenfolge auf deinem
                        Profil.
                      </p>
                    ) : (
                      <div className="flex flex-wrap gap-2">
                        {profile.badges.map((bid, idx) => {
                          const def = PROFILE_BADGE_CATALOG.find((b) => b.id === bid);
                          if (!def) return null;
                          return (
                            <div
                              key={bid}
                              className="inline-flex items-center gap-1.5 pl-2.5 pr-1 py-1 rounded-xl bg-white/[0.07] border border-white/15 text-xs font-semibold"
                            >
                              <BadgeGlyph id={def.id} color={def.color} />
                              <span>{def.label}</span>
                              <button
                                type="button"
                                aria-label={`${def.label} nach vorn`}
                                onClick={() => moveProfileBadge(idx, -1)}
                                disabled={idx === 0}
                                className="px-1 text-white/50 hover:text-white disabled:opacity-25"
                              >
                                ←
                              </button>
                              <button
                                type="button"
                                aria-label={`${def.label} nach hinten`}
                                onClick={() => moveProfileBadge(idx, 1)}
                                disabled={idx === profile.badges.length - 1}
                                className="px-1 text-white/50 hover:text-white disabled:opacity-25"
                              >
                                →
                              </button>
                              <button
                                type="button"
                                aria-label={`${def.label} entfernen`}
                                onClick={() => toggleProfileBadge(bid)}
                                className="p-1 rounded-lg text-white/50 hover:text-rose-300"
                              >
                                <X className="w-3 h-3" />
                              </button>
                            </div>
                          );
                        })}
                      </div>
                    )}
                  </div>

                  {(
                    [
                      { title: "Community und Stil", privileged: false },
                      { title: "Spezial und verifiziert", privileged: true },
                    ] as const
                  ).map((group) => (
                    <div key={group.title}>
                      <Label className="text-xs font-medium text-white/70 mb-3 block">
                        {group.title}
                      </Label>
                      <div className="grid sm:grid-cols-2 gap-2.5">
                        {PROFILE_BADGE_CATALOG.filter((b) => Boolean(b.privileged) === group.privileged).map(
                          (b) => {
                            const unlocked = !group.privileged || earnedBadges.includes(b.id);
                            const selected = profile.badges.includes(b.id);
                            return (
                              <button
                                key={b.id}
                                type="button"
                                disabled={!unlocked}
                                aria-pressed={selected}
                                onClick={() => unlocked && toggleProfileBadge(b.id)}
                                className={`flex items-center justify-between gap-3 p-3 rounded-2xl border text-left transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-white/60 ${
                                  !unlocked
                                    ? "bg-white/[0.015] border-white/5 opacity-50 cursor-not-allowed"
                                    : selected
                                      ? "sa-soft sa-border text-white"
                                      : "bg-white/[0.03] border-white/10 hover:border-white/25"
                                }`}
                              >
                                <div className="flex items-center gap-3 min-w-0">
                                  <div className="w-9 h-9 rounded-xl bg-white/[0.06] border border-white/10 flex items-center justify-center shrink-0">
                                    <BadgeGlyph id={b.id} color={b.color} />
                                  </div>
                                  <div className="min-w-0">
                                    <p className="text-xs font-semibold text-white">{b.label}</p>
                                    <p className="text-[11px] text-white/50 truncate">
                                      {unlocked ? b.description : "Noch nicht freigeschaltet"}
                                    </p>
                                  </div>
                                </div>
                                {!unlocked ? (
                                  <Lock className="w-3.5 h-3.5 text-white/40 shrink-0" />
                                ) : selected ? (
                                  <Check className="w-4 h-4 sa-text shrink-0" />
                                ) : null}
                              </button>
                            );
                          }
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              )}

              {/* ───── Links ───── */}
              {tab === "extras" && (
                <ProfileExtrasEditor
                  extras={profile.extras ?? DEFAULT_EXTRAS}
                  onChange={(next) => patchProfile({ extras: next })}
                />
              )}

              {tab === "links" && (
                <LinksEditor
                  links={profile.links}
                  onChange={(next) => patchProfile({ links: next })}
                />
              )}

              {/* ───── Server ───── */}
              {tab === "servers" && (
                <div className="space-y-6">
                  {editingServer === null ? (
                    <>
                      <div className="flex flex-wrap items-center justify-between gap-3">
                        <div>
                          <h2 className="text-lg font-bold text-white">Deine Server-Karten</h2>
                          <p className="text-xs text-white/55">
                            Eine Karte pro Discord-Server, erreichbar unter /s/dein-slug.
                          </p>
                        </div>
                        <Button
                          type="button"
                          onClick={() => {
                            setTouched(false);
                            setEditingServer({ ...EMPTY_SERVER });
                          }}
                          className="rounded-xl sa-solid gap-2 text-xs font-semibold"
                        >
                          <Plus className="w-4 h-4" />
                          <span>Neue Server-Karte</span>
                        </Button>
                      </div>

                      {availableGuilds.length > 0 && (
                        <div className={`${panel} space-y-2.5`}>
                          <p className="text-xs font-medium text-white/65">
                            Aus deinen Discord-Servern starten
                          </p>
                          <div className="flex flex-wrap gap-2">
                            {visibleGuilds.map((g: any) => (
                              <button
                                key={g.id}
                                type="button"
                                onClick={() => {
                                  setTouched(false);
                                  setEditingServer({
                                    ...EMPTY_SERVER,
                                    guild_id: String(g.id),
                                    name: g.name,
                                    subtitle: g.name,
                                    slug: slugify(g.name),
                                    icon_url: g.icon
                                      ? `https://cdn.discordapp.com/icons/${g.id}/${g.icon}.png?size=256`
                                      : "",
                                  });
                                }}
                                className="inline-flex items-center gap-2 px-3 py-1.5 rounded-xl bg-white/5 hover:bg-white/10 text-white hover:text-white border border-white/10 text-xs font-medium"
                              >
                                <Plus className="w-3 h-3 sa-text" />
                                <span className="truncate max-w-[160px]">{g.name}</span>
                              </button>
                            ))}
                            {availableGuilds.length > 6 && (
                              <button
                                type="button"
                                onClick={() => setShowAllGuilds((v) => !v)}
                                className="px-3 py-1.5 rounded-xl text-xs font-medium sa-text hover:bg-white/10"
                              >
                                {showAllGuilds
                                  ? "Weniger anzeigen"
                                  : `+${availableGuilds.length - 6} weitere`}
                              </button>
                            )}
                          </div>
                        </div>
                      )}

                      {servers.length === 0 ? (
                        <div className="text-center py-10 border border-dashed border-white/10 rounded-2xl">
                          <Server className="w-5 h-5 mx-auto mb-2 text-white/30" />
                          <p className="text-sm text-white/60">Noch keine Server-Karten</p>
                          <p className="text-xs text-white/40 mt-0.5">
                            Starte mit einem deiner Discord-Server oder lege eine neue Karte an.
                          </p>
                        </div>
                      ) : (
                        <ul className="space-y-3">
                          {servers.map((srv) => (
                            <li
                              key={srv.id || srv.slug}
                              className="flex flex-wrap items-center justify-between gap-3 p-4 rounded-2xl bg-white/[0.04] border border-white/10"
                            >
                              <div className="flex items-center gap-3 min-w-0">
                                {srv.icon_url ? (
                                  <img
                                    src={srv.icon_url}
                                    alt=""
                                    className="w-10 h-10 rounded-xl object-cover bg-white/10"
                                  />
                                ) : (
                                  <div className="w-10 h-10 rounded-xl bg-white/10 flex items-center justify-center">
                                    <Server className="w-4 h-4 text-white/50" />
                                  </div>
                                )}
                                <div className="min-w-0">
                                  <p className="text-sm font-semibold text-white truncate">
                                    {srv.name}
                                    {profile.featured_server_slug === srv.slug && (
                                      <span className="ml-2 text-[10px] font-medium px-1.5 py-0.5 rounded-md sa-soft sa-text">
                                        Showcase
                                      </span>
                                    )}
                                  </p>
                                  <p className="text-xs text-white/50">
                                    /s/{srv.slug} · {srv.views} Aufrufe
                                  </p>
                                </div>
                              </div>
                              <div className="flex items-center gap-2">
                                <Link
                                  to={`/s/${srv.slug}`}
                                  className="px-3 py-1.5 rounded-lg bg-white/5 hover:bg-white/10 text-white hover:text-white text-xs font-medium"
                                >
                                  Öffnen
                                </Link>
                                <Button
                                  type="button"
                                  variant="outline"
                                  size="sm"
                                  onClick={() => {
                                    setTouched(false);
                                    setEditingServer({ ...srv });
                                  }}
                                  className="border-white/15 bg-white/5 hover:bg-white/10 text-white hover:text-white"
                                >
                                  Bearbeiten
                                </Button>
                                {srv.id && (
                                  <ConfirmDelete
                                    label={`Server-Karte ${srv.name}`}
                                    onConfirm={() => handleDeleteServer(srv)}
                                  />
                                )}
                              </div>
                            </li>
                          ))}
                        </ul>
                      )}
                    </>
                  ) : (
                    <div className="space-y-5">
                      <div className="flex items-center justify-between gap-3">
                        <button
                          type="button"
                          onClick={() => setEditingServer(null)}
                          className="inline-flex items-center gap-1.5 text-xs font-semibold text-white/60 hover:text-white hover:bg-white/10"
                        >
                          <ArrowLeft className="w-4 h-4" />
                          <span>Zur Server-Liste</span>
                        </button>
                        <Button
                          type="button"
                          onClick={handleSaveServer}
                          disabled={savingServer}
                          className="rounded-xl sa-solid gap-2 text-xs font-semibold"
                        >
                          <Save className="w-3.5 h-3.5" />
                          <span>{savingServer ? "Speichert…" : "Server-Karte speichern"}</span>
                        </Button>
                      </div>

                      <div className="grid sm:grid-cols-2 gap-4">
                        <Field
                          label="Slug"
                          htmlFor="srv-slug"
                          error={showSrvErr("slug")}
                          hint="Nur a–z, 0–9, - und _"
                        >
                          <div
                            className={`flex items-center rounded-xl bg-[#0e0f16] border px-3 focus-within:ring-2 focus-within:ring-white/60 ${
                              showSrvErr("slug") ? "border-rose-500/60" : "border-white/10"
                            }`}
                          >
                            <span className="text-white/40 text-xs mr-1">/s/</span>
                            <input
                              id="srv-slug"
                              value={editingServer.slug}
                              maxLength={24}
                              onChange={(e) =>
                                patchServer({
                                  slug: e.target.value.toLowerCase().replace(/[^a-z0-9_-]/g, ""),
                                })
                              }
                              placeholder="mein-server"
                              className="w-full h-10 bg-transparent text-sm text-white outline-none"
                            />
                          </div>
                        </Field>
                        <Field label="Servername" htmlFor="srv-name" error={showSrvErr("name")}>
                          <Input
                            id="srv-name"
                            value={editingServer.name}
                            maxLength={48}
                            onChange={(e) => patchServer({ name: e.target.value })}
                            placeholder="Mein Discord-Server"
                            className={`bg-[#0e0f16] h-10 ${
                              showSrvErr("name") ? "border-rose-500/60" : "border-white/10"
                            }`}
                          />
                        </Field>
                      </div>

                      <div className="grid sm:grid-cols-2 gap-4">
                        <Field label="Kurztitel" htmlFor="srv-sub">
                          <Input
                            id="srv-sub"
                            value={editingServer.subtitle}
                            maxLength={48}
                            onChange={(e) => patchServer({ subtitle: e.target.value })}
                            placeholder="Community für Gaming und Chill"
                            className="bg-[#0e0f16] border-white/10"
                          />
                        </Field>
                        <Field
                          label="Discord-Einladungslink"
                          htmlFor="srv-invite"
                          error={showSrvErr("invite_url")}
                        >
                          <Input
                            id="srv-invite"
                            value={editingServer.invite_url}
                            onChange={(e) => patchServer({ invite_url: e.target.value })}
                            placeholder="https://discord.gg/dein-code"
                            className="bg-[#0e0f16] border-white/10"
                          />
                        </Field>
                      </div>

                      <Field label="Server-Icon" htmlFor="srv-icon" error={showSrvErr("icon_url")}>
                        <div className="flex gap-2">
                          <Input
                            id="srv-icon"
                            value={editingServer.icon_url}
                            onChange={(e) => patchServer({ icon_url: e.target.value })}
                            placeholder="https://beispiel.de/icon.png"
                            className="bg-[#0e0f16] border-white/10"
                          />
                          <UploadButton
                            uploading={uploading}
                            onFile={(f) => uploadImage(f, (url) => patchServer({ icon_url: url }))}
                          />
                        </div>
                      </Field>

                      <Field
                        label="Beschreibung"
                        htmlFor="srv-desc"
                        hint={`${editingServer.description.length}/400`}
                      >
                        <textarea
                          id="srv-desc"
                          rows={3}
                          maxLength={400}
                          value={editingServer.description}
                          onChange={(e) => patchServer({ description: e.target.value })}
                          placeholder="Worum geht es auf deinem Server und wer ist willkommen?"
                          className="w-full rounded-xl bg-[#0e0f16] border border-white/10 p-3 text-sm text-white outline-none focus-visible:ring-2 focus-visible:ring-white/60"
                        />
                      </Field>

                      <div>
                        <Label className="text-xs font-medium text-white/70 mb-2 block">
                          Server-Badges ({editingServer.badges.length}/{MAX_BADGES})
                        </Label>
                        <div className="flex flex-wrap gap-2">
                          {SERVER_BADGE_CATALOG.map((b) => {
                            const allowed =
                              !b.privileged ||
                              Boolean(user?.isAdmin) ||
                              editingServer.granted_badges.includes(b.id);
                            const selected = editingServer.badges.includes(b.id);
                            return (
                              <button
                                key={b.id}
                                type="button"
                                disabled={!allowed}
                                aria-pressed={selected}
                                onClick={() => {
                                  if (!allowed) return;
                                  if (!selected && editingServer.badges.length >= MAX_BADGES) {
                                    toast.error(`Maximal ${MAX_BADGES} Badges pro Karte möglich.`);
                                    return;
                                  }
                                  patchServer({
                                    badges: selected
                                      ? editingServer.badges.filter((x) => x !== b.id)
                                      : [...editingServer.badges, b.id],
                                  });
                                }}
                                className={`inline-flex items-center gap-2 px-3 py-1.5 rounded-xl text-xs font-semibold border ${
                                  !allowed
                                    ? "opacity-40 cursor-not-allowed border-white/5"
                                    : selected
                                      ? "sa-soft sa-border text-white"
                                      : "bg-white/[0.03] border-white/10 text-white/65 hover:border-white/25"
                                }`}
                              >
                                <BadgeGlyph id={b.id} color={b.color} />
                                <span>{b.label}</span>
                              </button>
                            );
                          })}
                        </div>
                      </div>

                      <div className="space-y-2">
                        <Label className="text-xs font-medium text-white/70 block">
                          Server-Links
                        </Label>
                        <LinksEditor
                          links={editingServer.links}
                          onChange={(next) => patchServer({ links: next })}
                        />
                      </div>

                      <div className="grid sm:grid-cols-3 gap-4 pt-4 border-t border-white/10">
                        <ColorField
                          label="Kartenfarbe"
                          value={editingServer.card_color}
                          onChange={(v) => patchServer({ card_color: v })}
                        />
                        <ColorField
                          label="Akzentfarbe"
                          value={editingServer.accent_color}
                          onChange={(v) => patchServer({ accent_color: v })}
                        />
                        <div className="sm:pt-1">
                          <Range
                            label="Deckkraft (0 % = durchsichtig)"
                            value={editingServer.card_opacity}
                            min={0}
                            max={100}
                            unit="%"
                            onChange={(n) => patchServer({ card_opacity: n })}
                          />
                        </div>
                      </div>

                      <div className="pt-4 border-t border-white/10 space-y-3">
                        <Label className="text-xs font-medium text-white/70 block">
                          Hintergrund der Server-Karte
                        </Label>
                        <BackgroundCustomizer
                          bgType={editingServer.bg_type}
                          bgValue={editingServer.bg_value}
                          bgBlur={editingServer.bg_blur}
                          bgDarken={editingServer.bg_darken}
                          bgEffect={editingServer.bg_effect}
                          onChange={(patch) => patchServer(patch as Partial<WebServerCardData>)}
                          onUploadFile={uploadImage}
                          uploading={uploading}
                        />
                      </div>
                    </div>
                  )}
                </div>
              )}
            </div>
          </div>

          {/* Sticky Vorschau (Desktop) */}
          <aside className="hidden xl:block xl:col-span-5 xl:sticky xl:top-6">{preview}</aside>
        </div>
      </div>

      {/* Vorschau-Drawer (Mobil/Tablet) */}
      <button
        type="button"
        onClick={() => setPreviewOpen(true)}
        className="xl:hidden fixed right-4 bottom-24 z-30 inline-flex items-center gap-2 px-4 h-11 rounded-full bg-white text-black text-xs font-bold shadow-xl"
      >
        <Eye className="w-4 h-4" />
        Vorschau
      </button>
      {previewOpen && (
        <div
          className="xl:hidden fixed inset-0 z-40 bg-black/80 backdrop-blur-sm overflow-y-auto p-4"
          role="dialog"
          aria-modal="true"
          aria-label="Vorschau"
        >
          <div className="max-w-xl mx-auto space-y-3">
            <Button
              type="button"
              variant="outline"
              onClick={() => setPreviewOpen(false)}
              className="ml-auto flex gap-2 border-white/15 bg-white/10"
            >
              <X className="w-4 h-4" />
              Schließen
            </Button>
            {preview}
          </div>
        </div>
      )}

      {/* Speicherleiste */}
      <div
        className={`fixed inset-x-0 bottom-0 z-30 transition-transform duration-300 motion-reduce:transition-none ${
          dirty ? "translate-y-0" : "translate-y-full"
        }`}
        aria-hidden={!dirty}
      >
        <div className="max-w-3xl mx-auto m-4 flex items-center justify-between gap-3 px-4 py-3 rounded-2xl bg-[#14151d]/95 backdrop-blur border border-white/15 shadow-2xl">
          <p className="text-sm text-white/80 flex items-center gap-2">
            <span className="w-2 h-2 rounded-full bg-amber-400 animate-pulse motion-reduce:animate-none" />
            Du hast ungespeicherte Änderungen
          </p>
          <div className="flex items-center gap-2">
            <Button
              type="button"
              variant="ghost"
              onClick={discardChanges}
              tabIndex={dirty ? 0 : -1}
              className="gap-2 text-white/70 hover:text-white hover:bg-white/10"
            >
              <RotateCcw className="w-4 h-4" />
              Verwerfen
            </Button>
            <Button
              type="button"
              onClick={handleSaveProfile}
              disabled={saving}
              tabIndex={dirty ? 0 : -1}
              className="rounded-xl px-5 gap-2 sa-solid font-semibold"
            >
              <Save className="w-4 h-4" />
              {saving ? "Speichert…" : "Profil speichern"}
            </Button>
          </div>
        </div>
      </div>
    </div>
  );
}
