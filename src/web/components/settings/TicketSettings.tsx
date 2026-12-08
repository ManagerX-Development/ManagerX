import { type ReactNode, useEffect, useState } from "react";
import { ImagePlus, Save, Ticket, Trash2, Upload } from "lucide-react";
import { toast } from "sonner";
import { API_URL } from "../../lib/api";
import { Button } from "../ui/button";
import { Input } from "../ui/input";
import { Label } from "../ui/label";
import { SearchableSelect } from "../ui/SearchableSelect";

type GuildOption = {
    id: string;
    name: string;
    color?: string;
};

type TicketSettingsData = {
    configured: boolean;
    parent_category_id: string;
    support_role_id: string;
    log_channel_id: string;
    max_open_per_user: number;
    reminder_after_hours: number;
    panel_title: string;
    panel_description: string;
    panel_color: string;
    banner_url: string;
};

type TicketSettingsProps = {
    guildId: string;
    token: string | null;
    categories: GuildOption[];
    roles: GuildOption[];
    channels: GuildOption[];
};

const emptySettings: TicketSettingsData = {
    configured: false,
    parent_category_id: "",
    support_role_id: "",
    log_channel_id: "",
    max_open_per_user: 1,
    reminder_after_hours: 0,
    panel_title: "Support-Ticket",
    panel_description: "Erstelle über den Button ein privates Ticket. Wähle anschließend den passenden Bereich aus.",
    panel_color: "#5865F2",
    banner_url: "",
};

const getApiError = async (response: Response) => {
    const body = await response.json().catch(() => ({}));
    return typeof body.detail === "string" ? body.detail : `Anfrage fehlgeschlagen (HTTP ${response.status}).`;
};

const publicAssetUrl = (url: string) => {
    const baseUrl = API_URL.replace(/\/v1\/?$/, "");
    return `${baseUrl}${url}`;
};

