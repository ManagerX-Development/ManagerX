/// <reference types="vite/client" />
import React, { useState, useEffect } from "react";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "../ui/card";
import { Label } from "../ui/label";
import { Switch } from "../ui/switch";
import { Button } from "../ui/button";
import {
    ClipboardList,
    Save,
    MessageSquare,
    Hash,
    UserPlus,
    ShieldAlert,
    History,
    Volume2,
} from "lucide-react";
import { SearchableSelect } from "../ui/SearchableSelect";
import { toast } from "sonner";

interface LoggingSettingsProps {
    guildId: string;
}

import { API_URL } from "../../lib/api";

export default function LoggingSettings({ guildId }: LoggingSettingsProps) {
    const [loading, setLoading] = useState(true);
    const [loadedGuildId, setLoadedGuildId] = useState("");
    const [saving, setSaving] = useState(false);
    const [destinations, setDestinations] = useState<{ id: string; name: string; category_name?: string | null; type?: string; search_value?: string }[]>([]);
    const [channelsLoading, setChannelsLoading] = useState(true);
    const [loadedChannelsGuildId, setLoadedChannelsGuildId] = useState("");
    const [channelLoadError, setChannelLoadError] = useState("");
    const [channelLoadErrorGuildId, setChannelLoadErrorGuildId] = useState("");
    const [channelWarning, setChannelWarning] = useState("");
    const [channelWarningGuildId, setChannelWarningGuildId] = useState("");
    const [channelReloadVersion, setChannelReloadVersion] = useState(0);
    const [settings, setSettings] = useState({
        enabled: false,
        channel_id: "",
        log_messages: true,
        log_members: true,
        log_mod: true,
        log_server: true,
        log_voice: true,
        message_content: true
    });

    useEffect(() => {
        let cancelled = false;

        const loadChannels = async () => {
            try {
                const res = await fetch(`${API_URL}/dashboard/guilds/${guildId}/channels`, {
                    headers: {
                        "Authorization": `Bearer ${localStorage.getItem("token")}`
                    }
                });
                const data = await res.json();
                if (!res.ok) {
                    throw new Error(data.detail || `HTTP ${res.status}`);
                }

                const channelOptions = [
                    ...(data.channels || []).map((channel: { id: string; name: string; category_name?: string | null }) => ({
                        ...channel,
                        name: `#${channel.name}`,
                        type: "Textkanal",
                        search_value: `text ${channel.name}`
                    })),
                    ...(data.forum_channels || []).map((channel: { id: string; name: string; category_name?: string | null }) => ({
                        ...channel,
                        name: `#${channel.name}`,
                        type: "Forum",
                        search_value: `forum ${channel.name}`
                    })),
                ];
                if (!cancelled) {
                    setDestinations(channelOptions);
                    setChannelLoadError("");
                    setChannelLoadErrorGuildId("");
                    setChannelWarning(data.warning || "");
                    setChannelWarningGuildId(guildId);
                }
            } catch (error) {
                if (!cancelled) {
                    const message = error instanceof Error ? error.message : "Kanalliste konnte nicht geladen werden.";
                    setDestinations([]);
                    setChannelLoadError(message);
                    setChannelLoadErrorGuildId(guildId);
                    toast.error(`Kanalliste konnte nicht geladen werden: ${message}`);
                }
            } finally {
                if (!cancelled) {
                    setLoadedChannelsGuildId(guildId);
                    setChannelsLoading(false);
                }
            }
        };

        void loadChannels();
        return () => {
            cancelled = true;
        };
    }, [guildId, channelReloadVersion]);

    useEffect(() => {
        let cancelled = false;

        const loadSettings = async () => {
            try {
                const res = await fetch(`${API_URL}/dashboard/settings/${guildId}/logging`, {
                    headers: {
                        "Authorization": `Bearer ${localStorage.getItem("token")}`
                    }
                });
                if (!res.ok) throw new Error(`HTTP ${res.status}`);
                const data = await res.json();
                if (!cancelled && data.success && data.data) {
                    setSettings(prev => ({ ...prev, ...data.data }));
                }
            } catch (error) {
                if (!cancelled) {
                    console.error("Failed to fetch logging settings:", error);
                    toast.error("Fehler beim Laden der Log-Einstellungen.");
                }
            } finally {
                if (!cancelled) {
                    setLoadedGuildId(guildId);
                    setLoading(false);
                }
            }
        };

        void loadSettings();
        return () => {
            cancelled = true;
        };
    }, [guildId]);

    const handleSave = async () => {
        setSaving(true);
        try {
            const res = await fetch(`${API_URL}/dashboard/settings/${guildId}/logging`, {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                    "Authorization": `Bearer ${localStorage.getItem("token")}`
                },
                body: JSON.stringify(settings)
            });
            const data = await res.json();
            if (res.ok && data.success) {
                toast.success("Log-Einstellungen gespeichert! 📜");
            } else {
                throw new Error(data.detail || `HTTP ${res.status}`);
            }
        } catch (error) {
            console.error("Failed to save logging settings:", error);
            toast.error(error instanceof Error ? error.message : "Fehler beim Speichern der Einstellungen.");
        } finally {
            setSaving(false);
        }
    };

    const retryChannelLoad = () => {
        setChannelsLoading(true);
        setChannelReloadVersion(version => version + 1);
    };

    if (loading || loadedGuildId !== guildId) return (
        <div className="space-y-6 animate-pulse">
            <div className="h-64 bg-white/5 rounded-3xl" />
        </div>
    );

    const channelsAreLoading = channelsLoading || loadedChannelsGuildId !== guildId;
    const currentChannelError = channelLoadErrorGuildId === guildId ? channelLoadError : "";
    const currentChannelWarning = channelWarningGuildId === guildId ? channelWarning : "";

    return (
        <div className="space-y-6 animate-in fade-in slide-in-from-bottom-4 duration-500">
            <Card className="glass border-white/10 shadow-2xl overflow-hidden rounded-[2rem]">
                <div className="absolute top-0 right-0 w-64 h-64 bg-primary/5 blur-[80px] -mr-32 -mt-32 pointer-events-none" />

                <CardHeader className="relative pb-0 pt-8 px-8">
                    <div className="flex items-center justify-between">
                        <div className="space-y-1">
                            <div className="flex items-center gap-3">
                                <div className="p-2.5 rounded-2xl bg-primary/10 text-primary">
                                    <ClipboardList className="w-6 h-6" />
                                </div>
                                <CardTitle className="text-2xl font-bold tracking-tight text-white">Server-Logging</CardTitle>
                            </div>
                            <CardDescription className="text-muted-foreground font-medium ml-12">
                                Text- und Forum-Kanäle mit einem dauerhaften Beitrag je Kategorie.
                            </CardDescription>
                        </div>
                        <div className="flex items-center gap-3 bg-white/5 p-1.5 rounded-2xl border border-white/5">
                            <Label htmlFor="log-enabled" className="text-xs font-bold uppercase tracking-wider text-muted-foreground px-2">Status</Label>
                            <Switch
                                id="log-enabled"
                                checked={settings.enabled}
                                onCheckedChange={(checked) => setSettings({ ...settings, enabled: checked })}
                                className="data-[state=checked]:bg-primary"
                            />
                        </div>
                    </div>
                </CardHeader>

                <CardContent className="pt-8 space-y-8 px-8 pb-8">
                    {/* Log destination */}
                    <div className="space-y-3">
                        <Label className="text-white/90 font-semibold flex items-center gap-2">
                            <Hash className="w-4 h-4 text-primary" /> Log-Ziel
                        </Label>
                        <SearchableSelect
                            options={destinations}
                            value={settings.channel_id}
                            onChange={(val) => setSettings({ ...settings, channel_id: val })}
                            placeholder="Text- oder Forum-Kanal auswählen..."
                            emptyText="Keine passenden Text- oder Forum-Kanäle gefunden."
                            type="channel"
                            disabled={channelsAreLoading || destinations.length === 0}
                        />
                        {channelsAreLoading ? (
                            <p className="text-[11px] text-muted-foreground">Kanäle werden direkt vom Discord-Server geladen...</p>
                        ) : currentChannelError ? (
                            <div className="flex items-center justify-between gap-3">
                                <p className="text-[11px] text-destructive">{currentChannelError}</p>
                                <Button variant="outline" size="sm" onClick={retryChannelLoad}>
                                    Erneut laden
                                </Button>
                            </div>
                        ) : currentChannelWarning ? (
                            <div className="flex items-center justify-between gap-3">
                                <p className="text-[11px] text-amber-400">{currentChannelWarning}</p>
                                <Button variant="outline" size="sm" onClick={retryChannelLoad}>
                                    Neu versuchen
                                </Button>
                            </div>
                        ) : destinations.length === 0 ? (
                            <p className="text-[11px] text-amber-400">Keine Text- oder Forum-Kanäle verfügbar.</p>
                        ) : (
                            <p className="text-[11px] text-muted-foreground">
                                Im Forum erstellt ManagerX je Log-Kategorie einen dauerhaften Beitrag und hängt neue Einträge dort an.
                                Der Bot benötigt Kanalzugriff, öffentliche Threads, Nachrichten in Threads, „Threads verwalten“ und „Links einbetten“.
                            </p>
                        )}
                    </div>

                    <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                        {/* Message Logs */}
                        <div className="flex items-center justify-between p-4 rounded-2xl bg-white/5 border border-white/5 hover:bg-white/10 transition-colors">
                            <div className="flex items-center gap-3">
                                <MessageSquare className="w-5 h-5 text-primary/70" />
                                <div>
                                    <p className="text-sm font-semibold text-white">Nachrichten</p>
                                    <p className="text-[10px] text-muted-foreground">Inhalte gelöschter & bearbeiteter Nachrichten</p>
                                </div>
                            </div>
                            <Switch
                                checked={settings.log_messages}
                                onCheckedChange={(checked) => setSettings({ ...settings, log_messages: checked })}
                            />
                        </div>

                        {/* Member Logs */}
                        <div className="flex items-center justify-between p-4 rounded-2xl bg-white/5 border border-white/5 hover:bg-white/10 transition-colors">
                            <div className="flex items-center gap-3">
                                <UserPlus className="w-5 h-5 text-primary/70" />
                                <div>
                                    <p className="text-sm font-semibold text-white">Mitglieder</p>
                                    <p className="text-[10px] text-muted-foreground">Beitritte, Verlassen, Namensänderungen</p>
                                </div>
                            </div>
                            <Switch
                                checked={settings.log_members}
                                onCheckedChange={(checked) => setSettings({ ...settings, log_members: checked })}
                            />
                        </div>

                        {/* Moderation Logs */}
                        <div className="flex items-center justify-between p-4 rounded-2xl bg-white/5 border border-white/5 hover:bg-white/10 transition-colors">
                            <div className="flex items-center gap-3">
                                <ShieldAlert className="w-5 h-5 text-primary/70" />
                                <div>
                                    <p className="text-sm font-semibold text-white">Moderation</p>
                                    <p className="text-[10px] text-muted-foreground">Banns, Kicks, Timeouts</p>
                                </div>
                            </div>
                            <Switch
                                checked={settings.log_mod}
                                onCheckedChange={(checked) => setSettings({ ...settings, log_mod: checked })}
                            />
                        </div>

                        {/* Server Logs */}
                        <div className="flex items-center justify-between p-4 rounded-2xl bg-white/5 border border-white/5 hover:bg-white/10 transition-colors">
                            <div className="flex items-center gap-3">
                                <History className="w-5 h-5 text-primary/70" />
                                <div>
                                    <p className="text-sm font-semibold text-white">Server-Updates</p>
                                    <p className="text-[10px] text-muted-foreground">Server, Kanäle, Rollen & Einladungen</p>
                                </div>
                            </div>
                            <Switch
                                checked={settings.log_server}
                                onCheckedChange={(checked) => setSettings({ ...settings, log_server: checked })}
                            />
                        </div>

                        {/* Voice Logs */}
                        <div className="flex items-center justify-between p-4 rounded-2xl bg-white/5 border border-white/5 hover:bg-white/10 transition-colors">
                            <div className="flex items-center gap-3">
                                <Volume2 className="w-5 h-5 text-primary/70" />
                                <div>
                                    <p className="text-sm font-semibold text-white">Sprachkanäle</p>
                                    <p className="text-[10px] text-muted-foreground">Beitritt, Wechsel, Verlassen & Status</p>
                                </div>
                            </div>
                            <Switch
                                checked={settings.log_voice}
                                onCheckedChange={(checked) => setSettings({ ...settings, log_voice: checked })}
                            />
                        </div>
                    </div>

                    <p className="text-xs text-muted-foreground">
                        Nachrichtentexte werden bei Bearbeitungen und Löschungen mitprotokolliert. Stelle sicher, dass nur berechtigte Moderatoren Zugriff auf das Log-Ziel haben.
                    </p>

                    <div className="pt-4">
                        <Button
                            onClick={handleSave}
                            disabled={saving}
                            className="w-full h-14 bg-primary hover:bg-primary/90 text-white font-bold rounded-2xl shadow-xl shadow-primary/20 group transition-all"
                        >
                            {saving ? (
                                <div className="flex items-center gap-2">
                                    <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                                    Speichere Änderungen...
                                </div>
                            ) : (
                                <div className="flex items-center gap-2">
                                    <Save className="w-5 h-5 group-hover:scale-110 transition-transform" />
                                    Einstellungen speichern
                                </div>
                            )}
                        </Button>
                    </div>
                </CardContent>
            </Card>
        </div>
    );
}
