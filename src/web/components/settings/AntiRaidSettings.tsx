import { useEffect, useState } from "react";
import { AlertTriangle, Save, ShieldAlert } from "lucide-react";
import { toast } from "sonner";
import { useAuth } from "../core/AuthProvider";
import { API_URL } from "../../lib/api";
import { Button } from "../ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "../ui/card";
import { Input } from "../ui/input";
import { Label } from "../ui/label";
import { Switch } from "../ui/switch";

type Channel = { id: string; name: string };
type AntiRaidSettings = {
  enabled: boolean;
  join_threshold: number;
  join_window_seconds: number;
  min_account_age_days: number;
  timeout_seconds: number;
  log_channel_id: string;
};

const defaults: AntiRaidSettings = {
  enabled: false,
  join_threshold: 8,
  join_window_seconds: 10,
  min_account_age_days: 7,
  timeout_seconds: 0,
  log_channel_id: "",
};

export default function AntiRaidSettingsPage({ guildId }: { guildId: string }) {
  const { token } = useAuth();
  const [settings, setSettings] = useState(defaults);
  const [channels, setChannels] = useState<Channel[]>([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    let active = true;
    setLoading(true);
    const headers = { Authorization: `Bearer ${token}` };
    Promise.all([
      fetch(`${API_URL}/dashboard/anti-raid/${guildId}`, { headers }).then(async response => {
        const result = await response.json();
        if (!response.ok || !result.success) throw new Error(result.detail || "Anti-Raid-Einstellungen konnten nicht geladen werden.");
        return result.data;
      }),
      fetch(`${API_URL}/dashboard/guilds/${guildId}/channels`, { headers }).then(async response => {
        const result = await response.json();
        if (!response.ok) throw new Error(result.detail || "Kanäle konnten nicht geladen werden.");
        return result.channels || [];
      }),
    ])
      .then(([data, channelList]) => {
        if (!active) return;
        setSettings({
          enabled: Boolean(data.enabled),
          join_threshold: data.join_threshold ?? defaults.join_threshold,
          join_window_seconds: data.join_window_seconds ?? defaults.join_window_seconds,
          min_account_age_days: data.min_account_age_days ?? defaults.min_account_age_days,
          timeout_seconds: data.timeout_seconds ?? defaults.timeout_seconds,
          log_channel_id: data.log_channel_id || "",
        });
        setChannels(channelList);
      })
      .catch(error => {
        if (active) toast.error(error instanceof Error ? error.message : "Anti-Raid konnte nicht geladen werden.");
      })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [guildId, token]);

  const save = async () => {
    setSaving(true);
    try {
      const response = await fetch(`${API_URL}/dashboard/anti-raid/${guildId}`, {
        method: "PUT",
        headers: { Authorization: `Bearer ${token}`, "Content-Type": "application/json" },
        body: JSON.stringify(settings),
      });
      const result = await response.json();
      if (!response.ok || !result.success) throw new Error(result.detail || "Anti-Raid konnte nicht gespeichert werden.");
      toast.success("Anti-Raid-Einstellungen gespeichert.");
    } catch (error) {
      toast.error(error instanceof Error ? error.message : "Anti-Raid konnte nicht gespeichert werden.");
    } finally {
      setSaving(false);
    }
  };

  if (loading) return <div className="h-96 max-w-4xl animate-pulse rounded-3xl bg-white/5" />;

  return (
    <Card className="glass max-w-4xl overflow-hidden rounded-[2rem] border-white/10">
      <CardHeader className="px-8 pt-8">
        <div className="flex items-center justify-between gap-5">
          <div>
            <CardTitle className="flex items-center gap-3 text-2xl text-white">
              <span className="rounded-2xl bg-rose-500/10 p-2.5 text-rose-300"><ShieldAlert /></span>
              Anti-Raid-Schutz
            </CardTitle>
            <CardDescription className="ml-14 mt-2">
              Erkennt ungewöhnlich viele Beitritte und schützt neue Konten während eines vermuteten Raids.
            </CardDescription>
          </div>
          <div className="flex items-center gap-3">
            <Label htmlFor="antiraid-enabled">Aktiv</Label>
            <Switch id="antiraid-enabled" checked={settings.enabled} onCheckedChange={enabled => setSettings(current => ({ ...current, enabled }))} />
          </div>
        </div>
      </CardHeader>
      <CardContent className="space-y-7 px-8 pb-8 pt-6">
        <div className="grid gap-5 md:grid-cols-2">
          <div className="space-y-2">
            <Label>Join-Grenze</Label>
            <Input type="number" min={3} max={30} value={settings.join_threshold} onChange={event => setSettings(current => ({ ...current, join_threshold: Number(event.target.value) }))} />
            <p className="text-xs text-white/40">So viele Mitglieder müssen innerhalb des Zeitfensters beitreten.</p>
          </div>
          <div className="space-y-2">
            <Label>Zeitfenster (Sekunden)</Label>
            <Input type="number" min={5} max={60} value={settings.join_window_seconds} onChange={event => setSettings(current => ({ ...current, join_window_seconds: Number(event.target.value) }))} />
            <p className="text-xs text-white/40">Ein erkannter Raid bleibt anschließend fünf Minuten aktiv.</p>
          </div>
          <div className="space-y-2">
            <Label>Mindestalter verdächtiger Konten (Tage)</Label>
            <Input type="number" min={0} max={90} value={settings.min_account_age_days} onChange={event => setSettings(current => ({ ...current, min_account_age_days: Number(event.target.value) }))} />
            <p className="text-xs text-white/40">Konten jünger als dieser Wert gelten während des Raids als verdächtig. 0 schaltet den Altersfilter aus.</p>
          </div>
          <div className="space-y-2">
            <Label>Aktion bei verdächtigen Konten</Label>
            <select value={settings.timeout_seconds} onChange={event => setSettings(current => ({ ...current, timeout_seconds: Number(event.target.value) }))} className="h-10 w-full rounded-md border border-white/10 bg-black/20 px-3 text-sm text-white">
              <option value={0} className="bg-[#11141c]">Nur melden</option>
              <option value={60} className="bg-[#11141c]">Timeout: 1 Minute</option>
              <option value={300} className="bg-[#11141c]">Timeout: 5 Minuten</option>
              <option value={600} className="bg-[#11141c]">Timeout: 10 Minuten</option>
              <option value={1800} className="bg-[#11141c]">Timeout: 30 Minuten</option>
            </select>
            <p className="text-xs text-white/40">Es werden keine Mitglieder automatisch gebannt.</p>
          </div>
          <div className="space-y-2 md:col-span-2">
            <Label>Anti-Raid-Log-Kanal</Label>
            <select value={settings.log_channel_id} onChange={event => setSettings(current => ({ ...current, log_channel_id: event.target.value }))} className="h-10 w-full rounded-md border border-white/10 bg-black/20 px-3 text-sm text-white">
              <option value="" className="bg-[#11141c]">Kanal auswählen...</option>
              {channels.map(channel => <option key={channel.id} value={channel.id} className="bg-[#11141c]">#{channel.name}</option>)}
            </select>
          </div>
        </div>
        <div className="flex items-start gap-3 rounded-2xl border border-amber-400/15 bg-amber-400/[0.04] p-4 text-xs leading-relaxed text-amber-100/70">
          <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-300" />
          <p>Standardmäßig protokolliert Anti-Raid nur den Beitrittsansturm. Wenn du einen Timeout auswählst, trifft er während eines Raids nur Konten unter dem festgelegten Mindestalter.</p>
        </div>
        <Button onClick={save} disabled={saving} className="bg-primary text-white">
          <Save className="mr-2 h-4 w-4" />{saving ? "Speichert..." : "Anti-Raid speichern"}
        </Button>
      </CardContent>
    </Card>
  );
}
