import {
    ShieldCheck, Zap, Gamepad2, Users, Globe, Settings2, LayoutGrid,
    LucideIcon
} from "lucide-react";

export interface Category {
    id: string;
    title: string;
    icon: LucideIcon;
}

export interface Command {
    name: string;
    description: string;
    category: string;
    usage: string;
    badges: string[];
}

export const CATEGORIES: Category[] = [
    { id: "all", title: "Alle Befehle", icon: LayoutGrid },
    { id: "standard", title: "Standard", icon: Settings2 },
    { id: "moderation", title: "Moderation", icon: ShieldCheck },
    { id: "antispam", title: "Antispam", icon: Gamepad2 },
    { id: "fun", title: "Fun", icon: Users },
    { id: "server", title: "Server", icon: Zap },
    { id: "levelsystem", title: "Levelsystem", icon: Globe },
];

export const COMMANDS: Command[] = [
    //////////////
    // Standard Commands
    //////////////
    {
        name: "about",
        description: "Zeigt Informationen über den Bot an",
        category: "standard",
        usage: "/about",
        badges: ["standard"],
    },
    {
        name: "help",
        description: "Zeigt die Hilfe für den Bot an",
        category: "standard",
        usage: "/help [command]",
        badges: ["standard"],
    },
    {
        name: "user language set",
        description: "Setzt die Sprache für den Benutzer",
        category: "standard",
        usage: "/user language set [language]",
        badges: ["standard"]
    },
    {
        name: "user language show",
        description: "Zeigt die aktuelle Sprache des Benutzers an",
        category: "standard",
        usage: "/user language show",
        badges: ["standard"]
    },
    {
        name: "user data get",
        description: "Rufe deine gespeicherten Daten ab",
        category: "standard",
        usage: "/user data get",
        badges: ["standard"]
    },
    {
        name: "user data delete",
        description: "Lösche deine gespeicherten Daten",
        category: "standard",
        usage: "/user data delete",
        badges: ["standard"]
    },
    /////////////
    // Moderation Commands
    /////////////
    {
        name: "mod ban",
        description: "Bannt einen Benutzer vom Server",
        category: "moderation",
        usage: "/mod ban [user] [reason] [notify_user]",
        badges: ["moderation"]
    },
    {
        name: "mod kick",
        description: "Kickt einen Benutzer vom Server",
        category: "moderation",
        usage: "/mod kick [user] [reason] [notify_user]",
        badges: ["moderation"]
    },
    {
        name: "mod timeout",
        description: "Stummschaltet einen Benutzer auf dem Server",
        category: "moderation",
        usage: "/mod timeout [user] [duration] [reason] [notify_user]",
        badges: ["moderation"]
    },
    {
        name: "mod untimeout",
        description: "Entfernt die Stummschaltung eines Benutzers auf dem Server",
        category: "moderation",
        usage: "/mod untimeout [user] [reason] [notify_user]",
        badges: ["moderation"]
    },
    {
        name: "mod slowmode",
        description: "Aktiviert den Slowmodus für einen Kanal",
        category: "moderation",
        usage: "/mod slowmode [duration] [reason]",
        badges: ["moderation"]
    },
    {
        name: "mod votekick",
        description: "Startet eine Abstimmung, um einen Benutzer vom Server zu kicken",
        category: "moderation",
        usage: "/mod votekick [user] [reason] [duration]",
        badges: ["moderation"]
    },
    {
        name: "mod warn",
        description: "Warnt einen Benutzer auf dem Server",
        category: "moderation",
        usage: "/mod warn [user] [reason]",
        badges: ["moderation"]
    },
    {
        name: "mod warnings",
        description: "Zeigt die Warnungen eines Benutzers an",
        category: "moderation",
        usage: "/mod warnings [user]",
        badges: ["moderation"]
    },
    {
        name: "mod unwarn",
        description: "Entfernt eine Warnung von einem Benutzer auf dem Server",
        category: "moderation",
        usage: "/mod unwarn [user] [warning_id]",
        badges: ["moderation"]
    },
    {
        name: "mod clearwarnings",
        description: "Entfernt alle Warnungen von einem Benutzer auf dem Server",
        category: "moderation",
        usage: "/mod clearwarnings [user]",
        badges: ["moderation"]
    },
    /////////////
    // Antispam Commands
    /////////////


    /////////////
    // Fun Commands
    /////////////
    {
        name: "connect4",
        description: "Startet ein Spiel von Vier Gewinnt gegen den Bot oder einen anderen Benutzer",
        category: "fun",
        usage: "/connect4 [user] [difficulty]",
        badges: ["fun"]
    },
    {
        name: "tictactoe",
        description: "Startet ein Spiel von Tic Tac Toe gegen den Bot oder einen anderen Benutzer",
        category: "fun",
        usage: "/tictactoe [user] [difficulty]",
        badges: ["fun"]
    },
    {
        name: "connect4stats",
        description: "Zeigt die Statistiken des Benutzers für das Spiel Vier Gewinnt an",
        category: "fun",
        usage: "/connect4stats [user]",
        badges: ["fun"]
    },
    {
        name: "tictactoestats",
        description: "Zeigt die Statistiken des Benutzers für das Spiel Tic Tac Toe an",
        category: "fun",
        usage: "/tictactoestats [user]",
        badges: ["fun"]
    },

    /////////////
    // Levelsystem Commands
    /////////////
    {
        name: "levelsystem leaderboard",
        description: "Zeigt das Levelsystem-Ranglisten-Board an",
        category: "levelsystem",
        usage: "/levelsystem leaderboard [anzahl]",
        badges: ["levelsystem"]
    },
    {
        name: "levelsystem profil",
        description: "Zeigt das Levelsystem-Profil eines Benutzers an",
        category: "levelsystem",
        usage: "/levelsystem profil [user]",
        badges: ["levelsystem"]
    },
    {
        name: "levelsystem prestige",
        description: "Prestigiert den Benutzer im Levelsystem",
        category: "levelsystem",
        usage: "/levelsystem prestige",
        badges: ["levelsystem"]
    },
    {
        name: "levelsystem analytics",
        description: "Zeigt die Levelsystem-Analysen des Servers an",
        category: "levelsystem",
        usage: "/levelsystem analytics",
        badges: ["levelsystem"]
    },
    {
        name: "levelsystem export_data",
        description: "Exportiert die Levelsystem-Daten des Servers",
        category: "levelsystem",
        usage: "/levelsystem export_data",
        badges: ["levelsystem"]
    },
    {
        name: "levelsystem enable",
        description: "Aktiviert das Levelsystem auf dem Server",
        category: "levelsystem",
        usage: "/levelsystem enable",
        badges: ["levelsystem"]
    },
    {
        name: "levelsystem disable",
        description: "Deaktiviert das Levelsystem auf dem Server",
        category: "levelsystem",
        usage: "/levelsystem disable",
        badges: ["levelsystem"]
    },
    {
        name: "levelsystem status",
        description: "Zeigt den Status des Levelsystems auf dem Server an",
        category: "levelsystem",
        usage: "/levelsystem status",
        badges: ["levelsystem"]
    },
    {
        name: "levelsystem set_level",
        description: "Setzt das Level eines Benutzers im Levelsystem",
        category: "levelsystem",
        usage: "/levelsystem set_level [user] [level]",
        badges: ["levelsystem"]
    },
    {
        name: "levelsystem add_xp",
        description: "Fügt einem Benutzer XP im Levelsystem hinzu",
        category: "levelsystem",
        usage: "/levelsystem add_xp [user] [xp]",
        badges: ["levelsystem"]
    },
    {
        name: "levelsystem set_messages",
        description: "Setzt die Nachrichten des Levelsystems",
        category: "levelsystem",
        usage: "/levelsystem set_messages [user] [messages]",
        badges: ["levelsystem"]
    },
    {
        name: "levelsystem reset_user",
        description: "Setzt die Levelsystem-Daten eines Benutzers zurück",
        category: "levelsystem",
        usage: "/levelsystem reset_user [user]",
        badges: ["levelsystem"]
    },
    {
        name: "levelrole add",
        description: "Fügt eine Rolle im Levelsystem hinzu",
        category: "levelsystem",
        usage: "/levelrole add [rolle] [level]",
        badges: ["levelrole"]
    },
    {
        name: "levelrole add_multiple",
        description: "Fügt mehrere Rollen im Levelsystem hinzu",
        category: "levelsystem",
        usage: "/levelrole add_multiple [rollen] [level]",
        badges: ["levelrole"]
    },
    {
        name: "levelrole edit",
        description: "Bearbeitet eine Rolle im Levelsystem",
        category: "levelsystem",
        usage: "/levelrole edit [rolle] [level]",
        badges: ["levelrole"]
    },
    {
        name: "levelrole remove",
        description: "Entfernt eine Rolle im Levelsystem",
        category: "levelsystem",
        usage: "/levelrole remove [rolle]",
        badges: ["levelrole"]
    },
    {
        name: "levelrole list",
        description: "Listet alle Rollen im Levelsystem auf",
        category: "levelsystem",
        usage: "/levelrole list",
        badges: ["levelrole"]
    },
    {
        name: "xpboost add_global",
        description: "fügt einen globalen XP Boost hinzu",
        category: "levelsystem",
        usage: "/xpboost add_global [multiplier] [dauer_stunden]",
        badges: ["xpboost"]
    },
    {
        name: "xpboost add_user",
        description: "fügt einen persönlichen XP Boost hinzu",
        category: "levelsystem",
        usage: "/xpboost add_user [multiplier] [dauer_stunden]",
        badges: ["xpboost"]
    },
    {
        name: "levelconfig xp_settings",
        description: "ändert die XP-Einstellungen des Levelsystems",
        category: "levelsystem",
        usage: "/levelconfig xp_settings [setting] [value]",
        badges: ["levelconfig"]
    },
    {
        name: "levelconfig channel_multiplier",
        description: "ändert den Kanal-Multiplikator des Levelsystems",
        category: "levelsystem",
        usage: "/levelconfig channel_multiplier [channel] [multiplier]",
        badges: ["levelconfig"]
    },
    {
        name: "levelconfig blacklist_channel",
        description: "fügt einen Kanal zur schwarzen Liste des Levelsystems hinzu",
        category: "levelsystem",
        usage: "/levelconfig blacklist_channel [channel]",
        badges: ["levelconfig"]
    },
    {
        name: "levelconfig levelup_channel",
        description: "ändert den Level-Up-Kanal des Levelsystems",
        category: "levelsystem",
        usage: "/levelconfig levelup_channel [channel]",
        badges: ["levelconfig"]
    },
    {
        name: "levelconfig prestige_settings",
        description: "ändert die Prestige-Einstellungen des Levelsystems",
        category: "levelsystem",
        usage: "/levelconfig prestige_settings [setting] [value]",
        badges: ["levelconfig"]
    }
];
