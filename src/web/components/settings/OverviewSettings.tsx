/// <reference types="vite/client" />
import React, { useState, useEffect } from "react";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "../ui/card";
import {
    Users,
    MessageSquare,
    Zap,
    Activity,
    TrendingUp,
    ArrowUpRight,
    ArrowDownRight,
    ArrowRight,
    Heart,
    ShieldAlert,
    ClipboardList,
    Globe,
    UserPlus,
    Trash2,
    Mic,
    Brain,
    Radio,
    Trophy,
    AtSign,
    RefreshCw,
    ShieldCheck,
} from "lucide-react";
import { motion } from "framer-motion";
import OverviewCharts from "./OverviewCharts";
import { Badge } from "../ui/badge";

interface OverviewSettingsProps {
    guildId: string | null;
    initialStats?: any;
    settings?: Record<string, boolean | null>;
    onOpenModule?: (moduleId: string) => void;
}

import { API_URL } from "../../lib/api";

const moduleCatalog = [
    { id: "welcome", key: "welcome_message", name: "Welcome", description: "Begrüßungen und Join-Nachrichten", icon: Heart },
    { id: "levels", key: "level_system", name: "Level-System", description: "XP, Level und Ranglisten", icon: Trophy },
    { id: "antispam", key: "anti_spam", name: "Anti-Spam", description: "Schutz vor Spam und Flooding", icon: ShieldAlert },
    { id: "logging", key: "logging", name: "Server-Logging", description: "Nachrichten-, Mitglieder- und Moderationslogs", icon: ClipboardList },
    { id: "globalchat", key: "global_network", name: "Global Network", description: "Verbundene Community-Kanäle", icon: Globe },
    { id: "autorole", key: "auto_roles", name: "Auto-Rollen", description: "Rollen automatisch bei Beitritt vergeben", icon: UserPlus },
    { id: "autodelete", key: "auto_delete", name: "Auto-Delete", description: "Nachrichten automatisch aufräumen", icon: Trash2 },
    { id: "tempvc", key: "temp_vc", name: "TempVC", description: "Temporäre Sprachkanäle", icon: Mic },
    { id: "autoresponder", key: "auto_responder", name: "Auto-Responder", description: "Automatische Antworten auf Keywords", icon: Brain },
    { id: "newssync", key: "news_sync", name: "News-Sync", description: "Ankündigungen zwischen Kanälen spiegeln", icon: Radio },
    { id: "applications", key: "applications", name: "Bewerbungen", description: "Bewerbungsfragen und Eingänge", icon: ClipboardList },
    { id: "nametag", key: "nametag", name: "Nametag", description: "Spitznamen anhand der höchsten Rolle setzen", icon: AtSign },
    { id: "role-sync", key: "role_sync", name: "Role Sync", description: "Zugehörige Rollen automatisch synchronisieren", icon: RefreshCw },
    { id: "verification", key: "captcha_verification", name: "Verifizierung", description: "Mitglieder per Captcha freischalten", icon: ShieldCheck },
    { id: "antiraid", key: "anti_raid", name: "Anti-Raid", description: "Ungewöhnliche Beitrittswellen erkennen", icon: ShieldAlert },
];

