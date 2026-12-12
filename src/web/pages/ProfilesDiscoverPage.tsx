import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { motion } from "framer-motion";
import { Search, Sparkles, Users, Eye, Server, ArrowUpRight, IdCard } from "lucide-react";
import { Navbar } from "../components/layout/Navbar";
import { Footer } from "../components/layout/Footer";
import { SEO } from "../components/layout/SEO";
import { API_URL } from "../lib/api";
import { useAuth } from "../components/core/AuthProvider";
import { AvatarWithFrame } from "../components/webprofile/AvatarWithFrame";
import { ProfileBadgesRow, VerifiedCheckmark } from "../components/webprofile/ProfileBadgesRow";
import {
  WebProfileData,
  WebServerCardData,
  hexToRgba,
  resolveMediaUrl,
} from "../components/webprofile/webProfileCatalog";

export default function ProfilesDiscoverPage() {
  const { isAuthenticated } = useAuth();
  const [tab, setTab] = useState<"profiles" | "servers">("profiles");
  const [query, setQuery] = useState("");
  const [profiles, setProfiles] = useState<WebProfileData[]>([]);
  const [servers, setServers] = useState<WebServerCardData[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    const timer = setTimeout(async () => {
      setLoading(true);
      try {
        const qs = query.trim() ? `?q=${encodeURIComponent(query.trim())}` : "";
        const [pRes, sRes] = await Promise.all([
          fetch(`${API_URL}/public/profiles${qs}`),
          fetch(`${API_URL}/public/servers${qs}`),
        ]);
        const pJson = pRes.ok ? await pRes.json() : { profiles: [] };
        const sJson = sRes.ok ? await sRes.json() : { servers: [] };
        if (active) {
          setProfiles(pJson.profiles || []);
          setServers(sJson.servers || []);
        }
      } catch {
        if (active) {
          setProfiles([]);
          setServers([]);
        }
      } finally {
        if (active) setLoading(false);
      }
    }, 200);

    return () => {
      active = false;
      clearTimeout(timer);
    };
  }, [query]);

  return (
    <div className="min-h-screen bg-[#0a0c10] text-slate-300 flex flex-col font-sans selection:bg-primary/30">
      <SEO
        title="Web-Profile & Server-Karten"
        description="Entdecke individuelle ManagerX Web-Profile, Badges, Hintergründe und Community Server-Karten."
      />
      <Navbar />

      <main className="flex-grow container mx-auto px-4 pt-44 pb-24">
        <header className="max-w-4xl mx-auto text-center mb-14">
          <motion.div
            initial={{ opacity: 0, scale: 0.9 }}
            animate={{ opacity: 1, scale: 1 }}
            className="inline-flex items-center gap-2.5 px-4 py-1.5 rounded-full bg-primary/10 border border-primary/20 text-primary mb-6"
          >
            <IdCard className="w-4 h-4" />
            <span className="text-xs font-black uppercase tracking-[0.25em]">
              Web-Only Bio &amp; Server Cards
            </span>
          </motion.div>

          <h1 className="text-5xl md:text-7xl font-black tracking-tighter text-white uppercase italic leading-[0.95] mb-6">
            Profile &amp;{" "}
            <span className="text-transparent bg-clip-text bg-gradient-to-r from-primary via-accent to-primary">
              Badges
            </span>
          </h1>

          <p className="text-lg text-slate-400 max-w-2xl mx-auto mb-8">
            Erstelle deine eigene Link-in-Bio Profilkarte &amp; Server-Visitenkarte mit individuellen Hintergründen,
            Avatar-Rahmen, Badges und Server-Verknüpfungen — exklusiv für die ManagerX Webseite.
          </p>

          <div className="flex flex-wrap items-center justify-center gap-3">
            <Link
              to={isAuthenticated ? "/dash/profile" : "/dash/login"}
              className="btn-primary inline-flex items-center gap-2.5 !px-7 !py-3.5 text-sm"
            >
              <Sparkles className="w-4 h-4" />
              <span>{isAuthenticated ? "Mein Web-Profil öffnen" : "Jetzt einloggen & gestalten"}</span>
            </Link>
          </div>
        </header>

        {/* Controls */}
        <div className="max-w-5xl mx-auto mb-10 flex flex-col md:flex-row items-center justify-between gap-4">
          <div className="inline-flex p-1.5 rounded-2xl bg-white/5 border border-white/10">
            <button
              type="button"
              onClick={() => setTab("profiles")}
              className={`inline-flex items-center gap-2 px-5 py-2.5 rounded-xl text-xs font-bold uppercase tracking-wider transition-all ${
                tab === "profiles"
                  ? "bg-primary text-white shadow-lg"
                  : "text-slate-400 hover:text-white"
              }`}
            >
              <Users className="w-4 h-4" />
              <span>Profile ({profiles.length})</span>
            </button>
            <button
              type="button"
              onClick={() => setTab("servers")}
              className={`inline-flex items-center gap-2 px-5 py-2.5 rounded-xl text-xs font-bold uppercase tracking-wider transition-all ${
                tab === "servers"
                  ? "bg-primary text-white shadow-lg"
                  : "text-slate-400 hover:text-white"
              }`}
            >
              <Server className="w-4 h-4" />
              <span>Server-Karten ({servers.length})</span>
            </button>
          </div>

          <div className="relative w-full md:w-80">
            <Search className="w-4 h-4 text-slate-500 absolute left-4 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder={tab === "profiles" ? "Handle oder Name suchen..." : "Server oder Slug suchen..."}
              className="w-full bg-white/5 border border-white/10 rounded-2xl py-3 pl-11 pr-4 text-sm text-white focus:outline-none focus:border-primary/50"
            />
          </div>
        </div>

        {/* Grid */}
        <div className="max-w-5xl mx-auto">
          {loading ? (
            <div className="py-24 flex justify-center">
              <div className="w-10 h-10 border-4 border-primary border-t-transparent rounded-full animate-spin" />
            </div>
          ) : tab === "profiles" ? (
            profiles.length === 0 ? (
              <div className="glass rounded-[2rem] border border-white/10 p-16 text-center space-y-4">
                <p className="text-white font-bold text-lg">Noch keine öffentlichen Web-Profile gefunden</p>
                <p className="text-slate-400 text-sm">
                  Sei der Erste und gestalte deine eigene Karte mit Hintergrund &amp; Badges!
                </p>
                <Link
                  to={isAuthenticated ? "/dash/profile" : "/dash/login"}
                  className="inline-flex items-center gap-2 px-6 py-3 rounded-xl bg-primary text-white text-sm font-bold"
                >
                  <Sparkles className="w-4 h-4" />
                  Profil jetzt erstellen
                </Link>
              </div>
            ) : (
              <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-6">
                {profiles.map((p) => (
                  <Link
                    key={p.user_id}
                    to={`/u/${p.handle}`}
                    className="group rounded-[1.75rem] border border-white/10 hover:border-white/25 p-6 flex flex-col items-center text-center transition-all duration-300 hover:-translate-y-1 shadow-xl relative overflow-hidden"
                    style={{ backgroundColor: hexToRgba(p.card_color, Math.max(45, p.card_opacity)) }}
                  >
                    <AvatarWithFrame
                      avatarUrl={p.avatar_url}
                      displayName={p.display_name || p.handle}
                      frame={p.avatar_frame}
                      size="md"
                    />
                    <div className="flex items-center justify-center gap-1.5 mt-4 max-w-full">
                      <h3 className="text-lg font-black text-white truncate">
                        {p.display_name || p.handle}
                      </h3>
                      {(p.is_verified || (p.granted_badges || []).includes("verified")) && (
                        <VerifiedCheckmark label="Verifizierter Nutzer" size="sm" />
                      )}
                    </div>
                    <p className="text-xs text-white/55 mb-3">@{p.handle}</p>
                    <div className="mb-3 min-h-[32px] flex items-center">
                      <ProfileBadgesRow badges={(p.badges || []).slice(0, 5)} variant="profile" />
                    </div>
                    {p.bio && (
                      <p className="text-xs text-white/70 line-clamp-2 mb-4">{p.bio}</p>
                    )}
                    <div className="mt-auto pt-3 w-full border-t border-white/10 flex items-center justify-between text-[11px] text-white/55">
                      <span className="inline-flex items-center gap-1">
                        <Eye className="w-3.5 h-3.5" />
                        {p.views.toLocaleString("de-DE")}
                      </span>
                      <span className="inline-flex items-center gap-1 text-primary font-bold group-hover:translate-x-0.5 transition-transform">
                        Öffnen <ArrowUpRight className="w-3.5 h-3.5" />
                      </span>
                    </div>
                  </Link>
                ))}
              </div>
            )
          ) : servers.length === 0 ? (
            <div className="glass rounded-[2rem] border border-white/10 p-16 text-center space-y-4">
              <p className="text-white font-bold text-lg">Noch keine Server-Karten gefunden</p>
              <p className="text-slate-400 text-sm">
                Erstelle eine eigene Server-Visitenkarte unter <span className="text-white font-semibold">/s/dein-server</span>.
              </p>
            </div>
          ) : (
            <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-6">
              {servers.map((srv) => {
                const iconUrl = resolveMediaUrl(srv.icon_url);
                return (
                  <Link
                    key={srv.slug}
                    to={`/s/${srv.slug}`}
                    className="group rounded-[1.75rem] border border-white/10 hover:border-white/25 p-6 flex flex-col items-center text-center transition-all duration-300 hover:-translate-y-1 shadow-xl relative overflow-hidden"
                    style={{ backgroundColor: hexToRgba(srv.card_color, Math.max(45, srv.card_opacity)) }}
                  >
                    <div className="w-20 h-20 rounded-2xl overflow-hidden bg-white/10 border border-white/15 flex items-center justify-center mb-4">
                      {iconUrl ? (
                        <img src={iconUrl} alt={srv.name} className="w-full h-full object-cover" />
                      ) : (
                        <span className="text-xl font-black text-white">
                          {srv.name.slice(0, 2).toUpperCase()}
                        </span>
                      )}
                    </div>
                    <div className="flex items-center justify-center gap-1.5 max-w-full">
                      <h3 className="text-lg font-black text-white truncate">{srv.name}</h3>
                      {(srv.is_verified || (srv.granted_badges || []).includes("verified")) && (
                        <VerifiedCheckmark label="Verifizierter Server" size="sm" />
                      )}
                    </div>
                    <p className="text-xs text-white/55 mb-3">/s/{srv.slug}</p>
                    <div className="mb-3 min-h-[32px] flex items-center">
                      <ProfileBadgesRow badges={(srv.badges || []).slice(0, 5)} variant="server" />
                    </div>
                    {srv.description && (
                      <p className="text-xs text-white/70 line-clamp-2 mb-4">{srv.description}</p>
                    )}
                    <div className="mt-auto pt-3 w-full border-t border-white/10 flex items-center justify-between text-[11px] text-white/55">
                      <span className="inline-flex items-center gap-1">
                        <Eye className="w-3.5 h-3.5" />
                        {srv.views.toLocaleString("de-DE")}
                      </span>
                      <span className="inline-flex items-center gap-1 text-primary font-bold group-hover:translate-x-0.5 transition-transform">
                        Ansehen <ArrowUpRight className="w-3.5 h-3.5" />
                      </span>
                    </div>
                  </Link>
                );
              })}
            </div>
          )}
        </div>
      </main>

      <Footer />
    </div>
  );
}
