import logging
import re
import uuid
from io import BytesIO
from pathlib import Path

import discord
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from PIL import Image, UnidentifiedImageError
from pydantic import BaseModel, Field

from .dependencies import get_bot, get_current_user, get_ticket_db
from .guild_routes import check_guild_perms

logger = logging.getLogger(__name__)
router = APIRouter(
    prefix="/tickets",
    tags=["tickets"],
    dependencies=[Depends(get_current_user)],
)

UPLOAD_DIR = Path(__file__).resolve().parents[3] / "public" / "uploads" / "tickets"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
MAX_FILE_SIZE = 8 * 1024 * 1024
MAX_IMAGE_PIXELS = 24_000_000
ALLOWED_FORMATS = {
    "PNG": ".png",
    "JPEG": ".jpg",
    "WEBP": ".webp",
    "GIF": ".gif",
}


def _owned_banner_path(guild_id: int, banner_url: str | None):
    if not banner_url:
        return None
    pattern = rf"^/uploads/tickets/ticket-banner-{guild_id}-[0-9a-f]{{32}}\.(?:png|jpg|webp|gif)$"
    if not re.fullmatch(pattern, banner_url):
        return None
    return UPLOAD_DIR / Path(banner_url).name


class TicketSettingsUpdate(BaseModel):
    parent_category_id: str
    support_role_id: str
    log_channel_id: str
    max_open_per_user: int = Field(default=1, ge=1, le=25)
    reminder_after_hours: int = Field(default=0, ge=0, le=168)
    panel_title: str = Field(default="Support-Ticket", min_length=1, max_length=100)
    panel_description: str = Field(default="", max_length=2000)
    panel_color: str = Field(default="#5865F2", pattern=r"^#[0-9a-fA-F]{6}$")
    banner_url: str | None = None


def _serialize_settings(settings):
    if settings is None:
        settings = {}
    return {
        "configured": bool(settings),
        "parent_category_id": str(settings["parent_category_id"]) if settings.get("parent_category_id") else "",
        "support_role_id": str(settings["support_role_id"]) if settings.get("support_role_id") else "",
        "log_channel_id": str(settings["log_channel_id"]) if settings.get("log_channel_id") else "",
        "max_open_per_user": int(settings.get("max_open_per_user", 1)),
        "reminder_after_hours": int(settings.get("reminder_after_hours", 0)),
        "panel_title": settings.get("panel_title") or "Support-Ticket",
        "panel_description": (
            settings.get("panel_description")
            if settings.get("panel_description") is not None
            else "Erstelle über den Button ein privates Ticket. Wähle anschließend den passenden Bereich aus."
        ),
        "panel_color": settings.get("panel_color") or "#5865F2",
        "banner_url": settings.get("banner_url") or "",
    }


@router.get("/{guild_id}")
async def get_ticket_settings(
    guild_id: int,
    user: dict = Depends(get_current_user),
    bot=Depends(get_bot),
    db=Depends(get_ticket_db),
):
    await check_guild_perms(guild_id, int(user["id"]), bot)
    return {"success": True, "data": _serialize_settings(await db.get_settings(guild_id))}