export default function OverviewSettings({ guildId, initialStats, settings, onOpenModule }: OverviewSettingsProps) {
    const [fetchedStats, setFetchedStats] = useState<any>(null);
    const [loading, setLoading] = useState(Boolean(guildId && !initialStats));
    const [loadedGuildId, setLoadedGuildId] = useState("");
    const stats = initialStats || fetchedStats;

    useEffect(() => {
        if (initialStats || !guildId) return;
        let cancelled = false;

        const fetchStats = async () => {
            const token = localStorage.getItem("token");
            try {
                const response = await fetch(`${API_URL}/dashboard/guilds/${guildId}/stats`, {
                    headers: { "Authorization": `Bearer ${token}` }
                });
                if (response.ok) {
                    const data = await response.json();
                    if (!cancelled) setFetchedStats(data);
                }
            } catch (error) {
                if (!cancelled) console.error("Error fetching stats:", error);
            } finally {
                if (!cancelled) {
                    setLoadedGuildId(guildId);
                    setLoading(false);
                }
            }
        };

        void fetchStats();
        return () => {
            cancelled = true;
        };
    }, [guildId, initialStats]);

    // Prepare chart data from API history
    const messageData = (stats?.history || []).map((h: any) => ({
        name: h.name,
        value: h.messages
    }));

    const activeModuleCount = moduleCatalog.filter(module => settings?.[module.key] === true).length;
    const onlineShare = stats?.total_members
        ? `${Math.round((stats.online_members / stats.total_members) * 100)}%`
        : "--";

    if (!initialStats && (loading || loadedGuildId !== guildId)) {
        return <div className="p-8 text-center text-muted-foreground">Serverdaten werden geladen...</div>;
    }

    return (
        <div className="space-y-8">
            <motion.section
                initial={{ opacity: 0, y: 12 }}
                animate={{ opacity: 1, y: 0 }}
                className="relative overflow-hidden rounded-3xl border border-white/[0.09] bg-[linear-gradient(120deg,rgba(255,255,255,0.055),rgba(255,255,255,0.018)_58%,rgba(220,38,38,0.07))] p-6 sm:p-8"
            >
                <div className="pointer-events-none absolute -right-16 -top-28 h-64 w-64 rounded-full bg-primary/[0.12] blur-[90px]" />
                <div className="relative flex flex-col gap-6 sm:flex-row sm:items-end sm:justify-between">
                    <div>
                        <div className="mb-3 inline-flex items-center gap-2 rounded-full border border-emerald-400/20 bg-emerald-400/[0.07] px-3 py-1.5 text-[11px] font-medium text-emerald-300">
                            <span className="h-1.5 w-1.5 rounded-full bg-emerald-400" />
                            System aktiv
                        </div>
                        <h1 className="text-3xl font-semibold tracking-tight text-white sm:text-[2.1rem]">Dein Server auf einen Blick</h1>
                        <p className="mt-2 max-w-xl text-sm leading-relaxed text-white/55">Aktivität, Mitglieder und Einstellungen übersichtlich an einem Ort.</p>
                    </div>
                    <Badge variant="outline" className="w-fit rounded-full border-white/10 bg-white/[0.045] px-4 py-2 text-white/75">
                        {activeModuleCount} / {moduleCatalog.length} Module aktiv
                    </Badge>
                </div>
            </motion.section>

            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
                <StatCard
                    title="Mitglieder"
                    value={stats?.total_members || 0}
                    icon={Users}
                    tone={{ glow: "bg-primary/20", icon: "bg-primary/10 border-primary/20 text-primary" }}
                />
                <StatCard
                    title="Online jetzt"
                    value={stats?.online_members || 0}
                    icon={Zap}
                    tone={{ glow: "bg-amber-400/20", icon: "bg-amber-400/10 border-amber-400/20 text-amber-400" }}
                />
                <StatCard
                    title="Nachrichten heute"
                    value={stats?.messages_today || 0}
                    icon={MessageSquare}
                    trend={stats?.messages_trend || "up"}
                    trendValue={stats?.messages_trend_value}
                    tone={{ glow: "bg-emerald-400/20", icon: "bg-emerald-400/10 border-emerald-400/20 text-emerald-400" }}
                />
                <StatCard
                    title="Neue Mitglieder heute"
                    value={stats?.joined_today || 0}
                    icon={TrendingUp}
                    trend={stats?.joined_trend || "up"}
                    trendValue={stats?.joined_trend_value}
                    tone={{ glow: "bg-indigo-400/20", icon: "bg-indigo-400/10 border-indigo-400/20 text-indigo-400" }}
                />
            </div>

            <div className="grid grid-cols-1 gap-6">
                <Card className="glass border-white/[0.09] shadow-xl shadow-black/10 rounded-3xl overflow-hidden">
                    <CardHeader className="flex flex-row items-center justify-between">
                        <div className="space-y-1">
                            <CardTitle className="flex items-center gap-2">
                                <Activity className="w-5 h-5 text-primary" /> Server-Aktivität
                            </CardTitle>
                            <CardDescription>Aktuelle Statistiken und Verlauf der letzten sieben Tage</CardDescription>
                        </div>
                        <Badge variant="outline" className="bg-white/5 text-muted-foreground border-white/10 px-3 py-1">
                            Serverdaten
                        </Badge>
                    </CardHeader>
                    <CardContent>
                        <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
                             <div className="space-y-6">
                                 <div className="p-5 rounded-2xl bg-white/[0.025] border border-white/[0.07]">
                                     <OverviewCharts data={messageData} type="messages" color="#DC2626" />
                                     <p className="text-center text-[10px] font-bold uppercase tracking-widest text-muted-foreground mt-4">Nachrichten Volumen (7 Tage)</p>
                                 </div>
                             </div>
                             <div className="flex flex-col gap-6">
                                 <div className="grid grid-cols-2 gap-4">
                                     <QuickStat title="Server-Alter" value={stats?.server_age || "--"} />
                                     <QuickStat title="Online-Anteil" value={onlineShare} />
                                 </div>
                                 
                                 <div className="space-y-4">
                                     <div className="flex items-center justify-between">
                                         <span className="text-[10px] font-bold uppercase tracking-widest text-primary">Team & Community</span>
                                         <Badge variant="outline" className="text-[9px] h-4 bg-white/5 border-white/10 uppercase tracking-tighter">
                                             { (stats?.staff_members?.length || 0) + (stats?.user_members?.length || 0) } Members
                                         </Badge>
                                     </div>
                                     
                                     <div className="space-y-2 max-h-[120px] overflow-y-auto pr-2 custom-scrollbar">
                                         {stats?.staff_members?.map((m: any) => (
                                             <div key={m.id} className="flex items-center gap-3 p-2 rounded-xl bg-white/5 border border-white/5">
                                                 <img src={m.avatar} alt="" className="w-6 h-6 rounded-full border border-primary/30" />
                                                 <span className="text-xs font-bold text-white/90 truncate">{m.name}</span>
                                                 <Badge className="ml-auto text-[8px] bg-primary/20 text-primary border-primary/20 h-4">TEAM</Badge>
                                             </div>
                                         ))}
                                         {stats?.user_members?.map((m: any) => (
                                             <div key={m.id} className="flex items-center gap-3 p-2 rounded-xl bg-white/5 border border-white/5">
                                                 <img src={m.avatar} alt="" className="w-6 h-6 rounded-full border border-white/10" />
                                                 <span className="text-xs font-bold text-white/90 truncate">{m.name}</span>
                                                 <Badge className="ml-auto text-[8px] bg-white/10 text-white/60 border-white/10 h-4">USER</Badge>
                                             </div>
                                         ))}
                                         {(!stats?.staff_members?.length && !stats?.user_members?.length) && (
                                             <p className="text-[10px] text-muted-foreground italic text-center py-4">Keine Rollen definiert oder keine Mitglieder gefunden.</p>
                                         )}
                                     </div>
                                 </div>
                             </div>
                        </div>
                    </CardContent>
                </Card>

            </div>

            <section className="space-y-4">
                <div>
                    <h2 className="text-xl font-bold text-white">Alle Server-Module</h2>
                    <p className="mt-1 text-sm text-muted-foreground">Öffne eine Funktion, um ihre Einstellungen direkt zu verwalten.</p>
                </div>
                <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-3">
                    {moduleCatalog.map(module => (
                        <ModuleCard
                            key={module.id}
                            {...module}
                            active={settings?.[module.key] ?? null}
                            onClick={() => onOpenModule?.(module.id)}
                        />
                    ))}
                </div>
            </section>
        </div>
    );
}

