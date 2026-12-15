from fastapi import APIRouter, HTTPException, Depends
from mxmariadb import ManagementDatabase
import discord
from datetime import datetime

from .dependencies import get_current_user, get_bot
from .schemas import AutoResponderAddRequest, ApplicationQuestionsUpdate, NewsSyncUpdate
from .guild_routes import check_guild_perms, fetch_supported_guild_channels

router = APIRouter(
    prefix="/management",
    tags=["management"],
    dependencies=[Depends(get_current_user)]
)

async def send_management_notification(bot, guild_id: int, module_name: str, user_name: str):
    """Helper for dashboard notifications."""
    if not bot: return
    guild = bot.get_guild(guild_id)
    if not guild: return
    
    target_channel = guild.system_channel or next(iter(guild.text_channels), None)
    if not target_channel: return

    embed = discord.Embed(
        title="🛠️ Management-Settings aktualisiert",
        description=f"Das Modul **{module_name}** wurde über das Dashboard angepasst.",
        color=discord.Color.gold(),
        timestamp=datetime.now()
    )
    embed.add_field(name="Administrator", value=user_name, inline=True)
    embed.set_footer(text="ManagerX Dashboard System")
    try: await target_channel.send(embed=embed)
    except: pass

# --- Auto-Responder ---
@router.get("/{guild_id}/autoresponder")
async def get_autoresponder(guild_id: int):
    db = ManagementDatabase()
    try:
        await db.ensure_connection()
        data = await db.get_auto_responses(guild_id)
        return {"success": True, "data": data}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/{guild_id}/autoresponder")
async def add_autoresponder(guild_id: int, data: AutoResponderAddRequest, user: dict = Depends(get_current_user), bot = Depends(get_bot)):
    db = ManagementDatabase()
    try:
        await db.ensure_connection()
        await db.add_auto_response(
            guild_id, 
            data.keyword, 
            data.response, 
            data.match_type
        )
        await send_management_notification(bot, guild_id, "Auto-Responder", user.get("username"))
        return {"success": True}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/{guild_id}/autoresponder/{responder_id}")
async def delete_autoresponder(guild_id: int, responder_id: int):
    db = ManagementDatabase()
    try:
        await db.ensure_connection()
        await db.remove_auto_response(guild_id, responder_id)
        return {"success": True}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# --- News-Sync ---
@router.get("/{guild_id}/newssync")
async def get_newssync(guild_id: int, user: dict = Depends(get_current_user), bot = Depends(get_bot)):
    await check_guild_perms(guild_id, int(user["id"]), bot)
    db = ManagementDatabase()
    try:
        await db.ensure_connection()
        all_channels = await db.get_sync_channels()
        guild_syncs = [c for c in all_channels if c['guild_id'] == guild_id]
        return {"success": True, "data": guild_syncs}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/{guild_id}/newssync")
async def update_newssync(
    guild_id: int,
    data: NewsSyncUpdate,
    user: dict = Depends(get_current_user),
    bot = Depends(get_bot),
):
    guild, _ = await check_guild_perms(guild_id, int(user["id"]), bot)
    try:
        channel_id = int(data.channel_id)
    except (TypeError, ValueError):
        raise HTTPException(status_code=422, detail="Invalid channel ID")

    try:
        guild_channels = await fetch_supported_guild_channels(guild)
    except discord.HTTPException as e:
        raise HTTPException(status_code=502, detail=f"Could not verify guild channels: {e}")
    if not any(
        channel.id == channel_id and isinstance(channel, discord.TextChannel)
        for channel in guild_channels
    ):
        raise HTTPException(status_code=400, detail="Text channel does not belong to this server")
    if data.is_master and data.official:
        raise HTTPException(status_code=400, detail="Official news cannot be configured as a master network")

    db = ManagementDatabase()
    try:
        await db.ensure_connection()
        all_channels = await db.get_sync_channels()
        if data.official:
            sync_group = "dev_news"
            is_master = False
        elif data.is_master:
            sync_group = str(guild_id)
            is_master = True
        else:
            network_id = (data.network_id or "").strip()
            if network_id == "dev":
                sync_group = "dev_news"
            elif network_id.isdigit() and any(
                str(channel["sync_group"]) == network_id and channel["is_master"]
                for channel in all_channels
            ):
                sync_group = network_id
            else:
                raise HTTPException(status_code=404, detail="Network ID not found")
            is_master = False

        await db.replace_sync_channel(guild_id, channel_id, is_master=is_master, sync_group=sync_group)
        await send_management_notification(bot, guild_id, "News-Sync", user.get("username", "Unbekannter User"))
        return {"success": True}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/{guild_id}/newssync/{channel_id}")
async def delete_newssync(
    guild_id: int,
    channel_id: int,
    sync_group: str,
    user: dict = Depends(get_current_user),
    bot = Depends(get_bot),
):
    await check_guild_perms(guild_id, int(user["id"]), bot)
    db = ManagementDatabase()
    try:
        await db.ensure_connection()
        await db.remove_sync_channel(guild_id, channel_id, sync_group)
        return {"success": True}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# --- Applications ---
@router.get("/{guild_id}/applications")
async def get_app_questions(guild_id: int):
    db = ManagementDatabase()
    try:
        await db.ensure_connection()
        questions = await db.get_questions(guild_id)
        return {"success": True, "data": questions}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/{guild_id}/applications")
async def set_app_questions(guild_id: int, data: ApplicationQuestionsUpdate, user: dict = Depends(get_current_user), bot = Depends(get_bot)):
    questions = data.questions
    db = ManagementDatabase()
    try:
        await db.ensure_connection()
        await db.clear_questions(guild_id)
        for i, q_text in enumerate(questions):
            await db.add_question(guild_id, q_text, i)
        await send_management_notification(bot, guild_id, "Bewerbungssystem", user.get("username"))
        return {"success": True}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
