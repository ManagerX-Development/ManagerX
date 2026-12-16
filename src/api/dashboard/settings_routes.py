from fastapi import APIRouter, HTTPException, Depends
from typing import List, Dict, Any
import discord
from datetime import datetime

from .dependencies import (
    get_current_user, get_bot, get_welcome_db, get_antispam_db, 
    get_globalchat_db, get_level_db, get_logging_db, 
    get_autorole_db, get_autodelete_db, get_tempvc_db
)
from .guild_routes import check_guild_perms, fetch_supported_guild_channels
from .schemas import (
    GeneralSettingsUpdate, WelcomeSettingsUpdate, AntiSpamSettingsUpdate, 
    GlobalChatSettingsUpdate, LoggingSettingsUpdate, AutoRoleSettingsUpdate, 
    AutoDeleteItem, TempVCSettingsUpdate
)

router = APIRouter(
    prefix="/settings",
    tags=["settings"],
    dependencies=[Depends(get_current_user)]
)

async def send_dashboard_notification(bot_instance, guild_id: int, module_name: str, user_name: str, channel_id: int = None):
    """Helper to send a notification to a Discord channel when settings are saved."""
    if not bot_instance:
        return

    guild = bot_instance.get_guild(guild_id)
    if not guild:
        return

    # Try to find a suitable channel if none provided
    if not channel_id:
        target_channel = guild.system_channel or next(iter(guild.text_channels), None)
    else:
        target_channel = guild.get_channel(channel_id)

    if not target_channel:
        return

    embed = discord.Embed(
        title="⚙️ Dashboard Einstellungen aktualisiert",
        description=f"Die Einstellungen für das Modul **{module_name}** wurden über das Dashboard geändert.",
        color=discord.Color.blue(),
        timestamp=datetime.now()
    )
    embed.add_field(name="Administrator", value=user_name, inline=True)
    embed.add_field(name="Modul", value=module_name, inline=True)
    embed.set_footer(text="ManagerX Dashboard System", icon_url=bot_instance.user.avatar.url if bot_instance.user.avatar else None)

    try:
        await target_channel.send(embed=embed)
    except Exception as e:
        print(f"Failed to send dashboard notification: {e}")

@router.get("/{guild_id}")
async def get_settings(guild_id: int, user: dict = Depends(get_current_user), bot = Depends(get_bot)):
    """Fetch settings for a specific guild."""
    if not hasattr(bot, 'settings_db'):
         raise HTTPException(status_code=503, detail="Bot database not ready")
         
    try:
        await check_guild_perms(guild_id, int(user["id"]), bot)
        await bot.settings_db.ensure_connection()
        guild_settings = await bot.settings_db.get_guild_settings(guild_id)
        guild_lang = guild_settings.get("language", "de")
        
        return {
            "success": True,
            "data": {
                "language": guild_lang,
                "user_role_id": str(guild_settings.get("user_role_id")) if guild_settings.get("user_role_id") else None,
                "team_role_id": str(guild_settings.get("team_role_id")) if guild_settings.get("team_role_id") else None
            }
        }
    except HTTPException:
        raise
    except Exception as e:
         raise HTTPException(status_code=500, detail=str(e))

