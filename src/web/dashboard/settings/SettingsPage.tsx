import React, { useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { Link } from "react-router-dom";
import {
    Settings,
    Shield,
    Save,
    ChevronLeft,
    Globe,
    Trophy,
    ClipboardList,
    ShieldCheck,
    ShieldAlert,
    Trash2,
    LayoutDashboard,
    Sparkles,
    Zap,
    Heart,
    Mic,
    Brain,
    Radio,
    Bot,
    Server,
    ChevronRight,
    Home,
    Search,
    Archive,
    Ticket,
    BadgeCheck,
    AtSign,
    RefreshCw,
    History,
} from "lucide-react";
import { useAuth } from "../../components/core/AuthProvider";
import { Button } from "../../components/ui/button";
import { Input } from "../../components/ui/input";
import { Label } from "../../components/ui/label";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "../../components/ui/card";
import { cn } from "../../lib/utils";
import { lazy, Suspense } from "react";
import GuildSelector from "../../components/layout/GuildSelector";
import DashboardHeaderActions from "../../components/layout/DashboardHeaderActions";
const AutoRoleSettings = lazy(() => import("../../components/settings/AutoRoleSettings"));
const WelcomeSettings = lazy(() => import("../../components/settings/WelcomeSettings"));
const AntiSpamSettings = lazy(() => import("../../components/settings/AntiSpamSettings"));
const AntiRaidSettings = lazy(() => import("../../components/settings/AntiRaidSettings"));
const GlobalChatSettings = lazy(() => import("../../components/settings/GlobalChatSettings"));
const LevelSettings = lazy(() => import("../../components/settings/LevelSettings"));
const LoggingSettings = lazy(() => import("../../components/settings/LoggingSettings"));
const AutoDeleteSettings = lazy(() => import("../../components/settings/AutoDeleteSettings"));
const TempVCSettings = lazy(() => import("../../components/settings/TempVCSettings"));
const OverviewSettings = lazy(() => import("../../components/settings/OverviewSettings"));
const AutoResponderSettings = lazy(() => import("../../components/settings/AutoResponderSettings"));
const NewsSyncSettings = lazy(() => import("../../components/settings/NewsSyncSettings"));
const ApplicationSettings = lazy(() => import("../../components/settings/ApplicationSettings"));
const BackupSettings = lazy(() => import("../../components/settings/BackupSettings"));
const TicketSettings = lazy(() => import("../../components/settings/TicketSettings"));
const RobloxVerificationSettings = lazy(() => import("../../components/settings/RobloxVerificationSettings"));
const CaptchaVerificationSettings = lazy(() => import("../../components/settings/CaptchaVerificationSettings"));
const RoleFeatureSettings = lazy(() => import("../../components/settings/RoleFeatureSettings"));
const AuditLogSettings = lazy(() => import("../../components/settings/AuditLogSettings"));

import { API_URL } from "../../lib/api";
import { toast, Toaster } from "sonner";

const TabLoader = () => (
    <div className="w-full flex items-center justify-center py-24">
        <div className="flex flex-col items-center gap-4">
            <div className="w-10 h-10 border-2 border-primary/20 border-t-primary rounded-full animate-spin" />
            <p className="text-white/20 text-[10px] font-black uppercase tracking-widest">Lade Modul...</p>
        </div>
    </div>
);

async function fetchDashboardData(path: string, token: string): Promise<any> {
    const response = await fetch(`${API_URL}${path}`, {
        headers: { Authorization: `Bearer ${token}` },
    });
    const body = await response.text();
    let data: any = {};
    try {
        data = body ? JSON.parse(body) : {};
    } catch {
        if (response.ok) throw new Error("Die API hat eine ungültige Antwort geliefert.");
    }
    if (!response.ok) {
        throw new Error(data.detail || `API-Fehler ${response.status}`);
    }
    return data;
}

// Navigation sections
const navSections = [
    {
        label: null,
        items: [
            { value: "overview", icon: LayoutDashboard, label: "Dashboard", badge: null }
        ]
    },
    {
        label: "Core Suite",
        items: [
            { value: "general", icon: Settings, label: "Zentrale", badge: null },
            { value: "auditlog", icon: History, label: "Discord-Auditlog", badge: null },
        ]
    },
    {
        label: "Engagement",
        items: [
            { value: "levels", icon: Trophy, label: "Level System", badge: null },
            { value: "welcome", icon: Heart, label: "Welcome Suite", badge: null },
        ]
    },
    {
        label: "Protection",
        items: [
            { value: "antispam", icon: Zap, label: "Anti-Spam AI", badge: null },
            { value: "antiraid", icon: ShieldAlert, label: "Anti-Raid", badge: null },
            { value: "logging", icon: ClipboardList, label: "Advanced Audit", badge: null },
        ]
    },
    {
        label: "Expansion",
        items: [
            { value: "globalchat", icon: Globe, label: "Global Network", badge: null },
            { value: "autodelete", icon: Trash2, label: "Auto-Delete", badge: null },
            { value: "tempvc", icon: Mic, label: "TempVC Suite", badge: null },
        ]
    },
    {
        label: "Management",
        items: [
            { value: "autoresponder", icon: Brain, label: "Auto-Responder", badge: null },
            { value: "newssync", icon: Radio, label: "News-Network", badge: null },
            { value: "applications", icon: ClipboardList, label: "Bewerbungen", badge: null },
            { value: "backups", icon: Archive, label: "Server-Backups", badge: null },
            { value: "tickets", icon: Ticket, label: "Ticket-System", badge: null },
            { value: "roles", icon: ShieldCheck, label: "Rollen", badge: null },
            { value: "verification", icon: BadgeCheck, label: "Verifizierung", badge: null },
        ]
    }
];

export default function SettingsPage() {
    const { token, selectedGuildId } = useAuth();
    const [isLoading, setIsLoading] = useState(false);
    const [activeTab, setActiveTab] = useState("overview");
    const [activeRoleTab, setActiveRoleTab] = useState("role-sync");
    const [activeVerificationTab, setActiveVerificationTab] = useState("captcha");
    const [moduleSearch, setModuleSearch] = useState("");
    const [guildData, setGuildData] = useState<{ channels: any[], forumChannels: any[], roles: any[], categories: any[], voiceChannels: any[] }>({
        channels: [],
        forumChannels: [],
        roles: [],
        categories: [],
        voiceChannels: []
    });
    const [channelDataGuildId, setChannelDataGuildId] = useState("");

    const guildId = selectedGuildId;

    // Form States
    const [language, setLanguage] = useState("de");
    const [userRoleId, setUserRoleId] = useState<string | null>(null);
    const [teamRoleId, setTeamRoleId] = useState<string | null>(null);
    const [stats, setStats] = useState<any>(null);
    const [moduleStatus, setModuleStatus] = useState<Record<string, boolean | null>>({});

    React.useEffect(() => {
        let cancelled = false;

        const fetchAllData = async () => {
            if (!token || !guildId) return;
            setIsLoading(true);
            const errors: string[] = [];
            const load = async (label: string, path: string, apply: (data: any) => void) => {
                try {
                    const data = await fetchDashboardData(path, token);
                    if (!cancelled) apply(data);
                } catch (error) {
                    if (!cancelled) {
                        const message = error instanceof Error ? error.message : "Unbekannter Fehler";
                        errors.push(`${label}: ${message}`);
                        console.error(`Failed to load ${label}:`, error);
                    }
                }
            };

            try {
                await Promise.all([
                    load("Grundeinstellungen", `/dashboard/settings/${guildId}`, response => {
                        const data = response.data || {};
                        setLanguage(data.language || "de");
                        setUserRoleId(data.user_role_id || null);
                        setTeamRoleId(data.team_role_id || null);
                    }),
                    load("Statistiken", `/dashboard/guilds/${guildId}/stats`, setStats),
                    load("Modulstatus", `/dashboard/guilds/${guildId}/module-status`, response => {
                        setModuleStatus(response.modules || {});
                    }),
                    load("Rollen", `/dashboard/guilds/${guildId}/roles`, response => {
                        setGuildData(prev => ({ ...prev, roles: response.roles || [] }));
                    }),
                    load("Kategorien", `/dashboard/guilds/${guildId}/categories`, response => {
                        setGuildData(prev => ({ ...prev, categories: response.categories || [] }));
                    }),
                    load("Sprachkanäle", `/dashboard/guilds/${guildId}/voice_channels`, response => {
                        setGuildData(prev => ({ ...prev, voiceChannels: response.channels || [] }));
                    }),
                    load("Text- und Forumkanäle", `/dashboard/guilds/${guildId}/channels`, response => {
                        setGuildData(prev => ({
                            ...prev,
                            channels: response.channels || [],
                            forumChannels: response.forum_channels || [],
                        }));
                        setChannelDataGuildId(guildId);
                    }),
                ]);
                if (!cancelled && errors.length) toast.error(errors[0]);
            } finally {
                if (!cancelled) setIsLoading(false);
            }
        };
        fetchAllData();
        return () => {
            cancelled = true;
        };
    }, [token, guildId]);

    const handleSave = async () => {
        setIsLoading(true);
        try {
            const res = await fetch(`${API_URL}/dashboard/settings/${guildId}`, {
                method: "POST",
                headers: {
                    "Authorization": `Bearer ${token}`,
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({ language, user_role_id: userRoleId, team_role_id: teamRoleId })
            });
            if (!res.ok) throw new Error("API error");
            toast.success("Zentrale Einstellungen gespeichert.");
        } catch (e) {
            toast.error(e instanceof Error ? e.message : "Fehler beim Speichern.");
        } finally {
            setIsLoading(false);
        }
    };

    const normalizedModuleSearch = moduleSearch.trim().toLocaleLowerCase("de");
    const visibleNavSections = navSections
        .map(section => ({
            ...section,
            items: section.items.filter(item =>
                `${item.label} ${section.label || ""} ${item.value === "roles" ? "Sync Role Auto Role Nametag Role Sync" : item.value === "verification" ? "Roblox Captcha Verifizierung" : ""}`.toLocaleLowerCase("de").includes(normalizedModuleSearch)
            ),
        }))
        .filter(section => section.items.length > 0);

    const activeItem = navSections.flatMap(s => s.items).find(i => i.value === activeTab);
    const openModule = (moduleId: string) => {
        if (["autorole", "nametag", "role-sync"].includes(moduleId)) {
            setActiveRoleTab(moduleId);
            setActiveTab("roles");
            return;
        }
        setActiveTab(moduleId);
    };

    return (
        <div className="min-h-screen bg-[#090b10] text-white relative overflow-hidden">
            <Toaster theme="dark" position="bottom-right" />

            {/* Ambient bg */}
            <div className="fixed inset-0 pointer-events-none">
                <div className="absolute -top-56 right-[-8rem] h-[34rem] w-[34rem] rounded-full bg-primary/[0.055] blur-[110px]" />
                <div className="absolute bottom-[-18rem] left-[-12rem] h-[34rem] w-[34rem] rounded-full bg-indigo-500/[0.035] blur-[120px]" />
            </div>

            <div className="relative z-10 flex min-h-screen">
                {/* SIDEBAR */}
                <motion.aside
                    initial={{ opacity: 0, x: -20 }}
                    animate={{ opacity: 1, x: 0 }}
                    className="hidden lg:flex flex-col w-[17rem] xl:w-[18rem] shrink-0 border-r border-white/[0.07] bg-[#0b0d12]/95 backdrop-blur-2xl"
                >
                    {/* Brand */}
                    <div className="px-5 py-5 border-b border-white/[0.07]">
                        <div className="flex items-center gap-3">
                            <div className="w-10 h-10 rounded-[14px] bg-primary/10 border border-primary/20 flex items-center justify-center">
                                <Bot className="w-5 h-5 text-primary" />
                            </div>
                            <div>
                                <p className="text-[10px] font-bold uppercase tracking-[0.2em] text-white/40">ManagerX</p>
                                <p className="text-sm font-semibold text-white/90 mt-0.5">Serververwaltung</p>
                            </div>
                        </div>
                    </div>

                    {/* Guild Selector */}
                    <div className="p-4 border-b border-white/[0.07]">
                        <p className="text-[10px] font-semibold tracking-wide text-white/40 mb-2 px-1">Aktiver Server</p>
                        <GuildSelector />
                    </div>

                    <div className="px-4 pb-3 pt-4">
                        <label htmlFor="module-search" className="sr-only">Dashboard-Module suchen</label>
                        <div className="flex items-center gap-2 rounded-xl border border-white/[0.08] bg-white/[0.035] px-3 focus-within:border-white/20 focus-within:bg-white/[0.05] transition-colors">
                            <Search className="h-4 w-4 shrink-0 text-white/35" />
                            <input
                                id="module-search"
                                value={moduleSearch}
                                onChange={event => setModuleSearch(event.target.value)}
                                placeholder="Modul suchen..."
                                className="h-10 min-w-0 flex-1 bg-transparent text-sm text-white outline-none placeholder:text-white/35"
                            />
                        </div>
                    </div>

                    {/* Navigation */}
                    <nav className="scrollbar-hidden flex-1 overflow-y-auto px-3 pb-4 pt-2 space-y-1">
                        {visibleNavSections.length > 0 ? visibleNavSections.map((section, si) => (
                            <div key={si} className={si > 0 ? "pt-4" : ""}>
                                {section.label && (
                                    <p className="text-[10px] font-semibold tracking-wide text-white/35 px-3 mb-2">
                                        {section.label}
                                    </p>
                                )}
                                {section.items.map(item => (
                                    <SidebarItem
                                        key={item.value}
                                        {...item}
                                        active={activeTab === item.value}
                                        onClick={() => setActiveTab(item.value)}
                                    />
                                ))}
                            </div>
                        )) : (
                            <p className="px-3 py-6 text-center text-xs text-white/40">Kein passendes Modul gefunden.</p>
                        )}
                    </nav>

                    <div className="p-4 border-t border-white/[0.07]">
                        <p className="text-center text-[11px] leading-relaxed text-white/35">
                            Änderungen werden direkt im jeweiligen Modul gespeichert.
                        </p>
                    </div>
                </motion.aside>

                {/* MAIN CONTENT */}
                <div className="flex-1 flex flex-col min-w-0">
                    {/* Top Bar */}
                    <motion.div
                        initial={{ opacity: 0, y: -10 }}
                        animate={{ opacity: 1, y: 0 }}
                        className="sticky top-0 z-20 flex items-center justify-between gap-4 px-5 md:px-8 py-3.5 bg-[#090b10]/85 backdrop-blur-xl border-b border-white/[0.07]"
                    >
                        {/* Breadcrumb */}
                        <div className="flex items-center gap-2 text-sm">
                            <Link to="/dash/guilds" aria-label="Zur Serverauswahl">
                                <span className="flex items-center justify-center w-9 h-9 rounded-xl bg-white/[0.04] border border-white/[0.07] hover:bg-white/[0.08] transition-all">
                                    <ChevronLeft className="w-4 h-4 text-white/50" />
                                </span>
                            </Link>
                            <ChevronRight className="w-3 h-3 text-white/20" />
                            <span className="text-white/40 font-medium">Server</span>
                            <ChevronRight className="w-3 h-3 text-white/20" />
                            <span className="text-white/90 font-semibold">{activeItem?.label}</span>
                        </div>

                        {/* Mobile Guild + Save */}
                        <div className="flex items-center gap-3 lg:hidden">
                            <GuildSelector />
                            <Link
                                to="/dash/setup"
                                className="inline-flex h-10 items-center gap-2 rounded-xl border border-primary/30 bg-primary/10 px-3 text-sm font-bold text-primary hover:bg-primary/20"
                            >
                                <Sparkles className="h-4 w-4" />
                                Setup
                            </Link>
                            {activeTab === "general" && (
                                <button
                                    onClick={handleSave}
                                    disabled={isLoading}
                                    className="flex items-center gap-2 h-10 px-4 rounded-xl bg-primary hover:bg-primary/90 text-white font-bold text-sm transition-all hover:scale-[1.02] active:scale-[0.98] disabled:opacity-50 shadow-lg shadow-primary/30"
                                >
                                    {isLoading ? <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" /> : <Save className="w-4 h-4" />}
                                    Speichern
                                </button>
                            )}
                        </div>

                        {/* Desktop Save */}
                        <div className="hidden lg:flex items-center gap-3">
                            <Link
                                to="/dash/setup"
                                className="inline-flex h-10 items-center gap-2 rounded-xl border border-primary/30 bg-primary/10 px-4 text-sm font-bold text-primary hover:bg-primary/20"
                            >
                                <Sparkles className="h-4 w-4" />
                                Setup-Assistent
                            </Link>
                            {activeTab === "general" && (
                                <button
                                    onClick={handleSave}
                                    disabled={isLoading}
                                    className="flex items-center gap-2 h-10 px-6 rounded-xl bg-primary hover:bg-primary/90 text-white font-black text-sm uppercase tracking-wider transition-all hover:scale-[1.02] active:scale-[0.98] disabled:opacity-50 shadow-lg shadow-primary/30"
                                >
                                    {isLoading ? <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" /> : <Save className="w-4 h-4" />}
                                    Zentrale speichern
                                </button>
                            )}
                        </div>
                        <DashboardHeaderActions showServers={false} />
                    </motion.div>

                    {/* Mobile Sidebar Nav */}
                    <div className="lg:hidden overflow-x-auto border-b border-white/[0.07] bg-[#0b0d12]/80">
                        <div className="flex gap-1 p-3 min-w-max">
                            {navSections.flatMap(s => s.items).map(item => (
                                <button
                                    key={item.value}
                                    onClick={() => setActiveTab(item.value)}
                                    className={cn(
                                        "flex items-center gap-2 px-3.5 py-2.5 rounded-lg text-xs font-semibold whitespace-nowrap transition-all",
                                        activeTab === item.value
                                            ? "bg-white/[0.09] text-white"
                                            : "text-white/45 hover:text-white/80 hover:bg-white/[0.04]"
                                    )}
                                >
                                    <item.icon className="w-3.5 h-3.5" />
                                    {item.label}
                                </button>
                            ))}
                        </div>
                    </div>

                    {/* Tab Content */}
                    <div className="flex-1 p-5 sm:p-7 xl:p-9 pb-24">
                        <div className="mx-auto w-full max-w-[1500px]">
                        <AnimatePresence mode="wait">
                            <motion.div
                                key={activeTab}
                                initial={{ opacity: 0, y: 12 }}
                                animate={{ opacity: 1, y: 0 }}
                                exit={{ opacity: 0, y: -8 }}
                                transition={{ duration: 0.25, ease: [0.23, 1, 0.32, 1] }}
                            >
                                <Suspense fallback={<TabLoader />}>
                                    {/* Overview */}
                                    {activeTab === "overview" && (
                                        guildId ? <OverviewSettings guildId={guildId} initialStats={stats} settings={moduleStatus} onOpenModule={openModule} /> : <NoGuildPlaceholder />
                                    )}

                                    {/* General */}
                                    {activeTab === "general" && (
                                        <div className="space-y-6 max-w-2xl">
                                            <SectionHeader title="Server-Grundeinstellungen" desc="Dashboard-Rollen und Sprache für diesen Server." />
                                            <PanelCard>
                                                <FieldGroup label="Sprache" hint="Sprache für serverbezogene Bot-Texte.">
                                                    <StyledSelect value={language} onChange={(e) => setLanguage(e.target.value)}>
                                                        <option value="de" className="bg-[#0a0a0a]">Deutsch</option>
                                                        <option value="en" className="bg-[#0a0a0a]">English</option>
                                                    </StyledSelect>
                                                </FieldGroup>
                                                <div className="grid md:grid-cols-2 gap-6 pt-2">
                                                    <FieldGroup label="Team Rolle" hint="Staff-Mitglieder im Dashboard.">
                                                        <StyledSelect value={teamRoleId || ""} onChange={(e) => setTeamRoleId(e.target.value || null)}>
                                                            <option value="" className="bg-[#0a0a0a]">Keine Rolle</option>
                                                            {guildData.roles.map(role => (
                                                                <option key={role.id} value={role.id} className="bg-[#0a0a0a]">{role.name}</option>
                                                            ))}
                                                        </StyledSelect>
                                                    </FieldGroup>
                                                    <FieldGroup label="User Rolle" hint="Benutzer im Quick-View.">
                                                        <StyledSelect value={userRoleId || ""} onChange={(e) => setUserRoleId(e.target.value || null)}>
                                                            <option value="" className="bg-[#0a0a0a]">Keine Rolle</option>
                                                            {guildData.roles.map(role => (
                                                                <option key={role.id} value={role.id} className="bg-[#0a0a0a]">{role.name}</option>
                                                            ))}
                                                        </StyledSelect>
                                                    </FieldGroup>
                                                </div>
                                            </PanelCard>
                                        </div>
                                    )}

                                    {activeTab === "auditlog" && (
                                        guildId && token
                                            ? <AuditLogSettings guildId={guildId} token={token} />
                                            : <NoGuildPlaceholder />
                                    )}

                                    {/* Feature tabs */}
                                    {activeTab === "levels" && (guildId ? <LevelSettings guildId={guildId} channels={channelDataGuildId === guildId ? guildData.channels : []} /> : <NoGuildPlaceholder />)}
                                    {activeTab === "welcome" && (guildId ? <WelcomeSettings guildId={guildId} /> : <NoGuildPlaceholder />)}
                                    {activeTab === "antispam" && (guildId ? <AntiSpamSettings guildId={guildId} /> : <NoGuildPlaceholder />)}
                                    {activeTab === "antiraid" && (guildId ? <AntiRaidSettings guildId={guildId} /> : <NoGuildPlaceholder />)}
                                    {activeTab === "logging" && (guildId ? <LoggingSettings guildId={guildId} /> : <NoGuildPlaceholder />)}
                                    {activeTab === "globalchat" && (guildId ? <GlobalChatSettings guildId={guildId} /> : <NoGuildPlaceholder />)}
                                    {activeTab === "autodelete" && (guildId ? <AutoDeleteSettings guildId={guildId} channels={channelDataGuildId === guildId ? guildData.channels : []} /> : <NoGuildPlaceholder />)}
                                    {activeTab === "tempvc" && (guildId ? <TempVCSettings guildId={guildId} categories={guildData.categories} voiceChannels={guildData.voiceChannels} /> : <NoGuildPlaceholder />)}
                                    {activeTab === "autoresponder" && (guildId ? <AutoResponderSettings guildId={guildId} /> : <NoGuildPlaceholder />)}
                                    {activeTab === "newssync" && (guildId ? <NewsSyncSettings guildId={guildId} /> : <NoGuildPlaceholder />)}
                                    {activeTab === "applications" && (guildId ? <ApplicationSettings guildId={guildId} /> : <NoGuildPlaceholder />)}
                                    {activeTab === "backups" && (guildId ? <BackupSettings guildId={guildId} /> : <NoGuildPlaceholder />)}
                                    {activeTab === "tickets" && (guildId ? (
                                        <TicketSettings
                                            guildId={guildId}
                                            token={token}
                                            categories={guildData.categories}
                                            roles={guildData.roles}
                                            channels={channelDataGuildId === guildId ? guildData.channels : []}
                                        />
                                    ) : <NoGuildPlaceholder />)}
                                    {activeTab === "verification" && (guildId ? (
                                        <div className="space-y-6">
                                            <div role="tablist" aria-label="Verifizierungsfunktionen" className="flex flex-wrap gap-2 rounded-2xl border border-white/[0.08] bg-white/[0.025] p-2">
                                                {[
                                                    { id: "captcha", label: "Captcha", icon: ShieldCheck },
                                                    { id: "roblox", label: "Roblox", icon: BadgeCheck },
                                                ].map(tab => (
                                                    <button key={tab.id} type="button" role="tab" aria-selected={activeVerificationTab === tab.id} onClick={() => setActiveVerificationTab(tab.id)} className={cn("inline-flex items-center gap-2 rounded-xl px-4 py-2.5 text-sm font-medium transition-colors", activeVerificationTab === tab.id ? "bg-primary text-white shadow-lg shadow-primary/20" : "text-white/55 hover:bg-white/[0.06] hover:text-white")}>
                                                        <tab.icon className="h-4 w-4" />{tab.label}
                                                    </button>
                                                ))}
                                            </div>
                                            {activeVerificationTab === "captcha" && <CaptchaVerificationSettings guildId={guildId} roles={guildData.roles} channels={channelDataGuildId === guildId ? guildData.channels : []} token={token} />}
                                            {activeVerificationTab === "roblox" && <RobloxVerificationSettings guildId={guildId} roles={guildData.roles} channels={channelDataGuildId === guildId ? guildData.channels : []} token={token} />}
                                        </div>
                                    ) : <NoGuildPlaceholder />)}
                                    {activeTab === "roles" && (guildId ? (
                                        <div className="space-y-6">
                                            <div role="tablist" aria-label="Rollenfunktionen" className="flex flex-wrap gap-2 rounded-2xl border border-white/[0.08] bg-white/[0.025] p-2">
                                                {[
                                                    { id: "role-sync", label: "Sync Role", icon: RefreshCw },
                                                    { id: "autorole", label: "Auto Role", icon: ShieldCheck },
                                                    { id: "nametag", label: "Nametag", icon: AtSign },
                                                ].map(tab => (
                                                    <button key={tab.id} type="button" role="tab" aria-selected={activeRoleTab === tab.id} onClick={() => setActiveRoleTab(tab.id)} className={cn("inline-flex items-center gap-2 rounded-xl px-4 py-2.5 text-sm font-medium transition-colors", activeRoleTab === tab.id ? "bg-primary text-white shadow-lg shadow-primary/20" : "text-white/55 hover:bg-white/[0.06] hover:text-white")}>
                                                        <tab.icon className="h-4 w-4" />{tab.label}
                                                    </button>
                                                ))}
                                            </div>
                                            {activeRoleTab === "role-sync" && <RoleFeatureSettings guildId={guildId} roles={guildData.roles} feature="role-sync" />}
                                            {activeRoleTab === "autorole" && <AutoRoleSettings guildId={guildId} roles={guildData.roles} />}
                                            {activeRoleTab === "nametag" && <RoleFeatureSettings guildId={guildId} roles={guildData.roles} feature="nametag" />}
                                        </div>
                                    ) : <NoGuildPlaceholder />)}
                                </Suspense>
                            </motion.div>
                        </AnimatePresence>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    );
}

// ─── Helper Components ───────────────────────────────────────────────────────

const SidebarItem = ({ value, icon: Icon, label, badge, active, onClick }: {
    value: string; icon: any; label: string; badge: string | null; active: boolean; onClick: () => void;
}) => (
    <button
        onClick={onClick}
        className={cn(
            "w-full flex items-center gap-3 px-3 py-2.5 rounded-xl text-[13px] font-medium transition-all duration-200 group relative",
            active
                ? "bg-white/[0.08] text-white"
                : "text-white/50 hover:text-white/85 hover:bg-white/[0.04]"
        )}
    >
        {/* Active indicator */}
        {active && (
            <motion.div
                layoutId="sidebar-active"
                className="absolute left-0 top-1/2 -translate-y-1/2 w-[3px] h-5 rounded-r-full bg-primary"
            />
        )}
        <Icon className={cn("w-4 h-4 shrink-0 transition-colors", active ? "text-primary" : "text-white/35 group-hover:text-white/65")} />
        <span className="flex-1 text-left">{label}</span>
        {badge && (
            <span className="px-1.5 py-0.5 rounded-md bg-white/[0.06] text-[9px] font-black uppercase tracking-wider text-white/30">
                {badge}
            </span>
        )}
        {active && <ChevronRight className="w-3 h-3 text-primary/60 shrink-0" />}
    </button>
);

const SectionHeader = ({ title, desc }: { title: string; desc: string }) => (
    <div>
        <h2 className="text-2xl font-black text-white tracking-tight">{title}</h2>
        <p className="text-white/40 text-sm mt-1 font-medium">{desc}</p>
    </div>
);

const PanelCard = ({ children }: { children: React.ReactNode }) => (
    <div className="p-7 rounded-3xl bg-white/[0.03] border border-white/[0.07] space-y-7">
        {children}
    </div>
);

const FieldGroup = ({ label, hint, children }: { label: string; hint?: string; children: React.ReactNode }) => (
    <div className="space-y-2.5">
        <label className="text-[11px] font-black uppercase tracking-[0.2em] text-primary/70">{label}</label>
        {children}
        {hint && <p className="text-[10px] text-white/25 font-medium">{hint}</p>}
    </div>
);

const StyledSelect = ({ children, className, ...props }: React.SelectHTMLAttributes<HTMLSelectElement>) => (
    <select
        className={cn(
            "w-full h-13 px-5 rounded-2xl bg-white/[0.04] border border-white/[0.08] focus:border-primary/40 text-white outline-none transition-all duration-300 appearance-none text-sm font-medium",
            className
        )}
        style={{ height: "3.25rem" }}
        {...props}
    >
        {children}
    </select>
);

const NoGuildPlaceholder = () => (
    <div className="max-w-2xl">
        <div className="p-12 rounded-3xl bg-white/[0.02] border border-white/[0.06] flex flex-col items-center text-center gap-6">
            <div className="w-20 h-20 rounded-3xl bg-white/[0.04] border border-white/[0.07] flex items-center justify-center">
                <Server className="w-9 h-9 text-white/15" />
            </div>
            <div>
                <h3 className="text-xl font-black text-white/30 mb-2">Kein Server ausgewählt</h3>
                <p className="text-white/20 text-sm">Wähle zuerst einen Server über den Selektor aus.</p>
            </div>
        </div>
    </div>
);
