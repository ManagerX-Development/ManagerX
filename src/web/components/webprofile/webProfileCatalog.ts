import { API_URL } from "../../lib/api";

export interface WebProfileLink {
  id: string;
  platform: string;
  label: string;
  url: string;
}

export interface WebProfileData {
  user_id: string;
  handle: string;
  display_name: string;
  avatar_url: string;
  avatar_frame: string;
  name_color_mode: "solid" | "gradient" | "glow";
  name_color_primary: string;
  name_color_secondary: string;
  location: string;
  bio: string;
  card_color: string;
  card_opacity: number;
  accent_color: string;
  bg_type: "preset" | "gradient" | "image" | "video";
  bg_value: string;
  bg_blur: number;
  bg_darken: number;
  bg_effect: "none" | "sparkles" | "snow" | "grid" | "ember" | "aurora" | "stars";
  badges: string[];
  granted_badges: string[];
  is_verified?: boolean;
  links: WebProfileLink[];
  featured_server_slug: string;
  is_public: boolean;
  views: number;
  exists?: boolean;
}

export interface WebServerCardData {
  id?: number;
  slug: string;
  owner_user_id?: string;
  guild_id: string;
  name: string;
  subtitle: string;
  description: string;
  icon_url: string;
  invite_url: string;
  accent_color: string;
  card_color: string;
  card_opacity: number;
  bg_type: "preset" | "gradient" | "image" | "video";
  bg_value: string;
  bg_blur: number;
  bg_darken: number;
  bg_effect: "none" | "sparkles" | "snow" | "grid" | "ember" | "aurora" | "stars";
  badges: string[];
  granted_badges: string[];
  is_verified?: boolean;
  links: WebProfileLink[];
  is_public: boolean;
  views: number;
}

export type BadgeRarity = "legendary" | "exclusive" | "earned" | "community";

export interface BadgeDef {
  id: string;
  label: string;
  description: string;
  unlockHint?: string;
  rarity: BadgeRarity;
  color: string;
  glow: string;
  privileged: boolean;
}

export const RARITY_META: Record<
  BadgeRarity,
  { label: string; bg: string; text: string; border: string }
> = {
  legendary: {
    label: "Legendär",
    bg: "rgba(250, 204, 21, 0.16)",
    text: "#fde047",
    border: "rgba(250, 204, 21, 0.35)",
  },
  exclusive: {
    label: "Exklusiv",
    bg: "rgba(236, 72, 153, 0.16)",
    text: "#f472b6",
    border: "rgba(236, 72, 153, 0.35)",
  },
  earned: {
    label: "Meilenstein",
    bg: "rgba(56, 189, 248, 0.16)",
    text: "#7dd3fc",
    border: "rgba(56, 189, 248, 0.35)",
  },
  community: {
    label: "Community",
    bg: "rgba(255, 255, 255, 0.08)",
    text: "#e2e8f0",
    border: "rgba(255, 255, 255, 0.16)",
  },
};

