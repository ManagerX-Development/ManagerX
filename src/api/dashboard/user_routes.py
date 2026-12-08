from fastapi import APIRouter, HTTPException, Depends
from mxmariadb import (
    EconomyDatabase,
    GlobalChatDatabase,
    LevelDatabase,
    SettingsDB,
    StatsDB,
    WarnDatabase,
)

from .dependencies import get_current_user, get_bot
from .schemas import UserSettingsUpdate

router = APIRouter(
    prefix="/user",
    tags=["user"],
    dependencies=[Depends(get_current_user)]
)

@router.get("/settings")
async def get_user_settings(user: dict = Depends(get_current_user), bot = Depends(get_bot)):
    """Fetch user settings from SettingsDB."""
    settings_db = SettingsDB()
    try:
        user_id = int(user["id"])
        
        # Get language setting from SettingsDB
        language = await settings_db.get_user_language(user_id)
        
        # Get global stats from StatsDB
        stats_db = StatsDB()
        global_info = await stats_db.get_global_user_info(user_id)
        
        warns_count = await WarnDatabase().get_user_warning_count(user_id)
        global_chat_messages = await GlobalChatDatabase().get_user_message_count(user_id)
        top_servers = []
        for guild_id, level, xp in await LevelDatabase().get_top_guilds_for_user(user_id):
            guild_name = "Unknown Server"
            guild_icon = None
            if bot:
                guild = bot.get_guild(guild_id)
                if guild:
                    guild_name = guild.name
                    guild_icon = guild.icon.url if guild.icon else None
            top_servers.append({
                "guild_id": str(guild_id),
                "name": guild_name,
                "icon_url": guild_icon,
                "level": level,
                "xp": xp,
            })

        return {
            "success": True, 
            "data": {
                "user_id": str(user_id),
                "language": language,
                "username": user.get("username", "Unknown"),
                "global_stats": global_info,
                "moderation": {
                    "total_warnings": warns_count
                },
                "global_chat": {
                    "total_messages": global_chat_messages
                },
                "economy": {
                    "global_coins": await EconomyDatabase().get_global_balance(user_id),
                    "overrides": await EconomyDatabase().get_equipped_overrides(user_id)
                },
                "top_servers": top_servers,
                "is_private": global_info.get('is_private', 0) if global_info else 0
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {e}")

@router.post("/settings")
async def update_user_settings(data: UserSettingsUpdate, user: dict = Depends(get_current_user)):
    """Update user settings in SettingsDB."""
    settings_db = SettingsDB()
    try:
        user_id = int(user["id"])
        
        # Update language in SettingsDB if provided
        if data.language is not None:
            await settings_db.set_user_language(user_id, data.language)
            
        # Update privacy in StatsDB if provided
        if data.is_private is not None:
            await StatsDB().set_user_privacy(user_id, data.is_private)
                
        return {"success": True}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Update failed: {e}")
