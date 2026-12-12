import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { motion } from "framer-motion";
import { ArrowLeft, Share2, Sparkles, ShieldAlert, Volume2, VolumeX } from "lucide-react";
import { toast } from "sonner";
import { API_URL } from "../lib/api";
import { useAuth } from "../components/core/AuthProvider";
import { SEO } from "../components/layout/SEO";
import { ProfileBackground } from "../components/webprofile/ProfileBackground";
import { ServerProfileCard } from "../components/webprofile/ProfileCards";
import { WebServerCardData } from "../components/webprofile/webProfileCatalog";

export default function PublicServerPage() {
  const { slug } = useParams<{ slug: string }>();
  const { isAuthenticated } = useAuth();
  const [server, setServer] = useState<WebServerCardData | null>(null);
  const [owner, setOwner] = useState<{ handle: string; display_name: string; avatar_url?: string; is_verified?: boolean } | null>(null);
  const [loading, setLoading] = useState(true);
  const [notFound, setNotFound] = useState(false);
  const [videoMuted, setVideoMuted] = useState(true);

  useEffect(() => {
    let active = true;
    const loadServer = async () => {
      if (!slug) {
        setNotFound(true);
        setLoading(false);
        return;
      }
      setLoading(true);
      setNotFound(false);
      try {
        const res = await fetch(`${API_URL}/public/servers/${encodeURIComponent(slug)}`);
        if (!res.ok) {
          if (active) setNotFound(true);
          return;
        }
        const json = await res.json();
        if (active && json.success && json.server) {
          setServer(json.server);
          setOwner(json.owner || null);
        } else if (active) {
          setNotFound(true);
        }
      } catch {
        if (active) setNotFound(true);
      } finally {
        if (active) setLoading(false);
      }
    };
    loadServer();
    return () => {
      active = false;
    };
  }, [slug]);

  const handleShare = async () => {
    try {
      await navigator.clipboard.writeText(window.location.href);
      toast.success("Server-Link kopiert!");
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

  if (notFound || !server) {
    return (
      <div className="min-h-screen bg-[#07060a] text-white flex flex-col items-center justify-center px-4 text-center">
        <SEO title="Server-Karte nicht gefunden" description="Diese Server-Karte existiert nicht." />
        <div className="w-16 h-16 rounded-2xl bg-red-500/10 border border-red-500/20 flex items-center justify-center text-red-400 mb-6">
          <ShieldAlert className="w-8 h-8" />
        </div>
        <h1 className="text-3xl font-black tracking-tight mb-2">Server-Karte nicht gefunden</h1>
        <p className="text-white/55 text-sm max-w-md mb-8">
          Die Server-Karte <span className="text-white font-semibold">/s/{slug}</span> existiert nicht oder ist privat.
        </p>
        <Link
          to="/profiles"
          className="px-5 py-2.5 rounded-xl bg-white/10 hover:bg-white/15 border border-white/10 text-sm font-bold transition-colors"
        >
          Zur Übersicht
        </Link>
      </div>
    );
  }

  return (
    <div className="min-h-screen relative flex flex-col justify-between overflow-x-hidden text-white">
      <SEO
        title={`${server.name} (/s/${server.slug})`}
        description={server.description || `Discord Server-Karte für ${server.name}`}
      />

      <ProfileBackground
        bgType={server.bg_type}
        bgValue={server.bg_value}
        bgBlur={server.bg_blur}
        bgDarken={server.bg_darken}
        bgEffect={server.bg_effect}
        videoMuted={videoMuted}
      />

      <header className="relative z-20 w-full max-w-6xl mx-auto px-4 pt-5 flex items-center justify-between gap-3">
        <Link
          to={owner ? `/u/${owner.handle}` : "/profiles"}
          className="inline-flex items-center gap-2 px-3.5 py-2 rounded-xl bg-black/35 hover:bg-black/55 border border-white/10 backdrop-blur-md text-xs font-semibold text-white/80 hover:text-white transition-all"
        >
          <ArrowLeft className="w-3.5 h-3.5" />
          <span>{owner ? `@${owner.handle}` : "Entdecken"}</span>
        </Link>

        <div className="flex items-center gap-2">
          {server.bg_type === "video" && (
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

          <Link
            to={isAuthenticated ? "/dash/profile" : "/dash/login"}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-white/10 hover:bg-white/20 border border-white/15 backdrop-blur-md text-xs font-semibold text-white transition-all"
          >
            <Sparkles className="w-3.5 h-3.5 text-primary" />
            <span>Eigene Server-Karte</span>
          </Link>
        </div>
      </header>

      <main className="relative z-10 flex-1 flex items-center justify-center px-4 py-10">
        <motion.div
          initial={{ opacity: 0, y: 18, scale: 0.98 }}
          animate={{ opacity: 1, y: 0, scale: 1 }}
          transition={{ duration: 0.35, ease: "easeOut" }}
          className="w-full flex justify-center"
        >
          <ServerProfileCard server={server} owner={owner} />
        </motion.div>
      </main>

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
