import uuid
from pathlib import Path
from typing import Any, Dict, List
import aiofiles
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from mxmariadb import StatsDB, WebProfileDB
from mxmariadb.web_profile_db import normalize_slug
from src.api.web_profile_catalog import (
    ALLOWED_BG_EFFECTS,
    ALLOWED_BG_TYPES,
    ALLOWED_FRAMES,
    ALLOWED_NAME_MODES,
    get_optional_bot,
    sanitize_hex,
    sanitize_links,
    sanitize_profile_badges,
    sanitize_server_badges,
    sanitize_url,
)
from src.bot.core.config import BotConfig
from .dependencies import get_current_user

router = APIRouter(
    prefix="/web-profile",
    tags=["web-profile"],
    dependencies=[Depends(get_current_user)],
)

WEBPROFILE_UPLOAD_DIR = Path(__file__).resolve().parents[3] / "public" / "uploads" / "webprofiles"
WEBPROFILE_UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
ALLOWED_IMAGE_MIMES = {"image/jpeg", "image/png", "image/webp", "image/gif"}
ALLOWED_VIDEO_MIMES = {"video/mp4", "video/webm", "video/quicktime"}
MAX_IMAGE_BYTES = 5 * 1024 * 1024  # 5 MB
MAX_VIDEO_BYTES = 25 * 1024 * 1024  # 25 MB


def _is_bot_owner(user: dict) -> bool:
    if user.get("id") == "cms_admin":
        return True
    try:
        owners = getattr(BotConfig.security, "bot_owners", [])
        return int(user.get("id", 0)) in owners
    except Exception:
        return False


def _default_discord_avatar(user: dict) -> str:
    avatar = user.get("avatar")
    uid = user.get("id")
    if avatar and uid and uid != "cms_admin":
        if str(avatar).startswith("http"):
            return str(avatar)
        return f"https://cdn.discordapp.com/avatars/{uid}/{avatar}.png?size=256"
    return ""


async def _compute_earned_badges(user: dict, existing_profile: dict | None) -> List[str]:
    """Compute earned/granted privileged badges.

    Admin-granted badges (`granted_badges`) include `verified`, `partner`, `vip`,
    `booster`, `early_supporter`, `bug_hunter`, `event_winner`, `og`, etc.
    Bot owners automatically unlock `founder` and `team`.
    Network milestone badges require serious activity thresholds.
    """
    earned = list(existing_profile.get("granted_badges", []) if existing_profile else [])
    if _is_bot_owner(user):
        for b in ("founder", "team"):
            if b not in earned:
                earned.append(b)
    try:
        uid = int(user["id"])
        stats_db = StatsDB()
        info = await stats_db.get_global_user_info(uid)
        if info:
            level = int(info.get("level", 0) or 0)
            messages = int(info.get("total_messages", 0) or 0)
            voice_mins = float(info.get("total_voice_minutes", 0) or 0)
            streak = int(info.get("daily_streak", 0) or 0)

            milestones = [
                (level >= 15, "rising_star"),
                (level >= 35, "veteran"),
                (level >= 60, "legend"),
                (messages >= 10000, "chatterbox"),
                (voice_mins >= 6000, "voice_king"),
                (streak >= 30, "streak_master"),
            ]
            for condition, badge_id in milestones:
                if condition and badge_id not in earned:
                    earned.append(badge_id)
    except Exception:
        pass
    return earned


@router.get("")
async def get_my_web_profile(user: dict = Depends(get_current_user)):
    db = WebProfileDB()
    uid = str(user["id"])
    profile = await db.get_profile_by_user_id(uid)
    servers = await db.get_servers_by_owner(uid)
    earned_badges = await _compute_earned_badges(user, profile)

    bot = get_optional_bot()
    if bot:
        for s in servers:
            if not s.get("icon_url") and s.get("guild_id"):
                try:
                    guild = bot.get_guild(int(s["guild_id"]))
                    if guild and guild.icon:
                        s["icon_url"] = str(guild.icon.url)
                except Exception:
                    pass

    if not profile:
        suggested_handle = normalize_slug(user.get("username") or f"user-{uid[-6:]}")
        if len(suggested_handle) < 2:
            suggested_handle = f"user-{uid[-6:]}"
        profile = {
            "user_id": uid,
            "handle": suggested_handle,
            "display_name": user.get("username") or "ManagerX User",
            "avatar_url": _default_discord_avatar(user),
            "avatar_frame": "cosmic",
            "name_color_mode": "gradient",
            "name_color_primary": "#ff8a3d",
            "name_color_secondary": "#86efac",
            "location": "",
            "bio": "",
            "card_color": "#24090c",
            "card_opacity": 72,
            "accent_color": "#ef4444",
            "bg_type": "preset",
            "bg_value": "crimson-night",
            "bg_blur": 16,
            "bg_darken": 55,
            "bg_effect": "sparkles",
            "badges": earned_badges[:4],
            "granted_badges": earned_badges,
            "is_verified": False,
            "links": [],
            "featured_server_slug": "",
            "is_public": True,
            "views": 0,
            "exists": False,
        }
    else:
        profile["exists"] = True
        if not profile.get("avatar_url"):
            profile["avatar_url"] = _default_discord_avatar(user)

    return {
        "success": True,
        "profile": profile,
        "servers": servers,
        "earned_badges": earned_badges,
    }