const StatCard = ({
    title,
    value,
    icon: Icon,
    trend,
    trendValue,
    tone,
}: {
    title: string;
    value: number | string;
    icon: React.ElementType;
    trend?: "up" | "down" | "neutral";
    trendValue?: string;
    tone: { glow: string; icon: string };
}) => (
    <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        className="relative overflow-hidden rounded-2xl border border-white/[0.08] bg-white/[0.03] p-5 backdrop-blur-xl transition-colors group hover:bg-white/[0.045] hover:border-white/[0.13]"
    >
        <div className="mb-4 flex items-start justify-between">
            <div className={`rounded-2xl border p-3 ${tone.icon}`}>
                <Icon className="h-6 w-6" />
            </div>
            {trendValue && (
                <div className={`flex items-center gap-1 text-xs font-medium ${
                    trend === "up" ? "text-emerald-400" : trend === "down" ? "text-rose-400" : "text-muted-foreground"
                }`}>
                    {trend === "up" && <ArrowUpRight className="h-3 w-3" />}
                    {trend === "down" && <ArrowDownRight className="h-3 w-3" />}
                    {trendValue}
                </div>
            )}
        </div>
        <p className="mb-1 text-xs font-semibold uppercase tracking-wider text-muted-foreground">{title}</p>
        <p className="text-3xl font-bold text-white">
            {typeof value === "number" ? value.toLocaleString("de-DE") : value}
        </p>
    </motion.div>
);

