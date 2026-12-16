import React, { useState, useEffect } from "react";
import { motion } from "framer-motion";
import {
    Shield,
    Hash,
    Save,
    Clock,
    Zap,
    AlertTriangle
} from "lucide-react";
import { useAuth } from "../core/AuthProvider";
import { toast } from "sonner";
import { Button } from "../ui/button";
import { Input } from "../ui/input";
import { Label } from "../ui/label";
import { Switch } from "../ui/switch";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "../ui/card";

interface Channel {
    id: string;
    name: string;
}

import { API_URL } from "../../lib/api";

export default function AntiSpamSettings({ guildId }: { guildId: string }) {
    const { token } = useAuth();
    const [isLoading, setIsLoading] = useState(false);
    const [channels, setChannels] = useState<Channel[]>([]);

    // AntiSpam Form States
    const [maxMessages, setMaxMessages] = useState(5);
    const [timeFrame, setTimeFrame] = useState(10);
    const [logChannelId, setLogChannelId] = useState("");
    const [duplicateLimit, setDuplicateLimit] = useState(3);
    const [mentionLimit, setMentionLimit] = useState(5);
    const [timeoutSeconds, setTimeoutSeconds] = useState(300);
    const [deleteMessages, setDeleteMessages] = useState(true);

    useEffect(() => {
        const fetchData = async () => {
            if (!token || !guildId) return;
            try {
                // Fetch Channels
                const channelRes = await fetch(`${API_URL}/dashboard/guilds/${guildId}/channels`, {
                    headers: { "Authorization": `Bearer ${token}` }
                });
                if (channelRes.ok) {
                    const data = await channelRes.json();
                    setChannels(data.channels || []);
                }

                // Fetch AntiSpam Settings
                const settingsRes = await fetch(`${API_URL}/dashboard/settings/${guildId}/antispam`, {
                    headers: { "Authorization": `Bearer ${token}` }
                });
                if (settingsRes.ok) {
                    const resData = await settingsRes.json();
                    const s = resData.data;
                    if (s) {
                        setMaxMessages(s.max_messages ?? 5);
                        setTimeFrame(s.time_frame ?? 10);
                        setLogChannelId(s.log_channel_id || "");
                        setDuplicateLimit(s.duplicate_limit ?? 3);
                        setMentionLimit(s.mention_limit ?? 5);
                        setTimeoutSeconds(s.timeout_seconds ?? 300);
                        setDeleteMessages(Boolean(s.delete_messages ?? true));
                    }
                }
            } catch (e) {
                console.error("Fetch error", e);
            }
        };
        fetchData();
    }, [token, guildId]);

    const handleSave = async () => {
        if (duplicateLimit !== 0 && duplicateLimit < 2) {
            toast.error("Das Wiederholungslimit muss 0 (aus) oder mindestens 2 sein.");
            return;
        }
        if (mentionLimit !== 0 && mentionLimit < 2) {
            toast.error("Das Erwähnungslimit muss 0 (aus) oder mindestens 2 sein.");
            return;
        }
        setIsLoading(true);
        try {
            const payload = {
                max_messages: maxMessages,
                time_frame: timeFrame,
                log_channel_id: logChannelId,
                duplicate_limit: duplicateLimit,
                mention_limit: mentionLimit,
                timeout_seconds: timeoutSeconds,
                delete_messages: deleteMessages,
            };

            const res = await fetch(`${API_URL}/dashboard/settings/${guildId}/antispam`, {
                method: "POST",
                headers: {
                    "Authorization": `Bearer ${token}`,
                    "Content-Type": "application/json"
                },
                body: JSON.stringify(payload)
            });

            if (res.ok) {
                toast.success("AntiSpam-Einstellungen erfolgreich aktualisiert!");
            } else {
                const error = await res.json().catch(() => ({}));
                throw new Error(error.detail || "Einstellungen konnten nicht gespeichert werden.");
            }
        } catch (e) {
            toast.error(e instanceof Error ? e.message : "Fehler beim Speichern der Anti-Spam-Einstellungen.");
        } finally {
            setIsLoading(false);
        }
    };

    return (
        <div className="space-y-6">
            <Card className="glass border-white/5 bg-white/[0.02] shadow-2xl rounded-[2rem] overflow-hidden">
                <CardHeader className="bg-white/[0.01] border-b border-white/5 pb-6">
                    <CardTitle className="text-2xl font-bold flex items-center gap-2">
                        <Shield className="w-6 h-6 text-primary" />
                        Anti-Spam Schutz
                    </CardTitle>
                    <CardDescription>Verhindere Spam-Attacken auf deinem Server.</CardDescription>
                </CardHeader>

                <CardContent className="pt-8 space-y-8">
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
                        <div className="space-y-3">
                            <Label className="text-white/90 font-semibold flex items-center gap-2">
                                <Zap className="w-4 h-4" /> Max. Nachrichten
                            </Label>
                            <Input
                                type="number"
                                value={maxMessages}
                                onChange={(e) => setMaxMessages(parseInt(e.target.value))}
                                className="bg-black/20 border-white/10 h-12 rounded-xl"
                                min={1}
                                max={50}
                            />
                            <p className="text-[11px] text-muted-foreground">Anzahl der Nachrichten, die in einem Zeitraum erlaubt sind.</p>
                        </div>

                        <div className="space-y-3">
                            <Label className="text-white/90 font-semibold flex items-center gap-2">
                                <Clock className="w-4 h-4" /> Zeitraum (Sekunden)
                            </Label>
                            <Input
                                type="number"
                                value={timeFrame}
                                onChange={(e) => setTimeFrame(parseInt(e.target.value))}
                                className="bg-black/20 border-white/10 h-12 rounded-xl"
                                min={1}
                                max={300}
                            />
                            <p className="text-[11px] text-muted-foreground">Der Zeitraum in dem die Nachrichten gezählt werden.</p>
                        </div>
                    </div>

                    <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
                        <div className="space-y-3">
                            <Label className="text-white/90 font-semibold">Gleiche Nachricht wiederholen</Label>
                            <Input
                                type="number"
                                value={duplicateLimit}
                                onChange={e => setDuplicateLimit(Number(e.target.value) || 0)}
                                className="bg-black/20 border-white/10 h-12 rounded-xl"
                                min={0}
                                max={10}
                            />
                            <p className="text-[11px] text-muted-foreground">Erkennt identische Nachrichten im Zeitfenster. 0 schaltet den Filter aus.</p>
                        </div>
                        <div className="space-y-3">
                            <Label className="text-white/90 font-semibold">Erwähnungen pro Nachricht</Label>
                            <Input
                                type="number"
                                value={mentionLimit}
                                onChange={e => setMentionLimit(Number(e.target.value) || 0)}
                                className="bg-black/20 border-white/10 h-12 rounded-xl"
                                min={0}
                                max={50}
                            />
                            <p className="text-[11px] text-muted-foreground">Zu viele @Erwähnungen lösen den Schutz aus. 0 schaltet den Filter aus.</p>
                        </div>
                    </div>

                    <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
                        <div className="space-y-3">
                            <Label className="text-white/90 font-semibold">Timeout bei einem Verstoß</Label>
                            <select
                                value={timeoutSeconds}
                                onChange={e => setTimeoutSeconds(Number(e.target.value))}
                                className="w-full h-12 rounded-xl bg-black/20 border border-white/10 text-white px-4 outline-none"
                            >
                                <option value={0} className="bg-[#1a1c1e]">Kein Timeout, nur warnen</option>
                                <option value={60} className="bg-[#1a1c1e]">1 Minute</option>
                                <option value={300} className="bg-[#1a1c1e]">5 Minuten</option>
                                <option value={600} className="bg-[#1a1c1e]">10 Minuten</option>
                                <option value={1800} className="bg-[#1a1c1e]">30 Minuten</option>
                                <option value={3600} className="bg-[#1a1c1e]">60 Minuten</option>
                            </select>
                            <p className="text-[11px] text-muted-foreground">Der Bot braucht dafür die Discord-Berechtigung „Mitglieder moderieren“.</p>
                        </div>
                        <div className="flex items-center justify-between gap-5 rounded-2xl border border-white/10 bg-white/[0.025] p-5">
                            <div className="space-y-1">
                                <Label htmlFor="antispam-delete" className="text-white/90 font-semibold">Nachrichten löschen</Label>
                                <p className="text-[11px] text-muted-foreground">Löscht die letzten Nachrichten des betroffenen Mitglieds.</p>
                            </div>
                            <Switch id="antispam-delete" checked={deleteMessages} onCheckedChange={setDeleteMessages} />
                        </div>
                    </div>

                    <div className="space-y-3">
                        <Label className="text-white/90 font-semibold flex items-center gap-2">
                            <Hash className="w-4 h-4" /> Log-Kanal
                        </Label>
                        <select
                            value={logChannelId}
                            onChange={(e) => setLogChannelId(e.target.value)}
                            className="w-full h-12 rounded-xl bg-black/20 border border-white/10 text-white px-4 focus:ring-2 focus:ring-primary outline-none transition-all appearance-none"
                        >
                            <option value="" className="bg-[#1a1c1e]">Kein Log-Kanal (Deaktiviert)</option>
                            {channels.map(c => (
                                <option key={c.id} value={c.id} className="bg-[#1a1c1e] text-white">#{c.name}</option>
                            ))}
                        </select>
                        <p className="text-[11px] text-muted-foreground">Hier werden Spam-Vorfälle protokolliert.</p>
                    </div>

                    <div className="p-4 rounded-2xl bg-amber-500/5 border border-amber-500/10 flex items-start gap-3">
                        <AlertTriangle className="w-5 h-5 text-amber-500 shrink-0" />
                        <p className="text-[11px] text-amber-500/80 font-medium">
                            Hinweis: Schärfere Einstellungen können aktive Mitglieder fälschlich erkennen. Für Timeouts braucht der Bot „Mitglieder moderieren“; zum Löschen braucht er „Nachrichten verwalten“ im jeweiligen Kanal.
                        </p>
                    </div>
                </CardContent>
            </Card>

            <div className="flex justify-end">
                <Button
                    onClick={handleSave}
                    disabled={isLoading}
                    className="rounded-2xl px-10 py-6 gap-2 bg-primary hover:bg-primary/90 text-primary-foreground shadow-2xl shadow-primary/20 transition-all hover:scale-[1.05] active:scale-[0.95] font-bold text-lg"
                >
                    {isLoading ? (
                        <div className="w-6 h-6 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                    ) : (
                        <Save className="w-6 h-6" />
                    )}
                    Anti-Spam speichern
                </Button>
            </div>
        </div >
    );
}
