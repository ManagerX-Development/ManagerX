import React from "react";
import { Link } from "react-router-dom";
import {
  Eye,
  MapPin,
  IdCard,
  Users,
  ExternalLink,
  ArrowUpRight,
} from "lucide-react";
import { AvatarWithFrame } from "./AvatarWithFrame";
import { PlatformIcon } from "./PlatformIcon";
import { ProfileBadgesRow, VerifiedCheckmark } from "./ProfileBadgesRow";
import {
  WebProfileData,
  WebServerCardData,
  hexToRgba,
  resolveMediaUrl,
} from "./webProfileCatalog";

interface UserProfileCardProps {
  profile: WebProfileData;
  myServers?: WebServerCardData[];
  interactive?: boolean;
}

export function UserProfileCard({
  profile,
  myServers = [],
  interactive = true,
}: UserProfileCardProps) {
  const cardBg = hexToRgba(profile.card_color, profile.card_opacity);
  const displayName = profile.display_name || profile.handle || "ManagerX User";
  const accent = profile.accent_color || "#ef4444";
  const isVerified =
    Boolean(profile.is_verified) ||
    (profile.granted_badges || []).includes("verified");
  const bioLines = (profile.bio || "")
    .split(/\r?\n/)
    .map((l) => l.trim())
    .filter(Boolean);

  const nameStyle: React.CSSProperties =
    profile.name_color_mode === "gradient"
      ? {
          backgroundImage: `linear-gradient(90deg, ${profile.name_color_primary}, ${profile.name_color_secondary})`,
          WebkitBackgroundClip: "text",
          backgroundClip: "text",
          color: "transparent",
          filter: `drop-shadow(0 0 18px ${profile.name_color_primary}44)`,
        }
      : profile.name_color_mode === "glow"
        ? {
            color: profile.name_color_primary,
            textShadow: `0 0 22px ${profile.name_color_primary}bb`,
          }
        : {
            color: profile.name_color_primary,
          };

  return (
    <div
      className="w-full max-w-[435px] rounded-[2rem] border border-white/[0.14] backdrop-blur-2xl p-7 sm:p-8 flex flex-col items-center text-center relative overflow-hidden transition-transform duration-300"
      style={{
        backgroundColor: cardBg,
        boxShadow: `0 30px 90px -15px rgba(0,0,0,0.75), 0 0 55px -20px ${accent}55, inset 0 1px 0 rgba(255,255,255,0.14)`,
      }}
    >
      {/* Internal top aurora glow */}
      <div
        className="absolute -top-16 left-1/2 -translate-x-1/2 w-[120%] h-44 pointer-events-none opacity-65"
        style={{
          background: `radial-gradient(ellipse at 50% 25%, ${accent}44 0%, transparent 72%)`,
        }}
      />

      {/* Shimmering top hairline */}
      <div
        className="absolute top-0 left-10 right-10 h-[2px] opacity-80 pointer-events-none"
        style={{
          background: `linear-gradient(90deg, transparent, ${accent}, ${profile.name_color_secondary || accent}, transparent)`,
        }}
      />

      {/* Avatar + Frame */}
      <div className="mb-5 relative z-10">
        <AvatarWithFrame
          avatarUrl={profile.avatar_url}
          displayName={displayName}
          frame={profile.avatar_frame}
          size="lg"
        />
      </div>

      {/* Display Name + Verified Checkmark & @handle */}
      <div className="relative z-10 flex items-center justify-center gap-2 max-w-full">
        <h1
          className="text-2xl sm:text-[1.85rem] font-black tracking-tight leading-tight break-words"
          style={nameStyle}
        >
          {displayName}
        </h1>
        {isVerified && <VerifiedCheckmark label="Verifizierter Nutzer" />}
      </div>
      <p className="relative z-10 text-xs font-semibold text-white/55 mt-1 mb-4 tracking-wide">
        @{profile.handle || "handle"}
      </p>

      {/* Badges */}
      {profile.badges && profile.badges.length > 0 && (
        <div className="relative z-10 mb-4">
          <ProfileBadgesRow badges={profile.badges} variant="profile" />
        </div>
      )}

      {/* Location */}
      {profile.location && (
        <div className="relative z-10 inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-white/[0.05] border border-white/[0.08] text-[11px] font-semibold text-white/75 mb-3.5">
          <MapPin className="w-3.5 h-3.5 text-white/80 shrink-0" />
          <span>{profile.location}</span>
        </div>
      )}

      {/* Multi-line Bio */}
      {bioLines.length > 0 && (
        <div className="relative z-10 space-y-1 text-[13px] leading-relaxed text-white/85 font-medium mb-6 max-w-sm">
          {bioLines.map((line, i) => (
            <p key={i}>{line}</p>
          ))}
        </div>
      )}

      {/* Social & Custom Links */}
      {profile.links && profile.links.length > 0 && (
        <div className="relative z-10 w-full space-y-2.5 mt-1 mb-6">
          {profile.links.map((link) => {
            const inner = (
              <>
                <span className="w-7 h-7 rounded-lg bg-white/[0.08] flex items-center justify-center shrink-0">
                  <PlatformIcon platform={link.platform} className="w-4 h-4 text-white" />
                </span>
                <span className="truncate flex-1 text-center pr-7">
                  {link.label || link.platform}
                </span>
                {interactive && (
                  <ArrowUpRight className="w-3.5 h-3.5 text-white/40 group-hover:text-white group-hover:translate-x-0.5 group-hover:-translate-y-0.5 transition-all shrink-0" />
                )}
              </>
            );
            if (!interactive) {
              return (
                <div
                  key={link.id}
                  className="w-full py-2.5 px-3.5 rounded-2xl bg-white/[0.07] border border-white/[0.1] flex items-center gap-2.5 text-[13px] font-semibold text-white/95"
                >
                  {inner}
                </div>
              );
            }
            return (
              <a
                key={link.id}
                href={link.url}
                target="_blank"
                rel="noopener noreferrer"
                className="group w-full py-2.5 px-3.5 rounded-2xl bg-white/[0.07] hover:bg-white/[0.15] border border-white/[0.1] hover:border-white/[0.25] flex items-center gap-2.5 text-[13px] font-semibold text-white transition-all duration-200 hover:-translate-y-0.5 shadow-md"
              >
                {inner}
              </a>
            );
          })}
        </div>
      )}

      {/* MEINE SERVER */}
      {myServers.length > 0 && (
        <div className="relative z-10 w-full text-left mt-1 mb-4 space-y-2.5">
          <p className="text-[10px] font-black uppercase tracking-[0.2em] text-white/45 px-1">
            Meine Server
          </p>
          <div className="space-y-2">
            {myServers.map((srv) => {
              const iconResolved = resolveMediaUrl(srv.icon_url);
              const joinHref = srv.invite_url || `/s/${srv.slug}`;
              const isExternalJoin = Boolean(srv.invite_url);
              const srvVerified =
                Boolean(srv.is_verified) ||
                (srv.granted_badges || []).includes("verified");
              const srvAccent = srv.accent_color || accent;
              return (
                <div
                  key={srv.slug}
                  className="w-full p-2.5 rounded-2xl bg-white/[0.07] hover:bg-white/[0.11] border border-white/[0.1] transition-all flex items-center justify-between gap-3"
                >
                  <div className="flex items-center gap-3 min-w-0">
                    <div className="w-11 h-11 rounded-xl overflow-hidden bg-white/10 shrink-0 flex items-center justify-center border border-white/15 shadow-md">
                      {iconResolved ? (
                        <img
                          src={iconResolved}
                          alt={srv.name}
                          className="w-full h-full object-cover"
                        />
                      ) : (
                        <span className="text-sm font-black text-white">
                          {srv.name.slice(0, 2).toUpperCase()}
                        </span>
                      )}
                    </div>
                    <div className="min-w-0">
                      <div className="flex items-center gap-1">
                        <p className="text-xs font-bold text-white truncate">
                          {srv.name}
                        </p>
                        {srvVerified && (
                          <VerifiedCheckmark
                            label="Verifizierter Server"
                            size="sm"
                          />
                        )}
                      </div>
                      <p className="text-[11px] text-white/55 truncate">
                        {srv.subtitle || `/s/${srv.slug}`}
                      </p>
                    </div>
                  </div>

                  <div className="flex items-center gap-2 shrink-0">
                    {interactive ? (
                      <Link
                        to={`/s/${srv.slug}`}
                        title={`Server-Karte /s/${srv.slug} öffnen`}
                        className="p-1.5 rounded-lg text-white/55 hover:text-white hover:bg-white/10 transition-colors"
                      >
                        <IdCard className="w-4 h-4" />
                      </Link>
                    ) : (
                      <span className="p-1.5 text-white/55">
                        <IdCard className="w-4 h-4" />
                      </span>
                    )}

                    {interactive ? (
                      isExternalJoin ? (
                        <a
                          href={joinHref}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="px-3.5 py-1.5 rounded-xl text-xs font-bold text-white shadow-lg transition-transform hover:scale-105"
                          style={{
                            backgroundColor: srvAccent,
                            boxShadow: `0 6px 18px -4px ${srvAccent}99`,
                          }}
                        >
                          Beitreten
                        </a>
                      ) : (
                        <Link
                          to={joinHref}
                          className="px-3.5 py-1.5 rounded-xl text-xs font-bold text-white shadow-lg transition-transform hover:scale-105"
                          style={{
                            backgroundColor: srvAccent,
                            boxShadow: `0 6px 18px -4px ${srvAccent}99`,
                          }}
                        >
                          Beitreten
                        </Link>
                      )
                    ) : (
                      <span
                        className="px-3.5 py-1.5 rounded-xl text-xs font-bold text-white"
                        style={{ backgroundColor: srvAccent }}
                      >
                        Beitreten
                      </span>
                    )}
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* Views Footer */}
      <div className="relative z-10 mt-2 pt-3 border-t border-white/[0.08] w-full flex items-center justify-center gap-1.5 text-[11px] font-semibold text-white/55">
        <Eye className="w-3.5 h-3.5" />
        <span>{(profile.views ?? 0).toLocaleString("de-DE")} Aufrufe</span>
      </div>
    </div>
  );
}

interface ServerProfileCardProps {
  server: WebServerCardData;
  owner?: {
    handle: string;
    display_name: string;
    avatar_url?: string;
    is_verified?: boolean;
  } | null;
  interactive?: boolean;
}

export function ServerProfileCard({
  server,
  owner,
  interactive = true,
}: ServerProfileCardProps) {
  const cardBg = hexToRgba(server.card_color, server.card_opacity);
  const iconResolved = resolveMediaUrl(server.icon_url);
  const accent = server.accent_color || "#ef4444";
  const isVerified =
    Boolean(server.is_verified) ||
    (server.granted_badges || []).includes("verified");

  return (
    <div
      className="w-full max-w-[435px] rounded-[2rem] border border-white/[0.14] backdrop-blur-2xl p-7 sm:p-8 flex flex-col items-center text-center relative overflow-hidden"
      style={{
        backgroundColor: cardBg,
        boxShadow: `0 30px 90px -15px rgba(0,0,0,0.75), 0 0 55px -20px ${accent}55, inset 0 1px 0 rgba(255,255,255,0.14)`,
      }}
    >
      {/* Internal top aurora glow */}
      <div
        className="absolute -top-16 left-1/2 -translate-x-1/2 w-[120%] h-40 pointer-events-none opacity-65"
        style={{
          background: `radial-gradient(ellipse at 50% 25%, ${accent}44 0%, transparent 72%)`,
        }}
      />

      <div
        className="absolute top-0 left-10 right-10 h-[2px] opacity-80 pointer-events-none"
        style={{
          background: `linear-gradient(90deg, transparent, ${accent}, transparent)`,
        }}
      />

      {/* Server Icon */}
      <div
        className="relative z-10 w-24 h-24 rounded-2xl overflow-hidden bg-white/10 border border-white/20 shadow-2xl mb-5 flex items-center justify-center"
        style={{
          boxShadow: `0 16px 40px -10px ${accent}66`,
        }}
      >
        {iconResolved ? (
          <img
            src={iconResolved}
            alt={server.name}
            className="w-full h-full object-cover"
          />
        ) : (
          <span className="text-2xl font-black text-white">
            {(server.name || "MX").slice(0, 3).toUpperCase()}
          </span>
        )}
      </div>

      {/* Server Name + Verified Checkmark & /s/slug */}
      <div className="relative z-10 flex items-center justify-center gap-2 max-w-full">
        <h1 className="text-xl sm:text-2xl font-black tracking-tight text-white">
          {server.name || "Server Name"}
        </h1>
        {isVerified && <VerifiedCheckmark label="Verifizierter Server" />}
      </div>
      {interactive ? (
        <Link
          to={`/s/${server.slug}`}
          className="relative z-10 text-xs font-semibold text-white/55 hover:text-white underline underline-offset-4 mt-1 mb-4"
        >
          /s/{server.slug}
        </Link>
      ) : (
        <span className="relative z-10 text-xs font-semibold text-white/55 underline underline-offset-4 mt-1 mb-4">
          /s/{server.slug || "slug"}
        </span>
      )}

      {/* Server Badges */}
      {server.badges && server.badges.length > 0 && (
        <div className="relative z-10 mb-4">
          <ProfileBadgesRow badges={server.badges} variant="server" />
        </div>
      )}

      {/* Description */}
      {server.description && (
        <p className="relative z-10 text-[13px] leading-relaxed text-white/85 font-medium mb-6 max-w-xs whitespace-pre-line">
          {server.description}
        </p>
      )}

      {/* Primary Join CTA */}
      {server.invite_url && (
        <div className="relative z-10 mb-5">
          {interactive ? (
            <a
              href={server.invite_url}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center justify-center gap-2.5 px-7 py-3.5 rounded-2xl text-sm font-bold text-white shadow-xl transition-all hover:scale-105 active:scale-95"
              style={{
                background: `linear-gradient(135deg, ${accent}, ${accent}cc)`,
                boxShadow: `0 14px 35px -8px ${accent}aa`,
              }}
            >
              <Users className="w-4 h-4" />
              <span>Server beitreten</span>
              <ExternalLink className="w-3.5 h-3.5 opacity-80" />
            </a>
          ) : (
            <div
              className="inline-flex items-center justify-center gap-2.5 px-7 py-3.5 rounded-2xl text-sm font-bold text-white shadow-xl"
              style={{ backgroundColor: accent }}
            >
              <Users className="w-4 h-4" />
              <span>Server beitreten</span>
            </div>
          )}
        </div>
      )}

      {/* Server Social Links */}
      {server.links && server.links.length > 0 && (
        <div className="relative z-10 w-full space-y-2.5 mt-1 mb-4">
          {server.links.map((link) => {
            const inner = (
              <>
                <span className="w-7 h-7 rounded-lg bg-white/[0.08] flex items-center justify-center shrink-0">
                  <PlatformIcon platform={link.platform} className="w-4 h-4 text-white" />
                </span>
                <span className="truncate flex-1 text-center pr-7">
                  {link.label || link.platform}
                </span>
                {interactive && (
                  <ArrowUpRight className="w-3.5 h-3.5 text-white/40 group-hover:text-white group-hover:translate-x-0.5 group-hover:-translate-y-0.5 transition-all shrink-0" />
                )}
              </>
            );
            if (!interactive) {
              return (
                <div
                  key={link.id}
                  className="w-full py-2.5 px-3.5 rounded-2xl bg-white/[0.07] border border-white/[0.1] flex items-center gap-2.5 text-[13px] font-semibold text-white/95"
                >
                  {inner}
                </div>
              );
            }
            return (
              <a
                key={link.id}
                href={link.url}
                target="_blank"
                rel="noopener noreferrer"
                className="group w-full py-2.5 px-3.5 rounded-2xl bg-white/[0.07] hover:bg-white/[0.15] border border-white/[0.1] hover:border-white/[0.25] flex items-center gap-2.5 text-[13px] font-semibold text-white transition-all duration-200 hover:-translate-y-0.5 shadow-md"
              >
                {inner}
              </a>
            );
          })}
        </div>
      )}

      {/* Owner + Views */}
      <div className="relative z-10 mt-2 pt-3 border-t border-white/[0.08] w-full flex flex-wrap items-center justify-center gap-3 text-[11px] font-semibold text-white/55">
        {owner && interactive && (
          <Link
            to={`/u/${owner.handle}`}
            className="inline-flex items-center gap-1 hover:text-white transition-colors"
          >
            <span>von @{owner.handle}</span>
            {owner.is_verified && (
              <VerifiedCheckmark label="Verifizierter Besitzer" size="sm" />
            )}
          </Link>
        )}
        <span className="inline-flex items-center gap-1.5">
          <Eye className="w-3.5 h-3.5" />
          {(server.views ?? 0).toLocaleString("de-DE")} Aufrufe
        </span>
      </div>
    </div>
  );
}
