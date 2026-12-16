import { useEffect, useState } from "react";
import { CheckCircle2, Save, Send, ShieldCheck } from "lucide-react";
import { toast } from "sonner";
import { API_URL } from "../../lib/api";
import { Button } from "../ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "../ui/card";
import { Label } from "../ui/label";
import { Switch } from "../ui/switch";
import { SearchableSelect } from "../ui/SearchableSelect";

type Option = { id: string; name: string };
type Settings = {
  enabled: boolean;
  verified_role_id: string;
  pending_role_id: string;
  panel_channel_id: string;
};

export default function CaptchaVerificationSettings({
  guildId,
  roles,
  channels,
  token,
}: {
  guildId: string;
  roles: Option[];
  channels: Option[];
  token: string | null;
}) {
  const [settings, setSettings] = useState<Settings>({
    enabled: false,
    verified_role_id: "",
    pending_role_id: "",
    panel_channel_id: "",
  });
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [publishing, setPublishing] = useState(false);

  useEffect(() => {
    let active = true;
    setLoading(true);
    fetch(`${API_URL}/dashboard/verification/${guildId}`, {
      headers: { Authorization: `Bearer ${token}` },
    })
      .then(async response => {
        const result = await response.json();
        if (!response.ok || !result.success) throw new Error(result.detail || "Verifizierung konnte nicht geladen werden.");
        return result.data;
      })
      .then(data => {
        if (!active) return;
        setSettings({
          enabled: Boolean(data.enabled),
          verified_role_id: data.verified_role_id || "",
          pending_role_id: data.pending_role_id || "",
          panel_channel_id: data.panel_channel_id || "",
        });
      })
      .catch(error => {
        if (active) toast.error(error instanceof Error ? error.message : "Verifizierung konnte nicht geladen werden.");
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => { active = false; };
  }, [guildId, token]);

  const save = async () => {
    if (!token) {
      toast.error("Deine Sitzung ist abgelaufen. Bitte melde dich erneut an.");
      return;
    }
    setSaving(true);
    try {
      const response = await fetch(`${API_URL}/dashboard/verification/${guildId}`, {
        method: "PUT",
        headers: { Authorization: `Bearer ${token}`, "Content-Type": "application/json" },
        body: JSON.stringify(settings),
      });
      const result = await response.json();
      if (!response.ok || !result.success) throw new Error(result.detail || "Speichern fehlgeschlagen.");
      toast.success("Captcha-Verifizierung gespeichert.");
    } catch (error) {
      toast.error(error instanceof Error ? error.message : "Speichern fehlgeschlagen.");
    } finally {
      setSaving(false);
    }
  };

  const publishPanel = async () => {
    if (!token) {
      toast.error("Deine Sitzung ist abgelaufen. Bitte melde dich erneut an.");
      return;
    }
    setPublishing(true);
    try {
      const response = await fetch(`${API_URL}/dashboard/verification/${guildId}/panel`, {
        method: "POST",
        headers: { Authorization: `Bearer ${token}` },
      });
      const result = await response.json();
      if (!response.ok || !result.success) throw new Error(result.detail || "Panel konnte nicht veröffentlicht werden.");
      toast.success("Verifizierungs-Panel wurde veröffentlicht.");
    } catch (error) {
      toast.error(error instanceof Error ? error.message : "Panel konnte nicht veröffentlicht werden.");
    } finally {
      setPublishing(false);
    }
  };

  if (loading) return <div className="h-72 max-w-4xl animate-pulse rounded-3xl bg-white/5" />;

  return (
    <Card className="glass max-w-4xl overflow-hidden rounded-[2rem] border-white/10">
      <CardHeader className="px-8 pt-8">
        <div className="flex items-center justify-between gap-5">
          <div>
            <CardTitle className="flex items-center gap-3 text-2xl text-white">
              <span className="rounded-2xl bg-primary/10 p-2.5 text-primary"><ShieldCheck /></span>
              Captcha-Verifizierung
            </CardTitle>
            <CardDescription className="ml-14 mt-2">
              Mitglieder lösen ein kurzes Captcha, bevor sie die Verifizierungsrolle erhalten.
            </CardDescription>
          </div>
          <div className="flex items-center gap-3">
            <Label htmlFor="captcha-verification-enabled">Aktiv</Label>
            <Switch
              id="captcha-verification-enabled"
              checked={settings.enabled}
              onCheckedChange={enabled => setSettings(current => ({ ...current, enabled }))}
            />
          </div>
        </div>
      </CardHeader>
      <CardContent className="space-y-6 px-8 pb-8 pt-6">
        <div className="grid gap-5 md:grid-cols-2">
          <div className="space-y-2">
            <Label>Rolle nach erfolgreicher Verifizierung</Label>
            <SearchableSelect
              options={roles}
              value={settings.verified_role_id}
              onChange={verified_role_id => setSettings(current => ({ ...current, verified_role_id }))}
              placeholder="Verifizierungsrolle auswählen..."
              type="role"
            />
          </div>
          <div className="space-y-2">
            <Label>Rolle für neue, unverifizierte Mitglieder (optional)</Label>
            <SearchableSelect
              options={roles}
              value={settings.pending_role_id}
              onChange={pending_role_id => setSettings(current => ({ ...current, pending_role_id }))}
              placeholder="Keine Rolle auswählen..."
              type="role"
            />
          </div>
          <div className="space-y-2 md:col-span-2">
            <Label>Textkanal für das Verifizierungs-Panel</Label>
            <SearchableSelect
              options={channels}
              value={settings.panel_channel_id}
              onChange={panel_channel_id => setSettings(current => ({ ...current, panel_channel_id }))}
              placeholder="Panel-Kanal auswählen..."
              type="channel"
            />
          </div>
        </div>
        <p className="text-xs leading-relaxed text-white/45">
          Tipp: Beschränke die Kanalrechte der unverifizierten Rolle und erlaube der Verifizierungsrolle den normalen Serverzugriff.
          Nach dem Captcha wird die unverifizierte Rolle entfernt.
        </p>
        <div className="flex flex-wrap gap-3">
          <Button onClick={save} disabled={saving} className="bg-primary text-white">
            <Save className="mr-2 h-4 w-4" />{saving ? "Speichert..." : "Einstellungen speichern"}
          </Button>
          <Button onClick={publishPanel} disabled={publishing || !settings.enabled} variant="outline">
            <Send className="mr-2 h-4 w-4" />{publishing ? "Veröffentlicht..." : "Panel veröffentlichen"}
          </Button>
          {settings.enabled && <span className="inline-flex items-center gap-1.5 self-center text-xs text-emerald-300"><CheckCircle2 className="h-4 w-4" />Aktiviert</span>}
        </div>
      </CardContent>
    </Card>
  );
}