export default function TicketSettings({
    guildId,
    token,
    categories,
    roles,
    channels,
}: TicketSettingsProps) {
    const [settings, setSettings] = useState<TicketSettingsData>(emptySettings);
    const [loadedGuildId, setLoadedGuildId] = useState("");
    const [saving, setSaving] = useState(false);
    const [uploading, setUploading] = useState(false);

    useEffect(() => {
        if (!token || !guildId) return;

        let cancelled = false;
        fetch(`${API_URL}/dashboard/tickets/${guildId}`, {
            headers: { Authorization: `Bearer ${token}` },
        })
            .then(async response => {
                if (!response.ok) throw new Error(await getApiError(response));
                return response.json();
            })
            .then(result => {
                if (!cancelled) {
                    setSettings({ ...emptySettings, ...result.data });
                }
            })
            .catch(error => {
                if (!cancelled) {
                    setSettings(emptySettings);
                    toast.error(error instanceof Error ? error.message : "Ticket-Einstellungen konnten nicht geladen werden.");
                }
            })
            .finally(() => {
                if (!cancelled) setLoadedGuildId(guildId);
            });

        return () => {
            cancelled = true;
        };
    }, [guildId, token]);

    const loading = !token || loadedGuildId !== guildId;

    const update = <K extends keyof TicketSettingsData>(key: K, value: TicketSettingsData[K]) => {
        setSettings(current => ({ ...current, [key]: value }));
    };

    const save = async () => {
        if (!token) {
            toast.error("Du bist nicht angemeldet.");
            return;
        }
        setSaving(true);
        try {
            const response = await fetch(`${API_URL}/dashboard/tickets/${guildId}`, {
                method: "POST",
                headers: {
                    Authorization: `Bearer ${token}`,
                    "Content-Type": "application/json",
                },
                body: JSON.stringify(settings),
            });
            if (!response.ok) throw new Error(await getApiError(response));
            const result = await response.json();
            setSettings({ ...emptySettings, ...result.data });
            toast.success("Ticket-Einstellungen gespeichert.");
        } catch (error) {
            toast.error(error instanceof Error ? error.message : "Ticket-Einstellungen konnten nicht gespeichert werden.");
        } finally {
            setSaving(false);
        }
    };

    const uploadBanner = async (file?: File) => {
        if (!file || !token) return;
        setUploading(true);
        try {
            const formData = new FormData();
            formData.append("file", file);
            const response = await fetch(`${API_URL}/dashboard/tickets/${guildId}/banner`, {
                method: "POST",
                headers: { Authorization: `Bearer ${token}` },
                body: formData,
            });
            if (!response.ok) throw new Error(await getApiError(response));
            const result = await response.json();
            update("banner_url", result.url);
            toast.success("Ticket-Banner hochgeladen. Speichere die Einstellungen, um es zu übernehmen.");
        } catch (error) {
            toast.error(error instanceof Error ? error.message : "Das Banner konnte nicht hochgeladen werden.");
        } finally {
            setUploading(false);
        }
    };

    if (loading) {
        return (
            <div className="flex items-center justify-center py-24">
                <div className="h-9 w-9 animate-spin rounded-full border-2 border-primary/20 border-t-primary" />
            </div>
        );
    }

    return (
        <div className="max-w-5xl space-y-6">
            <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
                <div>
                    <h2 className="text-2xl font-black tracking-tight text-white">Ticket-System</h2>
                    <p className="mt-1 text-sm text-white/40">Konfiguriere Ticketkanäle und gestalte das öffentliche Support-Panel.</p>
                </div>
                <Button onClick={save} disabled={saving} className="gap-2">
                    <Save className="h-4 w-4" />
                    {saving ? "Speichert..." : "Einstellungen speichern"}
                </Button>
            </div>

            <div className="grid gap-6 xl:grid-cols-[1.15fr_0.85fr]">
                <div className="space-y-6">
                    <section className="space-y-6 rounded-3xl border border-white/[0.07] bg-white/[0.03] p-6 md:p-7">
                        <div>
                            <h3 className="font-bold text-white">Ticket-Verwaltung</h3>
                            <p className="mt-1 text-xs text-white/35">Wähle die Discord-Bereiche für neue Tickets und Protokolle.</p>
                        </div>
                        <div className="grid gap-5">
                            <Field label="Kategorie für neue Tickets">
                                <SearchableSelect
                                    options={categories}
                                    value={settings.parent_category_id}
                                    onChange={value => update("parent_category_id", value)}
                                    type="category"
                                    placeholder="Discord-Kategorie auswählen"
                                />
                            </Field>
                            <Field label="Support-Rolle">
                                <SearchableSelect
                                    options={roles}
                                    value={settings.support_role_id}
                                    onChange={value => update("support_role_id", value)}
                                    type="role"
                                    placeholder="Support-Rolle auswählen"
                                />
                            </Field>
                            <Field label="Log-Kanal">
                                <SearchableSelect
                                    options={channels}
                                    value={settings.log_channel_id}
                                    onChange={value => update("log_channel_id", value)}
                                    type="channel"
                                    placeholder="Textkanal auswählen"
                                />
                            </Field>
                            <div className="grid gap-5 sm:grid-cols-2">
                                <Field label="Offene Tickets pro Person">
                                    <Input
                                        type="number"
                                        min={1}
                                        max={25}
                                        value={settings.max_open_per_user}
                                        onChange={event => update("max_open_per_user", Number(event.target.value))}
                                        className="border-white/10 bg-white/5 text-white"
                                    />
                                </Field>
                                <Field label="Inaktivitäts-Erinnerung (Stunden)">
                                    <Input
                                        type="number"
                                        min={0}
                                        max={168}
                                        value={settings.reminder_after_hours}
                                        onChange={event => update("reminder_after_hours", Number(event.target.value))}
                                        className="border-white/10 bg-white/5 text-white"
                                    />
                                </Field>
                            </div>
                            <p className="text-xs text-white/30">0 Stunden deaktiviert die automatische Erinnerung.</p>
                        </div>
                    </section>

                    <section className="space-y-6 rounded-3xl border border-white/[0.07] bg-white/[0.03] p-6 md:p-7">
                        <div>
                            <h3 className="font-bold text-white">Panel gestalten</h3>
                            <p className="mt-1 text-xs text-white/35">Diese Inhalte erscheinen auf dem von <code>/tickets panel</code> geposteten Panel.</p>
                        </div>
                        <div className="grid gap-5">
                            <Field label="Titel">
                                <Input
                                    value={settings.panel_title}
                                    maxLength={100}
                                    onChange={event => update("panel_title", event.target.value)}
                                    className="border-white/10 bg-white/5 text-white"
                                />
                            </Field>
                            <Field label="Beschreibung">
                                <textarea
                                    value={settings.panel_description}
                                    maxLength={2000}
                                    rows={4}
                                    onChange={event => update("panel_description", event.target.value)}
                                    className="w-full resize-y rounded-xl border border-white/10 bg-white/5 px-3 py-2 text-sm text-white outline-none focus:border-primary/50"
                                />
                            </Field>
                            <Field label="Akzentfarbe">
                                <div className="flex items-center gap-3">
                                    <input
                                        type="color"
                                        value={settings.panel_color}
                                        onChange={event => update("panel_color", event.target.value.toUpperCase())}
                                        aria-label="Panel-Akzentfarbe"
                                        className="h-11 w-14 cursor-pointer rounded-lg border border-white/10 bg-transparent p-1"
                                    />
                                    <span className="font-mono text-sm text-white/60">{settings.panel_color}</span>
                                </div>
                            </Field>
                        </div>
                    </section>
                </div>

                <section className="h-fit space-y-6 rounded-3xl border border-white/[0.07] bg-white/[0.03] p-6 md:p-7">
                    <div>
                        <h3 className="font-bold text-white">Eigenes Banner</h3>
                        <p className="mt-1 text-xs text-white/35">PNG, JPEG, WebP oder GIF · maximal 8 MB</p>
                    </div>
                    <div className="overflow-hidden rounded-2xl border border-white/10 bg-[#2b2d31]">
                        <div className="h-1" style={{ backgroundColor: settings.panel_color }} />
                        <div className="p-5">
                            <div className="flex items-center gap-2 text-sm font-bold text-white">
                                <Ticket className="h-4 w-4 text-primary" />
                                {settings.panel_title || "Support-Ticket"}
                            </div>
                            <p className="mt-2 whitespace-pre-wrap text-xs text-white/60">
                                {settings.panel_description || "Deine Panel-Beschreibung wird hier angezeigt."}
                            </p>
                            {settings.banner_url ? (
                                <img
                                    src={publicAssetUrl(settings.banner_url)}
                                    alt="Vorschau des Ticket-Banners"
                                    className="mt-4 max-h-56 w-full rounded-lg object-cover"
                                />
                            ) : (
                                <div className="mt-4 flex h-32 items-center justify-center rounded-lg border border-dashed border-white/15 text-white/25">
                                    <ImagePlus className="h-8 w-8" />
                                </div>
                            )}
                        </div>
                    </div>
                    <div className="space-y-3">
                        <Label
                            htmlFor="ticket-banner"
                            className="flex h-11 cursor-pointer items-center justify-center gap-2 rounded-xl border border-white/10 bg-white/5 text-sm font-semibold text-white hover:bg-white/10"
                        >
                            <Upload className="h-4 w-4" />
                            {uploading ? "Lädt hoch..." : "Banner hochladen"}
                        </Label>
                        <input
                            id="ticket-banner"
                            type="file"
                            accept="image/png,image/jpeg,image/webp,image/gif"
                            disabled={uploading}
                            className="sr-only"
                            onChange={event => {
                                void uploadBanner(event.target.files?.[0]);
                                event.currentTarget.value = "";
                            }}
                        />
                        {settings.banner_url && (
                            <Button
                                type="button"
                                variant="outline"
                                onClick={() => update("banner_url", "")}
                                className="w-full gap-2 border-white/10 bg-transparent text-white/70 hover:bg-white/5"
                            >
                                <Trash2 className="h-4 w-4" />
                                Banner entfernen
                            </Button>
                        )}
                        <p className="text-[11px] leading-relaxed text-white/30">
                            Hochgeladene Banner sind öffentlich über den Bildlink erreichbar und werden im Discord-Panel angezeigt, sobald du die Einstellungen speicherst.
                        </p>
                    </div>
                </section>
            </div>
        </div>
    );
}

function Field({ label, children }: { label: string; children: ReactNode }) {
    return (
        <div className="space-y-2">
            <Label className="text-xs font-semibold text-white/70">{label}</Label>
            {children}
        </div>
    );
}
