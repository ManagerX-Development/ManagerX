import { useEffect, useMemo, useState } from "react";
import { Download, History, RefreshCw, Search } from "lucide-react";
import { API_URL } from "../../lib/api";
import { Badge } from "../ui/badge";
import { Button } from "../ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "../ui/card";
import { Input } from "../ui/input";

type AuditEntry = {
  id: string;
  action: string;
  actor_id: string | null;
  actor_name: string;
  target_id: string | null;
  target_name: string;
  reason: string | null;
  created_at: string;
  changes_before: Record<string, unknown>;
  changes_after: Record<string, unknown>;
};

function csvCell(value: unknown): string {
  let text = value == null ? "" : String(value);
  if (/^[=+\-@]/.test(text)) text = `'${text}`;
  return `"${text.replace(/"/g, '""')}"`;
}

function describeChanges(entry: AuditEntry): string {
  const changes = { vorher: entry.changes_before, nachher: entry.changes_after };
  return Object.values(changes).some(value => Object.keys(value || {}).length > 0)
    ? JSON.stringify(changes, null, 2)
    : "Keine Änderungsdetails von Discord bereitgestellt.";
}

export default function AuditLogSettings({ guildId, token }: { guildId: string; token: string }) {
  const [entries, setEntries] = useState<AuditEntry[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [query, setQuery] = useState("");
  const [refreshKey, setRefreshKey] = useState(0);

  useEffect(() => {
    let active = true;
    const load = async () => {
      setLoading(true);
      setError("");
      try {
        const response = await fetch(`${API_URL}/dashboard/guilds/${guildId}/audit-log?limit=500`, {
          headers: { Authorization: `Bearer ${token}` },
        });
        const data = await response.json();
        if (!response.ok || !data.success) {
          throw new Error(data.detail || `Audit-Log konnte nicht geladen werden (HTTP ${response.status}).`);
        }
        if (active) setEntries(data.entries || []);
      } catch (loadError) {
        if (active) {
          setEntries([]);
          setError(loadError instanceof Error ? loadError.message : "Audit-Log konnte nicht geladen werden.");
        }
      } finally {
        if (active) setLoading(false);
      }
    };
    void load();
    return () => { active = false; };
  }, [guildId, token, refreshKey]);

  const filteredEntries = useMemo(() => {
    const normalized = query.trim().toLocaleLowerCase("de");
    if (!normalized) return entries;
    return entries.filter(entry => [
      entry.action,
      entry.actor_name,
      entry.actor_id,
      entry.target_name,
      entry.target_id,
      entry.reason,
      describeChanges(entry),
    ].filter(Boolean).join(" ").toLocaleLowerCase("de").includes(normalized));
  }, [entries, query]);

  const exportCsv = () => {
    const columns = ["Zeitpunkt", "Aktion", "Ausgeführt von", "Actor-ID", "Betroffenes Ziel", "Target-ID", "Grund", "Änderungen vorher", "Änderungen nachher"];
    const rows = entries.map(entry => [
      new Date(entry.created_at).toISOString(),
      entry.action,
      entry.actor_name,
      entry.actor_id,
      entry.target_name,
      entry.target_id,
      entry.reason,
      JSON.stringify(entry.changes_before || {}),
      JSON.stringify(entry.changes_after || {}),
    ]);
    const csv = `\uFEFF${[columns, ...rows].map(row => row.map(csvCell).join(";")).join("\r\n")}`;
    const url = URL.createObjectURL(new Blob([csv], { type: "text/csv;charset=utf-8" }));
    const link = document.createElement("a");
    link.href = url;
    link.download = `managerx-auditlog-${guildId}.csv`;
    link.click();
    URL.revokeObjectURL(url);
  };

  return (
    <Card className="glass max-w-6xl overflow-hidden rounded-[2rem] border-white/10">
      <CardHeader className="px-6 pt-7 sm:px-8">
        <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
          <div>
            <CardTitle className="flex items-center gap-3 text-2xl text-white">
              <span className="rounded-2xl bg-primary/10 p-3 text-primary"><History className="h-5 w-5" /></span>
              Discord-Auditlog
            </CardTitle>
            <CardDescription className="mt-2 text-white/50">
              Die letzten bis zu 500 Aktionen dieses Servers, direkt aus dem Discord-Auditlog.
            </CardDescription>
          </div>
          <div className="flex flex-wrap gap-2">
            <Button variant="outline" onClick={() => setRefreshKey(value => value + 1)} disabled={loading}>
              <RefreshCw className={`mr-2 h-4 w-4 ${loading ? "animate-spin" : ""}`} />Aktualisieren
            </Button>
            <Button onClick={exportCsv} disabled={loading || entries.length === 0}>
              <Download className="mr-2 h-4 w-4" />CSV exportieren
            </Button>
          </div>
        </div>
        <div className="mt-5 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div className="relative w-full sm:max-w-sm">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-white/35" />
            <Input value={query} onChange={event => setQuery(event.target.value)} placeholder="Aktionen durchsuchen …" className="border-white/10 bg-white/[0.03] pl-9 text-white placeholder:text-white/30" />
          </div>
          <Badge variant="outline" className="w-fit border-white/10 bg-white/[0.04] text-white/60">
            {loading ? "Lädt …" : `${filteredEntries.length} von ${entries.length} Einträgen`}
          </Badge>
        </div>
      </CardHeader>
      <CardContent className="px-0 pb-0">
        {error && (
          <div className="mx-6 mb-4 rounded-xl border border-rose-400/20 bg-rose-400/[0.06] px-4 py-3 text-sm text-rose-200 sm:mx-8">
            {error}
          </div>
        )}
        <div className="max-h-[68vh] overflow-auto border-t border-white/[0.07]">
          <table className="w-full min-w-[900px] border-collapse text-left text-sm">
            <thead className="sticky top-0 z-10 bg-[#11141c] text-[11px] uppercase tracking-wider text-white/40">
              <tr>
                <th className="px-5 py-3 font-semibold">Zeitpunkt</th>
                <th className="px-5 py-3 font-semibold">Aktion</th>
                <th className="px-5 py-3 font-semibold">Ausgeführt von</th>
                <th className="px-5 py-3 font-semibold">Ziel</th>
                <th className="px-5 py-3 font-semibold">Grund / Änderungen</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-white/[0.06] text-white/75">
              {filteredEntries.map(entry => (
                <tr key={entry.id} className="align-top hover:bg-white/[0.025]">
                  <td className="whitespace-nowrap px-5 py-3 text-xs text-white/50">{new Date(entry.created_at).toLocaleString("de-DE")}</td>
                  <td className="px-5 py-3 font-medium">{entry.action}</td>
                  <td className="px-5 py-3">
                    <div>{entry.actor_name}</div>
                    {entry.actor_id && <div className="mt-0.5 text-[10px] text-white/35">{entry.actor_id}</div>}
                  </td>
                  <td className="px-5 py-3">
                    <div>{entry.target_name}</div>
                    {entry.target_id && <div className="mt-0.5 text-[10px] text-white/35">{entry.target_id}</div>}
                  </td>
                  <td className="max-w-[360px] px-5 py-3">
                    <div className="break-words text-white/55">{entry.reason || "—"}</div>
                    {(Object.keys(entry.changes_before || {}).length > 0 || Object.keys(entry.changes_after || {}).length > 0) && (
                      <details className="mt-2 text-xs text-white/45">
                        <summary className="cursor-pointer select-none hover:text-white/75">Änderungen anzeigen</summary>
                        <pre className="mt-2 max-h-48 overflow-auto whitespace-pre-wrap rounded-lg bg-black/20 p-3">{describeChanges(entry)}</pre>
                      </details>
                    )}
                  </td>
                </tr>
              ))}
              {!loading && filteredEntries.length === 0 && (
                <tr><td colSpan={5} className="px-5 py-12 text-center text-sm text-white/35">{error ? "Auditlog konnte nicht geladen werden." : "Keine passenden Auditlog-Einträge gefunden."}</td></tr>
              )}
            </tbody>
          </table>
        </div>
      </CardContent>
    </Card>
  );
}
