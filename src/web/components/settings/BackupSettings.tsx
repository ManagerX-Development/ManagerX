import { useCallback, useEffect, useState, type FormEvent } from "react";
import {
    Archive,
    Clock3,
    Database,
    Loader2,
    Plus,
    RotateCcw,
    ShieldAlert,
    Trash2,
} from "lucide-react";
import { toast } from "sonner";
import { useAuth } from "../core/AuthProvider";
import { API_URL } from "../../lib/api";
import { Button } from "../ui/button";
import { Input } from "../ui/input";
import { Label } from "../ui/label";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "../ui/card";
import {
    AlertDialog,
    AlertDialogCancel,
    AlertDialogContent,
    AlertDialogDescription,
    AlertDialogFooter,
    AlertDialogHeader,
    AlertDialogTitle,
} from "../ui/alert-dialog";

interface GuildBackup {
    id: number;
    name: string;
    created_by: number;
    role_count: number;
    channel_count: number;
    created_at: string;
}

interface BackupSettingsProps {
    guildId: string;
}

async function readResponse(response: Response) {
    const data = await response.json();
    if (!response.ok) {
        throw new Error(data.detail || `Anfrage fehlgeschlagen (${response.status})`);
    }
    return data;
}

export default function BackupSettings({ guildId }: BackupSettingsProps) {
    const { token } = useAuth();
    const [backups, setBackups] = useState<GuildBackup[]>([]);
    const [name, setName] = useState("");
    const [loading, setLoading] = useState(true);
    const [operation, setOperation] = useState<string | null>(null);
    const [restoreTarget, setRestoreTarget] = useState<GuildBackup | null>(null);
    const [confirmation, setConfirmation] = useState("");

    const loadBackups = useCallback(async () => {
        if (!token || !guildId) {
            setBackups([]);
            setLoading(false);
            return;
        }

        setLoading(true);
        try {
            const response = await fetch(`${API_URL}/dashboard/guilds/${guildId}/backups`, {
                headers: { Authorization: `Bearer ${token}` },
            });
            const data = await readResponse(response);
            setBackups(data.data || []);
        } catch (error) {
            toast.error(error instanceof Error ? error.message : "Backups konnten nicht geladen werden.");
        } finally {
            setLoading(false);
        }
    }, [guildId, token]);

    useEffect(() => {
        void loadBackups();
    }, [loadBackups]);

    const createBackup = async (event: FormEvent<HTMLFormElement>) => {
        event.preventDefault();
        const backupName = name.trim();
        if (!backupName) {
            toast.error("Bitte gib einen Namen für das Backup ein.");
            return;
        }

        setOperation("create");
        try {
            const response = await fetch(`${API_URL}/dashboard/guilds/${guildId}/backups`, {
                method: "POST",
                headers: {
                    Authorization: `Bearer ${token}`,
                    "Content-Type": "application/json",
                },
                body: JSON.stringify({ name: backupName }),
            });
            const data = await readResponse(response);
            toast.success(`Backup „${data.data.name}“ erstellt.`);
            setName("");
            await loadBackups();
        } catch (error) {
            toast.error(error instanceof Error ? error.message : "Backup konnte nicht erstellt werden.");
        } finally {
            setOperation(null);
        }
    };

    const restoreBackup = async () => {
        if (!restoreTarget || confirmation !== "WIEDERHERSTELLEN") return;

        setOperation(`restore-${restoreTarget.id}`);
        try {
            const response = await fetch(
                `${API_URL}/dashboard/guilds/${guildId}/backups/${restoreTarget.id}/restore`,
                {
                    method: "POST",
                    headers: {
                        Authorization: `Bearer ${token}`,
                        "Content-Type": "application/json",
                    },
                    body: JSON.stringify({ confirm_guild_replacement: true }),
                },
            );
            const data = await readResponse(response);
            const result = data.data;
            toast.success(
                `Wiederherstellung abgeschlossen: ${result.deleted_channels} Kanäle ersetzt, `
                + `${result.channels_created} Kanäle neu erstellt.`,
            );
            setRestoreTarget(null);
            setConfirmation("");
            await loadBackups();
        } catch (error) {
            toast.error(error instanceof Error ? error.message : "Wiederherstellung fehlgeschlagen.");
        } finally {
            setOperation(null);
        }
    };

    const deleteBackup = async (backup: GuildBackup) => {
        if (!window.confirm(`Backup „${backup.name}“ wirklich dauerhaft löschen?`)) return;

        setOperation(`delete-${backup.id}`);
        try {
            const response = await fetch(
                `${API_URL}/dashboard/guilds/${guildId}/backups/${backup.id}`,
                {
                    method: "DELETE",
                    headers: { Authorization: `Bearer ${token}` },
                },
            );
            await readResponse(response);
            toast.success("Backup gelöscht.");
            await loadBackups();
        } catch (error) {
            toast.error(error instanceof Error ? error.message : "Backup konnte nicht gelöscht werden.");
        } finally {
            setOperation(null);
        }
    };

    return (
        <div className="max-w-4xl space-y-6">
            <Card className="glass overflow-hidden rounded-[2rem] border-white/5 bg-white/[0.02] shadow-2xl">
                <CardHeader className="border-b border-white/5 bg-white/[0.01] px-8 py-8">
                    <CardTitle className="flex items-center gap-3 text-2xl font-bold text-white">
                        <Archive className="h-7 w-7 text-primary" />
                        Server-Backups
                    </CardTitle>
                    <CardDescription className="mt-2 text-sm text-white/50">
                        Sichere Rollen, Kanäle und Berechtigungen in MariaDB und stelle die
                        Serverstruktur nach einem Nuke wieder her.
                    </CardDescription>
                </CardHeader>
                <CardContent className="space-y-8 p-8">
                    <form onSubmit={createBackup} className="flex flex-col gap-3 sm:flex-row sm:items-end">
                        <div className="flex-1 space-y-2">
                            <Label htmlFor="backup-name" className="text-xs font-bold uppercase tracking-wider text-white/60">
                                Neues Backup
                            </Label>
                            <Input
                                id="backup-name"
                                value={name}
                                onChange={event => setName(event.target.value)}
                                maxLength={80}
                                placeholder="z. B. Vor dem Event"
                                className="h-11 border-white/10 bg-black/20 text-white"
                                disabled={operation !== null}
                            />
                        </div>
                        <Button type="submit" disabled={operation !== null || !name.trim()} className="h-11 gap-2">
                            {operation === "create" ? (
                                <Loader2 className="h-4 w-4 animate-spin" />
                            ) : (
                                <Plus className="h-4 w-4" />
                            )}
                            Backup erstellen
                        </Button>
                    </form>

                    <div className="rounded-2xl border border-red-500/20 bg-red-500/[0.06] p-4">
                        <div className="flex gap-3">
                            <ShieldAlert className="mt-0.5 h-5 w-5 shrink-0 text-red-400" />
                            <p className="text-sm leading-relaxed text-red-100/80">
                                Beim Wiederherstellen werden alle aktuellen Serverkanäle und Kategorien
                                gelöscht. Rollen werden aus dem Backup ergänzt. Der Vorgang lässt sich
                                nicht rückgängig machen.
                            </p>
                        </div>
                    </div>

                    <section className="space-y-4">
                        <div className="flex items-center justify-between">
                            <h3 className="font-bold text-white">Gespeicherte Backups</h3>
                            <Button
                                type="button"
                                variant="ghost"
                                size="sm"
                                onClick={() => void loadBackups()}
                                disabled={loading || operation !== null}
                                className="gap-2 text-white/60"
                            >
                                {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : <RotateCcw className="h-4 w-4" />}
                                Aktualisieren
                            </Button>
                        </div>

                        {loading ? (
                            <div className="flex items-center justify-center gap-2 py-12 text-sm text-white/40">
                                <Loader2 className="h-4 w-4 animate-spin" /> Backups werden geladen…
                            </div>
                        ) : backups.length === 0 ? (
                            <div className="rounded-2xl border border-dashed border-white/10 py-12 text-center">
                                <Database className="mx-auto mb-3 h-8 w-8 text-white/20" />
                                <p className="text-sm text-white/50">Für diesen Server gibt es noch keine Backups.</p>
                            </div>
                        ) : (
                            <div className="space-y-3">
                                {backups.map(backup => (
                                    <div
                                        key={backup.id}
                                        className="flex flex-col gap-4 rounded-2xl border border-white/10 bg-white/[0.025] p-5 sm:flex-row sm:items-center sm:justify-between"
                                    >
                                        <div className="min-w-0">
                                            <h4 className="truncate font-bold text-white">
                                                {backup.name}
                                                <span className="ml-2 text-xs font-medium text-white/35">#{backup.id}</span>
                                            </h4>
                                            <div className="mt-2 flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-white/45">
                                                <span>{backup.role_count} Rollen</span>
                                                <span>{backup.channel_count} Kanäle</span>
                                                <span className="inline-flex items-center gap-1">
                                                    <Clock3 className="h-3.5 w-3.5" />
                                                    {new Date(backup.created_at).toLocaleString()}
                                                </span>
                                            </div>
                                        </div>
                                        <div className="flex shrink-0 items-center gap-2">
                                            <Button
                                                type="button"
                                                variant="outline"
                                                className="gap-2 border-white/10 bg-white/[0.03]"
                                                onClick={() => {
                                                    setRestoreTarget(backup);
                                                    setConfirmation("");
                                                }}
                                                disabled={operation !== null}
                                            >
                                                <RotateCcw className="h-4 w-4" />
                                                Wiederherstellen
                                            </Button>
                                            <Button
                                                type="button"
                                                variant="ghost"
                                                size="icon"
                                                aria-label={`Backup ${backup.name} löschen`}
                                                onClick={() => void deleteBackup(backup)}
                                                disabled={operation !== null}
                                                className="text-white/45 hover:bg-red-500/10 hover:text-red-400"
                                            >
                                                {operation === `delete-${backup.id}` ? (
                                                    <Loader2 className="h-4 w-4 animate-spin" />
                                                ) : (
                                                    <Trash2 className="h-4 w-4" />
                                                )}
                                            </Button>
                                        </div>
                                    </div>
                                ))}
                            </div>
                        )}
                    </section>
                </CardContent>
            </Card>

            <AlertDialog
                open={restoreTarget !== null}
                onOpenChange={open => {
                    if (!open && operation?.startsWith("restore-") !== true) {
                        setRestoreTarget(null);
                        setConfirmation("");
                    }
                }}
            >
                <AlertDialogContent className="border-white/10 bg-[#0b0b0e] text-white">
                    <AlertDialogHeader>
                        <AlertDialogTitle className="flex items-center gap-2 text-red-400">
                            <ShieldAlert className="h-5 w-5" />
                            Serverstruktur ersetzen?
                        </AlertDialogTitle>
                        <AlertDialogDescription className="text-white/60">
                            Alle aktuellen Kanäle und Kategorien werden gelöscht. Danach werden
                            „{restoreTarget?.name}“, seine Rollen, Kanäle und Berechtigungen erstellt.
                            Mitglieder und Nachrichten werden nicht wiederhergestellt.
                        </AlertDialogDescription>
                    </AlertDialogHeader>
                    <div className="space-y-2">
                        <Label htmlFor="restore-confirm" className="text-xs font-bold uppercase tracking-wider text-white/60">
                            Tippe WIEDERHERSTELLEN zur Bestätigung
                        </Label>
                        <Input
                            id="restore-confirm"
                            value={confirmation}
                            onChange={event => setConfirmation(event.target.value)}
                            autoComplete="off"
                            className="border-white/10 bg-black/30 text-white"
                            disabled={operation?.startsWith("restore-") === true}
                        />
                    </div>
                    <AlertDialogFooter>
                        <AlertDialogCancel disabled={operation?.startsWith("restore-") === true}>
                            Abbrechen
                        </AlertDialogCancel>
                        <Button
                            type="button"
                            variant="destructive"
                            onClick={() => void restoreBackup()}
                            disabled={
                                confirmation !== "WIEDERHERSTELLEN"
                                || operation?.startsWith("restore-") === true
                            }
                        >
                            {operation?.startsWith("restore-") === true && (
                                <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                            )}
                            Kanäle löschen & wiederherstellen
                        </Button>
                    </AlertDialogFooter>
                </AlertDialogContent>
            </AlertDialog>
        </div>
    );
}