@router.put("")
async def save_my_web_profile(payload: Dict[str, Any], user: dict = Depends(get_current_user)):
    db = WebProfileDB()
    uid = str(user["id"])
    existing = await db.get_profile_by_user_id(uid)
    earned_badges = await _compute_earned_badges(user, existing)

    bg_type = str(payload.get("bg_type", "preset")).strip().lower()
    if bg_type not in ALLOWED_BG_TYPES:
        bg_type = "preset"

    raw_bg_value = str(payload.get("bg_value", "crimson-night") or "crimson-night").strip()
    if bg_type in {"image", "video"}:
        raw_bg_value = sanitize_url(raw_bg_value, allow_upload_path=True)
        if not raw_bg_value:
            bg_type = "preset"
            raw_bg_value = "crimson-night"

    avatar_frame = str(payload.get("avatar_frame", "cosmic")).strip().lower()
    if avatar_frame not in ALLOWED_FRAMES:
        avatar_frame = "cosmic"

    name_mode = str(payload.get("name_color_mode", "gradient")).strip().lower()
    if name_mode not in ALLOWED_NAME_MODES:
        name_mode = "gradient"

    bg_effect = str(payload.get("bg_effect", "sparkles")).strip().lower()
    if bg_effect not in ALLOWED_BG_EFFECTS:
        bg_effect = "sparkles"

    cleaned = {
        "handle": payload.get("handle"),
        "display_name": str(payload.get("display_name", "") or "").strip()[:80],
        "avatar_url": sanitize_url(payload.get("avatar_url"), allow_upload_path=True),
        "avatar_frame": avatar_frame,
        "name_color_mode": name_mode,
        "name_color_primary": sanitize_hex(payload.get("name_color_primary"), "#ff8a3d"),
        "name_color_secondary": sanitize_hex(payload.get("name_color_secondary"), "#86efac"),
        "location": str(payload.get("location", "") or "").strip()[:80],
        "bio": str(payload.get("bio", "") or "").strip()[:600],
        "card_color": sanitize_hex(payload.get("card_color"), "#24090c"),
        "card_opacity": payload.get("card_opacity", 72),
        "accent_color": sanitize_hex(payload.get("accent_color"), "#ef4444"),
        "bg_type": bg_type,
        "bg_value": raw_bg_value[:1000],
        "bg_blur": payload.get("bg_blur", 16),
        "bg_darken": payload.get("bg_darken", 55),
        "bg_effect": bg_effect,
        "badges": sanitize_profile_badges(payload.get("badges", []), earned_badges),
        "links": sanitize_links(payload.get("links", [])),
        "featured_server_slug": payload.get("featured_server_slug", ""),
        "is_public": bool(payload.get("is_public", True)),
    }

    try:
        saved = await db.upsert_profile(uid, cleaned)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    saved["exists"] = True
    return {"success": True, "profile": saved, "earned_badges": earned_badges}


