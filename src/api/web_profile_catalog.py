import re
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse

HEX_COLOR_RE = re.compile(r"^#[0-9a-fA-F]{6}$")

# Badges that can only be displayed if earned through hard milestones or granted by an admin
PRIVILEGED_PROFILE_BADGES = {
    # Admin-only / Exclusive
    "founder",
    "team",
    "moderator",
    "verified",
    "partner",
    "vip",
    "booster",
    "early_supporter",
    "premium_supporter",
    "bug_hunter",
    "event_winner",
    "og",
    # Hard network milestones
    "rising_star",
    "veteran",
    "legend",
    "chatterbox",
    "voice_king",
    "streak_master",
}

FREE_PROFILE_BADGES = {
    "creator",
    "developer",
    "gamer",
    "roleplay",
    "music",
    "community",
    "streamer",
    "designer",
    "anime",
    "night_owl",
    "coffee",
    "esports",
}

ALL_PROFILE_BADGES = PRIVILEGED_PROFILE_BADGES | FREE_PROFILE_BADGES

PRIVILEGED_SERVER_BADGES = {
    "verified",
    "partner",
    "official",
    "vip_server",
    "premium_server",
    "top_community",
    "supporter",
}

FREE_SERVER_BADGES = {
    "roleplay",
    "gaming",
    "community",
    "voice",
    "events",
    "germany",
    "esports",
    "music",
    "creative",
    "chill",
}

ALL_SERVER_BADGES = PRIVILEGED_SERVER_BADGES | FREE_SERVER_BADGES

ALLOWED_FRAMES = {
    "none",
    "cosmic",
    "crimson",
    "cyber",
    "gold",
    "emerald",
    "rainbow",
    "holo",
    "shadow",
}
ALLOWED_BG_TYPES = {"preset", "gradient", "image", "video"}
ALLOWED_BG_EFFECTS = {
    "none",
    "sparkles",
    "snow",
    "grid",
    "ember",
    "aurora",
    "stars",
}
ALLOWED_NAME_MODES = {"solid", "gradient", "glow"}
ALLOWED_PLATFORMS = {
    "youtube",
    "instagram",
    "github",
    "roblox",
    "tiktok",
    "discord",
    "twitch",
    "twitter",
    "spotify",
    "steam",
    "website",
}


def sanitize_hex(value: Optional[str], default: str) -> str:
    raw = (value or "").strip()
    return raw if HEX_COLOR_RE.match(raw) else default


def sanitize_url(value: Optional[str], allow_upload_path: bool = False) -> str:
    raw = (value or "").strip()
    if not raw:
        return ""
    if allow_upload_path and raw.startswith("/uploads/webprofiles/"):
        if ".." in raw:
            return ""
        return raw[:500]
    try:
        parsed = urlparse(raw)
        if parsed.scheme in {"http", "https"} and parsed.netloc:
            return raw[:500]
    except Exception:
        return ""
    return ""


def sanitize_links(links: Any, limit: int = 10) -> List[Dict[str, str]]:
    if not isinstance(links, list):
        return []
    cleaned: List[Dict[str, str]] = []
    for item in links[:limit]:
        if not isinstance(item, dict):
            continue
        url = sanitize_url(item.get("url"))
        if not url:
            continue
        platform = str(item.get("platform", "website") or "website").strip().lower()
        if platform not in ALLOWED_PLATFORMS:
            platform = "website"
        label = str(item.get("label", "") or "").strip()[:60] or platform.capitalize()
        cleaned.append(
            {
                "id": str(item.get("id") or f"link-{len(cleaned)}"),
                "platform": platform,
                "label": label,
                "url": url,
            }
        )
    return cleaned


def sanitize_profile_badges(selected: Any, earned_or_granted: List[str]) -> List[str]:
    if not isinstance(selected, list):
        return []
    allowed = FREE_PROFILE_BADGES | set(earned_or_granted)
    result: List[str] = []
    for badge_id in selected:
        bid = str(badge_id).strip().lower()
        if bid in allowed and bid not in result:
            result.append(bid)
        if len(result) >= 10:
            break
    return result


def sanitize_server_badges(selected: Any, granted: List[str]) -> List[str]:
    if not isinstance(selected, list):
        return []
    allowed = FREE_SERVER_BADGES | set(granted)
    result: List[str] = []
    for badge_id in selected:
        bid = str(badge_id).strip().lower()
        if bid in allowed and bid not in result:
            result.append(bid)
        if len(result) >= 10:
            break
    return result


def get_optional_bot():
    """Return the global bot instance when attached, or None."""
    try:
        from src.api.dashboard import routes as dash_routes
        return dash_routes.bot_instance
    except Exception:
        return None
