import json
import logging
import re
import uuid
from io import BytesIO
from pathlib import Path
from urllib.parse import urljoin

import discord
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from PIL import Image, UnidentifiedImageError
from pydantic import BaseModel, Field

from .dependencies import get_bot, get_current_user, get_ticket_db
from .guild_routes import check_guild_perms
from src.bot.core.config import BotConfig
from src.bot.cogs.management.tickets import TicketPanelView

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


class TicketCategoryUpdate(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    description: str = Field(default="", max_length=1000)
    questions: list[str] = Field(default_factory=list, max_length=5)
    discord_category_id: str | None = None


class TicketPanelPublish(BaseModel):
    channel_id: str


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
        "panel_channel_id": str(settings["panel_channel_id"]) if settings.get("panel_channel_id") else "",
        "panel_message_id": str(settings["panel_message_id"]) if settings.get("panel_message_id") else "",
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


def _serialize_category(category, guild):
    discord_category_id = category.get("discord_category_id")
    discord_category = guild.get_channel(int(discord_category_id)) if discord_category_id else None
    try:
        questions = json.loads(category.get("questions") or "[]")
        if not isinstance(questions, list):
            questions = []
    except (TypeError, json.JSONDecodeError):
        questions = []
    return {
        "id": int(category["id"]),
        "name": category["name"],
        "description": category["description"],
        "questions": questions,
        "discord_category_id": str(discord_category_id) if discord_category_id else "",
        "discord_category_name": discord_category.name if isinstance(discord_category, discord.CategoryChannel) else None,
    }


def _validate_questions(questions):
    cleaned = [question.strip() for question in questions if question.strip()]
    if len(cleaned) > 5 or any(len(question) > 45 for question in cleaned):
        raise HTTPException(status_code=400, detail="Es sind höchstens 5 Fragen mit je 45 Zeichen erlaubt.")
    return cleaned


async def _validated_discord_category(guild, category_id):
    if not category_id:
        return None
    try:
        parsed_id = int(category_id)
    except (TypeError, ValueError) as exc:
        raise HTTPException(status_code=400, detail="Ungültige Discord-Kategorie.") from exc
    category = guild.get_channel(parsed_id)
    if not isinstance(category, discord.CategoryChannel):
        raise HTTPException(status_code=400, detail="Die ausgewählte Discord-Kategorie gehört nicht zu diesem Server.")
    return category


@router.get("/{guild_id}/categories")
async def get_ticket_categories(
    guild_id: int,
    user: dict = Depends(get_current_user),
    bot=Depends(get_bot),
    db=Depends(get_ticket_db),
):
    guild, _ = await check_guild_perms(guild_id, int(user["id"]), bot)
    categories = await db.get_categories(guild_id)
    return {"success": True, "categories": [_serialize_category(item, guild) for item in categories]}


@router.post("/{guild_id}/categories")
async def create_ticket_category(
    guild_id: int,
    data: TicketCategoryUpdate,
    user: dict = Depends(get_current_user),
    bot=Depends(get_bot),
    db=Depends(get_ticket_db),
):
    guild, _ = await check_guild_perms(guild_id, int(user["id"]), bot)
    name = data.name.strip()
    if not name:
        raise HTTPException(status_code=400, detail="Der Kategoriename darf nicht leer sein.")
    existing = await db.get_categories(guild_id)
    if len(existing) >= 25:
        raise HTTPException(status_code=400, detail="Es können höchstens 25 Ticket-Kategorien eingerichtet werden.")
    if any(item["name"].casefold() == name.casefold() for item in existing):
        raise HTTPException(status_code=409, detail="Diese Ticket-Kategorie existiert bereits.")
    category = await _validated_discord_category(guild, data.discord_category_id)
    questions = _validate_questions(data.questions)
    try:
        category_id = await db.add_category(
            guild_id, name, data.description.strip(), json.dumps(questions, ensure_ascii=False),
            category.id if category else None,
        )
    except Exception as exc:
        logger.exception("Ticket-Kategorie konnte nicht im Dashboard erstellt werden.")
        raise HTTPException(status_code=500, detail="Ticket-Kategorie konnte nicht gespeichert werden.") from exc
    created = next((item for item in await db.get_categories(guild_id) if int(item["id"]) == category_id), None)
    return {"success": True, "category": _serialize_category(created, guild)}


@router.put("/{guild_id}/categories/{category_id}")
async def update_ticket_category(
    guild_id: int,
    category_id: int,
    data: TicketCategoryUpdate,
    user: dict = Depends(get_current_user),
    bot=Depends(get_bot),
    db=Depends(get_ticket_db),
):
    guild, _ = await check_guild_perms(guild_id, int(user["id"]), bot)
    name = data.name.strip()
    if not name:
        raise HTTPException(status_code=400, detail="Der Kategoriename darf nicht leer sein.")
    existing = await db.get_categories(guild_id)
    current = next((item for item in existing if int(item["id"]) == category_id), None)
    if current is None:
        raise HTTPException(status_code=404, detail="Ticket-Kategorie nicht gefunden.")
    if any(int(item["id"]) != category_id and item["name"].casefold() == name.casefold() for item in existing):
        raise HTTPException(status_code=409, detail="Diese Ticket-Kategorie existiert bereits.")
    category = await _validated_discord_category(guild, data.discord_category_id)
    questions = _validate_questions(data.questions)
    try:
        updated = await db.update_category(
            guild_id, category_id, name, data.description.strip(),
            json.dumps(questions, ensure_ascii=False), category.id if category else None,
        )
    except Exception as exc:
        logger.exception("Ticket-Kategorie konnte nicht aktualisiert werden.")
        raise HTTPException(status_code=500, detail="Ticket-Kategorie konnte nicht gespeichert werden.") from exc
    if not updated:
        raise HTTPException(status_code=404, detail="Ticket-Kategorie nicht gefunden.")
    saved = next(item for item in await db.get_categories(guild_id) if int(item["id"]) == category_id)
    return {"success": True, "category": _serialize_category(saved, guild)}


@router.delete("/{guild_id}/categories/{category_id}")
async def delete_ticket_category(
    guild_id: int,
    category_id: int,
    user: dict = Depends(get_current_user),
    bot=Depends(get_bot),
    db=Depends(get_ticket_db),
):
    await check_guild_perms(guild_id, int(user["id"]), bot)
    existing = await db.get_categories(guild_id)
    if not any(int(item["id"]) == category_id for item in existing):
        raise HTTPException(status_code=404, detail="Ticket-Kategorie nicht gefunden.")
    await db.remove_category(guild_id, category_id)
    return {"success": True}


@router.post("/{guild_id}/panel")
async def publish_ticket_panel(
    guild_id: int,
    data: TicketPanelPublish,
    user: dict = Depends(get_current_user),
    bot=Depends(get_bot),
    db=Depends(get_ticket_db),
):
    guild, _ = await check_guild_perms(guild_id, int(user["id"]), bot)
    try:
        channel_id = int(data.channel_id)
    except (TypeError, ValueError) as exc:
        raise HTTPException(status_code=400, detail="Ungültiger Panel-Kanal.") from exc
    channel = guild.get_channel(channel_id)
    if not isinstance(channel, discord.TextChannel):
        raise HTTPException(status_code=400, detail="Der Panel-Kanal gehört nicht zu diesem Server.")
    settings = await db.get_settings(guild_id)
    categories = await db.get_categories(guild_id)
    if settings is None or not categories:
        raise HTTPException(status_code=400, detail="Richte zuerst Ticket-Einstellungen und mindestens eine Ticket-Kategorie ein.")
    cog = bot.get_cog("TicketSystem")
    if cog is None:
        raise HTTPException(status_code=503, detail="Das Ticket-System ist aktuell nicht verfügbar.")
    embed = discord.Embed(
        title=settings.get("panel_title") or "Support-Ticket",
        description=settings.get("panel_description") or "Wähle unten den passenden Bereich aus, um ein privates Ticket zu erstellen.",
        color=discord.Color(int((settings.get("panel_color") or "#5865F2").lstrip("#"), 16)),
    )
    embed.set_footer(text="ManagerX Ticket-System")
    if settings.get("banner_url"):
        website_url = BotConfig.links.get("website", "").rstrip("/") + "/"
        embed.set_image(url=urljoin(website_url, settings["banner_url"].lstrip("/")))
    view = TicketPanelView(cog, categories)
    message = None
    try:
        if str(settings.get("panel_channel_id") or "") == str(channel.id) and settings.get("panel_message_id"):
            try:
                message = await channel.fetch_message(int(settings["panel_message_id"]))
                await message.edit(embed=embed, view=view)
            except discord.NotFound:
                message = None
        if message is None:
            message = await channel.send(embed=embed, view=view)
        await db.set_panel_message(guild_id, channel.id, message.id)
    except (discord.Forbidden, discord.HTTPException) as exc:
        logger.exception("Ticket-Panel konnte aus dem Dashboard nicht gesendet werden.")
        raise HTTPException(status_code=502, detail="Das Ticket-Panel konnte nicht in Discord veröffentlicht werden.") from exc
    return {"success": True, "message_id": str(message.id), "channel_id": str(channel.id)}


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
