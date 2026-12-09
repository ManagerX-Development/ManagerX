# Copyright (c) 2026 OPPRO.NET Network
import discord
from discord.ext import commands, tasks
from discord import SlashCommandGroup
import ezcord
import io
import json
import logging
import gzip
from datetime import datetime, timezone

logger = logging.getLogger(__name__)

# Branding & Colors (Local Fallbacks)
SUCCESS_COLOR = 0x2ecc71
ERROR_COLOR = 0xe74c3c
AUTHOR = "ManagerX"
FOOTER = "ManagerX Bot"

# Emojis directly from UI module
try:
    from src.bot.ui.emojis import emoji_warn
except ImportError:
    emoji_warn = "⚠️"
from mxmariadb import (
    StatsDB, WarnDatabase, NotesDatabase, LevelDatabase,
    ProfileDB, SettingsDB,
    AntiSpamDatabase, TempVCDatabase, CMSDatabase, RobloxVerificationDatabase
)
from mxmariadb import (
    GlobalChatDatabase, EconomyDatabase
)

class Settings(ezcord.Cog):
    """Cog für Benutzereinstellungen, Sprache und Datenverwaltung."""

    user = SlashCommandGroup("user", "Benutzer-Einstellungen")
    language = user.create_subgroup("language", "Spracheinstellungen")
    data = user.create_subgroup("data", "Datenverwaltung (DSGVO)")

    def __init__(self, bot):
        self.bot = bot
        self.cleanup_expired_user_data.start()

    def cog_unload(self):
        self.cleanup_expired_user_data.cancel()

    @tasks.loop(hours=24)
    async def cleanup_expired_user_data(self):
        cleanup_jobs = (
            (GlobalChatDatabase(), 30),
            (AntiSpamDatabase(), 30),
            (NotesDatabase(), 30),
            (WarnDatabase(), 180),
        )
        for db, retention_days in cleanup_jobs:
            try:
                await db.ensure_connection()
                await db.cleanup_old_data(days=retention_days)
            except Exception:
                logger.exception("Scheduled privacy cleanup failed for %s", type(db).__name__)

    @cleanup_expired_user_data.before_loop
    async def before_cleanup_expired_user_data(self):
        await self.bot.wait_until_ready()

    AVAILABLE_LANGUAGES = {
        "de": "Deutsch 🇩🇪",
        "en": "English 🇬🇧"
    }

    # --- Spracheinstellungen ---

    @language.command(name="set", description="Setze deine bevorzugte Sprache.")
    @discord.option("lang", description="Wähle eine Sprache", choices=[
        discord.OptionChoice(name="Deutsch 🇩🇪", value="de"),
        discord.OptionChoice(name="English 🇬🇧", value="en")
    ])
    async def set_lang(self, ctx: discord.ApplicationContext, lang: str):
        db = SettingsDB()
        await db.ensure_connection()
        await db.set_user_language(ctx.author.id, lang)
        
        msg = "✅ Sprache auf **Deutsch 🇩🇪** gesetzt." if lang == "de" else "✅ Language set to **English 🇬🇧**."
        await ctx.respond(msg, ephemeral=True)

    @language.command(name="show", description="Zeigt deine aktuell eingestellte Sprache.")
    async def show_lang(self, ctx: discord.ApplicationContext):
        db = SettingsDB()
        await db.ensure_connection()
        lang = await db.get_user_language(ctx.author.id)
        
        lang_name = self.AVAILABLE_LANGUAGES.get(lang, "English 🇬🇧")
        await ctx.respond(f"🌍 Deine aktuelle Sprache ist: **{lang_name}**", ephemeral=True)

    # --- Daten-Export (DSGVO Art. 15) ---

    @data.command(name="get", description="Erhalte einen komprimierten Export deiner Bot-Daten (JSON).")
    async def get_user_data(self, ctx: discord.ApplicationContext):
        """Erstellt ein Datenpaket aus allen verknüpften Datenbanken."""
        await ctx.defer(ephemeral=True)
        uid = ctx.author.id

        export_data = {
            "metadata": {
                "user_id": uid,
                "exported_at": datetime.now(timezone.utc).isoformat(),
                "source": "ManagerX",
                "scope": "In den vom Bot genutzten Datenbanken gespeicherte, dieser Discord-ID zugeordnete Datensätze"
            },
            "content": {}
        }

        try:
            dbs = {
                "settings": SettingsDB(),
                "statistics": StatsDB(),
                "levels": LevelDatabase(),
                "profile": ProfileDB(),
                "roblox_verification": RobloxVerificationDatabase(),
                "economy": EconomyDatabase(),
                "global_chat": GlobalChatDatabase(),
                "anti_spam": AntiSpamDatabase(),
                "temporary_voice_channels": TempVCDatabase(),
                "warnings": WarnDatabase(),
                "notes": NotesDatabase(),
                "feedback": CMSDatabase(),
            }
            for db in dbs.values():
                await db.ensure_connection()

            export_data["content"]["settings"] = {
                "language": await dbs["settings"].get_user_language(uid)
            }
            export_data["content"]["statistics"] = await dbs["statistics"].get_user_privacy_data(uid)
            export_data["content"]["levels"] = await dbs["levels"].get_user_privacy_data(uid)
            export_data["content"]["profile"] = await dbs["profile"].get_user_privacy_data(uid)
            export_data["content"]["roblox_verification"] = await dbs["roblox_verification"].get_user_privacy_data(uid)
            export_data["content"]["economy"] = await dbs["economy"].get_user_privacy_data(uid)
            export_data["content"]["global_chat"] = await dbs["global_chat"].get_user_privacy_data(uid)
            export_data["content"]["anti_spam"] = await dbs["anti_spam"].get_user_privacy_data(uid)
            export_data["content"]["temporary_voice_channels"] = await dbs["temporary_voice_channels"].get_user_privacy_data(uid)
            export_data["content"]["warnings"] = await dbs["warnings"].get_user_privacy_data(uid)
            export_data["content"]["notes"] = await dbs["notes"].get_user_privacy_data(uid)
            export_data["content"]["feedback"] = await dbs["feedback"].get_user_privacy_data(uid)

        except Exception:
            logger.exception("User data export failed")
            await ctx.followup.send(
                "Der vollständige Datenexport konnte nicht erstellt werden. "
                "Es wurden keine unvollständigen Daten als vollständiger Export ausgegeben. "
                "Bitte versuche es später erneut oder kontaktiere den Datenschutzkontakt.",
                ephemeral=True
            )
            return

        # JSON Datei erstellen
        json_str = json.dumps(export_data, indent=2, ensure_ascii=False, default=str)
        compressed_json = gzip.compress(json_str.encode("utf-8"))
        if len(compressed_json) > 8 * 1024 * 1024:
            await ctx.followup.send(
                "Dein Datenexport ist zu groß für den direkten Versand über Discord. "
                "Bitte kontaktiere den Datenschutzkontakt, damit wir dir den Export bereitstellen.",
                ephemeral=True
            )
            return
        file = discord.File(
            io.BytesIO(compressed_json),
            filename=f"managerx_data_{uid}.json.gz"
        )

        embed = discord.Embed(
            title="📂 Dein Daten-Export",
            description="Im Anhang findest du die in den ManagerX-Datenbanken gespeicherten Daten, die deiner Discord-ID zugeordnet sind.",
            color=SUCCESS_COLOR
        )
        embed.set_footer(text=FOOTER)
        await ctx.followup.send(embed=embed, file=file, ephemeral=True)

    # --- Daten-Löschung (DSGVO Art. 17) ---

    @data.command(name="delete", description="Lösche deine persönlichen Daten permanent.")
    async def delete_all_data(self, ctx: discord.ApplicationContext):
        embed = discord.Embed(
            title=f"{emoji_warn} ACHTUNG: Datenlöschung",
            description=(
                "Möchtest du deine persönlichen Daten wirklich löschen?\n\n"
                "**Gelöscht werden:** gespeicherte Statistiken, Levels, Profile, Einstellungen, "
                "Globalchat-Verläufe, Anti-Spam-Einträge, Voice-Channel-Zuordnungen, "
                "Wirtschaftsdaten, Warnungen, Notizen, Roblox-Kontoverknüpfungen und "
                "ausstehende Roblox-Verifizierungen sowie an ManagerX gesendetes Feedback.\n"
                "**Hinweis:** Bereits in Discord-Nachrichten oder Server-Logs veröffentlichte Inhalte "
                "werden durch diesen Befehl nicht aus Discord entfernt.\n\n"
                "Dieser Vorgang kann nicht rückgängig gemacht werden!"
            ),
            color=ERROR_COLOR
        )
        embed.set_author(name=AUTHOR)
        embed.set_footer(text=FOOTER)

        view = DeletionView(ctx.author.id, self.bot)
        await ctx.respond(embed=embed, view=view, ephemeral=True)