export const PROFILE_BADGE_CATALOG: BadgeDef[] = [
  // === LEGENDARY / EXCLUSIVE (Admin / Owner only) ===
  {
    id: "founder",
    label: "Founder",
    description: "Gründer & Eigentümer im ManagerX Netzwerk",
    unlockHint: "Nur für ManagerX Founder",
    rarity: "legendary",
    color: "#facc15",
    glow: "rgba(250, 204, 21, 0.45)",
    privileged: true,
  },
  {
    id: "og",
    label: "OG Legend",
    description: "Extrem seltener OG-Status der ersten Stunde",
    unlockHint: "Nur durch Admin-Vergabe",
    rarity: "legendary",
    color: "#f43f5e",
    glow: "rgba(244, 63, 94, 0.45)",
    privileged: true,
  },
  {
    id: "verified",
    label: "Verifiziert",
    description: "Offiziell durch die ManagerX Administration verifiziert",
    unlockHint: "Nur durch Admin-Verifizierung",
    rarity: "exclusive",
    color: "#38bdf8",
    glow: "rgba(56, 189, 248, 0.45)",
    privileged: true,
  },
  {
    id: "team",
    label: "Core Team",
    description: "Offizielles ManagerX Team-Mitglied",
    unlockHint: "Nur für Team-Mitglieder",
    rarity: "exclusive",
    color: "#fb923c",
    glow: "rgba(251, 146, 60, 0.4)",
    privileged: true,
  },
  {
    id: "moderator",
    label: "Global Mod",
    description: "Schützt das Netzwerk als Global Moderator",
    unlockHint: "Nur durch Admin-Vergabe",
    rarity: "exclusive",
    color: "#818cf8",
    glow: "rgba(129, 140, 248, 0.4)",
    privileged: true,
  },
  {
    id: "partner",
    label: "Partner",
    description: "Offizieller Community- & Projekt-Partner",
    unlockHint: "Nur durch Admin-Vergabe",
    rarity: "exclusive",
    color: "#22c55e",
    glow: "rgba(34, 197, 94, 0.4)",
    privileged: true,
  },
  {
    id: "vip",
    label: "VIP",
    description: "Ausgewählter VIP im ManagerX Netzwerk",
    unlockHint: "Nur durch Admin-Vergabe",
    rarity: "legendary",
    color: "#eab308",
    glow: "rgba(234, 179, 8, 0.45)",
    privileged: true,
  },
  {
    id: "booster",
    label: "Booster",
    description: "Unterstützt ManagerX als Server-/Network-Booster",
    unlockHint: "Nur durch Admin-Vergabe",
    rarity: "exclusive",
    color: "#e879f9",
    glow: "rgba(232, 121, 249, 0.45)",
    privileged: true,
  },
  {
    id: "premium_supporter",
    label: "Supporter",
    description: "Besonderer Unterstützer von ManagerX",
    unlockHint: "Nur durch Admin-Vergabe",
    rarity: "exclusive",
    color: "#a855f7",
    glow: "rgba(168, 85, 247, 0.4)",
    privileged: true,
  },
  {
    id: "early_supporter",
    label: "Early Supporter",
    description: "Unterstützer der ersten Stunde auf ManagerX",
    unlockHint: "Nur durch Admin-Vergabe",
    rarity: "exclusive",
    color: "#34d399",
    glow: "rgba(52, 211, 153, 0.4)",
    privileged: true,
  },
  {
    id: "bug_hunter",
    label: "Bug Hunter",
    description: "Hat kritische Bugs gemeldet und geholfen zu beheben",
    unlockHint: "Nur durch Admin-Vergabe",
    rarity: "exclusive",
    color: "#a3e635",
    glow: "rgba(163, 230, 53, 0.4)",
    privileged: true,
  },
  {
    id: "event_winner",
    label: "Event Sieger",
    description: "Gewinner eines offiziellen ManagerX Events",
    unlockHint: "Nur durch Admin-Vergabe",
    rarity: "exclusive",
    color: "#fbbf24",
    glow: "rgba(251, 191, 36, 0.4)",
    privileged: true,
  },

  // === HARD NETWORK MILESTONES ===
  {
    id: "rising_star",
    label: "Aufsteiger",
    description: "Erreicht ab globalem Netzwerk-Level 15",
    unlockHint: "Benötigt Level 15+",
    rarity: "earned",
    color: "#38bdf8",
    glow: "rgba(56, 189, 248, 0.35)",
    privileged: true,
  },
  {
    id: "veteran",
    label: "Veteran",
    description: "Erfahrener Nutzer mit Netzwerk-Level 35+",
    unlockHint: "Benötigt Level 35+",
    rarity: "earned",
    color: "#60a5fa",
    glow: "rgba(96, 165, 250, 0.35)",
    privileged: true,
  },
  {
    id: "legend",
    label: "Legende",
    description: "Elite-Status ab globalem Netzwerk-Level 60",
    unlockHint: "Benötigt Level 60+",
    rarity: "legendary",
    color: "#f59e0b",
    glow: "rgba(245, 158, 11, 0.45)",
    privileged: true,
  },
  {
    id: "chatterbox",
    label: "Schreibmaschine",
    description: "Über 10.000 Nachrichten im Netzwerk geschrieben",
    unlockHint: "Benötigt 10.000+ Nachrichten",
    rarity: "earned",
    color: "#2dd4bf",
    glow: "rgba(45, 212, 191, 0.35)",
    privileged: true,
  },
  {
    id: "voice_king",
    label: "Talk-Legende",
    description: "Über 100 Stunden im Voice aktiv gewesen",
    unlockHint: "Benötigt 100h+ Voice-Zeit",
    rarity: "earned",
    color: "#fb7185",
    glow: "rgba(251, 113, 133, 0.35)",
    privileged: true,
  },
  {
    id: "streak_master",
    label: "30d Streak",
    description: "30 Tage am Stück im Netzwerk aktiv gewesen",
    unlockHint: "Benötigt 30+ Tage Streak",
    rarity: "earned",
    color: "#f97316",
    glow: "rgba(249, 115, 22, 0.4)",
    privileged: true,
  },

  // === FREELY SELECTABLE COMMUNITY / FLAIR BADGES ===
  {
    id: "creator",
    label: "Creator",
    description: "Content Creator & Videoproduzent",
    rarity: "community",
    color: "#eab308",
    glow: "rgba(234, 179, 8, 0.3)",
    privileged: false,
  },
  {
    id: "developer",
    label: "Developer",
    description: "Entwickler & Code-Enthusiast",
    rarity: "community",
    color: "#22d3ee",
    glow: "rgba(34, 211, 238, 0.3)",
    privileged: false,
  },
  {
    id: "gamer",
    label: "Gamer",
    description: "Aktiver Spieler & Community-Member",
    rarity: "community",
    color: "#818cf8",
    glow: "rgba(129, 140, 248, 0.3)",
    privileged: false,
  },
  {
    id: "roleplay",
    label: "Roleplay",
    description: "Roleplay-Creator & Server-Enthusiast",
    rarity: "community",
    color: "#fbbf24",
    glow: "rgba(251, 191, 36, 0.3)",
    privileged: false,
  },
  {
    id: "esports",
    label: "E-Sports",
    description: "Kompetitiver Spieler & Turnier-Fan",
    rarity: "community",
    color: "#ef4444",
    glow: "rgba(239, 68, 68, 0.3)",
    privileged: false,
  },
  {
    id: "streamer",
    label: "Streamer",
    description: "Live-Streamer auf Twitch, YouTube & TikTok",
    rarity: "community",
    color: "#f87171",
    glow: "rgba(248, 113, 113, 0.3)",
    privileged: false,
  },
  {
    id: "music",
    label: "Musik",
    description: "Musik-Liebhaber & Producer",
    rarity: "community",
    color: "#f472b6",
    glow: "rgba(244, 114, 182, 0.3)",
    privileged: false,
  },
  {
    id: "designer",
    label: "Designer",
    description: "UI/UX, GFX & Creative Art",
    rarity: "community",
    color: "#c084fc",
    glow: "rgba(192, 132, 252, 0.3)",
    privileged: false,
  },
  {
    id: "anime",
    label: "Anime & Manga",
    description: "Anime- & Manga-Fan",
    rarity: "community",
    color: "#fb7185",
    glow: "rgba(251, 113, 133, 0.3)",
    privileged: false,
  },
  {
    id: "night_owl",
    label: "Nachteule",
    description: "Immer dann wach, wenn andere schlafen",
    rarity: "community",
    color: "#a5b4fc",
    glow: "rgba(165, 180, 252, 0.3)",
    privileged: false,
  },
  {
    id: "coffee",
    label: "Kaffee-Junkie",
    description: "Läuft zu 100% auf Koffein",
    rarity: "community",
    color: "#d97706",
    glow: "rgba(217, 119, 6, 0.3)",
    privileged: false,
  },
  {
    id: "community",
    label: "Community",
    description: "Community-Builder & Helfer",
    rarity: "community",
    color: "#2dd4bf",
    glow: "rgba(45, 212, 191, 0.3)",
    privileged: false,
  },
];

