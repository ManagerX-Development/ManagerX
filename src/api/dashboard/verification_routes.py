from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from .dependencies import get_bot, get_current_user
from .guild_routes import check_guild_perms


router = APIRouter(
    prefix="/verification",
    tags=["verification"],
    dependencies=[Depends(get_current_user)],
)


class CaptchaSettingsUpdate(BaseModel):
    enabled: bool = False
    verified_role_id: str | None = None
    pending_role_id: str | None = None
    panel_channel_id: str | None = None


def _optional_id(value: str | None, label: str) -> int | None:
    if value in (None, ""):
        return None
    try:
        parsed = int(value)
    except (TypeError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=f"{label} ist ungültig.") from exc
    if parsed <= 0:
        raise HTTPException(status_code=400, detail=f"{label} ist ungültig.")
    return parsed


@router.get("/{guild_id}")
async def get_captcha_settings(
    guild_id: int,
    user: dict = Depends(get_current_user),
    bot=Depends(get_bot),
):
    await check_guild_perms(guild_id, int(user["id"]), bot)
    if not hasattr(bot, "settings_db"):
        raise HTTPException(status_code=503, detail="Bot-Datenbank nicht bereit.")
    data = await bot.settings_db.get_captcha_verification_settings(guild_id)
    return {
        "success": True,
        "data": {key: (str(value) if key.endswith("_id") and value is not None else value) for key, value in data.items()},
    }


@router.put("/{guild_id}")
async def update_captcha_settings(
    guild_id: int,
    data: CaptchaSettingsUpdate,
    user: dict = Depends(get_current_user),
    bot=Depends(get_bot),
):
    guild, _ = await check_guild_perms(guild_id, int(user["id"]), bot)
    if not hasattr(bot, "settings_db"):
        raise HTTPException(status_code=503, detail="Bot-Datenbank nicht bereit.")

    verified_role_id = _optional_id(data.verified_role_id, "Verifizierungsrolle")
    pending_role_id = _optional_id(data.pending_role_id, "Unverifizierte Rolle")
    panel_channel_id = _optional_id(data.panel_channel_id, "Panel-Kanal")
    if data.enabled and (verified_role_id is None or panel_channel_id is None):
        raise HTTPException(status_code=400, detail="Zum Aktivieren brauchst du eine Verifizierungsrolle und einen Panel-Kanal.")
    if pending_role_id is not None and pending_role_id == verified_role_id:
        raise HTTPException(status_code=400, detail="Verifizierungsrolle und unverifizierte Rolle müssen verschieden sein.")

    bot_member = guild.me
    if data.enabled and (not bot_member or not bot_member.guild_permissions.manage_roles):
        raise HTTPException(status_code=400, detail="Der Bot benötigt die Berechtigung 'Rollen verwalten'.")
    for role_id, label in ((verified_role_id, "Verifizierungsrolle"), (pending_role_id, "Unverifizierte Rolle")):
        if role_id is None:
            continue
        role = guild.get_role(role_id)
        if role is None or role.is_default() or role.managed:
            raise HTTPException(status_code=400, detail=f"{label} ist ungültig.")
        if bot_member and role >= bot_member.top_role:
            raise HTTPException(status_code=400, detail=f"Die Bot-Rolle muss über '{role.name}' stehen.")

    if panel_channel_id is not None:
        channel = guild.get_channel(panel_channel_id)
        if channel is None or not hasattr(channel, "send"):
            raise HTTPException(status_code=400, detail="Der Panel-Kanal ist ungültig.")
        if bot_member:
            channel_permissions = channel.permissions_for(bot_member)
            if not channel_permissions.send_messages or not channel_permissions.embed_links:
                raise HTTPException(status_code=400, detail="Der Bot benötigt im Panel-Kanal die Rechte 'Nachrichten senden' und 'Links einbetten'.")

    await bot.settings_db.update_captcha_verification_settings(
        guild_id,
        enabled=data.enabled,
        verified_role_id=verified_role_id,
        pending_role_id=pending_role_id,
        panel_channel_id=panel_channel_id,
    )
    return {"success": True, "message": "Captcha-Verifizierung gespeichert."}


@router.post("/{guild_id}/panel")
async def publish_captcha_panel(
    guild_id: int,
    user: dict = Depends(get_current_user),
    bot=Depends(get_bot),
):
    guild, _ = await check_guild_perms(guild_id, int(user["id"]), bot)
    if not hasattr(bot, "settings_db"):
        raise HTTPException(status_code=503, detail="Bot-Datenbank nicht bereit.")
    settings = await bot.settings_db.get_captcha_verification_settings(guild_id)
    if not settings.get("enabled"):
        raise HTTPException(status_code=400, detail="Aktiviere und speichere die Captcha-Verifizierung zuerst.")
    channel_id = settings.get("panel_channel_id")
    channel = guild.get_channel(int(channel_id)) if channel_id else None
    if channel is None:
        raise HTTPException(status_code=400, detail="Der gespeicherte Panel-Kanal wurde nicht gefunden.")
    cog = bot.get_cog("CaptchaVerification")
    if cog is None:
        raise HTTPException(status_code=503, detail="Das Captcha-Verifizierungsmodul ist nicht geladen.")
    try:
        message = await cog.publish_panel(channel)
    except Exception as exc:
        raise HTTPException(status_code=502, detail="Das Verifizierungs-Panel konnte nicht veröffentlicht werden.") from exc
    return {"success": True, "message_id": str(message.id), "channel_id": str(channel.id)}
