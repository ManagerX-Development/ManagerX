import logging
import time
from collections import defaultdict, deque
from datetime import timedelta

import discord
from discord.ext import commands


logger = logging.getLogger(__name__)
RAID_ACTIVE_SECONDS = 300


class AntiRaid(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.join_times = defaultdict(deque)
        self.raid_until = {}
        self.settings_cache = {}

    async def _settings(self, guild_id: int):
        cached = self.settings_cache.get(guild_id)
        now = time.monotonic()
        if cached and now - cached[0] < 30:
            return cached[1]
        if not hasattr(self.bot, "settings_db"):
            return None
        settings = await self.bot.settings_db.get_antiraid_settings(guild_id)
        self.settings_cache[guild_id] = (now, settings)
        return settings

    def invalidate_settings(self, guild_id: int):
        self.settings_cache.pop(guild_id, None)

    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member):
        try:
            settings = await self._settings(member.guild.id)
            if not settings or not settings.get("enabled"):
                return

            guild_id = member.guild.id
            now = time.monotonic()
            window_seconds = int(settings.get("join_window_seconds", 10))
            joins = self.join_times[guild_id]
            while joins and now - joins[0] > window_seconds:
                joins.popleft()
            joins.append(now)

            active_until = self.raid_until.get(guild_id, 0)
            threshold_reached = len(joins) >= int(settings.get("join_threshold", 8))
            if threshold_reached:
                self.raid_until[guild_id] = max(active_until, now + RAID_ACTIVE_SECONDS)
                if active_until <= now:
                    await self._send_alert(member.guild, settings, len(joins), window_seconds)
                active_until = self.raid_until[guild_id]

            if now >= active_until:
                return
            await self._protect_joiner(member, settings)
        except Exception:
            logger.exception("Anti-Raid konnte den Beitritt von Mitglied %s in Guild %s nicht verarbeiten", member.id, member.guild.id)

    async def _protect_joiner(self, member: discord.Member, settings: dict):
        minimum_age_days = int(settings.get("min_account_age_days", 7) or 0)
        timeout_seconds = int(settings.get("timeout_seconds", 0) or 0)
        if minimum_age_days <= 0 or timeout_seconds <= 0:
            return

        account_age = discord.utils.utcnow() - member.created_at
        if account_age >= timedelta(days=minimum_age_days):
            return

        bot_member = member.guild.me
        if not bot_member or not bot_member.guild_permissions.moderate_members:
            logger.warning("Anti-Raid erkennt junges Konto %s, aber 'Mitglieder moderieren' fehlt in Guild %s", member.id, member.guild.id)
            return
        if member.top_role >= bot_member.top_role:
            logger.warning("Anti-Raid kann junges Konto %s wegen der Rollenposition nicht timeouten", member.id)
            return

        try:
            await member.timeout_for(
                timedelta(seconds=timeout_seconds),
                reason="ManagerX Anti-Raid: neues Konto während eines Join-Raids",
            )
        except discord.Forbidden:
            logger.warning("Discord verweigerte Anti-Raid-Timeout für Mitglied %s in Guild %s", member.id, member.guild.id)
            return
        except discord.HTTPException:
            logger.exception("Anti-Raid-Timeout für Mitglied %s fehlgeschlagen", member.id)
            return

        await self._send_member_action(member, settings, account_age, timeout_seconds)

    async def _send_alert(self, guild: discord.Guild, settings: dict, join_count: int, window_seconds: int):
        channel = self._log_channel(guild, settings)
        if not channel:
            return
        embed = discord.Embed(
            title="🚨 Möglicher Join-Raid erkannt",
            description=(
                f"**{join_count} Mitglieder** sind innerhalb von **{window_seconds} Sekunden** beigetreten.\n"
                f"Der Schutz bleibt für {RAID_ACTIVE_SECONDS // 60} Minuten aktiv."
            ),
            color=discord.Color.red(),
            timestamp=discord.utils.utcnow(),
        )
        embed.set_footer(text="ManagerX Anti-Raid")
        try:
            await channel.send(embed=embed, allowed_mentions=discord.AllowedMentions.none())
        except discord.HTTPException:
            logger.exception("Anti-Raid-Alarm konnte in Guild %s nicht gesendet werden", guild.id)

    async def _send_member_action(self, member: discord.Member, settings: dict, account_age: timedelta, timeout_seconds: int):
        channel = self._log_channel(member.guild, settings)
        if not channel:
            return
        age_minutes = max(0, int(account_age.total_seconds() // 60))
        embed = discord.Embed(
            title="Anti-Raid-Maßnahme",
            description=f"{member.mention} wurde während eines Join-Raids wegen eines jungen Kontos timeoutet.",
            color=discord.Color.orange(),
            timestamp=discord.utils.utcnow(),
        )
        embed.add_field(name="Kontoalter", value=f"{age_minutes} Minuten", inline=True)
        embed.add_field(name="Timeout", value=f"{timeout_seconds // 60} Minuten", inline=True)
        try:
            await channel.send(embed=embed, allowed_mentions=discord.AllowedMentions.none())
        except discord.HTTPException:
            logger.exception("Anti-Raid-Maßnahme konnte in Guild %s nicht protokolliert werden", member.guild.id)

    @staticmethod
    def _log_channel(guild: discord.Guild, settings: dict):
        try:
            channel_id = int(settings.get("log_channel_id") or 0)
        except (TypeError, ValueError):
            return None
        channel = guild.get_channel(channel_id)
        if channel is None:
            return None
        permissions = channel.permissions_for(guild.me)
        return channel if permissions.send_messages and permissions.embed_links else None


def setup(bot):
    bot.add_cog(AntiRaid(bot))