export const SERVER_BADGE_CATALOG: BadgeDef[] = [
  {
    id: "verified",
    label: "Verifiziert",
    description: "Offiziell verifizierter Server mit Haken",
    unlockHint: "Nur durch Admin-Verifizierung",
    rarity: "exclusive",
    color: "#38bdf8",
    glow: "rgba(56, 189, 248, 0.45)",
    privileged: true,
  },
  {
    id: "partner",
    label: "Partner",
    description: "Offizieller ManagerX Partner-Server",
    unlockHint: "Nur durch Admin-Vergabe",
    rarity: "exclusive",
    color: "#22c55e",
    glow: "rgba(34, 197, 94, 0.4)",
    privileged: true,
  },
  {
    id: "official",
    label: "Offiziell",
    description: "Offizielles ManagerX Netzwerk-Projekt",
    unlockHint: "Nur durch Admin-Vergabe",
    rarity: "legendary",
    color: "#10b981",
    glow: "rgba(16, 185, 129, 0.4)",
    privileged: true,
  },
  {
    id: "vip_server",
    label: "VIP Server",
    description: "Ausgewählter Premium-Showcase-Server",
    unlockHint: "Nur durch Admin-Vergabe",
    rarity: "legendary",
    color: "#facc15",
    glow: "rgba(250, 204, 21, 0.45)",
    privileged: true,
  },
  {
    id: "premium_server",
    label: "Premium",
    description: "Unterstützter Premium-Server",
    unlockHint: "Nur durch Admin-Vergabe",
    rarity: "exclusive",
    color: "#c084fc",
    glow: "rgba(192, 132, 252, 0.4)",
    privileged: true,
  },
  {
    id: "top_community",
    label: "Top Community",
    description: "Ausgezeichnete aktive Community",
    unlockHint: "Nur durch Admin-Vergabe",
    rarity: "exclusive",
    color: "#fb923c",
    glow: "rgba(251, 146, 60, 0.4)",
    privileged: true,
  },
  {
    id: "supporter",
    label: "Supporter",
    description: "Unterstützt das ManagerX Projekt",
    unlockHint: "Nur durch Admin-Vergabe",
    rarity: "exclusive",
    color: "#a855f7",
    glow: "rgba(168, 85, 247, 0.4)",
    privileged: true,
  },
  {
    id: "roleplay",
    label: "Roleplay",
    description: "Roleplay & RP-Community",
    rarity: "community",
    color: "#f59e0b",
    glow: "rgba(245, 158, 11, 0.3)",
    privileged: false,
  },
  {
    id: "gaming",
    label: "Gaming",
    description: "Gaming-Community & Matches",
    rarity: "community",
    color: "#818cf8",
    glow: "rgba(129, 140, 248, 0.3)",
    privileged: false,
  },
  {
    id: "esports",
    label: "E-Sports",
    description: "Turniere, Scrims & Clans",
    rarity: "community",
    color: "#ef4444",
    glow: "rgba(239, 68, 68, 0.3)",
    privileged: false,
  },
  {
    id: "community",
    label: "Community",
    description: "Aktive Discord-Community",
    rarity: "community",
    color: "#2dd4bf",
    glow: "rgba(45, 212, 191, 0.3)",
    privileged: false,
  },
  {
    id: "voice",
    label: "Voice Active",
    description: "Aktive Voice-Channels & Talk",
    rarity: "community",
    color: "#fb7185",
    glow: "rgba(251, 113, 133, 0.3)",
    privileged: false,
  },
  {
    id: "events",
    label: "Events",
    description: "Regelmäßige Community-Events",
    rarity: "community",
    color: "#facc15",
    glow: "rgba(250, 204, 21, 0.3)",
    privileged: false,
  },
  {
    id: "music",
    label: "Musik & Radio",
    description: "Musik, DJs & Chill-Streams",
    rarity: "community",
    color: "#f472b6",
    glow: "rgba(244, 114, 182, 0.3)",
    privileged: false,
  },
  {
    id: "creative",
    label: "Creative / Art",
    description: "Design, Editing & Content Creation",
    rarity: "community",
    color: "#38bdf8",
    glow: "rgba(56, 189, 248, 0.3)",
    privileged: false,
  },
  {
    id: "chill",
    label: "Chill Lounge",
    description: "Entspanntes Abhängen & Reden",
    rarity: "community",
    color: "#a78bfa",
    glow: "rgba(167, 139, 250, 0.3)",
    privileged: false,
  },
  {
    id: "germany",
    label: "DACH / DE",
    description: "Deutschsprachiger Server",
    rarity: "community",
    color: "#34d399",
    glow: "rgba(52, 211, 153, 0.3)",
    privileged: false,
  },
];

