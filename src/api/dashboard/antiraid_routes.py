from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from .dependencies import get_bot, get_current_user
from .guild_routes import check_guild_perms


router = APIRouter(
    prefix="/anti-raid",
    tags=["anti-raid"],
    dependencies=[Depends(get_current_user)],
)


class AntiRaidSettingsUpdate(BaseModel):
    enabled: bool = False
    join_threshold: int = 8
    join_window_seconds: int = 10
    min_account_age_days: int = 7
    timeout_seconds: int = 0
    log_channel_id: str | None = None


@router.get("/{guild_id}")
async def get_antiraid_settings(
    guild_id: int,
    user: dict = Depends(get_current_user),
    bot=Depends(get_bot),
):
    await check_guild_perms(guild_id, int(user["id"]), bot)
    if not hasattr(bot, "settings_db"):
        raise HTTPException(status_code=503, detail="Bot-Datenbank nicht bereit.")
    settings = await bot.settings_db.get_antiraid_settings(guild_id)
    return {
        "success": True,
        "data": {key: (str(value) if key == "log_channel_id" and value is not None else value) for key, value in settings.items()},
    }


@router.put("/{guild_id}")
async def update_antiraid_settings(
    guild_id: int,
    data: AntiRaidSettingsUpdate,
    user: dict = Depends(get_current_user),
    bot=Depends(get_bot),
):
    guild, _ = await check_guild_perms(guild_id, int(user["id"]), bot)
    if not hasattr(bot, "settings_db"):
        raise HTTPException(status_code=503, detail="Bot-Datenbank nicht bereit.")
    if not 3 <= data.join_threshold <= 30:
        raise HTTPException(status_code=400, detail="Die Join-Grenze muss zwischen 3 und 30 liegen.")
    if not 5 <= data.join_window_seconds <= 60:
        raise HTTPException(status_code=400, detail="Das Join-Zeitfenster muss zwischen 5 und 60 Sekunden liegen.")
    if not 0 <= data.min_account_age_days <= 90:
        raise HTTPException(status_code=400, detail="Das Mindestalter muss zwischen 0 und 90 Tagen liegen.")
    if data.timeout_seconds not in (0, 60, 300, 600, 1800):
        raise HTTPException(status_code=400, detail="Timeout muss aus, 1, 5, 10 oder 30 Minuten sein.")

    try:
        log_channel_id = int(data.log_channel_id) if data.log_channel_id else None
    except (TypeError, ValueError) as exc:
        raise HTTPException(status_code=400, detail="Der Log-Kanal ist ungültig.") from exc
    if data.enabled and log_channel_id is None:
        raise HTTPException(status_code=400, detail="Zum Aktivieren musst du einen Log-Kanal auswählen.")

    if log_channel_id is not None:
        channel = guild.get_channel(log_channel_id)
        bot_member = guild.me
        if channel is None or bot_member is None:
            raise HTTPException(status_code=400, detail="Der ausgewählte Log-Kanal ist ungültig.")
        channel_permissions = channel.permissions_for(bot_member)
        if not channel_permissions.send_messages or not channel_permissions.embed_links:
            raise HTTPException(status_code=400, detail="Der Bot braucht im Log-Kanal 'Nachrichten senden' und 'Links einbetten'.")
        if data.enabled and data.timeout_seconds and not bot_member.guild_permissions.moderate_members:
            raise HTTPException(status_code=400, detail="Für automatische Timeouts braucht der Bot 'Mitglieder moderieren'.")

    await bot.settings_db.update_antiraid_settings(
        guild_id,
        enabled=data.enabled,
        join_threshold=data.join_threshold,
        join_window_seconds=data.join_window_seconds,
        min_account_age_days=data.min_account_age_days,
        timeout_seconds=data.timeout_seconds,
        log_channel_id=log_channel_id,
    )
    cog = bot.get_cog("AntiRaid")
    if cog:
        cog.invalidate_settings(guild_id)
    return {"success": True, "message": "Anti-Raid-Einstellungen gespeichert."}
