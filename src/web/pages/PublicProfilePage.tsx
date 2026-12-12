import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { motion } from "framer-motion";
import { ArrowLeft, Share2, Sparkles, Edit3, ShieldAlert, Volume2, VolumeX } from "lucide-react";
import { toast } from "sonner";
import { API_URL } from "../lib/api";
import { useAuth } from "../components/core/AuthProvider";
import { SEO } from "../components/layout/SEO";
import { ProfileBackground } from "../components/webprofile/ProfileBackground";
import {
  ServerProfileCard,
  UserProfileCard,
} from "../components/webprofile/ProfileCards";
import {
  WebProfileData,
  WebServerCardData,
} from "../components/webprofile/webProfileCatalog";

export default function PublicProfilePage() {
  const { handle } = useParams<{ handle: string }>();
  const { user, isAuthenticated } = useAuth();
  const [profile, setProfile] = useState<WebProfileData | null>(null);
  const [myServers, setMyServers] = useState<WebServerCardData[]>([]);
  const [featuredServer, setFeaturedServer] = useState<WebServerCardData | null>(null);
  const [loading, setLoading] = useState(true);
  const [notFound, setNotFound] = useState(false);
  const [videoMuted, setVideoMuted] = useState(true);

  useEffect(() => {
    let active = true;
    const loadProfile = async () => {
      if (!handle) {
        setNotFound(true);
        setLoading(false);
        return;
      }
      setLoading(true);
      setNotFound(false);
      try {
        const res = await fetch(`${API_URL}/public/profiles/${encodeURIComponent(handle)}`);
        if (!res.ok) {
          if (active) setNotFound(true);
          return;
        }
        const json = await res.json();
        if (active && json.success && json.profile) {
          setProfile(json.profile);
          setMyServers(json.my_servers || []);
          setFeaturedServer(json.featured_server || null);
        } else if (active) {
          setNotFound(true);
        }
      } catch {
        if (active) setNotFound(true);
      } finally {
        if (active) setLoading(false);
      }
    };
    loadProfile();
    return () => {
      active = false;
    };
  }, [handle]);

  const handleShare = async () => {
    try {
      await navigator.clipboard.writeText(window.location.href);
      toast.success("Profil-Link kopiert!");
    } catch {
      toast.error("Link konnte nicht kopiert werden.");
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-[#07060a] flex items-center justify-center">
        <div className="w-12 h-12 border-4 border-primary border-t-transparent rounded-full animate-spin" />
      </div>
    );
  }

  if (notFound || !profile) {
    return (
      <div className="min-h-screen bg-[#07060a] text-white flex flex-col items-center justify-center px-4 text-center">
        <SEO title="Profil nicht gefunden" description="Dieses Web-Profil existiert nicht." />
        <div className="w-16 h-16 rounded-2xl bg-red-500/10 border border-red-500/20 flex items-center justify-center text-red-400 mb-6">
          <ShieldAlert className="w-8 h-8" />
        </div>
        <h1 className="text-3xl font-black tracking-tight mb-2">Profil nicht gefunden</h1>
        <p className="text-white/55 text-sm max-w-md mb-8">
          Das Profil <span className="text-white font-semibold">@{handle}</span> existiert nicht oder wurde auf privat gestellt.
        </p>
        <div className="flex flex-wrap gap-3 justify-center">
          <Link
            to="/profiles"
            className="px-5 py-2.5 rounded-xl bg-white/10 hover:bg-white/15 border border-white/10 text-sm font-bold transition-colors"
          >
            Profile entdecken
          </Link>
          <Link
            to={isAuthenticated ? "/dash/profile" : "/dash/login"}
            className="px-5 py-2.5 rounded-xl bg-primary hover:bg-primary/90 text-sm font-bold transition-colors"
          >
            Eigenes Profil erstellen
          </Link>
        </div>
      </div>
    );
  }

  const isOwner = Boolean(user?.id && String(user.id) === String(profile.user_id));

  return (
    <div className="min-h-screen relative flex flex-col justify-between overflow-x-hidden text-white">
      <SEO
        title={`${profile.display_name || profile.handle} (@${profile.handle})`}
        description={profile.bio || `ManagerX Web-Profil von @${profile.handle}`}
      />

      <ProfileBackground
        bgType={profile.bg_type}
        bgValue={profile.bg_value}
        bgBlur={profile.bg_blur}
        bgDarken={profile.bg_darken}
        bgEffect={profile.bg_effect}
        videoMuted={videoMuted}
      />

      {/* Minimal Floating Top Bar */}
      <header className="relative z-20 w-full max-w-6xl mx-auto px-4 pt-5 flex items-center justify-between gap-3">
        <Link
          to="/profiles"
          className="inline-flex items-center gap-2 px-3.5 py-2 rounded-xl bg-black/35 hover:bg-black/55 border border-white/10 backdrop-blur-md text-xs font-semibold text-white/80 hover:text-white transition-all"
        >
          <ArrowLeft className="w-3.5 h-3.5" />
          <span>Entdecken</span>
        </Link>

        <div className="flex items-center gap-2">
          {profile.bg_type === "video" && (
            <button
              type="button"
              onClick={() => setVideoMuted((m) => !m)}
              title={videoMuted ? "Video-Ton aktivieren" : "Video stummschalten"}
              className="inline-flex items-center gap-1.5 px-3 py-2 rounded-xl bg-black/35 hover:bg-black/55 border border-white/10 backdrop-blur-md text-xs font-semibold text-white/80 hover:text-white transition-all"
            >
              {videoMuted ? <VolumeX className="w-3.5 h-3.5" /> : <Volume2 className="w-3.5 h-3.5 text-primary" />}
              <span className="hidden sm:inline">{videoMuted ? "Ton aus" : "Ton an"}</span>
            </button>
          )}
          <button
            type="button"
            onClick={handleShare}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-black/35 hover:bg-black/55 border border-white/10 backdrop-blur-md text-xs font-semibold text-white/80 hover:text-white transition-all"
          >
            <Share2 className="w-3.5 h-3.5" />
            <span>Teilen</span>
          </button>

          {isOwner ? (
            <Link
              to="/dash/profile"
              className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-primary/90 hover:bg-primary text-xs font-bold text-white shadow-lg transition-all"
            >
              <Edit3 className="w-3.5 h-3.5" />
              <span>Profil bearbeiten</span>
            </Link>
          ) : (
            <Link
              to={isAuthenticated ? "/dash/profile" : "/dash/login"}
              className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-white/10 hover:bg-white/20 border border-white/15 backdrop-blur-md text-xs font-semibold text-white transition-all"
            >
              <Sparkles className="w-3.5 h-3.5 text-primary" />
              <span>Dein Web-Profil</span>
            </Link>
          )}
        </div>
      </header>

      {/* Main Centered Showcase */}
      <main className="relative z-10 flex-1 flex items-center justify-center px-4 py-10">
        <motion.div
          initial={{ opacity: 0, y: 18, scale: 0.98 }}
          animate={{ opacity: 1, y: 0, scale: 1 }}
          transition={{ duration: 0.35, ease: "easeOut" }}
          className={
            featuredServer
              ? "w-full max-w-[920px] flex flex-col lg:flex-row items-center justify-center gap-8"
              : "w-full flex justify-center"
          }
        >
          <UserProfileCard profile={profile} myServers={myServers} />

          {featuredServer && (
            <ServerProfileCard
              server={featuredServer}
              owner={{
                handle: profile.handle,
                display_name: profile.display_name || profile.handle,
                avatar_url: profile.avatar_url,
              }}
            />
          )}
        </motion.div>
      </main>

      {/* Subtle Footer */}
      <footer className="relative z-10 pb-5 text-center">
        <Link
          to="/"
          className="text-[11px] font-bold uppercase tracking-[0.25em] text-white/30 hover:text-white/70 transition-colors"
        >
          Powered by ManagerX Web Profiles
        </Link>
      </footer>
    </div>
  );
}