export interface BackgroundPreset {
  id: string;
  name: string;
  css: string;
  previewCardColor: string;
}

export const BACKGROUND_PRESETS: BackgroundPreset[] = [
  {
    id: "crimson-night",
    name: "Crimson Night",
    css: "radial-gradient(circle at 20% 20%, #991b1b 0%, transparent 48%), radial-gradient(circle at 80% 75%, #450a0a 0%, transparent 50%), radial-gradient(circle at 50% 45%, #4c1d95 0%, #07050a 78%)",
    previewCardColor: "#24090c",
  },
  {
    id: "midnight-cosmos",
    name: "Midnight Cosmos",
    css: "radial-gradient(circle at 25% 20%, #5b21b6 0%, transparent 48%), radial-gradient(circle at 75% 80%, #1d4ed8 0%, transparent 52%), linear-gradient(135deg, #050612 0%, #110b24 100%)",
    previewCardColor: "#110d24",
  },
  {
    id: "neon-tokyo",
    name: "Neon Tokyo",
    css: "radial-gradient(circle at 15% 20%, #db2777 0%, transparent 45%), radial-gradient(circle at 85% 80%, #0284c7 0%, transparent 48%), linear-gradient(145deg, #090414 0%, #0c1222 100%)",
    previewCardColor: "#180a1e",
  },
  {
    id: "cyber-cyan",
    name: "Cyber Neon",
    css: "radial-gradient(circle at 15% 25%, #0891b2 0%, transparent 48%), radial-gradient(circle at 85% 75%, #6d28d9 0%, transparent 48%), linear-gradient(160deg, #040b12 0%, #090d1a 100%)",
    previewCardColor: "#0a1724",
  },
  {
    id: "emerald-forest",
    name: "Emerald Mist",
    css: "radial-gradient(circle at 25% 25%, #047857 0%, transparent 50%), radial-gradient(circle at 80% 80%, #0f766e 0%, transparent 50%), linear-gradient(150deg, #030d0a 0%, #061813 100%)",
    previewCardColor: "#071d17",
  },
  {
    id: "amber-forge",
    name: "Sunset Ember",
    css: "radial-gradient(circle at 20% 25%, #c2410c 0%, transparent 50%), radial-gradient(circle at 85% 70%, #9d174d 0%, transparent 50%), linear-gradient(145deg, #0f0705 0%, #17090e 100%)",
    previewCardColor: "#241009",
  },
  {
    id: "abyss-aurora",
    name: "Abyss Aurora",
    css: "radial-gradient(circle at 20% 30%, #0d9488 0%, transparent 45%), radial-gradient(circle at 75% 25%, #4f46e5 0%, transparent 45%), radial-gradient(circle at 50% 85%, #7e22ce 0%, #04060d 70%)",
    previewCardColor: "#0a1220",
  },
  {
    id: "obsidian-gold",
    name: "Obsidian Gold",
    css: "radial-gradient(circle at 50% 15%, #92400e 0%, transparent 52%), radial-gradient(circle at 80% 85%, #451a03 0%, transparent 45%), linear-gradient(160deg, #070709 0%, #12100d 100%)",
    previewCardColor: "#14110b",
  },
];

