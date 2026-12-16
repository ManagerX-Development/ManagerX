from fastapi import APIRouter, HTTPException, Depends, Query
from datetime import timedelta
import discord
import logging
from discord.guild import _guild_channel_factory
from .dependencies import get_current_user, get_bot

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/guilds",
    tags=["guilds"]
)

async def check_guild_perms(guild_id: int, user_id: int, bot):
    if bot is None:
        raise HTTPException(status_code=503, detail="Bot-Verbindung nicht verfügbar")
    
    guild = bot.get_guild(guild_id)
    if not guild:
        raise HTTPException(status_code=404, detail="Guild not found or bot not in guild")
    
    member = guild.get_member(user_id)
    if not member:
        try:
            member = await guild.fetch_member(user_id)
        except:
            raise HTTPException(status_code=403, detail="Nutzer nicht auf dem Server gefunden")

    if not (member.guild_permissions.manage_guild or member.guild_permissions.administrator):
        raise HTTPException(status_code=403, detail="Insufficient permissions")
    
    return guild, member


def _audit_json_value(value, depth=0, seen=None):
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if depth >= 5:
        return str(value)
    seen = seen if seen is not None else set()
    identity = id(value)
    if identity in seen:
        return "[zyklische Referenz]"
    seen.add(identity)
    if isinstance(value, dict):
        return {str(key): _audit_json_value(item, depth + 1, seen) for key, item in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [_audit_json_value(item, depth + 1, seen) for item in value]
    if hasattr(value, "id"):
        result = {"id": str(value.id)}
        if getattr(value, "name", None) is not None:
            result["name"] = str(value.name)
        return result
    isoformat = getattr(value, "isoformat", None)
    if callable(isoformat):
        return isoformat()
    name = getattr(value, "name", None)
    return str(name if name is not None else value)


async def fetch_supported_guild_channels(guild):
    """Fetch Discord channels while skipping types this Pycord version cannot parse."""
    payloads = await guild._state.http.get_all_guild_channels(guild.id)
    channels = []
    skipped_types = {}

    for payload in payloads:
        channel_type = payload.get("type")
        factory, _ = _guild_channel_factory(channel_type)
        if factory is None:
            skipped_types[channel_type] = skipped_types.get(channel_type, 0) + 1
            continue
        channels.append(factory(guild=guild, state=guild._state, data=payload))

    if skipped_types:
        logger.warning(
            "Skipped unsupported Discord channel types for guild %s: %s",
            guild.id,
            skipped_types,
        )

    return channels

@router.get("/{guild_id}/channels")
async def get_guild_channels(guild_id: int, user: dict = Depends(get_current_user), bot = Depends(get_bot)):
    try:
        return await _get_guild_channels(guild_id, user, bot)
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Unerwarteter Fehler beim Laden der Kanäle für Guild %s", guild_id)
        raise HTTPException(
            status_code=500,
            detail="Kanalliste konnte serverseitig nicht geladen werden. Details stehen im API-Log.",
        ) from exc


async def _get_guild_channels(guild_id: int, user: dict, bot):
    guild, _ = await check_guild_perms(guild_id, int(user["id"]), bot)

    try:
        guild_channels = await fetch_supported_guild_channels(guild)
    except discord.HTTPException as exc:
        raise HTTPException(
            status_code=502,
            detail="Discord konnte die Kanalliste nicht abrufen. Bitte versuche es erneut.",
        ) from exc

    def serialize_channel(channel):
        category = getattr(channel, "category", None)
        is_nsfw = getattr(channel, "is_nsfw", None)
        return {
            "id": str(channel.id),
            "name": channel.name,
            "category_name": category.name if category else None,
            "position": getattr(channel, "position", 0),
            "nsfw": bool(is_nsfw()) if callable(is_nsfw) else False,
        }

    text_channels = sorted(
        (channel for channel in guild_channels if isinstance(channel, discord.TextChannel)),
        key=lambda channel: (
            getattr(getattr(channel, "category", None), "position", -1),
            getattr(channel, "position", 0),
            channel.name.casefold(),
        ),
    )
    forum_channels = sorted(
        (channel for channel in guild_channels if isinstance(channel, discord.ForumChannel)),
        key=lambda channel: (
            getattr(getattr(channel, "category", None), "position", -1),
            getattr(channel, "position", 0),
            channel.name.casefold(),
        ),
    )
    return {
        "success": True,
        "channels": [serialize_channel(channel) for channel in text_channels],
        "forum_channels": [serialize_channel(channel) for channel in forum_channels],
    }

@router.get("/{guild_id}/roles")
async def get_guild_roles(guild_id: int, user: dict = Depends(get_current_user), bot = Depends(get_bot)):
    guild, _ = await check_guild_perms(guild_id, int(user["id"]), bot)
    roles = [
        {"id": str(r.id), "name": r.name, "color": str(r.color)}
        for r in guild.roles
        if not r.is_default() and not r.managed
    ]
    return {"roles": roles}

@router.get("/{guild_id}/categories")
async def get_guild_categories(guild_id: int, user: dict = Depends(get_current_user), bot = Depends(get_bot)):
    guild, _ = await check_guild_perms(guild_id, int(user["id"]), bot)
    categories = [{"id": str(c.id), "name": c.name} for c in guild.categories]
    return {"categories": categories}

@router.get("/{guild_id}/voice_channels")
async def get_guild_voice_channels(guild_id: int, user: dict = Depends(get_current_user), bot = Depends(get_bot)):
    guild, _ = await check_guild_perms(guild_id, int(user["id"]), bot)
    channels = [{"id": str(c.id), "name": c.name} for c in guild.voice_channels]
    return {"channels": channels}


@router.get("/{guild_id}/audit-log")
async def get_guild_audit_log(
    guild_id: int,
    limit: int = Query(default=500, ge=1, le=500),
    user: dict = Depends(get_current_user),
    bot=Depends(get_bot),
):
    guild, _ = await check_guild_perms(guild_id, int(user["id"]), bot)
    bot_member = guild.me
    if not bot_member or not bot_member.guild_permissions.view_audit_log:
        raise HTTPException(
            status_code=403,
            detail="ManagerX benötigt die Discord-Berechtigung „Audit-Log ansehen“.",
        )
    try:
        entries = []
        async for entry in guild.audit_logs(limit=limit):
            try:
                changes = getattr(entry, "changes", None)
                before = getattr(changes, "before", None)
                after = getattr(changes, "after", None)
                actor = getattr(entry, "user", None)
                target = getattr(entry, "target", None)
                action = getattr(entry, "action", None)
                action_name = getattr(action, "name", None) or str(action or "Aktion")
                created_at = getattr(entry, "created_at", None) or discord.utils.utcnow()
                entries.append({
                    "id": str(getattr(entry, "id", "")),
                    "action": action_name.replace("_", " ").title(),
                    "actor_id": str(actor.id) if getattr(actor, "id", None) is not None else None,
                    "actor_name": getattr(actor, "display_name", None) or getattr(actor, "name", None) or "Unbekannt",
                    "target_id": str(target.id) if getattr(target, "id", None) is not None else None,
                    "target_name": getattr(target, "display_name", None) or getattr(target, "name", None) or (str(target) if target is not None else "Unbekannt"),
                    "reason": getattr(entry, "reason", None),
                    "created_at": created_at.isoformat(),
                    "changes_before": _audit_json_value(getattr(before, "__dict__", {})),
                    "changes_after": _audit_json_value(getattr(after, "__dict__", {})),
                })
            except Exception:
                logger.exception("Ungültiger Audit-Log-Eintrag %s in Guild %s wird übersprungen", getattr(entry, "id", "?"), guild_id)
    except discord.Forbidden as exc:
        raise HTTPException(
            status_code=403,
            detail="ManagerX benötigt die Discord-Berechtigung „Audit-Log ansehen“.",
        ) from exc
    except discord.HTTPException as exc:
        logger.exception("Discord-Audit-Log für Guild %s konnte nicht geladen werden", guild_id)
        raise HTTPException(status_code=502, detail="Discord-Audit-Log konnte nicht geladen werden.") from exc
    except Exception as exc:
        logger.exception("Unerwarteter Fehler beim Serialisieren des Audit-Logs für Guild %s", guild_id)
        raise HTTPException(status_code=500, detail="Audit-Log konnte serverseitig nicht verarbeitet werden. Details stehen im API-Log.") from exc

    return {"success": True, "entries": entries, "count": len(entries), "limit": limit}

@router.get("/{guild_id}/stats")
async def get_guild_stats(guild_id: int, user: dict = Depends(get_current_user), bot = Depends(get_bot)):
    guild, _ = await check_guild_perms(guild_id, int(user["id"]), bot)

    today_dt = discord.utils.utcnow()
    today_str = today_dt.strftime('%Y-%m-%d')
    yesterday_str = (today_dt - timedelta(days=1)).strftime('%Y-%m-%d')
    joined_today = 0
    joined_yesterday = 0
    messages_today = 0
    messages_yesterday = 0
    history = []

    try:
        welcome_history = []
        stats_history = []
        
        if hasattr(bot, 'welcome_db'):
            welcome_history = await bot.welcome_db.get_weekly_stats(guild_id)
            for day in welcome_history:
                if day['date'] == today_str: joined_today = day['joins']
                elif day['date'] == yesterday_str: joined_yesterday = day['joins']
        
        if hasattr(bot, 'stats_db'):
            messages_today = await bot.stats_db.get_daily_messages(guild_id, today_str)
            messages_yesterday = await bot.stats_db.get_daily_messages(guild_id, yesterday_str)
            stats_history = await bot.stats_db.get_weekly_stats(guild_id)

        for i in range(6, -1, -1):
            date_obj = today_dt - timedelta(days=i)
            d_str = date_obj.strftime('%Y-%m-%d')
            day_name = date_obj.strftime('%a')
            m_count = next((h['messages'] for h in stats_history if h['date'] == d_str), 0)
            j_count = next((h['joins'] for h in welcome_history if h['date'] == d_str), 0)
            history.append({"name": day_name, "messages": m_count, "joins": j_count})

        def calc_trend(today, yesterday):
            if today == yesterday: return "neutral", "0%"
            if yesterday == 0: return "up", "+100%"
            diff = today - yesterday
            pct = round((abs(diff) / yesterday) * 100)
            return ("up" if diff > 0 else "down"), f"{'+' if diff > 0 else '-'}{pct}%"

        m_trend, m_trend_val = calc_trend(messages_today, messages_yesterday)
        j_trend, j_trend_val = calc_trend(joined_today, joined_yesterday)

        server_age_str = f"{(today_dt - guild.created_at).days}d"
        staff_list = []
        user_list = []
        
        if hasattr(bot, 'settings_db'):
            await bot.settings_db.ensure_connection()
            gs = await bot.settings_db.get_guild_settings(guild_id)
            if tid := gs.get("team_role_id"):
                if tr := guild.get_role(int(tid)):
                    staff_list = [{"name": m.display_name, "id": str(m.id), "avatar": m.display_avatar.url} for m in tr.members]
            if uid := gs.get("user_role_id"):
                if ur := guild.get_role(int(uid)):
                    user_list = [{"name": m.display_name, "id": str(m.id), "avatar": m.display_avatar.url} for m in ur.members]

        total_members = guild.member_count or len(guild.members)
        online_members = sum(1 for m in guild.members if m.status != discord.Status.offline) if guild.members else 0
        
        return {
            "total_members": total_members,
            "online_members": online_members,
            "text_channels": len(guild.text_channels),
            "voice_channels": len(guild.voice_channels),
            "joined_today": joined_today,
            "joined_trend": j_trend,
            "joined_trend_value": j_trend_val,
            "messages_today": messages_today,
            "messages_trend": m_trend,
            "messages_trend_value": m_trend_val,
            "history": history,
            "server_age": server_age_str,
            "staff_members": staff_list,
            "user_members": user_list
        }
    except Exception as e:
        print(f"Stats error: {e}")
        return {"total_members": guild.member_count, "online_members": 0}

@router.get("/{guild_id}/module-status")
async def get_guild_module_status(guild_id: int, user: dict = Depends(get_current_user), bot = Depends(get_bot)):
    guild, _ = await check_guild_perms(guild_id, int(user["id"]), bot)
    from mxmariadb import (
        AntiSpamDatabase,
        AutoDeleteDB,
        AutoRoleDatabase,
        GlobalChatDatabase,
        LevelDatabase,
        LoggingDatabase,
        ManagementDatabase,
        TempVCDatabase,
        WelcomeDatabase,
    )

    async def get_level_status():
        config = await LevelDatabase().get_guild_config(guild_id)
        return bool(config.get("enabled", False))

    async def get_antispam_status():
        settings = await AntiSpamDatabase().get_spam_settings(guild_id)
        return bool(settings and settings.get("log_channel_id"))

    async def get_welcome_status():
        settings = await WelcomeDatabase().get_welcome_settings(guild_id)
        return bool(settings and settings.get("enabled"))

    async def get_globalchat_status():
        return bool(await GlobalChatDatabase().get_globalchat_channel(guild_id))

    async def get_logging_status():
        return bool(await LoggingDatabase().get_all_log_channels(guild_id))

    async def get_autorole_status():
        db = AutoRoleDatabase()
        await db.ensure_connection()
        return bool(await db.get_enabled_autoroles(guild_id))

    async def get_autodelete_status():
        db = AutoDeleteDB()
        await db.ensure_connection()
        return any(
            (channel := guild.get_channel(int(channel_id))) is not None
            and channel.guild.id == guild_id
            for channel_id, *_ in await db.get_all()
        )

    async def get_tempvc_status():
        db = TempVCDatabase()
        await db.ensure_connection()
        return bool(await db.get_tempvc_settings(guild_id))

    async def get_management_status(method: str):
        db = ManagementDatabase()
        await db.ensure_connection()
        if method == "auto_responder":
            return bool(await db.get_auto_responses(guild_id))
        if method == "applications":
            return bool(await db.get_questions(guild_id))
        return any(int(item.get("guild_id", 0)) == guild_id for item in await db.get_sync_channels())

    async def get_role_feature_status(feature: str):
        if not hasattr(bot, "settings_db"):
            raise RuntimeError("Settings database is not ready")
        await bot.settings_db.ensure_connection()
        settings = await bot.settings_db.get_role_feature_settings(guild_id)
        return bool(settings.get(feature))

    async def get_captcha_verification_status():
        if not hasattr(bot, "settings_db"):
            raise RuntimeError("Settings database is not ready")
        settings = await bot.settings_db.get_captcha_verification_settings(guild_id)
        return bool(settings.get("enabled"))

    async def get_antiraid_status():
        if not hasattr(bot, "settings_db"):
            raise RuntimeError("Settings database is not ready")
        settings = await bot.settings_db.get_antiraid_settings(guild_id)
        return bool(settings.get("enabled"))

    loaders = {
        "level_system": get_level_status,
        "anti_spam": get_antispam_status,
        "welcome_message": get_welcome_status,
        "global_network": get_globalchat_status,
        "logging": get_logging_status,
        "auto_roles": get_autorole_status,
        "auto_delete": get_autodelete_status,
        "temp_vc": get_tempvc_status,
        "auto_responder": lambda: get_management_status("auto_responder"),
        "applications": lambda: get_management_status("applications"),
        "news_sync": lambda: get_management_status("news_sync"),
        "nametag": lambda: get_role_feature_status("nametag_enabled"),
        "role_sync": lambda: get_role_feature_status("role_sync_enabled"),
        "captcha_verification": get_captcha_verification_status,
        "anti_raid": get_antiraid_status,
    }
    modules = {}
    for name, load_status in loaders.items():
        try:
            modules[name] = await load_status()
        except Exception:
            modules[name] = None
            logger.exception("Could not load %s module status for guild %s", name, guild_id)

    return {"success": True, "modules": modules}
