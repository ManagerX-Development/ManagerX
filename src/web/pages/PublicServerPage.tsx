import { useEffect, useRef, useState } from "react";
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

type Owner = {
  handle: string;
  display_name: string;
  avatar_url?: string;
  is_verified?: boolean;
};

const HEX_RE = /^#[0-9a-f]{6}$/i;

/** Akzentfarbe für Icons auf dunklem Grund: sehr dunkle Töne werden aufgehellt. */
function accentForDark(hex?: string) {
  if (!hex || !HEX_RE.test(hex)) return "#a78bfa";
  const [r, g, b] = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16));
  const lum = (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255;
  if (lum >= 0.3) return hex;
  const mix = (v: number) => Math.round(v + (255 - v) * 0.55).toString(16).padStart(2, "0");
  return `#${mix(r)}${mix(g)}${mix(b)}`;
}

const pill =
  "inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-black/35 hover:bg-black/55 border border-white/10 backdrop-blur-md text-xs font-semibold text-white/80 hover:text-white transition-colors";

export default function PublicServerPage() {
  const { slug } = useParams<{ slug: string }>();
  const { isAuthenticated } = useAuth();
  const [server, setServer] = useState<WebServerCardData | null>(null);
  const [owner, setOwner] = useState<Owner | null>(null);
  const [loading, setLoading] = useState(true);
  const [notFound, setNotFound] = useState(false);
  const [videoMuted, setVideoMuted] = useState(true);

  // Verhindert den doppelten Abruf (React StrictMode im Dev-Modus ruft Effects
  // zweimal auf). Das Backend zählt pro Abruf einen Aufruf, daher darf pro
  // Slug nur einmal geladen werden.
  const fetchedFor = useRef<string | null>(null);

  useEffect(() => {
    if (!slug) {
      setNotFound(true);
      setLoading(false);
      return;
    }
    if (fetchedFor.current === slug) return;
    fetchedFor.current = slug;

    setLoading(true);
    setNotFound(false);

    (async () => {
      try {
        const res = await fetch(`${API_URL}/public/servers/${encodeURIComponent(slug)}`);
        if (fetchedFor.current !== slug) return; // Slug hat inzwischen gewechselt
        if (!res.ok) {
          setNotFound(true);
          return;
        }
        const json = await res.json();
        if (fetchedFor.current !== slug) return;
        if (json.success && json.server) {
          setServer(json.server);
          setOwner(json.owner || null);
        } else {
          setNotFound(true);
        }
      } catch {
        if (fetchedFor.current === slug) setNotFound(true);
      } finally {
        if (fetchedFor.current === slug) setLoading(false);
      }
    })();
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
        <div
          role="status"
          aria-label="Lädt"
          className="w-12 h-12 border-4 border-white/80 border-t-transparent rounded-full animate-spin motion-reduce:animate-none"
        />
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
          className="px-5 py-2.5 rounded-xl bg-white/10 hover:bg-white/15 border border-white/10 text-sm font-bold text-white transition-colors"
        >
          Zur Übersicht
        </Link>
      </div>
    );
  }

  const accent = accentForDark(server.accent_color);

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
        <Link to={owner ? `/u/${owner.handle}` : "/profiles"} className={pill}>
          <ArrowLeft className="w-3.5 h-3.5" />
          <span>{owner ? `@${owner.handle}` : "Entdecken"}</span>
        </Link>

        <div className="flex items-center gap-2">
          {server.bg_type === "video" && (
            <button
              type="button"
              onClick={() => setVideoMuted((m) => !m)}
              aria-pressed={!videoMuted}
              title={videoMuted ? "Video-Ton aktivieren" : "Video stummschalten"}
              className={pill}
            >
              {videoMuted ? (
                <VolumeX className="w-3.5 h-3.5" />
              ) : (
                <Volume2 className="w-3.5 h-3.5" style={{ color: accent }} />
              )}
              <span className="hidden sm:inline">{videoMuted ? "Ton aus" : "Ton an"}</span>
            </button>
          )}

          <button type="button" onClick={handleShare} className={pill}>
            <Share2 className="w-3.5 h-3.5" />
            <span>Teilen</span>
          </button>

          <Link
            to={isAuthenticated ? "/dash/profile" : "/dash/login"}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-white/10 hover:bg-white/20 border border-white/15 backdrop-blur-md text-xs font-semibold text-white transition-colors"
          >
            <Sparkles className="w-3.5 h-3.5" style={{ color: accent }} />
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