@router.post("/{guild_id}")
async def update_settings(guild_id: int, data: GeneralSettingsUpdate, user: dict = Depends(get_current_user), bot = Depends(get_bot)):
    """Update general settings for a specific guild."""
    if not hasattr(bot, 'settings_db'):
         raise HTTPException(status_code=503, detail="Bot database not ready")
         
    try:
        guild, _ = await check_guild_perms(guild_id, int(user["id"]), bot)
        update_data = data.model_dump(exclude_unset=True)
        if "user_role_id" in update_data and update_data["user_role_id"] is not None:
             update_data["user_role_id"] = int(update_data["user_role_id"])
        if "team_role_id" in update_data and update_data["team_role_id"] is not None:
             update_data["team_role_id"] = int(update_data["team_role_id"])

        for role_key in ("user_role_id", "team_role_id"):
            role_id = update_data.get(role_key)
            if role_id is not None and guild.get_role(role_id) is None:
                raise HTTPException(status_code=400, detail=f"Die ausgewählte Rolle ({role_key}) gehört nicht zu diesem Server.")

        await bot.settings_db.ensure_connection()
        if update_data and hasattr(bot.settings_db, 'update_guild_settings'):
            await bot.settings_db.update_guild_settings(guild_id, **update_data)

        user_name = user.get("username", "Unbekannter User")
        await send_dashboard_notification(bot, guild_id, "Allgemein", user_name)
        return {"success": True, "message": "Settings updated"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to save settings: {e}")

# --- Welcome Module Routes ---
@router.get("/{guild_id}/channels")
async def get_guild_channels(guild_id: int, bot = Depends(get_bot)):
    """Returns a list of text channels for the guild."""
    guild = bot.get_guild(guild_id)
    if not guild:
        raise HTTPException(status_code=404, detail="Guild not found")
        
    channels = [{"id": str(c.id), "name": c.name} for c in guild.text_channels]
    return {"success": True, "channels": channels}

@router.get("/{guild_id}/welcome")
async def get_welcome_settings(guild_id: int, db = Depends(get_welcome_db)):
    """Fetch welcome-specific settings."""
    try:
        await db.ensure_connection()
        settings = await db.get_welcome_settings(guild_id)
        if settings and "channel_id" in settings and settings["channel_id"]:
            settings["channel_id"] = str(settings["channel_id"])
        if settings and "auto_role_id" in settings and settings["auto_role_id"]:
            settings["auto_role_id"] = str(settings["auto_role_id"])
            
        return {"success": True, "data": settings or {}}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {e}")

@router.post("/{guild_id}/welcome")
async def update_welcome_settings(guild_id: int, data: WelcomeSettingsUpdate, user: dict = Depends(get_current_user), db = Depends(get_welcome_db), bot = Depends(get_bot)):
    """Update welcome-specific settings."""
    update_data = data.model_dump(exclude_unset=True)
    if "channel_id" in update_data and update_data["channel_id"]:
        update_data["channel_id"] = int(update_data["channel_id"])
    if "auto_role_id" in update_data and update_data["auto_role_id"]:
        update_data["auto_role_id"] = int(update_data["auto_role_id"])

    try:
        await db.ensure_connection()
        success = await db.update_welcome_settings(guild_id, **update_data)
        if success:
            user_name = user.get("username", "Unbekannter User")
            cog = bot.get_cog("WelcomeSystem")
            if cog and hasattr(cog, 'invalidate_cache'):
                cog.invalidate_cache(guild_id)
            
            channel_id = update_data.get("channel_id")
            await send_dashboard_notification(bot, guild_id, "Welcome System", user_name, channel_id)
            
        return {"success": success}
    except Exception as e:
         raise HTTPException(status_code=500, detail=f"Failed to save welcome settings: {e}")

# --- AntiSpam Module Routes ---
@router.get("/{guild_id}/antispam")
async def get_antispam_settings(guild_id: int, user: dict = Depends(get_current_user), db = Depends(get_antispam_db), bot = Depends(get_bot)):
    """Fetch AntiSpam-specific settings."""
    try:
        await check_guild_perms(guild_id, int(user["id"]), bot)
        await db.ensure_connection()
        settings = await db.get_spam_settings(guild_id)
        if settings and "log_channel_id" in settings and settings["log_channel_id"]:
            settings["log_channel_id"] = str(settings["log_channel_id"])
        return {"success": True, "data": settings or {}}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {e}")

@router.post("/{guild_id}/antispam")
async def update_antispam_settings(guild_id: int, data: AntiSpamSettingsUpdate, user: dict = Depends(get_current_user), db = Depends(get_antispam_db), bot = Depends(get_bot)):
    """Update AntiSpam-specific settings."""
    try:
        guild, actor = await check_guild_perms(guild_id, int(user["id"]), bot)
        if not (actor.guild_permissions.manage_guild or actor.guild_permissions.administrator):
            raise HTTPException(status_code=403, detail="Du benötigst 'Server verwalten', um Anti-Spam zu ändern.")
        if data.max_messages is None or not 1 <= data.max_messages <= 50:
            raise HTTPException(status_code=400, detail="Das Nachrichtenlimit muss zwischen 1 und 50 liegen.")
        if data.time_frame is None or not 1 <= data.time_frame <= 300:
            raise HTTPException(status_code=400, detail="Das Zeitfenster muss zwischen 1 und 300 Sekunden liegen.")
        if data.duplicate_limit is None or (data.duplicate_limit != 0 and not 2 <= data.duplicate_limit <= 10):
            raise HTTPException(status_code=400, detail="Das Wiederholungslimit muss 0 (aus) oder zwischen 2 und 10 liegen.")
        if data.mention_limit is None or (data.mention_limit != 0 and not 2 <= data.mention_limit <= 50):
            raise HTTPException(status_code=400, detail="Das Erwähnungslimit muss 0 (aus) oder zwischen 2 und 50 liegen.")
        if data.timeout_seconds is None or data.timeout_seconds not in (0, 60, 300, 600, 1800, 3600):
            raise HTTPException(status_code=400, detail="Wähle eine gültige Timeout-Dauer zwischen aus und 60 Minuten.")

        await db.ensure_connection()
        log_channel_id = int(data.log_channel_id) if data.log_channel_id else None
        if log_channel_id is not None:
            log_channel = guild.get_channel(log_channel_id)
            if log_channel is None or not hasattr(log_channel, "permissions_for"):
                raise HTTPException(status_code=400, detail="Der ausgewählte Log-Kanal ist ungültig.")
            bot_member = guild.me
            if bot_member:
                if data.timeout_seconds and not bot_member.guild_permissions.moderate_members:
                    raise HTTPException(status_code=400, detail="Für die gewählte Timeout-Aktion braucht der Bot 'Mitglieder moderieren'.")
                permissions = log_channel.permissions_for(bot_member)
                if not permissions.send_messages or not permissions.embed_links:
                    raise HTTPException(status_code=400, detail="Der Bot braucht im Log-Kanal 'Nachrichten senden' und 'Links einbetten'.")
        success = await db.set_spam_settings(
            guild_id, 
            max_messages=data.max_messages,
            time_frame=data.time_frame,
            log_channel_id=log_channel_id,
            duplicate_limit=data.duplicate_limit,
            mention_limit=data.mention_limit,
            timeout_seconds=data.timeout_seconds,
            delete_messages=data.delete_messages,
        )
        anti_spam = bot.get_cog("AntiSpam")
        if anti_spam:
            anti_spam.invalidate_settings(guild_id)
        if success:
            user_name = user.get("username", "Unbekannter User")
            await send_dashboard_notification(bot, guild_id, "Anti-Spam", user_name, log_channel_id)
            
        return {"success": success}
    except HTTPException:
        raise
    except Exception as e:
         raise HTTPException(status_code=500, detail=f"Failed to save AntiSpam settings: {e}")

# --- GlobalChat Module Routes ---
@router.get("/{guild_id}/globalchat")
async def get_globalchat_settings(guild_id: int, db = Depends(get_globalchat_db)):
    """Fetch GlobalChat-specific settings."""
    try:
        await db.ensure_connection()
        settings = await db.get_guild_settings(guild_id)
        channel_id = await db.get_globalchat_channel(guild_id)
        settings["channel_id"] = str(channel_id) if channel_id else None
        return {"success": True, "data": settings or {}}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {e}")

@router.post("/{guild_id}/globalchat")
async def update_globalchat_settings(guild_id: int, data: GlobalChatSettingsUpdate, user: dict = Depends(get_current_user), db = Depends(get_globalchat_db), bot = Depends(get_bot)):
    """Update GlobalChat-specific settings."""
    try:
        await db.ensure_connection()
        success = True
        user_name = user.get("username", "Unbekannter User")
        
        new_channel_id = data.channel_id
        notification_channel_id = None
        if new_channel_id is not None:
            if str(new_channel_id).strip():
                try:
                    channel_id = int(new_channel_id)
                except (TypeError, ValueError) as exc:
                    raise HTTPException(status_code=400, detail="Ungültige Kanal-ID.") from exc

                guild = bot.get_guild(guild_id)
                channel = guild.get_channel(channel_id) if guild else None
                if guild and channel is None:
                    try:
                        channel = await bot.fetch_channel(channel_id)
                    except discord.HTTPException:
                        channel = None
                if not isinstance(channel, discord.TextChannel):
                    raise HTTPException(status_code=400, detail="Der ausgewählte Textkanal wurde nicht gefunden.")
                if channel.guild.id != guild_id:
                    raise HTTPException(status_code=400, detail="Der Kanal gehört nicht zu diesem Server.")
                if channel.is_nsfw():
                    raise HTTPException(
                        status_code=400,
                        detail="NSFW-markierte Kanäle können nicht als GlobalChat verwendet werden."
                    )
                success = await db.set_globalchat_channel(guild_id, channel_id)
                notification_channel_id = channel_id
            else:
                success = await db.remove_globalchat_channel(guild_id)

        if data.embed_color is not None:
            success = await db.update_guild_setting(guild_id, "embed_color", data.embed_color) and success
        
        if success:
            await send_dashboard_notification(bot, guild_id, "Global Chat", user_name, notification_channel_id)
            
        return {"success": success}
    except HTTPException:
        raise
    except Exception as e:
         raise HTTPException(status_code=500, detail=f"Failed to save GlobalChat settings: {e}")

# --- LevelSystem Module Routes ---
@router.get("/{guild_id}/levels")
async def get_level_settings(guild_id: int, db = Depends(get_level_db)):
    """Fetch LevelSystem settings."""
    try:
        await db.ensure_connection()
        settings = await db.get_guild_config(guild_id)
        return {"success": True, "data": settings or {}}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {e}")

@router.post("/{guild_id}/levels")
async def update_level_settings(guild_id: int, data: Dict[str, Any], user: dict = Depends(get_current_user), db = Depends(get_level_db), bot = Depends(get_bot)):
    """Update LevelSystem settings."""
    try:
        await db.ensure_connection()
        await db.set_guild_config(guild_id, **data)
        user_name = user.get("username", "Unbekannter User")
        await send_dashboard_notification(bot, guild_id, "Level-System", user_name)
        return {"success": True}
    except Exception as e:
         raise HTTPException(status_code=500, detail=f"Failed to save level settings: {e}")

# --- Logging Module Routes ---
@router.get("/{guild_id}/logging")
async def get_logging_settings(guild_id: int, user: dict = Depends(get_current_user), bot = Depends(get_bot), db = Depends(get_logging_db)):
    """Fetch Logging settings."""
    try:
        await check_guild_perms(guild_id, int(user["id"]), bot)
        await db.ensure_connection()
        channels = await db.get_all_log_channels(guild_id)
        legacy_channel = channels.get("general")
        channel_id = legacy_channel or next(
            (channels.get(log_type) for log_type in ("messages", "members", "moderation", "server", "voice")
             if channels.get(log_type)),
            None,
        )
        settings = {
            "enabled": bool(channels),
            "channel_id": str(channel_id) if channel_id else None,
            "log_messages": bool(channels.get("messages") or legacy_channel),
            "log_members": bool(channels.get("members") or legacy_channel),
            "log_mod": bool(channels.get("moderation") or legacy_channel),
            "log_server": bool(channels.get("server") or legacy_channel),
            "log_voice": bool(channels.get("voice") or legacy_channel),
            "message_content": True,
        }
        return {"success": True, "data": settings}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {e}")

@router.post("/{guild_id}/logging")
async def update_logging_settings(guild_id: int, data: LoggingSettingsUpdate, user: dict = Depends(get_current_user), db = Depends(get_logging_db), bot = Depends(get_bot)):
    """Update Logging settings."""
    try:
        guild, _ = await check_guild_perms(guild_id, int(user["id"]), bot)
        await db.ensure_connection()

        if not data.enabled:
            await db.replace_log_channels(guild_id, {})
            return {"success": True}

        log_types = {
            "messages": data.log_messages,
            "members": data.log_members,
            "moderation": data.log_mod,
            "server": data.log_server,
            "voice": data.log_voice,
        }
        enabled_types = [log_type for log_type, enabled in log_types.items() if enabled]
        if not enabled_types:
            await db.replace_log_channels(guild_id, {})
            return {"success": True}
        if not data.channel_id:
            raise HTTPException(status_code=400, detail="Wähle zuerst einen Log-Kanal oder ein Forum aus.")

        channel = guild.get_channel(int(data.channel_id))
        if isinstance(channel, discord.ForumChannel):
            bot_member = guild.me
            permissions = channel.permissions_for(bot_member)
            required_permissions = {
                "Kanal ansehen": permissions.view_channel,
                "öffentliche Threads erstellen": permissions.create_public_threads,
                "Nachrichten in Threads senden": permissions.send_messages_in_threads,
                "Threads verwalten": permissions.manage_threads,
                "Links einbetten": permissions.embed_links,
            }
            missing = [name for name, allowed in required_permissions.items() if not allowed]
            if missing:
                raise HTTPException(
                    status_code=400,
                    detail=f"Dem Bot fehlen im Forum die Rechte: {', '.join(missing)}.",
                )
        elif isinstance(channel, discord.TextChannel):
            permissions = channel.permissions_for(guild.me)
            if not permissions.view_channel or not permissions.send_messages or not permissions.embed_links:
                raise HTTPException(
                    status_code=400,
                    detail="Der Bot benötigt Kanal ansehen, Nachrichten senden und Links einbetten.",
                )
        else:
            raise HTTPException(status_code=400, detail="Das ausgewählte Ziel ist kein Text- oder Forum-Kanal.")

        await db.replace_log_channels(
            guild_id,
            {log_type: channel.id for log_type in enabled_types},
        )

        user_name = user.get("username", "Unbekannter User")
        await send_dashboard_notification(bot, guild_id, "Server-Log", user_name)
        return {"success": True}
    except HTTPException:
        raise
    except Exception as e:
         raise HTTPException(status_code=500, detail=f"Failed to save logging settings: {e}")

# --- AutoRole Module Routes ---
@router.get("/{guild_id}/autorole")
async def get_autorole_settings(guild_id: int, user: dict = Depends(get_current_user), db = Depends(get_autorole_db), bot = Depends(get_bot)):
    """Fetch AutoRole settings."""
    try:
        await check_guild_perms(guild_id, int(user["id"]), bot)
        await db.ensure_connection()
        roles = await db.get_all_autoroles(guild_id)
        settings = {}
        if roles:
            settings["role_id"] = str(roles[0]["role_id"])
            settings["enabled"] = roles[0]["enabled"]
        else:
            settings = {"role_id": "", "enabled": False}
        return {"success": True, "data": settings}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {e}")

@router.post("/{guild_id}/autorole")
async def update_autorole_settings(guild_id: int, data: AutoRoleSettingsUpdate, user: dict = Depends(get_current_user), db = Depends(get_autorole_db), bot = Depends(get_bot)):
    """Update AutoRole settings."""
    try:
        guild, _ = await check_guild_perms(guild_id, int(user["id"]), bot)
        await db.ensure_connection()
        roles = await db.get_all_autoroles(guild_id)
        role_id = str(data.role_id).strip() if data.role_id is not None else None
        if role_id is not None:
            if role_id:
                try:
                    selected_role_id = int(role_id)
                except ValueError:
                    raise HTTPException(status_code=422, detail="Invalid role ID")
                role_configured = any(int(role["role_id"]) == selected_role_id for role in roles)
                if not role_configured or data.enabled:
                    selected_role = guild.get_role(selected_role_id)
                    if selected_role is None or selected_role.is_default() or selected_role.managed:
                        raise HTTPException(status_code=400, detail="Role is not assignable on this server")
                    bot_member = guild.me
                    if bot_member and (
                        not bot_member.guild_permissions.manage_roles
                        or selected_role >= bot_member.top_role
                    ):
                        raise HTTPException(status_code=400, detail="Bot cannot assign the selected role")
                if not role_configured:
                    for role in roles:
                        await db.remove_autorole(role["autorole_id"])
                    await db.add_autorole(guild_id, selected_role_id)
                    roles = await db.get_all_autoroles(guild_id)
            else:
                if data.enabled:
                    raise HTTPException(status_code=400, detail="Choose a role before enabling Auto-Roles")
                for role in roles:
                    await db.remove_autorole(role["autorole_id"])
                roles = []

        if data.enabled is not None:
            if data.enabled and not roles:
                raise HTTPException(status_code=400, detail="Choose a role before enabling Auto-Roles")
            for r in roles:
                await db.toggle_autorole(r["autorole_id"], data.enabled)

        user_name = user.get("username", "Unbekannter User")
        await send_dashboard_notification(bot, guild_id, "Auto-Role", user_name)
        return {"success": True}
    except HTTPException:
        raise
    except Exception as e:
         raise HTTPException(status_code=500, detail=f"Failed to save autorole settings: {e}")

# --- AutoDelete Module Routes ---
@router.get("/{guild_id}/autodelete")
async def get_autodelete_settings(guild_id: int, user: dict = Depends(get_current_user), db = Depends(get_autodelete_db), bot = Depends(get_bot)):
    """Fetch AutoDelete settings."""
    try:
        guild, _ = await check_guild_perms(guild_id, int(user["id"]), bot)
        guild_channels = await fetch_supported_guild_channels(guild)
        text_channel_ids = {channel.id for channel in guild_channels if isinstance(channel, discord.TextChannel)}
        await db.ensure_connection()
        settings = [
            {
                "channel_id": str(channel_id),
                "duration": duration,
                "exclude_pinned": bool(exclude_pinned),
                "exclude_bots": bool(exclude_bots),
            }
            for channel_id, duration, exclude_pinned, exclude_bots in await db.get_all()
            if channel_id in text_channel_ids
        ]
        return {"success": True, "data": settings}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {e}")

@router.post("/{guild_id}/autodelete")
async def update_autodelete_settings(guild_id: int, items: List[AutoDeleteItem], user: dict = Depends(get_current_user), db = Depends(get_autodelete_db), bot = Depends(get_bot)):
    """Update AutoDelete settings."""
    try:
        guild, _ = await check_guild_perms(guild_id, int(user["id"]), bot)
        guild_channels = await fetch_supported_guild_channels(guild)
        text_channel_ids = {channel.id for channel in guild_channels if isinstance(channel, discord.TextChannel)}
        channel_configs = {}
        for item in items:
            try:
                channel_id = int(item.channel_id)
            except (TypeError, ValueError):
                raise HTTPException(status_code=422, detail="Invalid channel ID")
            if channel_id not in text_channel_ids:
                raise HTTPException(status_code=400, detail=f"Channel {channel_id} does not belong to this server")
            if item.duration <= 0:
                raise HTTPException(status_code=422, detail="Auto-Delete duration must be greater than zero")
            if channel_id in channel_configs:
                raise HTTPException(status_code=422, detail=f"Channel {channel_id} is configured more than once")
            channel_configs[channel_id] = item

        await db.ensure_connection()
        await db.replace_autodelete_for_channels(
            list(text_channel_ids),
            {
                channel_id: (item.duration, item.exclude_pinned, item.exclude_bots)
                for channel_id, item in channel_configs.items()
            }
        )
        
        user_name = user.get("username", "Unbekannter User")
        await send_dashboard_notification(bot, guild_id, "Auto-Delete", user_name)
        return {"success": True}
    except HTTPException:
        raise
    except Exception as e:
         raise HTTPException(status_code=500, detail=f"Failed to save autodelete settings: {e}")

# --- TempVC Module Routes ---
@router.get("/{guild_id}/tempvc")
async def get_tempvc_settings(guild_id: int, db = Depends(get_tempvc_db)):
    """Fetch TempVC-specific settings."""
    try:
        await db.ensure_connection()
        settings = await db.get_tempvc_settings(guild_id)
        if settings:
            data = {
                "creator_channel_id": str(settings[0]),
                "category_id": str(settings[1]),
                "auto_delete_time": settings[2]
            }
        else:
            data = {}
            
        ui_settings = await db.get_ui_settings(guild_id)
        if ui_settings:
            data["ui_enabled"] = bool(ui_settings[0])
            data["ui_prefix"] = ui_settings[1]
        else:
            data["ui_enabled"] = False
            data["ui_prefix"] = "🔧"
            
        return {"success": True, "data": data}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {e}")

@router.post("/{guild_id}/tempvc")
async def update_tempvc_settings(guild_id: int, data: TempVCSettingsUpdate, user: dict = Depends(get_current_user), db = Depends(get_tempvc_db), bot = Depends(get_bot)):
    """Update TempVC-specific settings."""
    try:
        await db.ensure_connection()
        creator_channel_id = int(data.creator_channel_id) if data.creator_channel_id else 0
        category_id = int(data.category_id) if data.category_id else 0
        auto_delete_time = int(data.auto_delete_time) if data.auto_delete_time else 0
        
        if creator_channel_id and category_id:
            await db.set_tempvc_settings(guild_id, creator_channel_id, category_id, auto_delete_time)
        
        ui_enabled = bool(data.ui_enabled)
        ui_prefix = data.ui_prefix or "🔧"
        await db.set_ui_settings(guild_id, ui_enabled, ui_prefix)
        
        user_name = user.get("username", "Unbekannter User")
        await send_dashboard_notification(bot, guild_id, "TempVC System", user_name, creator_channel_id or None)
        
        return {"success": True}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to save TempVC settings: {e}")