@router.post("/{guild_id}")
async def update_ticket_settings(
    guild_id: int,
    data: TicketSettingsUpdate,
    user: dict = Depends(get_current_user),
    bot=Depends(get_bot),
    db=Depends(get_ticket_db),
):
    guild, _ = await check_guild_perms(guild_id, int(user["id"]), bot)

    try:
        parent_category_id = int(data.parent_category_id)
        support_role_id = int(data.support_role_id)
        log_channel_id = int(data.log_channel_id)
    except (TypeError, ValueError) as exc:
        raise HTTPException(status_code=400, detail="Kategorie, Support-Rolle und Log-Kanal sind erforderlich.") from exc

    category = guild.get_channel(parent_category_id)
    role = guild.get_role(support_role_id)
    log_channel = guild.get_channel(log_channel_id)

    if not isinstance(category, discord.CategoryChannel):
        raise HTTPException(status_code=400, detail="Die Ticket-Kategorie gehört nicht zu diesem Server.")
    if role is None or role.id == guild.id:
        raise HTTPException(status_code=400, detail="Die Support-Rolle gehört nicht zu diesem Server.")
    if not isinstance(log_channel, discord.TextChannel):
        raise HTTPException(status_code=400, detail="Der Log-Kanal muss ein Textkanal dieses Servers sein.")

    banner_url = data.banner_url or None
    if banner_url is not None and _owned_banner_path(guild_id, banner_url) is None:
        raise HTTPException(status_code=400, detail="Ungültige Ticket-Banner-URL.")

    title = data.panel_title.strip()
    if not title:
        raise HTTPException(status_code=400, detail="Der Panel-Titel darf nicht leer sein.")

    previous_settings = await db.get_settings(guild_id)
    previous_banner = _owned_banner_path(
        guild_id,
        previous_settings.get("banner_url") if previous_settings else None,
    )
    await db.set_settings(
        guild_id,
        parent_category_id,
        support_role_id,
        log_channel_id,
        data.max_open_per_user,
        data.reminder_after_hours,
    )
    await db.set_panel_settings(
        guild_id,
        title,
        data.panel_description.strip(),
        data.panel_color.upper(),
        banner_url,
    )
    if previous_banner and banner_url != (previous_settings or {}).get("banner_url"):
        try:
            previous_banner.unlink(missing_ok=True)
        except OSError:
            logger.exception("Altes Ticket-Banner konnte nicht entfernt werden.")
    return {"success": True, "data": _serialize_settings(await db.get_settings(guild_id))}


@router.post("/{guild_id}/banner")
async def upload_ticket_banner(
    guild_id: int,
    file: UploadFile = File(...),
    user: dict = Depends(get_current_user),
    bot=Depends(get_bot),
    db=Depends(get_ticket_db),
):
    await check_guild_perms(guild_id, int(user["id"]), bot)

    content = await file.read(MAX_FILE_SIZE + 1)
    await file.close()
    if not content:
        raise HTTPException(status_code=400, detail="Die Bilddatei ist leer.")
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(status_code=413, detail="Das Banner darf maximal 8 MB groß sein.")

    try:
        with Image.open(BytesIO(content)) as image:
            image_format = image.format
            width, height = image.size
            if image_format not in ALLOWED_FORMATS:
                raise HTTPException(status_code=400, detail="Erlaubt sind PNG, JPEG, WebP und GIF.")
            if width * height > MAX_IMAGE_PIXELS:
                raise HTTPException(status_code=400, detail="Die Bildauflösung ist zu groß.")
            image.verify()
    except HTTPException:
        raise
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as exc:
        raise HTTPException(status_code=400, detail="Die hochgeladene Datei ist kein gültiges Bild.") from exc

    extension = ALLOWED_FORMATS[image_format]
    settings = await db.get_settings(guild_id)
    current_banner = _owned_banner_path(
        guild_id,
        settings.get("banner_url") if settings else None,
    )
    for existing_banner in UPLOAD_DIR.glob(f"ticket-banner-{guild_id}-*"):
        if existing_banner == current_banner:
            continue
        try:
            existing_banner.unlink()
        except OSError as exc:
            logger.exception("Ein nicht verwendetes Ticket-Banner konnte nicht entfernt werden.")
            raise HTTPException(
                status_code=500,
                detail="Ein vorheriger Banner-Upload konnte nicht bereinigt werden.",
            ) from exc

    filename = f"ticket-banner-{guild_id}-{uuid.uuid4().hex}{extension}"
    destination = UPLOAD_DIR / filename
    try:
        destination.write_bytes(content)
    except OSError as exc:
        logger.exception("Ticket-Banner konnte nicht gespeichert werden.")
        raise HTTPException(status_code=500, detail="Das Banner konnte nicht gespeichert werden.") from exc

    return {"success": True, "url": f"/uploads/tickets/{filename}"}
