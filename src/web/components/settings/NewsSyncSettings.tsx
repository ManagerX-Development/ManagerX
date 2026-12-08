import { useCallback, useEffect, useState } from "react";
import {
    Link as LinkIcon,
    Plus,
    Radio,
    Shield,
    Trash2
} from "lucide-react";
import { useAuth } from "../core/AuthProvider";
import { toast } from "sonner";
import { Button } from "../ui/button";
import { Input } from "../ui/input";
import { Label } from "../ui/label";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "../ui/card";
import { SearchableSelect } from "../ui/SearchableSelect";
import { API_URL } from "../../lib/api";

interface Channel {
    id: string;
    name: string;
}

interface SyncConfig {
    channel_id: number;
    is_master: boolean;
    sync_group: string;
}

export default function NewsSyncSettings({ guildId }: { guildId: string }) {
    const { token } = useAuth();
    const [isLoading, setIsLoading] = useState(false);
    const [channels, setChannels] = useState<Channel[]>([]);
    const [syncData, setSyncData] = useState<SyncConfig[]>([]);
    const [joinGroupId, setJoinGroupId] = useState("");
    const [joinChannel, setJoinChannel] = useState("");
    const [masterChannel, setMasterChannel] = useState("");
    const [officialChannel, setOfficialChannel] = useState("");

    const fetchData = useCallback(async () => {
        if (!token || !guildId) return null;
        const headers = { "Authorization": `Bearer ${token}` };
        const [channelRes, syncRes] = await Promise.all([
            fetch(`${API_URL}/dashboard/guilds/${guildId}/channels`, { headers }),
            fetch(`${API_URL}/management/${guildId}/newssync`, { headers })
        ]);
        const channelData = await channelRes.json();
        const syncResponse = await syncRes.json();
        if (!channelRes.ok || !channelData.success) {
            throw new Error(channelData.detail || "Kanäle konnten nicht geladen werden.");
        }
        if (!syncRes.ok || !syncResponse.success) {
            throw new Error(syncResponse.detail || "News-Sync-Konfiguration konnte nicht geladen werden.");
        }
        return {
            channels: channelData.channels || [],
            syncData: syncResponse.data || []
        };
    }, [token, guildId]);

    useEffect(() => {
        let cancelled = false;
        const loadData = async () => {
            try {
                const data = await fetchData();
                if (!cancelled && data) {
                    setChannels(data.channels);
                    setSyncData(data.syncData);
                }
            } catch (error) {
                if (!cancelled) {
                    console.error("News-Sync load error:", error);
                    toast.error(error instanceof Error ? error.message : "News-Sync konnte nicht geladen werden.");
                }
            }
        };
        void loadData();
        return () => {
            cancelled = true;
        };
    }, [fetchData]);

    const saveConfig = async (payload: Record<string, string | boolean>) => {
        setIsLoading(true);
        try {
            const response = await fetch(`${API_URL}/management/${guildId}/newssync`, {
                method: "POST",
                headers: {
                    "Authorization": `Bearer ${token}`,
                    "Content-Type": "application/json"
                },
                body: JSON.stringify(payload)
            });
            const data = await response.json();
            if (!response.ok || !data.success) {
                throw new Error(data.detail || "News-Sync-Einstellung konnte nicht gespeichert werden.");
            }
            const refreshed = await fetchData();
            if (refreshed) {
                setChannels(refreshed.channels);
                setSyncData(refreshed.syncData);
            }
            toast.success("News-Sync-Einstellung gespeichert.");
        } catch (error) {
            console.error("News-Sync save error:", error);
            toast.error(error instanceof Error ? error.message : "Speichern fehlgeschlagen.");
        } finally {
            setIsLoading(false);
        }
    };

    const removeConfig = async (item: SyncConfig) => {
        setIsLoading(true);
        try {
            const query = new URLSearchParams({ sync_group: item.sync_group });
            const response = await fetch(
                `${API_URL}/management/${guildId}/newssync/${item.channel_id}?${query.toString()}`,
                { method: "DELETE", headers: { "Authorization": `Bearer ${token}` } }
            );
            const data = await response.json();
            if (!response.ok || !data.success) {
                throw new Error(data.detail || "News-Sync-Verbindung konnte nicht entfernt werden.");
            }
            const refreshed = await fetchData();
            if (refreshed) {
                setChannels(refreshed.channels);
                setSyncData(refreshed.syncData);
            }
            toast.success("News-Sync-Verbindung entfernt.");
        } catch (error) {
            console.error("News-Sync delete error:", error);
            toast.error(error instanceof Error ? error.message : "Entfernen fehlgeschlagen.");
        } finally {
            setIsLoading(false);
        }
    };

    const channelName = (channelId: number) =>
        channels.find(channel => channel.id === String(channelId))?.name || String(channelId);

    return (
        <div className="space-y-8">
            <Card className="glass border-white/5 bg-white/[0.02] shadow-2xl rounded-[2rem] overflow-hidden">
                <CardHeader className="bg-white/[0.01] border-b border-white/5 pb-8 pt-10 px-10">
                    <CardTitle className="text-3xl font-bold flex items-center gap-3">
                        <Radio className="w-8 h-8 text-primary" />
                        ManagerX News-Network
                    </CardTitle>
                    <CardDescription className="text-base mt-2">Verbinde deinen Server mit globalen News-Netzwerken oder starte dein eigenes.</CardDescription>
                </CardHeader>

                <CardContent className="p-10 space-y-10">
                    <div className="p-8 rounded-3xl border border-primary/20 bg-primary/5 relative overflow-hidden">
                        <Shield className="absolute top-4 right-4 w-20 h-20 text-primary/10 -mr-6 -mt-6" />
                        <div className="relative z-10 space-y-4">
                            <div className="flex items-center gap-2 px-3 py-1 rounded-full bg-primary/20 border border-primary/20 w-fit">
                                <span className="text-[10px] font-bold uppercase tracking-[0.2em] text-primary">Offiziell</span>
                            </div>
                            <h4 className="text-xl font-bold text-white">Bot Developer News</h4>
                            <p className="text-sm text-muted-foreground max-w-lg">Erhalte offizielle Updates, Changelogs und Ankündigungen direkt von den ManagerX Entwicklern.</p>
                            <div className="flex flex-col md:flex-row gap-4 pt-2">
                                <div className="flex-1">
                                    <SearchableSelect
                                        options={channels}
                                        value={officialChannel}
                                        onChange={setOfficialChannel}
                                        placeholder="Zielkanal für Bot-News..."
                                        type="channel"
                                    />
                                </div>
                                <Button
                                    disabled={isLoading || !officialChannel}
                                    onClick={() => void saveConfig({ channel_id: officialChannel, official: true })}
                                    className="bg-primary hover:bg-primary/90 font-bold px-8 rounded-xl h-12"
                                >
                                    Abonnieren
                                </Button>
                            </div>
                        </div>
                    </div>

                    <div className="grid grid-cols-1 md:grid-cols-2 gap-10">
                        <div className="space-y-6">
                            <h4 className="font-bold text-white flex items-center gap-2">
                                <Plus className="w-5 h-5 text-primary" /> Eigenes Netzwerk
                            </h4>
                            <div className="p-6 rounded-2xl border border-white/5 bg-white/[0.02] space-y-4">
                                <p className="text-sm text-muted-foreground leading-relaxed">Mache diesen Server zum Master und teile die Network-ID mit anderen Servern.</p>
                                <div className="p-4 rounded-xl bg-black/40 border border-white/10 font-mono text-center text-primary text-lg font-bold">
                                    Network-ID: {guildId}
                                </div>
                                <Label className="text-xs font-bold uppercase tracking-widest text-primary">Master-Kanal</Label>
                                <SearchableSelect
                                    options={channels}
                                    value={masterChannel}
                                    onChange={setMasterChannel}
                                    placeholder="Master-Kanal auswählen..."
                                    type="channel"
                                />
                                <Button
                                    variant="outline"
                                    disabled={isLoading || !masterChannel}
                                    onClick={() => void saveConfig({ channel_id: masterChannel, is_master: true })}
                                    className="w-full border-white/10 hover:bg-white/5 rounded-xl h-12 font-bold"
                                >
                                    Master-Kanal festlegen
                                </Button>
                            </div>
                        </div>

                        <div className="space-y-6">
                            <h4 className="font-bold text-white flex items-center gap-2">
                                <LinkIcon className="w-5 h-5 text-primary" /> Netzwerk beitreten
                            </h4>
                            <div className="p-6 rounded-2xl border border-white/5 bg-white/[0.01] space-y-4">
                                <Label htmlFor="news-network-id" className="text-xs font-bold uppercase tracking-widest text-primary">Network-ID eingeben</Label>
                                <Input
                                    id="news-network-id"
                                    value={joinGroupId}
                                    onChange={(e) => setJoinGroupId(e.target.value)}
                                    placeholder="ID eines Master-Servers..."
                                    className="bg-black/20 border-white/10 h-12 rounded-xl"
                                />
                                <Label className="text-xs font-bold uppercase tracking-widest text-primary">Zielkanal</Label>
                                <SearchableSelect
                                    options={channels}
                                    value={joinChannel}
                                    onChange={setJoinChannel}
                                    placeholder="Kanal für News auswählen..."
                                    type="channel"
                                />
                                <Button
                                    disabled={isLoading || !joinGroupId.trim() || !joinChannel}
                                    className="w-full bg-white/10 hover:bg-white/20 text-white rounded-xl h-12 font-bold"
                                    onClick={() => void saveConfig({ channel_id: joinChannel, network_id: joinGroupId.trim() })}
                                >
                                    Verbinden
                                </Button>
                            </div>
                        </div>
                    </div>

                    <section className="space-y-4">
                        <h4 className="font-bold text-white">Aktive Verbindungen</h4>
                        {syncData.length === 0 ? (
                            <p className="text-sm text-muted-foreground rounded-2xl border border-white/5 p-5">Noch keine News-Sync-Verbindungen eingerichtet.</p>
                        ) : (
                            <div className="space-y-3">
                                {syncData.map((item, index) => (
                                    <div key={`${item.channel_id}-${item.sync_group}-${index}`} className="flex items-center justify-between gap-4 p-4 rounded-2xl border border-white/5 bg-white/[0.02]">
                                        <div className="min-w-0">
                                            <p className="font-semibold text-white truncate">#{channelName(item.channel_id)}</p>
                                            <p className="text-xs text-muted-foreground">
                                                {item.is_master ? "Master-Netzwerk" : item.sync_group === "dev_news" ? "Developer News" : `Network-ID: ${item.sync_group}`}
                                            </p>
                                        </div>
                                        <Button
                                            variant="ghost"
                                            size="icon"
                                            aria-label="Verbindung entfernen"
                                            disabled={isLoading}
                                            onClick={() => void removeConfig(item)}
                                            className="text-red-400 hover:text-red-300 hover:bg-red-500/10"
                                        >
                                            <Trash2 className="w-4 h-4" />
                                        </Button>
                                    </div>
                                ))}
                            </div>
                        )}
                    </section>
                </CardContent>
            </Card>
        </div>
    );
}
