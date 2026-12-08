from fastapi import APIRouter, HTTPException, Depends
from datetime import timedelta
import discord
import logging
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

@router.get("/{guild_id}/channels")
async def get_guild_channels(guild_id: int, user: dict = Depends(get_current_user), bot = Depends(get_bot)):
    guild, _ = await check_guild_perms(guild_id, int(user["id"]), bot)
    source = "discord"
    warning = None

    try:
        guild_channels = await guild.fetch_channels()
    except discord.HTTPException as exc:
        if not guild.channels:
            raise HTTPException(
                status_code=502,
                detail="Discord konnte die Kanalliste nicht abrufen. Bitte versuche es erneut.",
            ) from exc
        logger.warning(
            "Using cached channels for guild %s after Discord API error: %s",
            guild_id,
            exc,
        )
        guild_channels = guild.channels
        source = "cache"
        warning = "Discord war nicht erreichbar; es wird eine möglicherweise veraltete Kanalliste angezeigt."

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
        "source": source,
        "warning": warning,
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

@router.get("/{guild_id}/mega-data")
async def get_mega_data(guild_id: int, user: dict = Depends(get_current_user), bot = Depends(get_bot)):
    guild, _ = await check_guild_perms(guild_id, int(user["id"]), bot)

    try:
        stats = await get_guild_stats(guild_id, user, bot)
        core_settings = {}
        if hasattr(bot, "settings_db"):
            await bot.settings_db.ensure_connection()
            core_settings = await bot.settings_db.get_guild_settings(guild_id)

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

        level_config = await LevelDatabase().get_guild_config(guild_id)
        level_active = bool(level_config.get("enabled", False))
        antispam_active = bool(await AntiSpamDatabase().get_spam_settings(guild_id))
        welcome_settings = await WelcomeDatabase().get_welcome_settings(guild_id)
        welcome_active = bool(welcome_settings and welcome_settings.get("enabled"))
        global_active = bool(await GlobalChatDatabase().get_globalchat_channel(guild_id))
        logging_active = bool(await LoggingDatabase().get_all_log_channels(guild_id))

        autorole_db = AutoRoleDatabase()
        await autorole_db.ensure_connection()
        autorole_active = bool(await autorole_db.get_enabled_autoroles(guild_id))
        autodelete_db = AutoDeleteDB()
        await autodelete_db.ensure_connection()
        autodelete_active = any(
            (channel := guild.get_channel(channel_id)) is not None
            and channel.guild.id == guild_id
            for channel_id, *_ in await autodelete_db.get_all()
        )

        tempvc_db = TempVCDatabase()
        await tempvc_db.ensure_connection()
        tempvc_active = bool(await tempvc_db.get_tempvc_settings(guild_id))

        db_m = ManagementDatabase()
        await db_m.ensure_connection()
        autoresponder_active = len(await db_m.get_auto_responses(guild_id)) > 0
        applications_active = len(await db_m.get_questions(guild_id)) > 0
        newssync_active = any(c['guild_id'] == guild_id for c in await db_m.get_sync_channels())

        return {
            "success": True,
            "data": {
                "settings": {
                    "welcome_message": welcome_active,
                    "language": core_settings.get("language", "de"),
                    "user_role_id": str(core_settings.get("user_role_id")) if core_settings.get("user_role_id") else None,
                    "team_role_id": str(core_settings.get("team_role_id")) if core_settings.get("team_role_id") else None,
                    "auto_mod": antispam_active,
                    "level_system": level_active,
                    "anti_spam": antispam_active,
                    "global_network": global_active,
                    "logging": logging_active,
                    "auto_roles": autorole_active,
                    "auto_delete": autodelete_active,
                    "temp_vc": tempvc_active,
                    "auto_responder": autoresponder_active,
                    "applications": applications_active,
                    "news_sync": newssync_active,
                },
                "stats": stats,
                "metadata": {
                    "channels": [{"id": str(c.id), "name": c.name} for c in guild.text_channels],
                    "forum_channels": [{"id": str(c.id), "name": c.name} for c in guild.forum_channels],
                    "roles": [{"id": str(r.id), "name": r.name, "color": str(r.color)} for r in guild.roles if not r.is_default() and not r.managed],
                    "categories": [{"id": str(c.id), "name": c.name} for c in guild.categories],
                    "voice_channels": [{"id": str(c.id), "name": c.name} for c in guild.voice_channels]
                }
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
