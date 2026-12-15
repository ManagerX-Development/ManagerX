import { useEffect, useState } from "react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "../ui/card";
import { Button } from "../ui/button";
import { Label } from "../ui/label";
import { Input } from "../ui/input";
import { Switch } from "../ui/switch";
import { SearchableSelect } from "../ui/SearchableSelect";
import { API_URL } from "../../lib/api";
import { toast } from "sonner";
import { Save, Plus, Trash2, AtSign, RefreshCw, Search, Check } from "lucide-react";

type Role = { id: string; name: string };
type Mapping = { role_id?: string; name?: string; source_role_id?: string; target_role_ids?: string[] };

export default function RoleFeatureSettings({ guildId, roles, feature }: { guildId: string; roles: Role[]; feature: "nametag" | "role-sync" }) {
  const isNametag = feature === "nametag";
  const [enabled, setEnabled] = useState(false);
  const [mappings, setMappings] = useState<Mapping[]>([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    let active = true;
    setLoading(true);
    fetch(`${API_URL}/dashboard/role-features/${guildId}`, { headers: { Authorization: `Bearer ${localStorage.getItem("token")}` } })
      .then(async response => {
        const data = await response.json();
        if (!response.ok || !data.success) throw new Error(data.detail || "Einstellungen konnten nicht geladen werden.");
        return data.data;
      })
      .then(data => {
        if (!active) return;
        setEnabled(Boolean(data[isNametag ? "nametag_enabled" : "role_sync_enabled"]));
        setMappings(data[isNametag ? "nametag_mappings" : "role_sync_mappings"] || []);
      })
      .catch(error => { if (active) toast.error(error instanceof Error ? error.message : "Laden fehlgeschlagen."); })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [guildId, isNametag]);

  const updateMapping = (index: number, patch: Mapping) => setMappings(current => current.map((item, i) => i === index ? { ...item, ...patch } : item));
  const save = async () => {
    setSaving(true);
    try {
      const response = await fetch(`${API_URL}/dashboard/role-features/${guildId}/${feature}`, {
        method: "PUT", headers: { "Content-Type": "application/json", Authorization: `Bearer ${localStorage.getItem("token")}` },
        body: JSON.stringify({ enabled, mappings }),
      });
      const data = await response.json();
      if (!response.ok || !data.success) throw new Error(data.detail || "Speichern fehlgeschlagen.");
      toast.success("Einstellungen gespeichert.");
    } catch (error) { toast.error(error instanceof Error ? error.message : "Speichern fehlgeschlagen."); }
    finally { setSaving(false); }
  };

  if (loading) return <div className="h-64 animate-pulse rounded-3xl bg-white/5" />;
  return <Card className="glass max-w-4xl overflow-hidden rounded-[2rem] border-white/10">
    <CardHeader className="px-8 pt-8">
      <div className="flex items-center justify-between gap-4">
        <div><CardTitle className="flex items-center gap-3 text-2xl text-white"><span className="rounded-2xl bg-primary/10 p-2.5 text-primary">{isNametag ? <AtSign /> : <RefreshCw />}</span>{isNametag ? "Nametag" : "Role Sync"}</CardTitle>
          <CardDescription className="ml-14 mt-2">{isNametag ? "Setzt den Spitznamen passend zur höchsten konfigurierten Rolle." : "Vergibt Zielrollen automatisch, solange die ausgewählte Quellrolle vorhanden ist."}</CardDescription></div>
        <div className="flex items-center gap-3"><Label htmlFor={`enabled-${feature}`}>Aktiv</Label><Switch id={`enabled-${feature}`} checked={enabled} onCheckedChange={setEnabled} /></div>
      </div>
    </CardHeader>
    <CardContent className="space-y-5 px-8 pb-8 pt-6">
      {mappings.map((mapping, index) => <div key={index} className="grid gap-4 rounded-2xl border border-white/10 bg-white/[0.025] p-5 md:grid-cols-[1fr_1fr_auto]">
        <div className="space-y-2"><Label>{isNametag ? "Rolle" : "Quellrolle"}</Label><SearchableSelect options={roles} value={isNametag ? mapping.role_id || "" : mapping.source_role_id || ""} onChange={value => updateMapping(index, isNametag ? { role_id: value } : { source_role_id: value })} placeholder="Rolle auswählen..." type="role" /></div>
        {isNametag ? <div className="space-y-2"><Label>Nametag-Vorlage</Label><Input maxLength={100} value={mapping.name || ""} onChange={event => updateMapping(index, { name: event.target.value })} placeholder="z. B. Team | {name}" /><p className="text-xs text-white/40">Mit <code className="rounded bg-white/[0.06] px-1 py-0.5 text-white/70">{"{name}"}</code> wird der Discord-Name eingesetzt. Beispiel: <span className="text-white/65">Team | Max</span></p>{mapping.name?.includes("{name}") && <p className="text-xs text-primary/90">Vorschau: {mapping.name.replace(/\{name\}/g, "Max").slice(0, 32)}</p>}</div> : <RoleMultiSelect
          roles={roles.filter(role => role.id !== mapping.source_role_id)}
          selectedIds={mapping.target_role_ids || []}
          onChange={target_role_ids => updateMapping(index, { target_role_ids })}
        />}
        <Button variant="ghost" onClick={() => setMappings(current => current.filter((_, i) => i !== index))} aria-label="Zuordnung entfernen" className="self-center text-rose-300"><Trash2 className="h-4 w-4" /></Button>
      </div>)}
      <div className="flex flex-wrap gap-3"><Button variant="outline" onClick={() => setMappings(current => [...current, isNametag ? { role_id: "", name: "" } : { source_role_id: "", target_role_ids: [] }])}><Plus className="mr-2 h-4 w-4" />Zuordnung hinzufügen</Button><Button onClick={save} disabled={saving} className="bg-primary text-white"><Save className="mr-2 h-4 w-4" />{saving ? "Speichert..." : "Einstellungen speichern"}</Button></div>
    </CardContent>
  </Card>;
}

function RoleMultiSelect({ roles, selectedIds, onChange }: { roles: Role[]; selectedIds: string[]; onChange: (ids: string[]) => void }) {
  const [query, setQuery] = useState("");
  const selected = new Set(selectedIds);
  const normalizedQuery = query.trim().toLocaleLowerCase("de");
  const filteredRoles = roles.filter(role => role.name.toLocaleLowerCase("de").includes(normalizedQuery));

  const toggleRole = (roleId: string) => {
    onChange(selected.has(roleId) ? selectedIds.filter(id => id !== roleId) : [...selectedIds, roleId]);
  };

  return (
    <div className="space-y-2">
      <div className="flex items-center justify-between gap-2">
        <Label>Zu synchronisierende Rollen</Label>
        <span className="rounded-full border border-white/[0.08] bg-white/[0.04] px-2.5 py-1 text-[11px] font-medium text-white/55">
          {selectedIds.length} ausgewählt
        </span>
      </div>
      <div className="overflow-hidden rounded-xl border border-white/[0.09] bg-[#0b0d12] focus-within:border-white/20 transition-colors">
        <div className="flex items-center gap-2.5 border-b border-white/[0.07] px-3">
          <Search className="h-4 w-4 shrink-0 text-white/35" />
          <input
            value={query}
            onChange={event => setQuery(event.target.value)}
            placeholder="Rollen durchsuchen..."
            aria-label="Rollen durchsuchen"
            className="h-10 min-w-0 flex-1 bg-transparent text-sm text-white outline-none placeholder:text-white/35"
          />
        </div>
        <div role="group" aria-label="Zu synchronisierende Rollen auswählen" className="max-h-40 overflow-y-auto p-1.5">
          {filteredRoles.length ? filteredRoles.map(role => {
            const isSelected = selected.has(role.id);
            return (
              <button
                key={role.id}
                type="button"
                aria-pressed={isSelected}
                onClick={() => toggleRole(role.id)}
                className={`flex w-full items-center gap-3 rounded-lg px-2.5 py-2 text-left text-[13px] transition-colors ${
                  isSelected ? "bg-primary/10 text-white" : "text-white/65 hover:bg-white/[0.055] hover:text-white"
                }`}
              >
                <span className={`flex h-4 w-4 shrink-0 items-center justify-center rounded-[5px] border transition-colors ${
                  isSelected ? "border-primary bg-primary text-white" : "border-white/20 bg-white/[0.025]"
                }`}>
                  {isSelected && <Check className="h-3 w-3" strokeWidth={3} />}
                </span>
                <span className="min-w-0 flex-1 truncate">{role.name}</span>
                {isSelected && <span className="text-[10px] font-medium text-primary">Ausgewählt</span>}
              </button>
            );
          }) : (
            <p className="px-3 py-5 text-center text-xs text-white/40">Keine passenden Rollen gefunden.</p>
          )}
        </div>
      </div>
      <p className="text-xs text-white/40">Wähle alle Rollen aus, die bei dieser Quellrolle vergeben werden sollen.</p>
    </div>
  );
}
