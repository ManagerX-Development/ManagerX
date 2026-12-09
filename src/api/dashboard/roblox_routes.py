import logging

import discord
from fastapi import APIRouter, Depends, HTTPException, Request

from mxmariadb import RobloxVerificationDatabase
from .dependencies import get_bot, get_current_user
from .guild_routes import check_guild_perms

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/roblox",
    tags=["roblox-verification"],
)


def _db_error(exc: Exception, action: str) -> HTTPException:
    """Loggt den vollständigen Traceback und liefert dem Dashboard gültiges JSON."""
    logger.exception("Roblox dashboard: %s failed", action)
    code = exc.args[0] if exc.args and isinstance(exc.args[0], int) else None
    suffix = f" (DB-Code {code})" if code is not None else f" ({type(exc).__name__})"
    return HTTPException(
        status_code=500,
        detail=f"Die Roblox-Einstellungen konnten nicht {action} werden{suffix}. Details stehen im Bot-Log.",
    )


@router.get("/{guild_id}")
async def get_roblox_settings(
    guild_id: int,
    user: dict = Depends(get_current_user),
    bot=Depends(get_bot),
):
    await check_guild_perms(guild_id, int(user["id"]), bot)
    try:
        db = RobloxVerificationDatabase()
        await db.ensure_connection()
        data = await db.get_guild_config(guild_id)
    except Exception as exc:
        raise _db_error(exc, "geladen") from exc
    return {"success": True, "data": data}


@router.put("/{guild_id}")
async def update_roblox_settings(
    guild_id: int,
    request: Request,
    user: dict = Depends(get_current_user),
    bot=Depends(get_bot),
):
    guild, _ = await check_guild_perms(guild_id, int(user["id"]), bot)
    try:
        data = await request.json()
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Ungültiger JSON-Inhalt.") from exc
    if not isinstance(data, dict):
        raise HTTPException(status_code=400, detail="Ungültige Roblox-Einstellungen.")
    raw_group_id = data.get("group_id")
    raw_mappings = data.get("mappings", [])
    raw_account_role_id = data.get("account_role_id")
    if not isinstance(raw_mappings, list) or len(raw_mappings) > 100:
        raise HTTPException(status_code=400, detail="Ungültige Rangzuordnungen.")

    group_id = None
    if raw_group_id not in (None, ""):
        try:
            group_id = int(raw_group_id)
        except (TypeError, ValueError) as exc:
            raise HTTPException(status_code=400, detail="Die Roblox-Gruppen-ID muss numerisch sein.") from exc
        if not 1 <= group_id <= 9223372036854775807:
            raise HTTPException(status_code=400, detail="Die Roblox-Gruppen-ID ist ungültig.")

    account_role_id = None
    if raw_account_role_id not in (None, ""):
        try:
            account_role_id = int(raw_account_role_id)
        except (TypeError, ValueError) as exc:
            raise HTTPException(status_code=400, detail="Die Verifizierungsrolle ist ungültig.") from exc
        if not 1 <= account_role_id <= 9223372036854775807:
            raise HTTPException(status_code=400, detail="Die Verifizierungsrolle ist ungültig.")

    mappings = []
    seen_ranks = set()
    for item in raw_mappings:
        try:
            rank = int(item["rank"])
            role_id = int(item["role_id"])
        except (KeyError, TypeError, ValueError) as exc:
            raise HTTPException(status_code=400, detail="Jede Zuordnung benötigt Rang und Discord-Rolle.") from exc
        if not 1 <= rank <= 255 or rank in seen_ranks:
            raise HTTPException(status_code=400, detail="Ränge müssen eindeutig und zwischen 1 und 255 liegen.")
        if not 1 <= role_id <= 9223372036854775807:
            raise HTTPException(status_code=400, detail="Eine ausgewählte Discord-Rolle ist ungültig.")
        seen_ranks.add(rank)
        mappings.append({"rank": rank, "role_id": role_id})

    role_ids = [mapping["role_id"] for mapping in mappings]
    if account_role_id is not None:
        role_ids.append(account_role_id)
    bot_member = guild.me
    if role_ids:
        if bot_member is None or not bot_member.guild_permissions.manage_roles:
            raise HTTPException(
                status_code=400,
                detail="Der Bot benötigt die Berechtigung „Rollen verwalten“.",
            )
        for role_id in role_ids:
            role = guild.get_role(role_id)
            if role is None or role.is_default() or role.managed:
                raise HTTPException(status_code=400, detail="Eine ausgewählte Discord-Rolle ist ungültig.")
            if role >= bot_member.top_role:
                raise HTTPException(status_code=400, detail=f"Der Bot kann die Rolle {role.name} nicht verwalten.")

    try:
        db = RobloxVerificationDatabase()
        await db.ensure_connection()
        await db.save_guild_config(
            guild_id,
            group_id,
            mappings,
            account_role_id=account_role_id,
        )
    except Exception as exc:
        raise _db_error(exc, "gespeichert") from exc
    return {
        "success": True,
        "data": {
            "group_id": group_id,
            "account_role_id": str(account_role_id) if account_role_id is not None else None,
            "mappings": [
                {"rank": item["rank"], "role_id": str(item["role_id"])}
                for item in mappings
            ],
        },
    }


@router.post("/{guild_id}/panel")
async def publish_roblox_panel(
    guild_id: int,
    request: Request,
    user: dict = Depends(get_current_user),
    bot=Depends(get_bot),
):
    guild, _ = await check_guild_perms(guild_id, int(user["id"]), bot)
    try:
        data = await request.json()
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Ungültiger JSON-Inhalt.") from exc
    if not isinstance(data, dict):
        raise HTTPException(status_code=400, detail="Ungültige Panel-Einstellungen.")
    try:
        channel_id = int(data["channel_id"])
    except (KeyError, TypeError, ValueError) as exc:
        raise HTTPException(status_code=400, detail="Wähle einen Textkanal für das Panel aus.") from exc

    channel = guild.get_channel(channel_id)
    if not isinstance(channel, discord.TextChannel):
        raise HTTPException(status_code=400, detail="Der ausgewählte Kanal ist kein Textkanal dieses Servers.")
    bot_member = guild.me
    if bot_member is None:
        raise HTTPException(status_code=503, detail="Der Bot ist auf diesem Server nicht verfügbar.")
    permissions = channel.permissions_for(bot_member)
    if not permissions.view_channel or not permissions.send_messages or not permissions.embed_links:
        raise HTTPException(
            status_code=400,
            detail="Dem Bot fehlen im gewählten Kanal die Rechte Kanal ansehen, Nachrichten senden oder Links einbetten.",
        )

    cog = bot.get_cog("RobloxVerification")
    if cog is None:
        raise HTTPException(status_code=503, detail="Das Roblox-Verifizierungsmodul ist nicht geladen.")
    try:
        message = await cog.publish_panel(channel)
    except discord.Forbidden as exc:
        logger.warning("Discord denied Roblox verification panel send in guild %s", guild_id)
        raise HTTPException(status_code=403, detail="Discord hat das Senden des Panels verweigert.") from exc
    except discord.HTTPException as exc:
        logger.exception("Could not publish Roblox verification panel in guild %s", guild_id)
        raise HTTPException(status_code=502, detail="Das Panel konnte bei Discord nicht veröffentlicht werden.") from exc

    return {
        "success": True,
        "data": {
            "channel_id": str(channel.id),
            "message_id": str(message.id),
        },
    }