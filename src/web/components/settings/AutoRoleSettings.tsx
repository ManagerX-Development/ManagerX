/// <reference types="vite/client" />
import { useState, useEffect } from "react";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "../ui/card";
import { Label } from "../ui/label";
import { Switch } from "../ui/switch";
import { Button } from "../ui/button";
import {
    Save,
    ShieldCheck,
    AtSign
} from "lucide-react";
import { toast } from "sonner";
import { SearchableSelect } from "../ui/SearchableSelect";

interface AutoRoleSettingsProps {
    guildId: string;
    roles: any[];
}

import { API_URL } from "../../lib/api";

export default function AutoRoleSettings({ guildId, roles }: AutoRoleSettingsProps) {
    const [loading, setLoading] = useState(true);
    const [saving, setSaving] = useState(false);
    const [loadedGuildId, setLoadedGuildId] = useState<string | null>(null);
    const [settings, setSettings] = useState({
        enabled: false,
        role_id: ""
    });

    useEffect(() => {
        let cancelled = false;
        const loadSettings = async () => {
            try {
                const res = await fetch(`${API_URL}/dashboard/settings/${guildId}/autorole`, {
                    headers: {
                        "Authorization": `Bearer ${localStorage.getItem("token")}`
                    }
                });
                const data = await res.json();
                if (!res.ok || !data.success) {
                    throw new Error(data.detail || "Failed to fetch Auto-Roles settings");
                }
                if (!cancelled) {
                    setSettings({
                        enabled: Boolean(data.data?.enabled),
                        role_id: data.data?.role_id || ""
                    });
                }
            } catch (error) {
                if (!cancelled) {
                    console.error("Failed to fetch autorole settings:", error);
                    setSettings({ enabled: false, role_id: "" });
                    toast.error(error instanceof Error ? error.message : "Fehler beim Laden der Auto-Rollen Einstellungen.");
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
            const res = await fetch(`${API_URL}/dashboard/settings/${guildId}/autorole`, {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                    "Authorization": `Bearer ${localStorage.getItem("token")}`
                },
                body: JSON.stringify({ role_id: settings.role_id, enabled: settings.enabled })
            });
            const data = await res.json();
            if (!res.ok || !data.success) {
                throw new Error(data.detail || "Failed to save Auto-Roles settings");
            }
            toast.success("Auto-Rollen Einstellungen gespeichert!");
        } catch (error) {
            console.error("Failed to save autorole settings:", error);
            toast.error(error instanceof Error ? error.message : "Fehler beim Speichern der Einstellungen.");
        } finally {
            setSaving(false);
        }
    };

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
                                    <ShieldCheck className="w-6 h-6" />
                                </div>
                                <CardTitle className="text-2xl font-bold tracking-tight text-white">Auto-Roles</CardTitle>
                            </div>
                            <CardDescription className="text-muted-foreground font-medium ml-12">
                                Weist neuen Mitgliedern automatisch eine Rolle zu.
                            </CardDescription>
                        </div>
                        <div className="flex items-center gap-3 bg-white/5 p-1.5 rounded-2xl border border-white/5">
                            <Label htmlFor="autorole-enabled" className="text-xs font-bold uppercase tracking-wider text-muted-foreground px-2">Status</Label>
                            <Switch
                                id="autorole-enabled"
                                checked={settings.enabled}
                                onCheckedChange={(checked) => {
                                    if (checked && !settings.role_id) {
                                        toast.error("Wähle zuerst eine Ziel-Rolle aus.");
                                        return;
                                    }
                                    setSettings({ ...settings, enabled: checked });
                                }}
                                className="data-[state=checked]:bg-primary"
                            />
                        </div>
                    </div>
                </CardHeader>

                <CardContent className="pt-8 space-y-8 px-8 pb-8">
                    {/* Role ID */}
                    <div className="space-y-3">
                        <Label className="text-white/90 font-semibold flex items-center gap-2">
                            <AtSign className="w-4 h-4 text-primary" /> Ziel-Rolle
                        </Label>
                        <SearchableSelect
                            options={roles}
                            value={settings.role_id}
                            onChange={(val) => setSettings({ ...settings, role_id: val, enabled: val ? settings.enabled : false })}
                            placeholder="Ziel-Rolle auswählen..."
                            type="role"
                        />
                        <p className="text-[11px] text-muted-foreground italic">Stelle sicher, dass die Bot-Rolle über der Ziel-Rolle steht!</p>
                    </div>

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
