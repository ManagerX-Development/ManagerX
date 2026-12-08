import logging

import discord
import ezcord
from discord.commands import Option, SlashCommandGroup

from mxmariadb.backup_db import GuildBackupDatabase

logger = logging.getLogger(__name__)


class Backup(ezcord.Cog):
    """Back up and restore Discord server roles, channels, and permissions."""

    def __init__(self, bot):
        self.bot = bot
        self.db = GuildBackupDatabase()

    backup = SlashCommandGroup("backup", "Erstelle und verwalte Server-Backups")

    @staticmethod
    def _serialize_overwrites(channel):
        serialized = []
        for target, overwrite in channel.overwrites.items():
            if isinstance(target, discord.Role):
                target_type = "role"
            elif isinstance(target, discord.Member):
                target_type = "member"
            else:
                continue
            allow, deny = overwrite.pair()
            serialized.append({
                "type": target_type,
                "id": target.id,
                "allow": allow.value,
                "deny": deny.value,
            })
        return serialized

    @classmethod
    def _serialize_channel(cls, channel):
        kind = channel.type.name
        if kind not in {
            "category", "text", "news", "voice", "stage_voice", "forum",
        }:
            return None

        data = {
            "id": channel.id,
            "name": channel.name,
            "type": kind,
            "position": channel.position,
            "category_id": channel.category_id,
            "permissions_synced": getattr(channel, "permissions_synced", False),
            "overwrites": cls._serialize_overwrites(channel),
        }

        if kind in {"text", "news"}:
            data.update({
                "topic": channel.topic,
                "nsfw": channel.nsfw,
                "slowmode_delay": channel.slowmode_delay,
                "default_auto_archive_duration": channel.default_auto_archive_duration,
                "default_thread_slowmode_delay": channel.default_thread_slowmode_delay,
            })
        elif kind in {"voice", "stage_voice"}:
            data.update({
                "bitrate": channel.bitrate,
                "user_limit": channel.user_limit,
                "rtc_region": str(channel.rtc_region) if channel.rtc_region else None,
                "video_quality_mode": channel.video_quality_mode.value,
                "slowmode_delay": channel.slowmode_delay,
                "nsfw": channel.nsfw,
            })
            if kind == "stage_voice":
                data["topic"] = channel.topic
        elif kind == "forum":
            data.update({
                "topic": channel.topic,
                "nsfw": channel.nsfw,
                "slowmode_delay": channel.slowmode_delay,
                "default_auto_archive_duration": channel.default_auto_archive_duration,
                "default_thread_slowmode_delay": channel.default_thread_slowmode_delay,
                "default_sort_order": (
                    channel.default_sort_order.value
                    if channel.default_sort_order is not None else None
                ),
                "available_tags": [
                    {"name": tag.name, "moderated": tag.moderated}
                    for tag in channel.available_tags
                ],
            })
        return data

    @classmethod
    def _create_snapshot(cls, guild):
        roles = [
            {
                "id": role.id,
                "name": role.name,
                "permissions": role.permissions.value,
                "colour": role.colour.value,
                "hoist": role.hoist,
                "mentionable": role.mentionable,
                "position": role.position,
                "unicode_emoji": role.unicode_emoji,
            }
            for role in sorted(guild.roles, key=lambda item: item.position)
            if role != guild.default_role and not role.managed
        ]
        channels = []
        unsupported = 0
        for channel in guild.channels:
            serialized = cls._serialize_channel(channel)
            if serialized is None:
                unsupported += 1
            else:
                channels.append(serialized)

        return {
            "version": 1,
            "guild_id": guild.id,
            "everyone_role_id": guild.default_role.id,
            "guild_channels": {
                "afk_channel_id": guild.afk_channel.id if guild.afk_channel else None,
                "system_channel_id": guild.system_channel.id if guild.system_channel else None,
                "rules_channel_id": guild.rules_channel.id if guild.rules_channel else None,
                "public_updates_channel_id": (
                    guild.public_updates_channel.id if guild.public_updates_channel else None
                ),
                "afk_timeout": guild.afk_timeout,
            },
            "roles": roles,
            "channels": channels,
            "unsupported_channels": unsupported,
        }

    @staticmethod
    def _build_overwrites(guild, saved, role_map):
        overwrites = {}
        skipped = 0
        for item in saved:
            if item["type"] == "role":
                target = role_map.get(item["id"])
            else:
                target = guild.get_member(item["id"])
            if target is None:
                skipped += 1
                continue
            overwrites[target] = discord.PermissionOverwrite.from_pair(
                discord.Permissions(item["allow"]),
                discord.Permissions(item["deny"]),
            )
        return overwrites, skipped

    @staticmethod
    def _manage_guild(ctx):
        return ctx.guild is not None and ctx.author.guild_permissions.manage_guild

    async def create_guild_backup(self, guild, name: str, created_by: int):
        snapshot = self._create_snapshot(guild)
        backup_id = await self.db.create_backup(
            guild_id=guild.id,
            name=name,
            created_by=created_by,
            role_count=len(snapshot["roles"]),
            channel_count=len(snapshot["channels"]),
            payload=snapshot,
        )
        return {
            "id": backup_id,
            "name": name,
            "role_count": len(snapshot["roles"]),
            "channel_count": len(snapshot["channels"]),
            "unsupported_channels": snapshot["unsupported_channels"],
        }

    async def restore_guild(self, guild, backup_id: int):
        me = guild.me
        if me is None or not me.guild_permissions.manage_roles or not me.guild_permissions.manage_channels:
            raise PermissionError("Dem Bot fehlen die Rechte zum Verwalten von Rollen und Kanälen.")

        backup = await self.db.get_backup(guild.id, backup_id)
        if backup is None:
            raise LookupError("Dieses Backup wurde nicht gefunden.")

        snapshot = backup["payload"]
        if snapshot.get("version") != 1 or snapshot.get("guild_id") != guild.id:
            raise ValueError("Das Backup hat ein unbekanntes Format oder gehört zu einem anderen Server.")
        unsupported = snapshot.get("unsupported_channels", 0)
        if unsupported:
            raise ValueError(
                f"Das Backup enthält {unsupported} nicht unterstützte Kanaltypen; "
                "es wurde nichts gelöscht."
            )

        existing_channels = sorted(
            guild.channels,
            key=lambda channel: isinstance(channel, discord.CategoryChannel),
        )
        deleted_channels = 0
        delete_errors = []
        for channel in existing_channels:
            try:
                await channel.delete(reason=f"Replace channels with backup #{backup_id}")
                deleted_channels += 1
            except discord.HTTPException as exc:
                logger.warning(
                    "Could not delete channel %r before restoring backup %s: %s",
                    channel.name,
                    backup_id,
                    exc,
                )
                delete_errors.append(channel.name)

        if delete_errors:
            failed = ", ".join(delete_errors[:10])
            if len(delete_errors) > 10:
                failed += f" und {len(delete_errors) - 10} weitere"
            raise RuntimeError(
                f"{deleted_channels} Kanäle wurden entfernt, aber {len(delete_errors)} "
                f"konnten nicht gelöscht werden ({failed}). Das Backup wurde nicht angelegt, "
                "um eine gemischte Struktur zu vermeiden."
            )

        role_map = {snapshot["everyone_role_id"]: guild.default_role}
        errors = []
        roles_created = 0
        channels_created = 0
        skipped_overwrites = 0
        channel_map = {}

        for saved in sorted(snapshot["roles"], key=lambda item: item["position"]):
            try:
                role = await guild.create_role(
                    name=saved["name"],
                    permissions=discord.Permissions(saved["permissions"]),
                    colour=saved["colour"],
                    hoist=saved["hoist"],
                    mentionable=saved["mentionable"],
                    unicode_emoji=saved.get("unicode_emoji"),
                    reason=f"Restore backup #{backup_id}",
                )
                role_map[saved["id"]] = role
                roles_created += 1
            except discord.HTTPException as exc:
                logger.warning("Could not restore role %r from backup %s: %s", saved["name"], backup_id, exc)
                errors.append(f"Rolle {saved['name']}")

        positions = {}
        bot_top_position = me.top_role.position
        if any(item["position"] >= bot_top_position for item in snapshot["roles"]):
            errors.append("Rollenpositionen (Bot-Rollenhierarchie)")
        else:
            positions = {
                role_map[item["id"]]: item["position"]
                for item in snapshot["roles"]
                if item["id"] in role_map
            }
        if positions:
            try:
                await guild.edit_role_positions(
                    positions,
                    reason=f"Restore backup #{backup_id}",
                )
            except discord.Forbidden as exc:
                logger.debug("Bot cannot restore role positions from backup %s: %s", backup_id, exc)
                errors.append("Rollenpositionen (fehlende Rechte)")
            except discord.HTTPException as exc:
                logger.warning("Could not restore role positions from backup %s: %s", backup_id, exc)
                errors.append("Rollenpositionen")

        channels = snapshot["channels"]
        category_map = {}
        category_data = sorted(
            (item for item in channels if item["type"] == "category"),
            key=lambda item: item["position"],
        )
        other_channels = sorted(
            (item for item in channels if item["type"] != "category"),
            key=lambda item: item["position"],
        )

        for saved in category_data + other_channels:
            category = category_map.get(saved.get("category_id"))
            if saved.get("permissions_synced") and category is not None:
                overwrites = category.overwrites
            else:
                overwrites, skipped = self._build_overwrites(
                    guild,
                    saved.get("overwrites", []),
                    role_map,
                )
                skipped_overwrites += skipped
            common = {
                "name": saved["name"],
                "position": saved["position"],
                "overwrites": overwrites,
                "reason": f"Restore backup #{backup_id}",
            }
            try:
                kind = saved["type"]
                if kind == "category":
                    channel = await guild.create_category(**common)
                    category_map[saved["id"]] = channel
                elif kind in {"text", "news"}:
                    channel = await guild.create_text_channel(
                        **common,
                        category=category,
                        topic=saved.get("topic"),
                        nsfw=saved.get("nsfw", False),
                        slowmode_delay=saved.get("slowmode_delay", 0),
                        default_auto_archive_duration=saved.get(
                            "default_auto_archive_duration", 1440
                        ),
                        default_thread_slowmode_delay=saved.get(
                            "default_thread_slowmode_delay", 0
                        ),
                    )
                    if kind == "news":
                        try:
                            channel = await channel.edit(
                                type=discord.ChannelType.news,
                                reason=f"Restore backup #{backup_id}",
                            )
                        except discord.HTTPException as exc:
                            logger.warning(
                                "Could not convert restored channel %r to news: %s",
                                saved["name"],
                                exc,
                            )
                            errors.append(f"News-Typ für {saved['name']}")
                elif kind == "voice":
                    channel = await guild.create_voice_channel(
                        **common,
                        category=category,
                        bitrate=saved["bitrate"],
                        user_limit=saved["user_limit"],
                        rtc_region=saved.get("rtc_region"),
                        video_quality_mode=discord.VideoQualityMode(
                            saved["video_quality_mode"]
                        ),
                        slowmode_delay=saved.get("slowmode_delay", 0),
                        nsfw=saved.get("nsfw", False),
                    )
                elif kind == "stage_voice":
                    channel = await guild.create_stage_channel(
                        **common,
                        category=category,
                        topic=saved.get("topic", ""),
                        bitrate=saved["bitrate"],
                        user_limit=saved["user_limit"],
                        rtc_region=saved.get("rtc_region"),
                        video_quality_mode=discord.VideoQualityMode(
                            saved["video_quality_mode"]
                        ),
                        slowmode_delay=saved.get("slowmode_delay", 0),
                        nsfw=saved.get("nsfw", False),
                    )
                elif kind == "forum":
                    tags = [
                        discord.ForumTag(name=tag["name"], moderated=tag["moderated"])
                        for tag in saved.get("available_tags", [])
                    ]
                    channel = await guild.create_forum_channel(
                        **common,
                        category=category,
                        topic=saved.get("topic"),
                        nsfw=saved.get("nsfw", False),
                        slowmode_delay=saved.get("slowmode_delay", 0),
                        default_auto_archive_duration=saved.get(
                            "default_auto_archive_duration", 1440
                        ),
                        default_thread_slowmode_delay=saved.get(
                            "default_thread_slowmode_delay", 0
                        ),
                        available_tags=tags,
                        default_sort_order=(
                            discord.enums.SortOrder(saved["default_sort_order"])
                            if saved.get("default_sort_order") is not None else None
                        ),
                    )
                else:
                    continue
                channels_created += 1
                channel_map[saved["id"]] = channel
            except (discord.HTTPException, ValueError, TypeError) as exc:
                logger.warning(
                    "Could not restore channel %r from backup %s: %s",
                    saved["name"],
                    backup_id,
                    exc,
                )
                errors.append(f"Kanal {saved['name']}")

        guild_channel_settings = snapshot.get("guild_channels", {})
        guild_updates = {}
        for setting, field in (
            ("afk_channel_id", "afk_channel"),
            ("system_channel_id", "system_channel"),
            ("rules_channel_id", "rules_channel"),
            ("public_updates_channel_id", "public_updates_channel"),
        ):
            saved_channel_id = guild_channel_settings.get(setting)
            if saved_channel_id is not None:
                restored_channel = channel_map.get(saved_channel_id)
                if restored_channel is not None:
                    guild_updates[field] = restored_channel
                else:
                    errors.append(f"Servereinstellung {field}")
        if "afk_channel" in guild_updates:
            guild_updates["afk_timeout"] = guild_channel_settings.get("afk_timeout", 300)

        if guild_updates:
            if me.guild_permissions.manage_guild:
                try:
                    await guild.edit(
                        **guild_updates,
                        reason=f"Restore backup #{backup_id}",
                    )
                except discord.HTTPException as exc:
                    logger.warning(
                        "Could not restore guild channel settings from backup %s: %s",
                        backup_id,
                        exc,
                    )
                    errors.append("Servereinstellungen")
            else:
                errors.append("Servereinstellungen (Bot benötigt Server verwalten)")

        return {
            "name": backup["name"],
            "deleted_channels": deleted_channels,
            "roles_created": roles_created,
            "channels_created": channels_created,
            "skipped_overwrites": skipped_overwrites,
            "errors": errors,
        }

    @backup.command(name="create", description="Sichert Rollen, Kanäle und Berechtigungen")
    async def create_backup(
        self,
        ctx: discord.ApplicationContext,
        name: Option(str, "Ein Name für das Backup", required=True, max_length=80),
    ):
        if not self._manage_guild(ctx):
            return await ctx.respond(
                "❌ Du benötigst die Berechtigung **Server verwalten**.",
                ephemeral=True,
            )

        name = name.strip()
        if not name:
            return await ctx.respond("❌ Der Backup-Name darf nicht leer sein.", ephemeral=True)

        backup = await self.create_guild_backup(ctx.guild, name, ctx.author.id)
        await ctx.respond(
            f"✅ Backup **{name}** erstellt (ID `{backup['id']}`): "
            f"{backup['role_count']} Rollen und {backup['channel_count']} Kanäle."
            + (
                f" {backup['unsupported_channels']} nicht unterstützte Kanaltypen "
                "wurden ausgelassen."
                if backup["unsupported_channels"] else ""
            ),
            ephemeral=True,
        )

    @backup.command(name="list", description="Zeigt die gespeicherten Server-Backups")
    async def list_backups(self, ctx: discord.ApplicationContext):
        if not self._manage_guild(ctx):
            return await ctx.respond(
                "❌ Du benötigst die Berechtigung **Server verwalten**.",
                ephemeral=True,
            )

        backups = await self.db.list_backups(ctx.guild.id)
        if not backups:
            return await ctx.respond("Es gibt noch keine Backups für diesen Server.", ephemeral=True)

        embed = discord.Embed(title=f"Backups für {ctx.guild.name}", color=discord.Color.blurple())
        for item in backups:
            created = item["created_at"].strftime("%d.%m.%Y %H:%M")
            embed.add_field(
                name=f"#{item['id']} – {item['name']}",
                value=(
                    f"{item['role_count']} Rollen · {item['channel_count']} Kanäle\n"
                    f"Erstellt am {created} von <@{item['created_by']}>"
                ),
                inline=False,
            )
        await ctx.respond(embed=embed, ephemeral=True)

    @backup.command(name="restore", description="Ersetzt die Serverkanäle durch ein Backup")
    async def restore_backup(
        self,
        ctx: discord.ApplicationContext,
        backup_id: Option(int, "ID aus /backup list", required=True, min_value=1),
        confirm: Option(
            bool,
            "Bestätige, dass alle aktuellen Kanäle gelöscht und neu erstellt werden",
            required=True,
        ),
    ):
        if not self._manage_guild(ctx):
            return await ctx.respond(
                "❌ Du benötigst die Berechtigung **Server verwalten**.",
                ephemeral=True,
            )
        if not confirm:
            return await ctx.respond(
                "Wiederherstellung abgebrochen. Setze `confirm` auf `True`, um alle aktuellen "
                "Kanäle zu löschen und das Backup wiederherzustellen.",
                ephemeral=True,
            )

        me = ctx.guild.me
        if me is None or not me.guild_permissions.manage_roles or not me.guild_permissions.manage_channels:
            return await ctx.respond(
                "❌ Dem Bot fehlen die Berechtigungen **Rollen verwalten** und/oder "
                "**Kanäle verwalten**.",
                ephemeral=True,
            )

        await ctx.defer(ephemeral=True)
        backup = await self.db.get_backup(ctx.guild.id, backup_id)
        if backup is None:
            return await ctx.followup.send("❌ Dieses Backup wurde nicht gefunden.")

        snapshot = backup["payload"]
        if snapshot.get("version") != 1 or snapshot.get("guild_id") != ctx.guild.id:
            return await ctx.followup.send(
                "❌ Das Backup hat ein unbekanntes Format oder gehört zu einem anderen Server."
            )
        unsupported = snapshot.get("unsupported_channels", 0)
        if unsupported:
            return await ctx.followup.send(
                f"❌ Dieses Backup enthält {unsupported} nicht unterstützte Kanaltypen. "
                "Es wurde nichts gelöscht. Erstelle erst ein vollständiges Backup oder "
                "entferne die nicht unterstützten Kanäle vor dem Backup."
            )

        existing_channels = sorted(
            ctx.guild.channels,
            key=lambda channel: isinstance(channel, discord.CategoryChannel),
        )
        deleted_channels = 0
        delete_errors = []
        for channel in existing_channels:
            try:
                await channel.delete(reason=f"Replace channels with backup #{backup_id}")
                deleted_channels += 1
            except discord.HTTPException as exc:
                logger.warning(
                    "Could not delete channel %r before restoring backup %s: %s",
                    channel.name,
                    backup_id,
                    exc,
                )
                delete_errors.append(channel.name)

        if delete_errors:
            failed = ", ".join(delete_errors[:10])
            if len(delete_errors) > 10:
                failed += f" und {len(delete_errors) - 10} weitere"
            return await ctx.followup.send(
                f"❌ {deleted_channels} Kanäle wurden entfernt, aber {len(delete_errors)} "
                f"konnten nicht gelöscht werden ({failed}). Das Backup wurde nicht angelegt, "
                "um eine gemischte Struktur zu vermeiden."
            )

        role_map = {snapshot["everyone_role_id"]: ctx.guild.default_role}
        errors = []
        roles_created = 0
        channels_created = 0
        skipped_overwrites = 0
        channel_map = {}

        for saved in sorted(snapshot["roles"], key=lambda item: item["position"]):
            try:
                role = await ctx.guild.create_role(
                    name=saved["name"],
                    permissions=discord.Permissions(saved["permissions"]),
                    colour=saved["colour"],
                    hoist=saved["hoist"],
                    mentionable=saved["mentionable"],
                    unicode_emoji=saved.get("unicode_emoji"),
                    reason=f"Restore backup #{backup_id}",
                )
                role_map[saved["id"]] = role
                roles_created += 1
            except discord.HTTPException as exc:
                logger.warning("Could not restore role %r from backup %s: %s", saved["name"], backup_id, exc)
                errors.append(f"Rolle {saved['name']}")

        positions = {}
        bot_top_position = ctx.guild.me.top_role.position
        if any(item["position"] >= bot_top_position for item in snapshot["roles"]):
            errors.append("Rollenpositionen (Bot-Rollenhierarchie)")
        else:
            positions = {
                role_map[item["id"]]: item["position"]
                for item in snapshot["roles"]
                if item["id"] in role_map
            }
        if positions:
            try:
                await ctx.guild.edit_role_positions(
                    positions,
                    reason=f"Restore backup #{backup_id}",
                )
            except discord.Forbidden as exc:
                logger.debug("Bot cannot restore role positions from backup %s: %s", backup_id, exc)
                errors.append("Rollenpositionen (fehlende Rechte)")
            except discord.HTTPException as exc:
                logger.warning("Could not restore role positions from backup %s: %s", backup_id, exc)
                errors.append("Rollenpositionen")

        channels = snapshot["channels"]
        category_map = {}
        category_data = sorted(
            (item for item in channels if item["type"] == "category"),
            key=lambda item: item["position"],
        )
        other_channels = sorted(
            (item for item in channels if item["type"] != "category"),
            key=lambda item: item["position"],
        )

        for saved in category_data + other_channels:
            category = category_map.get(saved.get("category_id"))
            if saved.get("permissions_synced") and category is not None:
                overwrites = category.overwrites
            else:
                overwrites, skipped = self._build_overwrites(
                    ctx.guild,
                    saved.get("overwrites", []),
                    role_map,
                )
                skipped_overwrites += skipped
            common = {
                "name": saved["name"],
                "position": saved["position"],
                "overwrites": overwrites,
                "reason": f"Restore backup #{backup_id}",
            }
            try:
                kind = saved["type"]
                if kind == "category":
                    channel = await ctx.guild.create_category(**common)
                    category_map[saved["id"]] = channel
                elif kind in {"text", "news"}:
                    channel = await ctx.guild.create_text_channel(
                        **common,
                        category=category,
                        topic=saved.get("topic"),
                        nsfw=saved.get("nsfw", False),
                        slowmode_delay=saved.get("slowmode_delay", 0),
                        default_auto_archive_duration=saved.get(
                            "default_auto_archive_duration", 1440
                        ),
                        default_thread_slowmode_delay=saved.get(
                            "default_thread_slowmode_delay", 0
                        ),
                    )
                    if kind == "news":
                        try:
                            await channel.edit(
                                type=discord.ChannelType.news,
                                reason=f"Restore backup #{backup_id}",
                            )
                        except discord.HTTPException as exc:
                            logger.warning(
                                "Could not convert restored channel %r to news: %s",
                                saved["name"],
                                exc,
                            )
                            errors.append(f"News-Typ für {saved['name']}")
                elif kind == "voice":
                    channel = await ctx.guild.create_voice_channel(
                        **common,
                        category=category,
                        bitrate=saved["bitrate"],
                        user_limit=saved["user_limit"],
                        rtc_region=saved.get("rtc_region"),
                        video_quality_mode=discord.VideoQualityMode(
                            saved["video_quality_mode"]
                        ),
                        slowmode_delay=saved.get("slowmode_delay", 0),
                        nsfw=saved.get("nsfw", False),
                    )
                elif kind == "stage_voice":
                    channel = await ctx.guild.create_stage_channel(
                        **common,
                        category=category,
                        topic=saved.get("topic", ""),
                        bitrate=saved["bitrate"],
                        user_limit=saved["user_limit"],
                        rtc_region=saved.get("rtc_region"),
                        video_quality_mode=discord.VideoQualityMode(
                            saved["video_quality_mode"]
                        ),
                        slowmode_delay=saved.get("slowmode_delay", 0),
                        nsfw=saved.get("nsfw", False),
                    )
                elif kind == "forum":
                    tags = [
                        discord.ForumTag(name=tag["name"], moderated=tag["moderated"])
                        for tag in saved.get("available_tags", [])
                    ]
                    channel = await ctx.guild.create_forum_channel(
                        **common,
                        category=category,
                        topic=saved.get("topic"),
                        nsfw=saved.get("nsfw", False),
                        slowmode_delay=saved.get("slowmode_delay", 0),
                        default_auto_archive_duration=saved.get(
                            "default_auto_archive_duration", 1440
                        ),
                        default_thread_slowmode_delay=saved.get(
                            "default_thread_slowmode_delay", 0
                        ),
                        available_tags=tags,
                        default_sort_order=(
                            discord.enums.SortOrder(saved["default_sort_order"])
                            if saved.get("default_sort_order") is not None else None
                        ),
                    )
                else:
                    continue
                channels_created += 1
                channel_map[saved["id"]] = channel
            except (discord.HTTPException, ValueError, TypeError) as exc:
                logger.warning(
                    "Could not restore channel %r from backup %s: %s",
                    saved["name"],
                    backup_id,
                    exc,
                )
                errors.append(f"Kanal {saved['name']}")

        guild_channel_settings = snapshot.get("guild_channels", {})
        guild_updates = {}
        for setting, field in (
            ("afk_channel_id", "afk_channel"),
            ("system_channel_id", "system_channel"),
            ("rules_channel_id", "rules_channel"),
            ("public_updates_channel_id", "public_updates_channel"),
        ):
            saved_channel_id = guild_channel_settings.get(setting)
            if saved_channel_id is not None:
                restored_channel = channel_map.get(saved_channel_id)
                if restored_channel is not None:
                    guild_updates[field] = restored_channel
                else:
                    errors.append(f"Servereinstellung {field}")
        if "afk_channel" in guild_updates:
            guild_updates["afk_timeout"] = guild_channel_settings.get("afk_timeout", 300)

        if guild_updates:
            if me.guild_permissions.manage_guild:
                try:
                    await ctx.guild.edit(
                        **guild_updates,
                        reason=f"Restore backup #{backup_id}",
                    )
                except discord.HTTPException as exc:
                    logger.warning(
                        "Could not restore guild channel settings from backup %s: %s",
                        backup_id,
                        exc,
                    )
                    errors.append("Servereinstellungen")
            else:
                errors.append("Servereinstellungen (Bot benötigt Server verwalten)")

        result = (
            f"✅ Backup **{backup['name']}** wiederhergestellt: "
            f"{deleted_channels} alte Kanäle entfernt, {roles_created} Rollen und "
            f"{channels_created} Kanäle neu erstellt."
        )
        if skipped_overwrites:
            result += f"\n⚠️ {skipped_overwrites} Berechtigungsüberschreibungen übersprungen (Ziel fehlt)."
        if errors:
            result += f"\n⚠️ {len(errors)} Elemente konnten nicht wiederhergestellt werden: "
            result += ", ".join(errors[:10])
            if len(errors) > 10:
                result += f" und {len(errors) - 10} weitere."
        await ctx.followup.send(result)

    @backup.command(name="delete", description="Löscht ein gespeichertes Backup")
    async def delete_backup(
        self,
        ctx: discord.ApplicationContext,
        backup_id: Option(int, "ID aus /backup list", required=True, min_value=1),
    ):
        if not self._manage_guild(ctx):
            return await ctx.respond(
                "❌ Du benötigst die Berechtigung **Server verwalten**.",
                ephemeral=True,
            )
        deleted = await self.db.delete_backup(ctx.guild.id, backup_id)
        if not deleted:
            return await ctx.respond("❌ Dieses Backup wurde nicht gefunden.", ephemeral=True)
        await ctx.respond(f"✅ Backup `{backup_id}` wurde gelöscht.", ephemeral=True)


def setup(bot):
    bot.add_cog(Backup(bot))
