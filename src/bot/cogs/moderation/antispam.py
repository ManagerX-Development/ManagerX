import logging
import re
import time
from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone

import discord
import ezcord
from discord import SlashCommandGroup

from mxmariadb import AntiSpamDatabase as SpamDB


logger = logging.getLogger(__name__)
antispam = SlashCommandGroup("antispam")


def _normalize_content(content: str) -> str:
    return re.sub(r"\s+", " ", content).strip().casefold()


class AntiSpam(ezcord.Cog):
    def __init__(self, bot: ezcord.Bot):
        self.bot = bot
        self.db = SpamDB()
        self.user_messages = defaultdict(lambda: defaultdict(deque))
        self.recent_actions = {}
        self.settings_cache = {}
        self.whitelist_cache = {}

    async def get_settings(self, guild_id: int):
        cached = self.settings_cache.get(guild_id)
        now = time.monotonic()
        if cached and now - cached[0] < 15:
            return cached[1]
        settings = await self.db.get_spam_settings(guild_id)
        self.settings_cache[guild_id] = (now, settings)
        return settings

    def invalidate_settings(self, guild_id: int):
        self.settings_cache.pop(guild_id, None)

    async def is_whitelisted(self, guild_id: int, user_id: int):
        cached = self.whitelist_cache.get(guild_id)
        now = time.monotonic()
        if cached and now - cached[0] < 60:
            return user_id in cached[1]
        entries = await self.db.get_whitelist(guild_id)
        user_ids = {int(entry["user_id"]) for entry in entries}
        self.whitelist_cache[guild_id] = (now, user_ids)
        return user_id in user_ids

    @ezcord.Cog.listener()
    async def on_message(self, message: discord.Message):
        if message.author.bot or message.webhook_id or message.guild is None:
            return
        if message.author.guild_permissions.manage_messages:
            return

        guild_id = message.guild.id
        user_id = message.author.id
        try:
            settings = await self.get_settings(guild_id)
            if not settings or not settings.get("log_channel_id"):
                return
            if await self.is_whitelisted(guild_id, user_id):
                return
        except Exception:
            logger.exception("Anti-Spam-Einstellungen konnten für Guild %s nicht geladen werden", guild_id)
            return

        now = datetime.now(timezone.utc)
        window = self.user_messages[guild_id][user_id]
        cutoff = now - timedelta(seconds=int(settings.get("time_frame", 10)))
        while window and window[0][0] <= cutoff:
            window.popleft()

        normalized = _normalize_content(message.content)
        mention_count = len(message.mentions) + len(message.role_mentions)
        mention_limit = int(settings.get("mention_limit", 5) or 0)
        if mention_limit and message.mention_everyone:
            mention_count = max(mention_count, mention_limit + 1)
        window.append((now, normalized, mention_count))

        reason = None
        observed_count = 0
        duplicate_limit = int(settings.get("duplicate_limit", 3) or 0)
        max_messages = int(settings.get("max_messages", 5))

        if mention_limit and mention_count > mention_limit:
            reason, observed_count = "Erwähnungsflut", mention_count
        elif duplicate_limit and normalized:
            duplicate_count = sum(1 for _, content, _ in window if content == normalized)
            if duplicate_count >= duplicate_limit:
                reason, observed_count = "Wiederholte Nachricht", duplicate_count
        if reason is None and len(window) > max_messages:
            reason, observed_count = "Nachrichtenflut", len(window)

        if reason:
            await self.handle_spam_violation(message, settings, reason, observed_count)

    async def handle_spam_violation(self, message, settings, reason: str, observed_count: int):
        user = message.author
        guild = message.guild
        key = (guild.id, user.id)
        now = discord.utils.utcnow()
        last_action = self.recent_actions.get(key)
        if last_action and (now - last_action).total_seconds() < 60:
            return
        self.recent_actions[key] = now
        if len(self.recent_actions) > 5000:
            expiry = now - timedelta(minutes=10)
            self.recent_actions = {entry: stamp for entry, stamp in self.recent_actions.items() if stamp > expiry}

        preview = message.content[:500] or "<Nachricht ohne Text>"
        safe_preview = preview.replace("```", "` ` `")
        timeout_seconds = max(0, int(settings.get("timeout_seconds", 300) or 0))
        timeout_applied = False
        try:
            await self.db.log_spam(guild.id, user.id, f"[{reason}] {preview}", observed_count)
            if settings.get("delete_messages", True):
                delete_limit = 1 if reason == "Erwähnungsflut" else min(25, max(1, observed_count))
                await self.delete_recent_messages(
                    message.channel,
                    user,
                    limit=delete_limit,
                )

            bot_member = guild.me
            if timeout_seconds and bot_member and bot_member.guild_permissions.moderate_members:
                try:
                    await user.timeout_for(
                        timedelta(seconds=timeout_seconds),
                        reason=f"ManagerX Anti-Spam: {reason}",
                    )
                    timeout_applied = True
                except discord.Forbidden:
                    logger.warning("Anti-Spam darf User %s in Guild %s nicht timeouten", user.id, guild.id)
                except discord.HTTPException:
                    logger.exception("Anti-Spam-Timeout für User %s fehlgeschlagen", user.id)

            await self.send_spam_log(guild, user, message, settings, reason, observed_count, timeout_applied, safe_preview)
            action = f"für {timeout_seconds // 60} Min. timeoutet" if timeout_applied else "gestoppt und verwarnt"
            warning = discord.Embed(
                title="🛡️ Anti-Spam",
                description=f"{user.mention} wurde wegen **{reason.lower()}** {action}.",
                color=discord.Color.red() if timeout_applied else discord.Color.orange(),
            )
            warning.add_field(name="Erkannte Aktivität", value=f"{observed_count} Ereignisse", inline=True)
            warning.add_field(
                name="Grenzwert",
                value=f"{settings['max_messages']} Nachrichten / {settings['time_frame']} Sek.",
                inline=True,
            )
            await message.channel.send(embed=warning, delete_after=10, allowed_mentions=discord.AllowedMentions.none())
        except Exception:
            logger.exception("Anti-Spam-Aktion für User %s in Guild %s fehlgeschlagen", user.id, guild.id)
        finally:
            self.user_messages[guild.id][user.id].clear()

    async def send_spam_log(self, guild, user, message, settings, reason, observed_count, timeout_applied, preview):
        raw_channel_id = settings.get("log_channel_id")
        channel = guild.get_channel(int(raw_channel_id)) if raw_channel_id else None
        if channel is None:
            return
        embed = discord.Embed(
            title="Anti-Spam-Verstoß",
            color=discord.Color.red(),
            timestamp=datetime.now(timezone.utc),
        )
        embed.add_field(name="Mitglied", value=f"{user.mention} (`{user.id}`)", inline=True)
        embed.add_field(name="Kanal", value=message.channel.mention, inline=True)
        embed.add_field(name="Grund", value=reason, inline=True)
        embed.add_field(name="Erkannte Aktivität", value=str(observed_count), inline=True)
        embed.add_field(name="Aktion", value="Timeout" if timeout_applied else "Warnung", inline=True)
        embed.add_field(name="Nachricht", value=f"```{preview[:900]}```", inline=False)
        try:
            await channel.send(embed=embed, allowed_mentions=discord.AllowedMentions.none())
        except discord.HTTPException:
            logger.exception("Anti-Spam-Log konnte nicht in Guild %s gesendet werden", guild.id)

    async def delete_recent_messages(self, channel, user, limit=5):
        try:
            messages = []
            async for recent in channel.history(limit=100):
                if recent.author.id == user.id:
                    messages.append(recent)
                    if len(messages) >= limit:
                        break
            for recent in messages:
                try:
                    await recent.delete()
                except discord.NotFound:
                    continue
        except discord.Forbidden:
            logger.warning("Anti-Spam kann Nachrichten in Kanal %s nicht löschen", channel.id)
        except discord.HTTPException:
            logger.exception("Anti-Spam konnte Nachrichten in Kanal %s nicht löschen", channel.id)

    async def _require_manager(self, ctx):
        if ctx.guild is None or not ctx.author.guild_permissions.manage_guild:
            await ctx.respond("Du benötigst 'Server verwalten', um Anti-Spam-Einstellungen zu ändern.", ephemeral=True)
            return False
        return True

    @antispam.command(name="setup", description="Richte den Anti-Spam-Schutz ein.")
    async def setup_antispam(
        self,
        ctx: discord.ApplicationContext,
        log_channel: discord.TextChannel,
        max_messages: int = 5,
        time_frame: int = 10,
    ):
        if not await self._require_manager(ctx):
            return
        if not 1 <= max_messages <= 50 or not 1 <= time_frame <= 300:
            await ctx.respond("Nachrichtenlimit muss 1–50 und Zeitfenster 1–300 Sekunden sein.", ephemeral=True)
            return
        permissions = log_channel.permissions_for(ctx.guild.me)
        if not permissions.send_messages or not permissions.embed_links:
            await ctx.respond("Im Log-Kanal brauche ich 'Nachrichten senden' und 'Links einbetten'.", ephemeral=True)
            return
        await self.db.set_spam_settings(ctx.guild.id, max_messages, time_frame, log_channel.id)
        self.invalidate_settings(ctx.guild.id)
        await ctx.respond(
            f"Anti-Spam ist eingerichtet: **{max_messages} Nachrichten in {time_frame} Sekunden**. "
            "Wiederholungen und Erwähnungsfluten werden zusätzlich erkannt.",
            ephemeral=True,
        )

    @antispam.command(name="set", description="Ändere die Nachrichten-Grenzwerte.")
    async def set_parameters(
        self,
        ctx: discord.ApplicationContext,
        max_messages: int = None,
        time_frame: int = None,
    ):
        if not await self._require_manager(ctx):
            return
        settings = await self.db.get_spam_settings(ctx.guild.id)
        if not settings:
            await ctx.respond("Richte Anti-Spam zuerst mit `/antispam setup` ein.", ephemeral=True)
            return
        new_max = max_messages if max_messages is not None else settings["max_messages"]
        new_window = time_frame if time_frame is not None else settings["time_frame"]
        if not 1 <= new_max <= 50 or not 1 <= new_window <= 300:
            await ctx.respond("Nachrichtenlimit muss 1–50 und Zeitfenster 1–300 Sekunden sein.", ephemeral=True)
            return
        await self.db.set_spam_settings(
            ctx.guild.id, new_max, new_window, settings.get("log_channel_id"),
            settings.get("duplicate_limit", 3), settings.get("mention_limit", 5),
            settings.get("timeout_seconds", 300), settings.get("delete_messages", True),
        )
        self.invalidate_settings(ctx.guild.id)
        await ctx.respond(f"Grenzwerte aktualisiert: **{new_max} Nachrichten in {new_window} Sekunden**.", ephemeral=True)

    @antispam.command(name="log-channel", description="Ändere den Log-Kanal.")
    async def set_log_channel(self, ctx: discord.ApplicationContext, log_channel: discord.TextChannel):
        if not await self._require_manager(ctx):
            return
        permissions = log_channel.permissions_for(ctx.guild.me)
        if not permissions.send_messages or not permissions.embed_links:
            await ctx.respond("Im Log-Kanal brauche ich 'Nachrichten senden' und 'Links einbetten'.", ephemeral=True)
            return
        await self.db.set_log_channel(ctx.guild.id, log_channel.id)
        self.invalidate_settings(ctx.guild.id)
        await ctx.respond(f"Anti-Spam-Logs gehen jetzt an {log_channel.mention}.", ephemeral=True)

    @antispam.command(name="view", description="Zeige die Anti-Spam-Einstellungen.")
    async def view_settings(self, ctx: discord.ApplicationContext):
        settings = await self.db.get_spam_settings(ctx.guild.id)
        if not settings:
            await ctx.respond("Anti-Spam ist nicht eingerichtet. Nutze `/antispam setup`.", ephemeral=True)
            return
        channel_id = settings.get("log_channel_id")
        channel = ctx.guild.get_channel(int(channel_id)) if channel_id else None
        embed = discord.Embed(title="Anti-Spam-Einstellungen", color=discord.Color.blue())
        embed.add_field(name="Status", value="Aktiv" if channel else "Deaktiviert (kein Log-Kanal)", inline=False)
        embed.add_field(name="Nachrichten", value=f"{settings['max_messages']} in {settings['time_frame']} Sek.", inline=True)
        embed.add_field(name="Wiederholungen", value=str(settings.get("duplicate_limit", 3) or "Aus"), inline=True)
        embed.add_field(name="Erwähnungen", value=str(settings.get("mention_limit", 5) or "Aus"), inline=True)
        embed.add_field(name="Timeout", value=f"{settings.get('timeout_seconds', 300) // 60} Min." if settings.get("timeout_seconds") else "Aus", inline=True)
        embed.add_field(name="Nachrichten löschen", value="Ja" if settings.get("delete_messages", True) else "Nein", inline=True)
        embed.add_field(name="Log-Kanal", value=channel.mention if channel else "Nicht gesetzt", inline=True)
        await ctx.respond(embed=embed, ephemeral=True)

    @antispam.command(name="logs", description="Zeige die letzten Anti-Spam-Vorfälle.")
    async def view_logs(self, ctx: discord.ApplicationContext, limit: int = 10):
        if not await self._require_manager(ctx):
            return
        if not 1 <= limit <= 20:
            await ctx.respond("Limit muss zwischen 1 und 20 liegen.", ephemeral=True)
            return
        logs = await self.db.get_spam_logs(ctx.guild.id, limit)
        embed = discord.Embed(title="Letzte Anti-Spam-Vorfälle", color=discord.Color.orange())
        if not logs:
            embed.description = "Keine Vorfälle gespeichert."
        else:
            rows = []
            for entry in logs:
                preview = str(entry.get("message", ""))[:100].replace("`", "ˋ")
                rows.append(f"<@{entry['user_id']}> · {entry.get('timestamp')}\n`{preview}`")
            embed.description = "\n\n".join(rows)[:4000]
        await ctx.respond(embed=embed, ephemeral=True)

    @antispam.command(name="clear", description="Lösche alle Anti-Spam-Protokolle.")
    async def clear_logs(self, ctx: discord.ApplicationContext):
        if ctx.guild is None or not ctx.author.guild_permissions.administrator:
            await ctx.respond("Dafür brauchst du Administratorrechte.", ephemeral=True)
            return
        deleted = await self.db.clear_spam_logs(ctx.guild.id)
        await ctx.respond(f"{deleted} Anti-Spam-Protokolle gelöscht.", ephemeral=True)

    @antispam.command(name="whitelist", description="Nimm ein Mitglied von der Erkennung aus.")
    async def add_whitelist(self, ctx: discord.ApplicationContext, user: discord.Member):
        if not await self._require_manager(ctx):
            return
        await self.db.add_to_whitelist(ctx.guild.id, user.id, added_by=ctx.author.id)
        self.whitelist_cache.pop(ctx.guild.id, None)
        await ctx.respond(f"{user.mention} ist jetzt von Anti-Spam ausgenommen.", ephemeral=True)

    @antispam.command(name="unwhitelist", description="Entferne ein Mitglied von der Anti-Spam-Ausnahme.")
    async def remove_whitelist(self, ctx: discord.ApplicationContext, user: discord.Member):
        if not await self._require_manager(ctx):
            return
        removed = await self.db.remove_from_whitelist(ctx.guild.id, user.id)
        self.whitelist_cache.pop(ctx.guild.id, None)
        await ctx.respond("Ausnahme entfernt." if removed else "Das Mitglied war nicht auf der Ausnahmeliste.", ephemeral=True)

    @antispam.command(name="disable", description="Deaktiviere Anti-Spam für diesen Server.")
    async def disable_antispam(self, ctx: discord.ApplicationContext):
        if ctx.guild is None or not ctx.author.guild_permissions.administrator:
            await ctx.respond("Dafür brauchst du Administratorrechte.", ephemeral=True)
            return
        await self.db.disable_spam_settings(ctx.guild.id)
        self.invalidate_settings(ctx.guild.id)
        self.user_messages.pop(ctx.guild.id, None)
        await ctx.respond("Anti-Spam wurde deaktiviert.", ephemeral=True)


def setup(bot: ezcord.Bot):
    bot.add_cog(AntiSpam(bot))