@router.post("/upload")
async def upload_webprofile_media(
    file: UploadFile = File(...),
    user: dict = Depends(get_current_user),
):
    is_image = file.content_type in ALLOWED_IMAGE_MIMES
    is_video = file.content_type in ALLOWED_VIDEO_MIMES
    if not is_image and not is_video:
        raise HTTPException(
            status_code=415,
            detail="Nur Bilder (JPG, PNG, WebP, GIF) oder Videos (MP4, WebM, MOV) sind erlaubt.",
        )

    content = await file.read()
    max_size = MAX_VIDEO_BYTES if is_video else MAX_IMAGE_BYTES
    if len(content) > max_size:
        limit_mb = 25 if is_video else 5
        raise HTTPException(
            status_code=413,
            detail=f"Datei ist zu groß (max. {limit_mb} MB).",
        )

    ext_map = {
        "image/jpeg": ".jpg",
        "image/png": ".png",
        "image/webp": ".webp",
        "image/gif": ".gif",
        "video/mp4": ".mp4",
        "video/webm": ".webm",
        "video/quicktime": ".mov",
    }
    ext = ext_map.get(file.content_type, ".bin")
    filename = f"{uuid.uuid4().hex}{ext}"
    file_path = WEBPROFILE_UPLOAD_DIR / filename

    async with aiofiles.open(file_path, "wb") as f:
        await f.write(content)

    return {
        "success": True,
        "url": f"/uploads/webprofiles/{filename}",
        "media_type": "video" if is_video else "image",
    }


def _clean_server_payload(payload: Dict[str, Any], granted_badges: List[str]) -> Dict[str, Any]:
    bg_type = str(payload.get("bg_type", "preset")).strip().lower()
    if bg_type not in ALLOWED_BG_TYPES:
        bg_type = "preset"

    raw_bg_value = str(payload.get("bg_value", "crimson-night") or "crimson-night").strip()
    if bg_type in {"image", "video"}:
        raw_bg_value = sanitize_url(raw_bg_value, allow_upload_path=True)
        if not raw_bg_value:
            bg_type = "preset"
            raw_bg_value = "crimson-night"

    bg_effect = str(payload.get("bg_effect", "sparkles")).strip().lower()
    if bg_effect not in ALLOWED_BG_EFFECTS:
        bg_effect = "sparkles"

    return {
        "slug": payload.get("slug", ""),
        "guild_id": str(payload.get("guild_id", "") or "").strip()[:64],
        "name": str(payload.get("name", "") or "").strip()[:80],
        "subtitle": str(payload.get("subtitle", "") or "").strip()[:80],
        "description": str(payload.get("description", "") or "").strip()[:600],
        "icon_url": sanitize_url(payload.get("icon_url"), allow_upload_path=True),
        "invite_url": sanitize_url(payload.get("invite_url")),
        "accent_color": sanitize_hex(payload.get("accent_color"), "#ef4444"),
        "card_color": sanitize_hex(payload.get("card_color"), "#24090c"),
        "card_opacity": payload.get("card_opacity", 72),
        "bg_type": bg_type,
        "bg_value": raw_bg_value[:1000],
        "bg_blur": payload.get("bg_blur", 16),
        "bg_darken": payload.get("bg_darken", 55),
        "bg_effect": bg_effect,
        "badges": sanitize_server_badges(payload.get("badges", []), granted_badges),
        "links": sanitize_links(payload.get("links", [])),
        "is_public": bool(payload.get("is_public", True)),
    }


@router.post("/servers")
async def create_server_card(payload: Dict[str, Any], user: dict = Depends(get_current_user)):
    db = WebProfileDB()
    uid = str(user["id"])
    existing_servers = await db.get_servers_by_owner(uid)
    if len(existing_servers) >= 8 and not _is_bot_owner(user):
        raise HTTPException(status_code=400, detail="Maximal 8 Server-Karten pro Account.")

    # Privileged server badges (verified, partner, official, etc.) are granted by admin
    cleaned = _clean_server_payload(payload, [])
    try:
        created = await db.create_server_card(uid, cleaned)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"success": True, "server": created}


@router.put("/servers/{server_id}")
async def update_server_card(
    server_id: int,
    payload: Dict[str, Any],
    user: dict = Depends(get_current_user),
):
    db = WebProfileDB()
    uid = str(user["id"])
    existing = await db.get_server_by_id(server_id)
    if not existing:
        raise HTTPException(status_code=404, detail="Server-Karte nicht gefunden.")

    granted = list(existing.get("granted_badges", []))
    cleaned = _clean_server_payload(payload, granted)
    try:
        updated = await db.update_server_card(
            server_id,
            uid,
            cleaned,
            is_admin=_is_bot_owner(user),
        )
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"success": True, "server": updated}


@router.delete("/servers/{server_id}")
async def delete_server_card(server_id: int, user: dict = Depends(get_current_user)):
    db = WebProfileDB()
    uid = str(user["id"])
    try:
        deleted = await db.delete_server_card(server_id, uid, is_admin=_is_bot_owner(user))
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    if not deleted:
        raise HTTPException(status_code=404, detail="Server-Karte nicht gefunden.")
    return {"success": True}
