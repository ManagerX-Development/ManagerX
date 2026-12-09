import { useEffect, useState } from "react";
import { BadgeCheck, Plus, Save, Send, Trash2 } from "lucide-react";
import { toast } from "sonner";
import { API_URL } from "../../lib/api";
import { Button } from "../ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "../ui/card";
import { Input } from "../ui/input";
import { Label } from "../ui/label";

interface RobloxRoleMapping {
    rank: string;
    role_id: string;
}

interface RobloxSettings {
    group_id: string;
    account_role_id: string;
    mappings: RobloxRoleMapping[];
}

interface RobloxVerificationSettingsProps {
    guildId: string;
    roles: Array<{ id: string; name: string }>;
    channels: Array<{ id: string; name: string }>;
    token: string | null;
}

export default function RobloxVerificationSettings({
    guildId,
    roles,
    channels,
    token,
}: RobloxVerificationSettingsProps) {
    const [settings, setSettings] = useState<RobloxSettings>({
        group_id: "",
        account_role_id: "",
        mappings: [],
    });
    const [loading, setLoading] = useState(true);
    const [saving, setSaving] = useState(false);
    const [loadedGuildId, setLoadedGuildId] = useState<string | null>(null);
    const [loadError, setLoadError] = useState<string | null>(null);
    const [loadAttempt, setLoadAttempt] = useState(0);
    const [selectedPanelChannelId, setSelectedPanelChannelId] = useState("");
    const panelChannelId = channels.some(channel => channel.id === selectedPanelChannelId)
        ? selectedPanelChannelId
        : channels[0]?.id || "";
    const [publishingPanel, setPublishingPanel] = useState(false);

    useEffect(() => {
        let cancelled = false;
        const loadSettings = async () => {
            setLoading(true);
            try {
                const response = await fetch(`${API_URL}/dashboard/roblox/${guildId}`, {
                    headers: { Authorization: `Bearer ${token}` },
                });
                const result = await response.json();
                if (!response.ok || !result.success) {
                    throw new Error(result.detail || "Roblox-Einstellungen konnten nicht geladen werden.");
                }
                if (!cancelled) {
                    setLoadError(null);
                    setSettings({
                        group_id: result.data.group_id ? String(result.data.group_id) : "",
                        account_role_id: result.data.account_role_id ? String(result.data.account_role_id) : "",
                        mappings: (result.data.mappings || []).map((mapping: { rank: number; role_id: string }) => ({
                            rank: String(mapping.rank),
                            role_id: String(mapping.role_id),
                        })),
                    });
                }
            } catch (error) {
                if (!cancelled) {
                    console.error("Failed to load Roblox verification settings:", error);
                    setLoadError(error instanceof Error ? error.message : "Roblox-Einstellungen konnten nicht geladen werden.");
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
    }, [guildId, token, loadAttempt]);

    const saveSettings = async () => {
        if (!token) {
            toast.error("Deine Sitzung ist abgelaufen. Bitte melde dich erneut an.");
            return;
        }
        setSaving(true);
        try {
            const response = await fetch(`${API_URL}/dashboard/roblox/${guildId}`, {
                method: "PUT",
                headers: {
                    Authorization: `Bearer ${token}`,
                    "Content-Type": "application/json",
                },
                body: JSON.stringify({
                    group_id: settings.group_id,
                    account_role_id: settings.account_role_id,
                    mappings: settings.mappings.map(mapping => ({
                        rank: Number(mapping.rank),
                        role_id: mapping.role_id,
                    })),
                }),
            });
            const result = await response.json();
            if (!response.ok || !result.success) {
                throw new Error(result.detail || "Roblox-Einstellungen konnten nicht gespeichert werden.");
            }
            setSettings({
                group_id: result.data.group_id ? String(result.data.group_id) : "",
                account_role_id: result.data.account_role_id ? String(result.data.account_role_id) : "",
                mappings: (result.data.mappings || []).map((mapping: { rank: number; role_id: string }) => ({
                    rank: String(mapping.rank),
                    role_id: String(mapping.role_id),
                })),
            });
            toast.success("Roblox-Verifizierung gespeichert.");
        } catch (error) {
            console.error("Failed to save Roblox verification settings:", error);
            toast.error(error instanceof Error ? error.message : "Roblox-Einstellungen konnten nicht gespeichert werden.");
        } finally {
            setSaving(false);
        }
    };

    const publishPanel = async () => {
        if (!token) {
            toast.error("Deine Sitzung ist abgelaufen. Bitte melde dich erneut an.");
            return;
        }
        if (!panelChannelId) {
            toast.error("Wähle zuerst einen Textkanal für das Panel aus.");
            return;
        }
        setPublishingPanel(true);
        try {
            const response = await fetch(`${API_URL}/dashboard/roblox/${guildId}/panel`, {
                method: "POST",
                headers: {
                    Authorization: `Bearer ${token}`,
                    "Content-Type": "application/json",
                },
                body: JSON.stringify({ channel_id: panelChannelId }),
            });
            const result = await response.json();
            if (!response.ok || !result.success) {
                throw new Error(result.detail || "Das Roblox-Panel konnte nicht veröffentlicht werden.");
            }
            toast.success("Das Roblox-Verifizierungs-Panel wurde im ausgewählten Kanal veröffentlicht.");
        } catch (error) {
            console.error("Failed to publish Roblox verification panel:", error);
            toast.error(error instanceof Error ? error.message : "Das Roblox-Panel konnte nicht veröffentlicht werden.");
        } finally {
            setPublishingPanel(false);
        }
    };

    if (loading || loadedGuildId !== guildId) {
        return <div className="h-72 animate-pulse rounded-3xl bg-white/5" />;
    }
    if (loadError) {
        return (
            <Card className="max-w-2xl rounded-3xl border-white/10 bg-white/[0.03]">
                <CardContent className="space-y-4 p-6">
                    <p className="text-sm text-red-300">{loadError}</p>
                    <Button
                        type="button"
                        variant="outline"
                        className="border-white/10 bg-white/5 text-white hover:bg-white/10"
                        onClick={() => {
                            setLoadedGuildId(null);
                            setLoading(true);
                            setLoadAttempt(attempt => attempt + 1);
                        }}
                    >
                        Erneut versuchen
                    </Button>
                </CardContent>
            </Card>
        );
    }

    return (
        <div className="max-w-4xl space-y-6">
            <Card className="glass overflow-hidden rounded-[2rem] border-white/10 shadow-2xl">
                <CardHeader className="px-8 pt-8">
                    <div className="flex items-center gap-3">
                        <div className="rounded-2xl bg-primary/10 p-2.5 text-primary">
                            <BadgeCheck className="h-6 w-6" />
                        </div>
                        <div>
                            <CardTitle className="text-2xl font-bold text-white">Roblox-Verifizierung</CardTitle>
                            <CardDescription className="mt-1 text-muted-foreground">
                                Mitglieder verwenden immer denselben Roblox-Button. Eine Gruppenprüfung wird nur aktiv, wenn du eine Roblox-Gruppen-ID einrichtest.
                            </CardDescription>
                        </div>
                    </div>
                </CardHeader>
                <CardContent className="space-y-8 px-8 pb-8 pt-6">
                    <div className="space-y-2">
                        <Label htmlFor="roblox-group-id" className="text-white/90">Roblox-Gruppen-ID</Label>
                        <Input
                            id="roblox-group-id"
                            inputMode="numeric"
                            value={settings.group_id}
                            onChange={event => setSettings(current => ({ ...current, group_id: event.target.value.replace(/\D/g, "") }))}
                            placeholder="z. B. 1234567"
                            className="border-white/10 bg-white/5 text-white"
                        />
                        <p className="text-xs text-white/45">
                            Optional: Ohne Gruppen-ID wird nur das Roblox-Konto verifiziert. Mit Gruppen-ID prüft derselbe Roblox-Button zusätzlich die Mitgliedschaft und den Rang; Rangzuordnungen können Discord-Rollen vergeben.
                        </p>
                    </div>

                    <div className="space-y-2">
                        <Label htmlFor="roblox-account-role" className="text-white/90">Allgemeine Verifizierungsrolle</Label>
                        <select
                            id="roblox-account-role"
                            value={settings.account_role_id}
                            onChange={event => setSettings(current => ({
                                ...current,
                                account_role_id: event.target.value,
                            }))}
                            className="h-10 w-full rounded-md border border-white/10 bg-[#111217] px-3 text-sm text-white"
                        >
                            <option value="">Keine Rolle vergeben</option>
                            {roles.map(role => (
                                <option key={role.id} value={role.id}>{role.name}</option>
                            ))}
                        </select>
                        <p className="text-xs text-white/45">
                            Diese Rolle wird bei jeder erfolgreichen Roblox-Verifizierung vergeben – auch wenn keine Gruppen-ID eingerichtet ist.
                        </p>
                    </div>

                    <div className="space-y-4">
                        <div className="flex flex-wrap items-center justify-between gap-3">
                            <div>
                                <h3 className="font-semibold text-white">Rang-zu-Rolle</h3>
                                <p className="mt-1 text-xs text-white/45">Nur der exakt passende Roblox-Rang erhält die ausgewählte Discord-Rolle.</p>
                            </div>
                            <Button
                                type="button"
                                variant="outline"
                                className="border-white/10 bg-white/5 text-white hover:bg-white/10"
                                onClick={() => setSettings(current => ({
                                    ...current,
                                    mappings: [...current.mappings, { rank: "", role_id: "" }],
                                }))}
                                disabled={settings.mappings.length >= 100}
                            >
                                <Plus className="mr-2 h-4 w-4" /> Rang hinzufügen
                            </Button>
                        </div>

                        {settings.mappings.length === 0 ? (
                            <div className="rounded-2xl border border-dashed border-white/10 px-5 py-8 text-center text-sm text-white/45">
                                Noch keine Discord-Rollen zugeordnet.
                            </div>
                        ) : (
                            <div className="space-y-3">
                                {settings.mappings.map((mapping, index) => (
                                    <div key={index} className="grid gap-3 rounded-2xl border border-white/10 bg-white/[0.03] p-4 sm:grid-cols-[minmax(120px,0.7fr)_minmax(0,1.3fr)_auto] sm:items-end">
                                        <div className="space-y-2">
                                            <Label htmlFor={`roblox-rank-${index}`} className="text-xs text-white/65">Roblox-Rang (1–255)</Label>
                                            <Input
                                                id={`roblox-rank-${index}`}
                                                type="number"
                                                min={1}
                                                max={255}
                                                step={1}
                                                value={mapping.rank}
                                                onChange={event => setSettings(current => ({
                                                    ...current,
                                                    mappings: current.mappings.map((item, itemIndex) => itemIndex === index
                                                        ? { ...item, rank: event.target.value }
                                                        : item),
                                                }))}
                                                className="border-white/10 bg-white/5 text-white"
                                            />
                                        </div>
                                        <div className="space-y-2">
                                            <Label htmlFor={`roblox-role-${index}`} className="text-xs text-white/65">Discord-Rolle</Label>
                                            <select
                                                id={`roblox-role-${index}`}
                                                value={mapping.role_id}
                                                onChange={event => setSettings(current => ({
                                                    ...current,
                                                    mappings: current.mappings.map((item, itemIndex) => itemIndex === index
                                                        ? { ...item, role_id: event.target.value }
                                                        : item),
                                                }))}
                                                className="h-10 w-full rounded-md border border-white/10 bg-[#111217] px-3 text-sm text-white"
                                            >
                                                <option value="">Rolle auswählen…</option>
                                                {roles.map(role => (
                                                    <option key={role.id} value={role.id}>{role.name}</option>
                                                ))}
                                            </select>
                                        </div>
                                        <Button
                                            type="button"
                                            variant="ghost"
                                            size="icon"
                                            aria-label="Rangzuordnung entfernen"
                                            className="text-white/50 hover:bg-red-500/10 hover:text-red-400"
                                            onClick={() => setSettings(current => ({
                                                ...current,
                                                mappings: current.mappings.filter((_, itemIndex) => itemIndex !== index),
                                            }))}
                                        >
                                            <Trash2 className="h-4 w-4" />
                                        </Button>
                                    </div>
                                ))}
                            </div>
                        )}
                    </div>

                    <div className="rounded-2xl border border-primary/20 bg-primary/[0.06] p-4 text-sm leading-relaxed text-white/65">
                        In der Roblox-OAuth-App muss als Redirect-URI exakt{" "}
                        <code className="break-all rounded bg-black/30 px-1.5 py-0.5 text-xs text-white">
                            {window.location.origin}/v1/public/roblox/callback
                        </code>{" "}
                        eingetragen sein. Der Bot braucht außerdem „Rollen verwalten“ und muss in der Rollenliste über allen zugewiesenen Rollen stehen.
                    </div>

                    <Button
                        onClick={saveSettings}
                        disabled={saving}
                        className="h-12 w-full rounded-2xl bg-primary font-bold text-white hover:bg-primary/90"
                    >
                        {saving ? (
                            <span className="flex items-center gap-2">
                                <span className="h-4 w-4 animate-spin rounded-full border-2 border-white/30 border-t-white" />
                                Speichere…
                            </span>
                        ) : (
                            <span className="flex items-center gap-2"><Save className="h-4 w-4" /> Einstellungen speichern</span>
                        )}
                    </Button>

                    <div className="space-y-4 rounded-2xl border border-white/10 bg-white/[0.03] p-5">
                        <div>
                            <h3 className="font-semibold text-white">Panel auf dem Server veröffentlichen</h3>
                            <p className="mt-1 text-xs text-white/45">
                                Veröffentlicht ein einzelnes Roblox-Verifizierungs-Panel mit einem Button. Eine Gruppenprüfung erfolgt nur, wenn oben eine Gruppen-ID gespeichert ist.
                            </p>
                        </div>
                        <div className="flex flex-col gap-3 sm:flex-row">
                            <select
                                aria-label="Textkanal für das Roblox-Panel"
                                value={panelChannelId}
                                onChange={event => setSelectedPanelChannelId(event.target.value)}
                                className="h-11 min-w-0 flex-1 rounded-xl border border-white/10 bg-[#111217] px-3 text-sm text-white"
                            >
                                <option value="">Textkanal auswählen…</option>
                                {channels.map(channel => (
                                    <option key={channel.id} value={channel.id}>#{channel.name}</option>
                                ))}
                            </select>
                            <Button
                                type="button"
                                onClick={publishPanel}
                                disabled={publishingPanel || !panelChannelId}
                                className="h-11 rounded-xl bg-primary px-5 font-bold text-white hover:bg-primary/90"
                            >
                                {publishingPanel ? (
                                    <span className="flex items-center gap-2">
                                        <span className="h-4 w-4 animate-spin rounded-full border-2 border-white/30 border-t-white" />
                                        Veröffentliche…
                                    </span>
                                ) : (
                                    <span className="flex items-center gap-2"><Send className="h-4 w-4" /> Panel senden</span>
                                )}
                            </Button>
                        </div>
                    </div>
                </CardContent>
            </Card>
        </div>
    );
}