# --- Views für den Löschprozess ---

class DeletionView(discord.ui.View):
    def __init__(self, user_id, bot):
        super().__init__(timeout=60)
        self.user_id = user_id
        self.bot = bot

    @discord.ui.button(label="Fortfahren", style=discord.ButtonStyle.danger, emoji="🗑️")
    async def delete_button(self, button: discord.ui.Button, interaction: discord.Interaction):
        if interaction.user.id != self.user_id:
            return await interaction.response.send_message("Nicht dein Menü!", ephemeral=True)

        embed = discord.Embed(
            title="⚠️ LETZTE BESTÄTIGUNG",
            description="Möchtest du die deiner Discord-ID zugeordneten Daten unwiderruflich löschen?",
            color=ERROR_COLOR
        )
        view = DeletionConfirmationView(self.user_id, self.bot)
        await interaction.response.edit_message(embed=embed, view=view)

class DeletionConfirmationView(discord.ui.View):
    def __init__(self, user_id, bot):
        super().__init__(timeout=60)
        self.user_id = user_id
        self.bot = bot

    @discord.ui.button(label="JA, ALLES LÖSCHEN", style=discord.ButtonStyle.danger, emoji="🔥")
    async def confirm_button(self, button: discord.ui.Button, interaction: discord.Interaction):
        if interaction.user.id != self.user_id:
            return await interaction.response.send_message("Nicht dein Menü!", ephemeral=True)

        await interaction.response.defer()
        uid = self.user_id
        deletions = (
            (StatsDB(), "delete_user_data"),
            (LevelDatabase(), "delete_user_data"),
            (ProfileDB(), "delete_user_data"),
            (RobloxVerificationDatabase(), "delete_user_data"),
            (SettingsDB(), "delete_user_data"),
            (GlobalChatDatabase(), "delete_user_data"),
            (AntiSpamDatabase(), "delete_user_data"),
            (TempVCDatabase(), "delete_user_data"),
            (EconomyDatabase(), "delete_user_data"),
            (WarnDatabase(), "delete_user_data"),
            (NotesDatabase(), "delete_user_data"),
            (CMSDatabase(), "delete_user_privacy_data"),
        )
        failed_deletions = []
        for db, method_name in deletions:
            try:
                await db.ensure_connection()
                if await getattr(db, method_name)(uid) is False:
                    failed_deletions.append(type(db).__name__)
            except Exception:
                failed_deletions.append(type(db).__name__)
                logger.exception("User data deletion failed for %s", type(db).__name__)

        if failed_deletions:
            logger.error(
                "User data deletion was partial; failed data stores: %s",
                ", ".join(failed_deletions)
            )
            embed = discord.Embed(
                title="⚠️ Löschung nicht vollständig",
                description=(
                    "Mindestens ein Datenbereich konnte nicht gelöscht werden. "
                    "Die Löschung kann teilweise erfolgt sein. Bitte kontaktiere den Datenschutzkontakt "
                    "und nenne dabei deine Discord-ID, damit die Anfrage geprüft werden kann."
                ),
                color=ERROR_COLOR
            )
            return await interaction.edit_original_response(embed=embed, view=None)

        embed = discord.Embed(
            title="✅ Löschung erfolgreich",
            description=(
                "Die deiner Discord-ID zugeordneten Daten wurden aus den ManagerX-Datenbanken gelöscht. "
                "In Discord veröffentlichte Nachrichten oder Server-Logs sind davon nicht betroffen."
            ),
            color=SUCCESS_COLOR
        )
        await interaction.edit_original_response(embed=embed, view=None)

    @discord.ui.button(label="Abbrechen", style=discord.ButtonStyle.secondary)
    async def cancel_button(self, button: discord.ui.Button, interaction: discord.Interaction):
        if interaction.user.id != self.user_id:
            return await interaction.response.send_message("Nicht dein Menü!", ephemeral=True)
        await interaction.response.edit_message(content="Abgebrochen.", embed=None, view=None)

def setup(bot):
    bot.add_cog(Settings(bot))