export const AVATAR_FRAMES = [
  { id: "cosmic", name: "Cosmic Nebula" },
  { id: "crimson", name: "Crimson Flame" },
  { id: "cyber", name: "Cyber HUD" },
  { id: "gold", name: "Royal Gold" },
  { id: "emerald", name: "Emerald Aura" },
  { id: "holo", name: "Hologram" },
  { id: "rainbow", name: "Prismatic" },
  { id: "shadow", name: "Shadow Pulse" },
  { id: "none", name: "Kein Rahmen" },
];

export const LINK_PLATFORMS = [
  { id: "youtube", label: "YouTube" },
  { id: "instagram", label: "Instagram" },
  { id: "github", label: "GitHub" },
  { id: "roblox", label: "Roblox" },
  { id: "tiktok", label: "TikTok" },
  { id: "discord", label: "Discord" },
  { id: "twitch", label: "Twitch" },
  { id: "twitter", label: "X / Twitter" },
  { id: "spotify", label: "Spotify" },
  { id: "steam", label: "Steam" },
  { id: "website", label: "Eigene URL" },
];

export function resolveMediaUrl(url?: string): string {
  if (!url) return "";
  if (url.startsWith("/uploads/")) {
    const apiBase = API_URL.replace(/\/v1\/?$/, "");
    return apiBase ? `${apiBase}${url}` : url;
  }
  return url;
}

export function hexToRgba(hex: string, alphaPercent: number): string {
  const clean = (hex || "#24090c").replace("#", "");
  if (clean.length !== 6) return `rgba(36, 9, 12, ${alphaPercent / 100})`;
  const r = parseInt(clean.slice(0, 2), 16);
  const g = parseInt(clean.slice(2, 4), 16);
  const b = parseInt(clean.slice(4, 6), 16);
  if (Number.isNaN(r) || Number.isNaN(g) || Number.isNaN(b)) {
    return `rgba(36, 9, 12, ${alphaPercent / 100})`;
  }
  return `rgba(${r}, ${g}, ${b}, ${Math.max(0.15, Math.min(0.98, alphaPercent / 100))})`;
}
