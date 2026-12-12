from typing import Optional
from fastapi import APIRouter, HTTPException, Query
from mxmariadb import WebProfileDB
from mxmariadb.web_profile_db import is_valid_slug, normalize_slug
from src.api.web_profile_catalog import get_optional_bot

router = APIRouter(tags=["web-profiles-public"])


def _enrich_avatar(profile: dict, bot) -> dict:
    """Fallback to Discord avatar if custom avatar_url is empty."""
    if not profile.get("avatar_url") and bot is not None:
        try:
            uid = int(profile["user_id"])
            discord_user = bot.get_user(uid)
            if discord_user and discord_user.display_avatar:
                profile["avatar_url"] = str(discord_user.display_avatar.url)
        except Exception:
            pass
    return profile


def _enrich_server_icon(server: dict, bot) -> dict:
    if not server.get("icon_url") and server.get("guild_id") and bot is not None:
        try:
            guild = bot.get_guild(int(server["guild_id"]))
            if guild and guild.icon:
                server["icon_url"] = str(guild.icon.url)
        except Exception:
            pass
    return server


@router.get("/profiles")
async def list_public_profiles(
    q: Optional[str] = Query(default=None, max_length=60),
    limit: int = Query(default=24, ge=1, le=60),
):
    db = WebProfileDB()
    profiles = await db.list_public_profiles(search=q, limit=limit)
    bot = get_optional_bot()
    return {
        "success": True,
        "profiles": [_enrich_avatar(p, bot) for p in profiles],
    }


@router.get("/profiles/{handle}")
async def get_public_profile(
    handle: str,
    preview: bool = Query(default=False),
):
    db = WebProfileDB()
    profile = await db.get_profile_by_handle(handle)
    if not profile or not profile.get("is_public"):
        raise HTTPException(status_code=404, detail="Profil nicht gefunden.")

    if not preview:
        await db.increment_profile_views(profile["handle"])
        profile["views"] = int(profile.get("views", 0)) + 1

    bot = get_optional_bot()
    _enrich_avatar(profile, bot)

    # Fetch user's public server cards ("MEINE SERVER")
    all_servers = await db.get_servers_by_owner(profile["user_id"])
    my_servers = [_enrich_server_icon(s, bot) for s in all_servers if s.get("is_public")]

    featured_server = None
    if profile.get("featured_server_slug"):
        candidate = next(
            (s for s in my_servers if s["slug"] == profile["featured_server_slug"]),
            None,
        )
        if not candidate:
            candidate = await db.get_server_by_slug(profile["featured_server_slug"])
            if candidate and candidate.get("is_public"):
                candidate = _enrich_server_icon(candidate, bot)
            else:
                candidate = None
        featured_server = candidate

    return {
        "success": True,
        "profile": profile,
        "my_servers": my_servers,
        "featured_server": featured_server,
    }


@router.get("/servers")
async def list_public_servers(
    q: Optional[str] = Query(default=None, max_length=60),
    limit: int = Query(default=24, ge=1, le=60),
):
    db = WebProfileDB()
    servers = await db.list_public_servers(search=q, limit=limit)
    bot = get_optional_bot()
    return {
        "success": True,
        "servers": [_enrich_server_icon(s, bot) for s in servers],
    }


@router.get("/servers/{slug}")
async def get_public_server(
    slug: str,
    preview: bool = Query(default=False),
):
    db = WebProfileDB()
    server = await db.get_server_by_slug(slug)
    if not server or not server.get("is_public"):
        raise HTTPException(status_code=404, detail="Server-Karte nicht gefunden.")

    if not preview:
        await db.increment_server_views(server["slug"])
        server["views"] = int(server.get("views", 0)) + 1

    bot = get_optional_bot()
    _enrich_server_icon(server, bot)

    owner_profile = await db.get_profile_by_user_id(server["owner_user_id"])
    owner_summary = None
    if owner_profile and owner_profile.get("is_public"):
        _enrich_avatar(owner_profile, bot)
        owner_summary = {
            "handle": owner_profile["handle"],
            "display_name": owner_profile["display_name"] or owner_profile["handle"],
            "avatar_url": owner_profile.get("avatar_url", ""),
            "is_verified": bool(owner_profile.get("is_verified")),
        }

    return {
        "success": True,
        "server": server,
        "owner": owner_summary,
    }


@router.get("/profile-handles/check")
async def check_handle_availability(
    handle: str = Query(..., min_length=1, max_length=40),
    type: str = Query(default="profile"),
):
    normalized = normalize_slug(handle)
    if not is_valid_slug(normalized):
        return {
            "valid": False,
            "available": False,
            "normalized": normalized,
            "reason": "Erlaubt sind 2-32 Zeichen (a-z, 0-9, -, _) ohne reservierte Namen.",
        }
    db = WebProfileDB()
    if type == "server":
        available = await db.is_server_slug_available(normalized)
    else:
        available = await db.is_handle_available(normalized)
    return {
        "valid": True,
        "available": available,
        "normalized": normalized,
        "reason": None if available else "Bereits vergeben.",
    }
