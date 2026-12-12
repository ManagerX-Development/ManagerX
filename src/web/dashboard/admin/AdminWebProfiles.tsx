import React, { useEffect, useState } from "react";
import { X, Award, Check, Server, User } from "lucide-react";
import { toast } from "sonner";
import { API_URL } from "../../lib/api";
import { useAuth } from "../../components/core/AuthProvider";
import { BadgeGlyph } from "../../components/webprofile/ProfileBadgesRow";
import {
  PROFILE_BADGE_CATALOG,
  SERVER_BADGE_CATALOG,
  WebProfileData,
  WebServerCardData,
} from "../../components/webprofile/webProfileCatalog";

export default function AdminWebProfiles({ onClose }: { onClose: () => void }) {
  const { token } = useAuth();
  const [profiles, setProfiles] = useState<WebProfileData[]>([]);
  const [servers, setServers] = useState<WebServerCardData[]>([]);
  const [loading, setLoading] = useState(true);
  const [tab, setTab] = useState<"profiles" | "servers">("profiles");

  useEffect(() => {
    const load = async () => {
      try {
        const res = await fetch(`${API_URL}/admin/web-profiles`, {
          headers: { Authorization: `Bearer ${token}` },
          credentials: "include",
        });
        const json = await res.json();
        if (json.success) {
          setProfiles(json.profiles || []);
          setServers(json.servers || []);
        }
      } catch {
        toast.error("Fehler beim Laden der Web-Profile.");
      } finally {
        setLoading(false);
      }
    };
    if (token) load();
  }, [token]);

  const toggleProfileBadge = async (profile: WebProfileData, badgeId: string) => {
    const current = profile.granted_badges || [];
    const next = current.includes(badgeId)
      ? current.filter((b) => b !== badgeId)
      : [...current, badgeId];
    try {
      const res = await fetch(`${API_URL}/admin/web-profiles/badges`, {
        method: "POST",
        headers: {
          Authorization: `Bearer ${token}`,
          "Content-Type": "application/json",
        },
        credentials: "include",
        body: JSON.stringify({ user_id: profile.user_id, badges: next }),
      });
      if (!res.ok) throw new Error("Failed");
      setProfiles((prev) =>
        prev.map((p) =>
          p.user_id === profile.user_id ? { ...p, granted_badges: next } : p
        )
      );
      toast.success(`Badges für @${profile.handle} aktualisiert.`);
    } catch {
      toast.error("Konnte Badges nicht speichern.");
    }
  };

  const toggleServerBadge = async (server: WebServerCardData, badgeId: string) => {
    const current = server.granted_badges || [];
    const next = current.includes(badgeId)
      ? current.filter((b) => b !== badgeId)
      : [...current, badgeId];
    try {
      const res = await fetch(`${API_URL}/admin/web-servers/badges`, {
        method: "POST",
        headers: {
          Authorization: `Bearer ${token}`,
          "Content-Type": "application/json",
        },
        credentials: "include",
        body: JSON.stringify({ slug: server.slug, badges: next }),
      });
      if (!res.ok) throw new Error("Failed");
      setServers((prev) =>
        prev.map((s) =>
          s.slug === server.slug ? { ...s, granted_badges: next } : s
        )
      );
      toast.success(`Server-Badges für /s/${server.slug} aktualisiert.`);
    } catch {
      toast.error("Konnte Server-Badges nicht speichern.");
    }
  };

  const privilegedProfileBadges = PROFILE_BADGE_CATALOG.filter((b) => b.privileged);
  const privilegedServerBadges = SERVER_BADGE_CATALOG.filter((b) => b.privileged);

  return (
    <div className="fixed inset-0 z-50 bg-black/80 backdrop-blur-md flex items-center justify-center p-4">
      <div className="w-full max-w-4xl max-h-[85vh] bg-[#0b0c10] border border-white/10 rounded-3xl shadow-2xl flex flex-col overflow-hidden">
        <div className="px-6 py-5 border-b border-white/10 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-primary/15 border border-primary/30 flex items-center justify-center text-primary">
              <Award className="w-5 h-5" />
            </div>
            <div>
              <h2 className="text-lg font-black text-white">
                Web-Profile &amp; Badge Vergabe
              </h2>
              <p className="text-xs text-white/50">
                Verleihe Team-, Partner-, Founder- oder Verified-Badges für die Webseite.
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="p-2 rounded-xl text-white/60 hover:text-white hover:bg-white/10"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        <div className="px-6 pt-4 flex gap-2">
          <button
            type="button"
            onClick={() => setTab("profiles")}
            className={`inline-flex items-center gap-2 px-4 py-2 rounded-xl text-xs font-bold ${
              tab === "profiles"
                ? "bg-primary text-white"
                : "bg-white/5 text-white/60 hover:text-white"
            }`}
          >
            <User className="w-3.5 h-3.5" />
            Profile ({profiles.length})
          </button>
          <button
            type="button"
            onClick={() => setTab("servers")}
            className={`inline-flex items-center gap-2 px-4 py-2 rounded-xl text-xs font-bold ${
              tab === "servers"
                ? "bg-primary text-white"
                : "bg-white/5 text-white/60 hover:text-white"
            }`}
          >
            <Server className="w-3.5 h-3.5" />
            Server-Karten ({servers.length})
          </button>
        </div>

        <div className="p-6 overflow-y-auto space-y-4">
          {loading ? (
            <div className="py-12 flex justify-center">
              <div className="w-8 h-8 border-4 border-primary border-t-transparent rounded-full animate-spin" />
            </div>
          ) : tab === "profiles" ? (
            profiles.length === 0 ? (
              <p className="text-sm text-white/50 text-center py-8">
                Noch keine öffentlichen Web-Profile vorhanden.
              </p>
            ) : (
              profiles.map((p) => (
                <div
                  key={p.user_id}
                  className="p-4 rounded-2xl bg-white/[0.03] border border-white/10 space-y-3"
                >
                  <div className="flex items-center justify-between gap-2">
                    <div>
                      <p className="text-sm font-bold text-white">
                        {p.display_name || p.handle}{" "}
                        <span className="text-white/45 font-normal">@{p.handle}</span>
                      </p>
                      <p className="text-[11px] text-white/40">
                        User ID: {p.user_id} · {p.views} Aufrufe
                      </p>
                    </div>
                  </div>
                  <div className="flex flex-wrap gap-2">
                    {privilegedProfileBadges.map((b) => {
                      const active = (p.granted_badges || []).includes(b.id);
                      return (
                        <button
                          key={b.id}
                          type="button"
                          onClick={() => toggleProfileBadge(p, b.id)}
                          className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl text-xs font-bold border transition-all ${
                            active
                              ? "bg-primary/20 border-primary text-white"
                              : "bg-white/[0.02] border-white/10 text-white/60 hover:text-white"
                          }`}
                        >
                          <BadgeGlyph id={b.id} color={b.color} />
                          <span>{b.label}</span>
                          {active && <Check className="w-3 h-3 text-primary" />}
                        </button>
                      );
                    })}
                  </div>
                </div>
              ))
            )
          ) : servers.length === 0 ? (
            <p className="text-sm text-white/50 text-center py-8">
              Noch keine öffentlichen Server-Karten vorhanden.
            </p>
          ) : (
            servers.map((s) => (
              <div
                key={s.slug}
                className="p-4 rounded-2xl bg-white/[0.03] border border-white/10 space-y-3"
              >
                <div>
                  <p className="text-sm font-bold text-white">
                    {s.name}{" "}
                    <span className="text-white/45 font-normal">/s/{s.slug}</span>
                  </p>
                </div>
                <div className="flex flex-wrap gap-2">
                  {privilegedServerBadges.map((b) => {
                    const active = (s.granted_badges || []).includes(b.id);
                    return (
                      <button
                        key={b.id}
                        type="button"
                        onClick={() => toggleServerBadge(s, b.id)}
                        className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl text-xs font-bold border transition-all ${
                          active
                            ? "bg-primary/20 border-primary text-white"
                            : "bg-white/[0.02] border-white/10 text-white/60 hover:text-white"
                        }`}
                      >
                        <BadgeGlyph id={b.id} color={b.color} />
                        <span>{b.label}</span>
                        {active && <Check className="w-3 h-3 text-primary" />}
                      </button>
                    );
                  })}
                </div>
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  );
}
