import logging

import discord
from discord.ext import commands, tasks


logger = logging.getLogger(__name__)


class RoleFeatures(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self._audit_cursors = {}
        self._audit_permission_warnings = set()
        self._member_cache_warnings = set()

    def cog_unload(self):
        self._reconcile_members.cancel()

    async def _settings(self, guild_id):
        if not hasattr(self.bot, "settings_db"):
            return {}
        await self.bot.settings_db.ensure_connection()
        return await self.bot.settings_db.get_role_feature_settings(guild_id)

    async def _sync_member(self, member, settings):
        if settings.get("nametag_enabled"):
            await self._apply_nametag(member, settings)
        if settings.get("role_sync_enabled"):
            await self._apply_role_sync(member, settings)

    async def reconcile_guild(self, guild, settings=None):
        """Apply current settings to cached members after a dashboard save."""
        settings = settings if settings is not None else await self._settings(guild.id)
        for member in tuple(guild.members):
            try:
                await self._sync_member(member, settings)
            except Exception:
                logger.exception("Role-Features-Abgleich für Mitglied %s in Guild %s fehlgeschlagen", member.id, guild.id)

    async def _apply_nametag(self, member, settings):
        mappings = settings.get("nametag_mappings", [])
        applicable = []
        for item in mappings:
            try:
                role = member.guild.get_role(int(item.get("role_id", 0)))
            except (TypeError, ValueError):
                continue
            if role and role in member.roles:
                applicable.append((role.position, item.get("name", "")))

        if not applicable:
            return

        template = max(applicable, key=lambda entry: entry[0])[1]
        name = template.replace("{name}", member.name).strip()[:32]
        bot_member = member.guild.me
        if member.nick == name or not bot_member or bot_member.top_role <= member.top_role:
            return

        try:
            await member.edit(nick=name, reason="ManagerX Nametag: höchste konfigurierte Rolle")
        except discord.HTTPException as exc:
            logger.warning("Nametag für Mitglied %s in Guild %s fehlgeschlagen: %s", member.id, member.guild.id, exc)

    async def _apply_role_sync(self, member, settings):
        mappings = settings.get("role_sync_mappings", [])
        try:
            source_ids = {int(item["source_role_id"]) for item in mappings}
            managed_targets = {int(role_id) for item in mappings for role_id in item.get("target_role_ids", [])}
        except (KeyError, TypeError, ValueError):
            logger.warning("Ungültige Role-Sync-Zuordnung in Guild %s", member.guild.id)
            return

        active_sources = {role.id for role in member.roles if role.id in source_ids}
        targets = set()
        for item in mappings:
            try:
                if int(item["source_role_id"]) in active_sources:
                    targets.update(int(role_id) for role_id in item.get("target_role_ids", []))
            except (KeyError, TypeError, ValueError):
                continue

        bot_member = member.guild.me
        if not bot_member:
            return

        add_roles = [member.guild.get_role(role_id) for role_id in targets]
        add_roles = [
            role for role in add_roles
            if role and not role.managed and role < bot_member.top_role and role not in member.roles
        ]
        remove_roles = [
            role for role in member.roles
            if role.id in managed_targets - targets
            and not role.managed
            and role < bot_member.top_role
        ]
        try:
            if add_roles:
                await member.add_roles(*add_roles, reason="ManagerX Role Sync")
            if remove_roles:
                await member.remove_roles(*remove_roles, reason="ManagerX Role Sync")
        except discord.HTTPException as exc:
            logger.warning("Role-Sync für Mitglied %s in Guild %s fehlgeschlagen: %s", member.id, member.guild.id, exc)

    async def _audit_changed_member_ids(self, guild):
        bot_member = guild.me
        if not bot_member or not bot_member.guild_permissions.view_audit_log:
            if guild.id not in self._audit_permission_warnings:
                logger.warning("ManagerX fehlt 'Audit-Log ansehen' in Guild %s; Live-Events und 5-Minuten-Abgleich bleiben aktiv.", guild.id)
                self._audit_permission_warnings.add(guild.id)
            return set()

        cursor = self._audit_cursors.get(guild.id)
        after = discord.Object(id=cursor) if cursor else None
        try:
            entries = [entry async for entry in guild.audit_logs(limit=100, after=after)]
        except discord.Forbidden:
            if guild.id not in self._audit_permission_warnings:
                logger.warning("Discord verweigert ManagerX den Zugriff auf das Audit-Log in Guild %s.", guild.id)
                self._audit_permission_warnings.add(guild.id)
            return set()
        except discord.HTTPException as exc:
            logger.warning("Audit-Log-Abfrage für Guild %s fehlgeschlagen: %s", guild.id, exc)
            return set()

        if not entries:
            return set()

        self._audit_cursors[guild.id] = max(entry.id for entry in entries)
        member_actions = {
            discord.AuditLogAction.member_update,
            discord.AuditLogAction.member_role_update,
        }
        return {
            entry.target.id
            for entry in entries
            if entry.action in member_actions and getattr(entry.target, "id", None) is not None
        }

    @commands.Cog.listener()
    async def on_ready(self):
        if not self._reconcile_members.is_running():
            self._reconcile_members.start()

    @tasks.loop(minutes=5)
    async def _reconcile_members(self):
        for guild in self.bot.guilds:
            try:
                settings = await self._settings(guild.id)
                if not settings.get("nametag_enabled") and not settings.get("role_sync_enabled"):
                    continue

                changed_member_ids = await self._audit_changed_member_ids(guild)
                members = tuple(guild.members)
                if not guild.chunked and guild.id not in self._member_cache_warnings:
                    logger.warning(
                        "Mitglieder-Cache für Guild %s ist noch nicht vollständig; der Abgleich prüft aktuell %s gecachte Mitglieder.",
                        guild.id,
                        len(members),
                    )
                    self._member_cache_warnings.add(guild.id)

                members_by_id = {member.id: member for member in members}
                ordered_members = [members_by_id.pop(member_id) for member_id in changed_member_ids if member_id in members_by_id]
                ordered_members.extend(members_by_id.values())
                for member in ordered_members:
                    try:
                        await self._sync_member(member, settings)
                    except Exception:
                        logger.exception("Role-Features-Abgleich für Mitglied %s in Guild %s fehlgeschlagen", member.id, guild.id)
            except Exception:
                logger.exception("Role-Features-Abgleich für Guild %s fehlgeschlagen", guild.id)

    @_reconcile_members.before_loop
    async def _before_reconcile_members(self):
        await self.bot.wait_until_ready()

    @commands.Cog.listener()
    async def on_member_join(self, member):
        try:
            await self._sync_member(member, await self._settings(member.guild.id))
        except Exception:
            logger.exception("Role-Features konnten beim Beitritt von Mitglied %s nicht angewendet werden", member.id)

    @commands.Cog.listener()
    async def on_member_update(self, before, after):
        roles_changed = before.roles != after.roles
        nickname_changed = before.nick != after.nick
        if not roles_changed and not nickname_changed:
            return

        try:
            settings = await self._settings(after.guild.id)
            if settings.get("nametag_enabled") and (roles_changed or nickname_changed):
                await self._apply_nametag(after, settings)
            if settings.get("role_sync_enabled") and roles_changed:
                await self._apply_role_sync(after, settings)
        except Exception:
            logger.exception("Role-Features konnten nach einer Mitgliederänderung für %s nicht angewendet werden", after.id)


async def setup(bot):
    await bot.add_cog(RoleFeatures(bot))
