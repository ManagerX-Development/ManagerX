import { useState, useEffect } from "react";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "../ui/card";
import { Label } from "../ui/label";
import { Switch } from "../ui/switch";
import { Input } from "../ui/input";
import { Button } from "../ui/button";
import {
    Save,
    Clock,
    Plus,
    X,
    Trash2,
} from "lucide-react";
import { toast } from "sonner";
import { SearchableSelect } from "../ui/SearchableSelect";

interface AutoDeleteSettingsProps {
    guildId: string;
    channels: any[];
}

interface ChannelConfig {
    channel_id: string;
    duration: number;
    exclude_pinned: boolean;
    exclude_bots: boolean;
}

import { API_URL } from "../../lib/api";

export default function AutoDeleteSettings({ guildId, channels }: AutoDeleteSettingsProps) {
    const [loading, setLoading] = useState(true);
    const [saving, setSaving] = useState(false);
    const [loadedGuildId, setLoadedGuildId] = useState<string | null>(null);
    const [configs, setConfigs] = useState<ChannelConfig[]>([]);

    useEffect(() => {
        let cancelled = false;
        const loadSettings = async () => {
            try {
                const res = await fetch(`${API_URL}/dashboard/settings/${guildId}/autodelete`, {
                    headers: {
                        "Authorization": `Bearer ${localStorage.getItem("token")}`
                    }
                });
                const data = await res.json();
                if (!res.ok || !data.success) {
                    throw new Error(data.detail || "Failed to fetch Auto-Delete settings");
                }
                if (!cancelled) setConfigs(data.data || []);
            } catch (error) {
                if (!cancelled) {
                    console.error("Failed to fetch autodelete settings:", error);
                    setConfigs([]);
                    toast.error(error instanceof Error ? error.message : "Fehler beim Laden der Auto-Delete Einstellungen.");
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
        if (configs.some(config => !config.channel_id || !Number.isInteger(config.duration) || config.duration <= 0)) {
            toast.error("Wähle für jede Konfiguration einen Kanal und eine Verzögerung größer als null.");
            return;
        }
        if (new Set(configs.map(config => config.channel_id)).size !== configs.length) {
            toast.error("Ein Kanal kann nur einmal konfiguriert werden.");
            return;
        }

        setSaving(true);
        try {
            const res = await fetch(`${API_URL}/dashboard/settings/${guildId}/autodelete`, {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                    "Authorization": `Bearer ${localStorage.getItem("token")}`
                },
                body: JSON.stringify(configs)
            });
            const data = await res.json();
            if (!res.ok || !data.success) {
                throw new Error(data.detail || "Failed to save Auto-Delete settings");
            }
            toast.success("Auto-Delete Einstellungen gespeichert!");
        } catch (error) {
            console.error("Failed to save autodelete settings:", error);
            toast.error(error instanceof Error ? error.message : "Fehler beim Speichern der Einstellungen.");
        } finally {
            setSaving(false);
        }
    };

    const addChannel = () => {
        setConfigs([...configs, { channel_id: "", duration: 60, exclude_pinned: true, exclude_bots: false }]);
    };

    const removeChannel = (index: number) => {
        setConfigs(configs.filter((_, i) => i !== index));
    };

    function updateChannel<K extends keyof ChannelConfig>(index: number, field: K, value: ChannelConfig[K]) {
        const newConfigs = [...configs];
        newConfigs[index] = { ...newConfigs[index], [field]: value };
        setConfigs(newConfigs);
    }

    if (loading || loadedGuildId !== guildId) return (
        <div className="space-y-6 animate-pulse">
            <div className="h-64 bg-white/5 rounded-3xl" />
        </div>
    );

    return (
        <div className="space-y-6 animate-in fade-in slide-in-from-bottom-4 duration-500">
            <Card className="glass border-white/10 shadow-2xl overflow-hidden rounded-[2rem]">
                <div className="absolute top-0 right-0 w-64 h-64 bg-primary/5 blur-[80px] -mr-32 -mt-32 pointer-events-none" />

                <CardHeader className="relative pb-0 pt-8 px-8">
                    <div className="flex items-center justify-between">
                        <div className="space-y-1">
                            <div className="flex items-center gap-3">
                                <div className="p-2.5 rounded-2xl bg-primary/10 text-primary">
                                    <Trash2 className="w-6 h-6" />
                                </div>
                                <CardTitle className="text-2xl font-bold tracking-tight text-white">Auto-Delete</CardTitle>
                            </div>
                            <CardDescription className="text-muted-foreground font-medium ml-12">
                                Lösche Nachrichten in bestimmten Kanälen automatisch nach einer Zeit.
                            </CardDescription>
                        </div>
                        <Button
                            variant="outline"
                            size="sm"
                            onClick={addChannel}
                            className="bg-primary/10 border-primary/20 hover:bg-primary/20 text-primary rounded-xl"
                        >
                            <Plus className="w-4 h-4 mr-2" /> Hinzufügen
                        </Button>
                    </div>
                </CardHeader>

                <CardContent className="pt-8 space-y-6 px-8 pb-8">
                    {configs.length === 0 ? (
                        <div className="text-center py-12 border-2 border-dashed border-white/5 rounded-3xl">
                            <p className="text-muted-foreground text-sm">Noch keine Kanäle konfiguriert.</p>
                        </div>
                    ) : (
                        <div className="space-y-4">
                            {configs.map((config, index) => (
                                <div key={index} className="flex flex-col md:flex-row gap-4 p-6 rounded-2xl bg-white/5 border border-white/5 relative group transition-all hover:border-primary/30">
                                    <div className="flex-1 space-y-2">
                                        <Label className="text-xs uppercase tracking-wider text-muted-foreground">Kanal-ID</Label>
                                        <SearchableSelect
                                            options={channels}
                                            value={config.channel_id}
                                            onChange={(val) => updateChannel(index, "channel_id", val)}
                                            placeholder="Kanal auswählen..."
                                            type="channel"
                                            className="h-10 text-sm"
                                        />
                                    </div>
                                    <div className="flex-1 space-y-2">
                                        <Label className="text-xs uppercase tracking-wider text-muted-foreground">Verzögerung (Sekunden)</Label>
                                        <div className="relative">
                                            <Input
                                                type="number"
                                                min={1}
                                                value={config.duration}
                                                onChange={(e) => updateChannel(index, "duration", Number(e.target.value))}
                                                className="bg-white/5 border-white/5 focus:border-primary/50 h-10 pl-10"
                                            />
                                            <Clock className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-muted-foreground" />
                                        </div>
                                    </div>
                                    <div className="flex items-center gap-5 md:pt-6">
                                        <label className="flex items-center gap-2 text-xs text-muted-foreground">
                                            <Switch
                                                checked={config.exclude_pinned}
                                                onCheckedChange={(checked) => updateChannel(index, "exclude_pinned", checked)}
                                            />
                                            Angepinnte behalten
                                        </label>
                                        <label className="flex items-center gap-2 text-xs text-muted-foreground">
                                            <Switch
                                                checked={config.exclude_bots}
                                                onCheckedChange={(checked) => updateChannel(index, "exclude_bots", checked)}
                                            />
                                            Bot-Nachrichten behalten
                                        </label>
                                    </div>
                                    <Button
                                        variant="ghost"
                                        size="icon"
                                        onClick={() => removeChannel(index)}
                                        className="h-10 w-10 text-red-500/50 hover:text-red-500 hover:bg-red-500/10 rounded-xl"
                                    >
                                        <X className="w-5 h-5" />
                                    </Button>
                                </div>
                            ))}
                        </div>
                    )}

                    <div className="pt-4 border-t border-white/5">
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
                                    Konfiguration speichern
                                </div>
                            )}
                        </Button>
                    </div>
                </CardContent>
            </Card>
        </div>
    );
}
