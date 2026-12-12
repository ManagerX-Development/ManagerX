import React from "react";
import {
  Sprout,
  Gem,
  Megaphone,
  Star,
  Handshake,
  Crown,
  BadgeCheck,
  Flame,
  Code2,
  Gamepad2,
  Drama,
  Music2,
  Users,
  Radio,
  Bug,
  Flag,
  Mic,
  Sparkles,
  ShieldCheck,
  ShieldAlert,
  Trophy,
  Palette,
  Moon,
  Coffee,
  Crosshair,
  MessageSquareHeart,
  Award,
  Zap,
  HeartHandshake,
  Compass,
} from "lucide-react";
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from "../ui/tooltip";
import {
  BadgeDef,
  PROFILE_BADGE_CATALOG,
  RARITY_META,
  SERVER_BADGE_CATALOG,
} from "./webProfileCatalog";

export function BadgeGlyph({ id, color }: { id: string; color: string }) {
  const style = { color };
  const cls = "w-4 h-4";
  switch (id) {
    case "founder":
      return <Crown className={cls} style={style} />;
    case "og":
      return <Award className={cls} style={style} />;
    case "team":
      return <Megaphone className={cls} style={style} />;
    case "moderator":
      return <ShieldAlert className={cls} style={style} />;
    case "verified":
      return <BadgeCheck className={cls} style={style} />;
    case "partner":
      return <Handshake className={cls} style={style} />;
    case "vip":
    case "vip_server":
      return <Gem className={cls} style={style} />;
    case "booster":
    case "premium_server":
      return <Zap className={cls} style={style} />;
    case "early_supporter":
      return <Sprout className={cls} style={style} />;
    case "premium_supporter":
    case "supporter":
      return <HeartHandshake className={cls} style={style} />;
    case "bug_hunter":
      return <Bug className={cls} style={style} />;
    case "event_winner":
      return <Trophy className={cls} style={style} />;
    case "rising_star":
      return <Compass className={cls} style={style} />;
    case "veteran":
      return <ShieldCheck className={cls} style={style} />;
    case "legend":
      return <Flame className={cls} style={style} />;
    case "chatterbox":
      return <MessageSquareHeart className={cls} style={style} />;
    case "voice_king":
    case "voice":
      return <Mic className={cls} style={style} />;
    case "streak_master":
      return <Flame className={cls} style={style} />;
    case "creator":
      return <Star className={cls} style={{ color, fill: color }} />;
    case "developer":
      return <Code2 className={cls} style={style} />;
    case "gamer":
    case "gaming":
      return <Gamepad2 className={cls} style={style} />;
    case "roleplay":
      return <Drama className={cls} style={style} />;
    case "esports":
      return <Crosshair className={cls} style={style} />;
    case "music":
      return <Music2 className={cls} style={style} />;
    case "designer":
    case "creative":
      return <Palette className={cls} style={style} />;
    case "anime":
      return <Sparkles className={cls} style={style} />;
    case "night_owl":
    case "chill":
      return <Moon className={cls} style={style} />;
    case "coffee":
      return <Coffee className={cls} style={style} />;
    case "community":
    case "top_community":
      return <Users className={cls} style={style} />;
    case "streamer":
      return <Radio className={cls} style={style} />;
    case "official":
      return <ShieldCheck className={cls} style={style} />;
    case "events":
      return <Sparkles className={cls} style={style} />;
    case "germany":
      return <Flag className={cls} style={style} />;
    default:
      return <Star className={cls} style={style} />;
  }
}

export function VerifiedCheckmark({
  label = "Verifiziert",
  size = "md",
}: {
  label?: string;
  size?: "sm" | "md";
}) {
  const box = size === "sm" ? "w-4 h-4" : "w-5 h-5";
  const icon = size === "sm" ? "w-4 h-4" : "w-5 h-5";

  return (
    <TooltipProvider delayDuration={100}>
      <Tooltip>
        <TooltipTrigger asChild>
          <span
            aria-label={label}
            className={`inline-flex items-center justify-center shrink-0 ${box} rounded-full`}
            style={{
              filter: "drop-shadow(0 0 8px rgba(56, 189, 248, 0.7))",
            }}
          >
            <BadgeCheck className={`${icon} text-sky-400 fill-sky-500/25`} />
          </span>
        </TooltipTrigger>
        <TooltipContent
          side="top"
          className="bg-[#0e131f]/95 border-sky-400/30 text-white px-3 py-1.5 rounded-xl shadow-2xl"
        >
          <p className="text-xs font-bold text-sky-300">{label}</p>
        </TooltipContent>
      </Tooltip>
    </TooltipProvider>
  );
}

export function ProfileBadgesRow({
  badges,
  variant = "profile",
}: {
  badges: string[];
  variant?: "profile" | "server";
}) {
  if (!badges || badges.length === 0) return null;

  const catalog = variant === "server" ? SERVER_BADGE_CATALOG : PROFILE_BADGE_CATALOG;
  const resolved: BadgeDef[] = badges
    .map((id) => catalog.find((b) => b.id === id))
    .filter((b): b is BadgeDef => Boolean(b));

  if (resolved.length === 0) return null;

  return (
    <TooltipProvider delayDuration={100}>
      <div className="flex flex-wrap items-center justify-center gap-2">
        {resolved.map((badge) => {
          const rarity = RARITY_META[badge.rarity];
          return (
            <Tooltip key={badge.id}>
              <TooltipTrigger asChild>
                <button
                  type="button"
                  aria-label={badge.label}
                  className="w-9 h-9 rounded-[11px] flex items-center justify-center transition-all duration-200 hover:scale-115 hover:-translate-y-0.5 cursor-default relative overflow-hidden"
                  style={{
                    background: `linear-gradient(145deg, ${badge.color}1e, rgba(255,255,255,0.03))`,
                    border: `1px solid ${badge.color}44`,
                    boxShadow: `0 6px 18px -6px ${badge.glow}, inset 0 1px 0 rgba(255,255,255,0.12)`,
                  }}
                >
                  <BadgeGlyph id={badge.id} color={badge.color} />
                </button>
              </TooltipTrigger>
              <TooltipContent
                side="top"
                className="bg-[#111018]/95 border-white/15 text-white px-3 py-2 rounded-xl shadow-2xl max-w-[230px]"
              >
                <div className="flex items-center justify-between gap-2 mb-0.5">
                  <p className="text-xs font-bold" style={{ color: badge.color }}>
                    {badge.label}
                  </p>
                  <span
                    className="text-[9px] font-black uppercase tracking-wider px-1.5 py-0.5 rounded-md"
                    style={{
                      backgroundColor: rarity.bg,
                      color: rarity.text,
                      border: `1px solid ${rarity.border}`,
                    }}
                  >
                    {rarity.label}
                  </span>
                </div>
                <p className="text-[11px] text-white/75 leading-snug">
                  {badge.description}
                </p>
              </TooltipContent>
            </Tooltip>
          );
        })}
      </div>
    </TooltipProvider>
  );
}