const QuickStat = ({ title, value }: { title: string, value: string }) => (
    <div className="p-4 rounded-2xl bg-white/5 border border-white/5 flex flex-col justify-center">
        <span className="text-[10px] font-bold uppercase tracking-widest text-muted-foreground mb-1">{title}</span>
        <span className="text-lg font-black text-white">{value}</span>
    </div>
);

const ModuleCard = ({
    name,
    description,
    icon: Icon,
    active,
    onClick,
}: {
    name: string;
    description: string;
    icon: React.ElementType;
    active: boolean | null;
    onClick: () => void;
}) => (
    <button
        type="button"
        onClick={onClick}
        className="group rounded-2xl border border-white/[0.08] bg-white/[0.025] p-5 text-left transition-colors hover:border-white/[0.16] hover:bg-white/[0.045] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary"
    >
        <div className="flex items-start justify-between gap-3">
            <div className="flex items-start gap-3">
                <div className="rounded-xl border border-white/[0.09] bg-white/[0.045] p-2 text-white/75 group-hover:border-primary/20 group-hover:bg-primary/10 group-hover:text-primary transition-colors">
                    <Icon className="h-5 w-5" />
                </div>
                <div>
                    <h3 className="font-bold text-white">{name}</h3>
                    <p className="mt-1 text-xs leading-relaxed text-muted-foreground">{description}</p>
                </div>
            </div>
            <ArrowRight className="h-4 w-4 shrink-0 text-muted-foreground transition group-hover:translate-x-1 group-hover:text-primary" />
        </div>
        <div className="mt-4">
            <ModuleStatus active={active} />
        </div>
    </button>
);

const ModuleStatus = ({ active }: { active: boolean | null }) => (
    <span className={`inline-flex items-center gap-2 rounded-full border px-2.5 py-1 text-[10px] font-bold uppercase tracking-wider ${
        active === null
            ? "border-white/10 bg-white/5 text-muted-foreground"
            : active
                ? "border-emerald-500/20 bg-emerald-500/10 text-emerald-400"
                : "border-white/10 bg-white/5 text-white/50"
    }`}>
        <span className={`h-1.5 w-1.5 rounded-full ${active === null ? "bg-white/30" : active ? "bg-emerald-400" : "bg-white/30"}`} />
        {active === null ? "Status unbekannt" : active ? "Aktiv" : "Inaktiv"}
    </span>
);
