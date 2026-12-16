# Copyright (c) 2026 OPPRO.NET Network
import json
import logging
import re
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import aiomysql
from mxmariadb.connector import MariaConnector

logger = logging.getLogger(__name__)

HANDLE_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{1,31}$")
RESERVED_HANDLES = {
    "admin",
    "api",
    "auth",
    "blog",
    "commands",
    "dash",
    "dashboard",
    "leaderboard",
    "legal",
    "login",
    "plugins",
    "profile",
    "profiles",
    "roadmap",
    "s",
    "settings",
    "status",
    "team",
    "tutorials",
    "u",
    "user",
    "v1",
}


# Badges, die ein Server NICHT selbst setzen darf. Sie zählen nur, wenn sie per
# set_server_granted_badges() (oder durch einen Admin) vergeben wurden.
# WICHTIG: Diese Liste muss zu den Einträgen mit `privileged: true` in
# SERVER_BADGE_CATALOG (webProfileCatalog.ts) passen.
PRIVILEGED_SERVER_BADGES = {
    "verified",
    "partner",
    "official",
    "staff",
    "team",
    "admin",
}

FEATURED_POSITIONS = {"top", "bottom", "left", "right"}
MAX_BADGES = 8


EXTRA_STATUS = {"none", "online", "idle", "dnd", "streaming", "offline"}
EXTRA_BORDERS = {"none", "solid", "gradient", "neon", "animated"}
EXTRA_ENTRANCES = {"none", "fade", "slide", "zoom", "pop"}


def _x_str(v: Any, n: int) -> str:
    return (v if isinstance(v, str) else "")[:n]


def _x_int(v: Any, lo: int, hi: int, default: int) -> int:
    try:
        return max(lo, min(hi, int(v)))
    except (TypeError, ValueError):
        return default


def _x_url(v: Any) -> str:
    s = _x_str(v, 300).strip()
    return s if re.match(r"^https?://\S+$", s, re.I) else ""


def sanitize_extras(raw: Any) -> Dict[str, Any]:
    """Prüft und begrenzt die Zusatzfunktionen (Status, Rahmen, Musik, Countdown ...).

    Nur bekannte Felder mit begrenzter Länge werden gespeichert, alles andere
    wird verworfen. So kann niemand beliebige Daten oder Skripte einschleusen.
    """
    r = raw if isinstance(raw, dict) else {}
    status = r.get("status") if isinstance(r.get("status"), dict) else {}
    now_playing = r.get("now_playing") if isinstance(r.get("now_playing"), dict) else {}
    pinned = r.get("pinned") if isinstance(r.get("pinned"), dict) else {}
    countdown = r.get("countdown") if isinstance(r.get("countdown"), dict) else {}
    frame = r.get("frame") if isinstance(r.get("frame"), dict) else {}
    taglines = r.get("taglines") if isinstance(r.get("taglines"), list) else []
    stats = r.get("stats") if isinstance(r.get("stats"), list) else []

    date = countdown.get("date")
    if not (isinstance(date, str) and re.match(r"^\d{4}-\d{2}-\d{2}$", date)):
        date = ""

    clean_stats = []
    for item in stats:
        if not isinstance(item, dict):
            continue
        label, value = _x_str(item.get("label"), 20), _x_str(item.get("value"), 14)
        if label or value:
            clean_stats.append({"label": label, "value": value})

    return {
        "status": {
            "mode": status.get("mode") if status.get("mode") in EXTRA_STATUS else "none",
            "emoji": _x_str(status.get("emoji"), 4),
            "text": _x_str(status.get("text"), 60),
        },
        "taglines": [t for t in (_x_str(x, 60) for x in taglines) if t][:5],
        "now_playing": {
            "enabled": bool(now_playing.get("enabled")),
            "title": _x_str(now_playing.get("title"), 80),
            "artist": _x_str(now_playing.get("artist"), 80),
            "url": _x_url(now_playing.get("url")),
        },
        "pinned": {
            "enabled": bool(pinned.get("enabled")),
            "title": _x_str(pinned.get("title"), 40),
            "text": _x_str(pinned.get("text"), 280),
        },
        "countdown": {
            "enabled": bool(countdown.get("enabled")),
            "label": _x_str(countdown.get("label"), 40),
            "date": date,
        },
        "stats": clean_stats[:4],
        "frame": {
            "border": frame.get("border") if frame.get("border") in EXTRA_BORDERS else "none",
            "glow": _x_int(frame.get("glow"), 0, 100, 0),
            "radius": _x_int(frame.get("radius"), 8, 48, 24),
            "blur": _x_int(frame.get("blur"), 0, 24, 0),
            "tilt": bool(frame.get("tilt")),
        },
        "entrance": r.get("entrance") if r.get("entrance") in EXTRA_ENTRANCES else "fade",
        "show_views": bool(r.get("show_views", True)),
        "show_since": bool(r.get("show_since", False)),
    }


def _safe_json_obj(raw: Any) -> Dict[str, Any]:
    if isinstance(raw, dict):
        return raw
    if not raw:
        return {}
    try:
        parsed = json.loads(raw)
        return parsed if isinstance(parsed, dict) else {}
    except Exception:
        return {}


def sanitize_server_badges(requested: Any, granted: List[str], is_admin: bool = False):
    """Filtert die gewünschten Badges einer Server-Karte.

    Gibt (badges, granted_out) zurück. Privilegierte Badges bleiben nur erhalten,
    wenn sie freigeschaltet sind. Admins schalten sie dabei selbst frei.
    """
    requested_list = [b for b in (requested if isinstance(requested, list) else []) if isinstance(b, str)]
    granted_out = list(dict.fromkeys(granted or []))
    if is_admin:
        for b in requested_list:
            if b in PRIVILEGED_SERVER_BADGES and b not in granted_out:
                granted_out.append(b)
    badges = [b for b in dict.fromkeys(requested_list) if b not in PRIVILEGED_SERVER_BADGES or b in granted_out]
    return badges[:MAX_BADGES], granted_out


def normalize_slug(raw: str) -> str:
    """Normalize a profile handle or server slug to a safe URL-friendly lowercase identifier."""
    cleaned = re.sub(r"[^a-z0-9_-]+", "", (raw or "").strip().lower().lstrip("@"))
    return cleaned[:32]


def is_valid_slug(slug: str) -> bool:
    return bool(slug and HANDLE_RE.match(slug) and slug not in RESERVED_HANDLES)


def _safe_json_list(raw: Any) -> List[Any]:
    if isinstance(raw, list):
        return raw
    if not raw:
        return []
    try:
        parsed = json.loads(raw)
        return parsed if isinstance(parsed, list) else []
    except Exception:
        return []


def _deserialize_profile(row: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    if not row:
        return None
    data = dict(row)
    if data.get("featured_server_position") not in FEATURED_POSITIONS:
        data["featured_server_position"] = "bottom"
    data["extras"] = sanitize_extras(_safe_json_obj(data.pop("extras_json", None)))
    data["badges"] = _safe_json_list(data.pop("badges_json", "[]"))
    data["granted_badges"] = _safe_json_list(data.pop("granted_badges_json", "[]"))
    data["is_verified"] = "verified" in data["granted_badges"]
    data["links"] = _safe_json_list(data.pop("links_json", "[]"))
    data["is_public"] = bool(data.get("is_public", 1))
    data["card_opacity"] = int(data.get("card_opacity") if data.get("card_opacity") is not None else 72)
    data["bg_blur"] = int(data.get("bg_blur") if data.get("bg_blur") is not None else 16)
    data["bg_darken"] = int(data.get("bg_darken") if data.get("bg_darken") is not None else 55)
    data["views"] = int(data.get("views") or 0)
    return data


def _deserialize_server(row: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    if not row:
        return None
    data = dict(row)
    data["badges"] = _safe_json_list(data.pop("badges_json", "[]"))
    data["granted_badges"] = _safe_json_list(data.pop("granted_badges_json", "[]"))
    data["badges"] = [
        b for b in data["badges"]
        if b not in PRIVILEGED_SERVER_BADGES or b in data["granted_badges"]
    ]
    data["is_verified"] = "verified" in data["granted_badges"]
    data["links"] = _safe_json_list(data.pop("links_json", "[]"))
    data["is_public"] = bool(data.get("is_public", 1))
    data["card_opacity"] = int(data.get("card_opacity") if data.get("card_opacity") is not None else 72)
    data["bg_blur"] = int(data.get("bg_blur") if data.get("bg_blur") is not None else 16)
    data["bg_darken"] = int(data.get("bg_darken") if data.get("bg_darken") is not None else 55)
    data["views"] = int(data.get("views") or 0)
    return data


class WebProfileDB(MariaConnector):
    """Website-only profile & server card database (MariaDB + SQLite compatible).

    HINWEIS zu Transaktionen:
    aiomysql nutzt standardmaessig autocommit=False und MariaDB arbeitet mit
    REPEATABLE READ. Eine Verbindung, die nur liest, behaelt sonst ihren alten
    Snapshot und sieht neue Zeilen anderer Verbindungen nicht. Darum wird vor
    jedem Lesezugriff ein `await conn.commit()` ausgefuehrt (beendet die
    Lese-Transaktion und holt einen frischen Snapshot).
    """

    def __init__(self):
        super().__init__()

    async def init_db(self):
        async with self.pool.acquire() as conn:
            async with conn.cursor() as cur:
                await cur.execute(
                    """
                    CREATE TABLE IF NOT EXISTS web_profiles (
                        user_id VARCHAR(64) PRIMARY KEY,
                        handle VARCHAR(40) UNIQUE NOT NULL,
                        display_name VARCHAR(80) NOT NULL DEFAULT '',
                        avatar_url TEXT,
                        avatar_frame VARCHAR(40) NOT NULL DEFAULT 'cosmic',
                        name_color_mode VARCHAR(20) NOT NULL DEFAULT 'gradient',
                        name_color_primary VARCHAR(20) NOT NULL DEFAULT '#a78bfa',
                        name_color_secondary VARCHAR(20) NOT NULL DEFAULT '#67e8f9',
                        location VARCHAR(80) NOT NULL DEFAULT '',
                        bio TEXT,
                        card_color VARCHAR(20) NOT NULL DEFAULT '#14111f',
                        card_opacity INT NOT NULL DEFAULT 72,
                        accent_color VARCHAR(20) NOT NULL DEFAULT '#8b5cf6',
                        bg_type VARCHAR(20) NOT NULL DEFAULT 'preset',
                        bg_value TEXT,
                        bg_blur INT NOT NULL DEFAULT 16,
                        bg_darken INT NOT NULL DEFAULT 55,
                        bg_effect VARCHAR(30) NOT NULL DEFAULT 'sparkles',
                        badges_json TEXT,
                        granted_badges_json TEXT,
                        links_json TEXT,
                        featured_server_slug VARCHAR(50) NOT NULL DEFAULT '',
                        featured_server_position VARCHAR(10) NOT NULL DEFAULT 'bottom',
                        extras_json TEXT,
                        is_public INT NOT NULL DEFAULT 1,
                        views BIGINT NOT NULL DEFAULT 0,
                        created_at VARCHAR(50) NOT NULL,
                        updated_at VARCHAR(50) NOT NULL,
                        INDEX idx_web_profiles_handle (handle)
                    )
                    """
                )
                await cur.execute(
                    """
                    CREATE TABLE IF NOT EXISTS web_server_cards (
                        id BIGINT AUTO_INCREMENT PRIMARY KEY,
                        slug VARCHAR(40) UNIQUE NOT NULL,
                        owner_user_id VARCHAR(64) NOT NULL,
                        guild_id VARCHAR(64) NOT NULL DEFAULT '',
                        name VARCHAR(80) NOT NULL,
                        subtitle VARCHAR(80) NOT NULL DEFAULT '',
                        description TEXT,
                        icon_url TEXT,
                        invite_url TEXT,
                        accent_color VARCHAR(20) NOT NULL DEFAULT '#8b5cf6',
                        card_color VARCHAR(20) NOT NULL DEFAULT '#14111f',
                        card_opacity INT NOT NULL DEFAULT 72,
                        bg_type VARCHAR(20) NOT NULL DEFAULT 'preset',
                        bg_value TEXT,
                        bg_blur INT NOT NULL DEFAULT 16,
                        bg_darken INT NOT NULL DEFAULT 55,
                        bg_effect VARCHAR(30) NOT NULL DEFAULT 'sparkles',
                        badges_json TEXT,
                        granted_badges_json TEXT,
                        links_json TEXT,
                        is_public INT NOT NULL DEFAULT 1,
                        views BIGINT NOT NULL DEFAULT 0,
                        created_at VARCHAR(50) NOT NULL,
                        updated_at VARCHAR(50) NOT NULL,
                        INDEX idx_web_servers_slug (slug),
                        INDEX idx_web_servers_owner (owner_user_id)
                    )
                    """
                )
            # Migration: Spalte nachrüsten, falls die Tabelle schon existiert
            try:
                await cur.execute(
                    "ALTER TABLE web_profiles ADD COLUMN IF NOT EXISTS "
                    "featured_server_position VARCHAR(10) NOT NULL DEFAULT 'bottom'"
                )
            except Exception as exc:  # noqa: BLE001
                logger.debug("Migration featured_server_position: %s", exc)
            try:
                await cur.execute("ALTER TABLE web_profiles ADD COLUMN IF NOT EXISTS extras_json TEXT")
            except Exception as exc:  # noqa: BLE001
                logger.debug("Migration extras_json: %s", exc)
            await conn.commit()
        logger.info("WebProfileDB tables initialized")

    # ===== USER WEB PROFILES =====

    async def get_profile_by_user_id(self, user_id: str) -> Optional[Dict[str, Any]]:
        await self.ensure_connection()
        async with self.pool.acquire() as conn:
            await conn.commit()  # frischer Snapshot
            async with conn.cursor(aiomysql.DictCursor) as cur:
                await cur.execute("SELECT * FROM web_profiles WHERE user_id = %s", (str(user_id),))
                row = await cur.fetchone()
                return _deserialize_profile(row)

    async def get_profile_by_handle(self, handle: str) -> Optional[Dict[str, Any]]:
        await self.ensure_connection()
        normalized = normalize_slug(handle)
        if not normalized:
            return None
        async with self.pool.acquire() as conn:
            await conn.commit()
            async with conn.cursor(aiomysql.DictCursor) as cur:
                await cur.execute("SELECT * FROM web_profiles WHERE handle = %s", (normalized,))
                row = await cur.fetchone()
                return _deserialize_profile(row)

    async def is_handle_available(self, handle: str, exclude_user_id: Optional[str] = None) -> bool:
        await self.ensure_connection()
        normalized = normalize_slug(handle)
        if not is_valid_slug(normalized):
            return False
        async with self.pool.acquire() as conn:
            await conn.commit()
            async with conn.cursor() as cur:
                if exclude_user_id is not None:
                    await cur.execute(
                        "SELECT user_id FROM web_profiles WHERE handle = %s AND user_id != %s",
                        (normalized, str(exclude_user_id)),
                    )
                else:
                    await cur.execute("SELECT user_id FROM web_profiles WHERE handle = %s", (normalized,))
                return (await cur.fetchone()) is None

    async def upsert_profile(self, user_id: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        await self.ensure_connection()
        uid = str(user_id)
        now = datetime.now(timezone.utc).isoformat()
        existing = await self.get_profile_by_user_id(uid)

        raw_handle = payload.get("handle") or (existing["handle"] if existing else f"user-{uid[-6:]}")
        handle = normalize_slug(raw_handle)
        if not is_valid_slug(handle):
            raise ValueError("Ungültiger Handle. Erlaubt sind 2-32 Zeichen (a-z, 0-9, -, _).")

        if not await self.is_handle_available(handle, exclude_user_id=uid):
            raise ValueError("Dieser Handle ist bereits vergeben.")

        display_name = str(payload.get("display_name", existing["display_name"] if existing else "") or "")[:80]
        avatar_url = str(payload.get("avatar_url", existing["avatar_url"] if existing else "") or "")[:500]
        avatar_frame = str(payload.get("avatar_frame", existing["avatar_frame"] if existing else "cosmic") or "cosmic")[:40]
        name_color_mode = str(payload.get("name_color_mode", existing["name_color_mode"] if existing else "gradient") or "gradient")[:20]
        name_color_primary = str(payload.get("name_color_primary", existing["name_color_primary"] if existing else "#a78bfa") or "#a78bfa")[:20]
        name_color_secondary = str(payload.get("name_color_secondary", existing["name_color_secondary"] if existing else "#67e8f9") or "#67e8f9")[:20]
        location = str(payload.get("location", existing["location"] if existing else "") or "")[:80]
        bio = str(payload.get("bio", existing["bio"] if existing else "") or "")[:600]
        card_color = str(payload.get("card_color", existing["card_color"] if existing else "#14111f") or "#14111f")[:20]
        card_opacity = max(0, min(100, int(payload.get("card_opacity", existing["card_opacity"] if existing else 72))))
        accent_color = str(payload.get("accent_color", existing["accent_color"] if existing else "#8b5cf6") or "#8b5cf6")[:20]
        bg_type = str(payload.get("bg_type", existing["bg_type"] if existing else "preset") or "preset")[:20]
        bg_value = str(payload.get("bg_value", existing["bg_value"] if existing else "crimson-night") or "crimson-night")[:1000]
        bg_blur = max(0, min(32, int(payload.get("bg_blur", existing["bg_blur"] if existing else 16))))
        bg_darken = max(0, min(90, int(payload.get("bg_darken", existing["bg_darken"] if existing else 55))))
        bg_effect = str(payload.get("bg_effect", existing["bg_effect"] if existing else "sparkles") or "sparkles")[:30]
        badges = payload.get("badges", existing["badges"] if existing else [])
        links = payload.get("links", existing["links"] if existing else [])
        featured_raw = payload.get("featured_server_slug", existing["featured_server_slug"] if existing else "")
        featured_server_slug = normalize_slug(featured_raw) if featured_raw else ""
        is_public = 1 if payload.get("is_public", existing["is_public"] if existing else True) else 0
        position = str(
            payload.get("featured_server_position", existing["featured_server_position"] if existing else "bottom")
            or "bottom"
        )
        if position not in FEATURED_POSITIONS:
            position = "bottom"
        extras_json = json.dumps(
            sanitize_extras(payload.get("extras", existing["extras"] if existing else {}))
        )

        badges_json = json.dumps(badges if isinstance(badges, list) else [])
        links_json = json.dumps(links if isinstance(links, list) else [])
        granted_json = json.dumps(existing["granted_badges"] if existing else [])

        async with self.pool.acquire() as conn:
            async with conn.cursor() as cur:
                if existing:
                    await cur.execute(
                        """
                        UPDATE web_profiles
                        SET handle = %s,
                            display_name = %s,
                            avatar_url = %s,
                            avatar_frame = %s,
                            name_color_mode = %s,
                            name_color_primary = %s,
                            name_color_secondary = %s,
                            location = %s,
                            bio = %s,
                            card_color = %s,
                            card_opacity = %s,
                            accent_color = %s,
                            bg_type = %s,
                            bg_value = %s,
                            bg_blur = %s,
                            bg_darken = %s,
                            bg_effect = %s,
                            badges_json = %s,
                            links_json = %s,
                            featured_server_slug = %s,
                            featured_server_position = %s,
                            extras_json = %s,
                            is_public = %s,
                            updated_at = %s
                        WHERE user_id = %s
                        """,
                        (
                            handle,
                            display_name,
                            avatar_url,
                            avatar_frame,
                            name_color_mode,
                            name_color_primary,
                            name_color_secondary,
                            location,
                            bio,
                            card_color,
                            card_opacity,
                            accent_color,
                            bg_type,
                            bg_value,
                            bg_blur,
                            bg_darken,
                            bg_effect,
                            badges_json,
                            links_json,
                            featured_server_slug,
                            position,
                            extras_json,
                            is_public,
                            now,
                            uid,
                        ),
                    )
                else:
                    await cur.execute(
                        """
                        INSERT INTO web_profiles (
                            user_id, handle, display_name, avatar_url, avatar_frame,
                            name_color_mode, name_color_primary, name_color_secondary,
                            location, bio, card_color, card_opacity, accent_color,
                            bg_type, bg_value, bg_blur, bg_darken, bg_effect,
                            badges_json, granted_badges_json, links_json,
                            featured_server_slug, featured_server_position, extras_json, is_public, views, created_at, updated_at
                        ) VALUES (
                            %s, %s, %s, %s, %s,
                            %s, %s, %s,
                            %s, %s, %s, %s, %s,
                            %s, %s, %s, %s, %s,
                            %s, %s, %s,
                            %s, %s, %s, %s, %s, %s, %s
                        )
                        """,
                        (
                            uid,
                            handle,
                            display_name,
                            avatar_url,
                            avatar_frame,
                            name_color_mode,
                            name_color_primary,
                            name_color_secondary,
                            location,
                            bio,
                            card_color,
                            card_opacity,
                            accent_color,
                            bg_type,
                            bg_value,
                            bg_blur,
                            bg_darken,
                            bg_effect,
                            badges_json,
                            granted_json,
                            links_json,
                            featured_server_slug,
                            position,
                            extras_json,
                            is_public,
                            0,
                            now,
                            now,
                        ),
                    )
            await conn.commit()

        # Wichtig: get_profile_by_user_id committet vor dem SELECT -> sieht den neuen Stand
        saved = await self.get_profile_by_user_id(uid)
        if saved is None:
            logger.error("upsert_profile: Profil für user_id=%s nach dem Speichern nicht lesbar", uid)
            raise RuntimeError("Profil wurde gespeichert, konnte aber nicht gelesen werden.")
        return saved

    async def set_granted_badges(self, user_id: str, badge_ids: List[str]) -> bool:
        await self.ensure_connection()
        now = datetime.now(timezone.utc).isoformat()
        async with self.pool.acquire() as conn:
            async with conn.cursor() as cur:
                await cur.execute(
                    "UPDATE web_profiles SET granted_badges_json = %s, updated_at = %s WHERE user_id = %s",
                    (json.dumps(badge_ids), now, str(user_id)),
                )
                updated = cur.rowcount > 0
            await conn.commit()
        return updated

    async def increment_profile_views(self, handle: str) -> None:
        await self.ensure_connection()
        normalized = normalize_slug(handle)
        if not normalized:
            return
        async with self.pool.acquire() as conn:
            async with conn.cursor() as cur:
                await cur.execute(
                    "UPDATE web_profiles SET views = views + 1 WHERE handle = %s",
                    (normalized,),
                )
            await conn.commit()

    async def list_public_profiles(self, search: Optional[str] = None, limit: int = 24) -> List[Dict[str, Any]]:
        await self.ensure_connection()
        async with self.pool.acquire() as conn:
            await conn.commit()
            async with conn.cursor(aiomysql.DictCursor) as cur:
                if search and search.strip():
                    term = f"%{search.strip().lower()}%"
                    await cur.execute(
                        """
                        SELECT * FROM web_profiles
                        WHERE is_public = 1
                          AND (LOWER(handle) LIKE %s OR LOWER(display_name) LIKE %s OR LOWER(bio) LIKE %s)
                        ORDER BY views DESC, updated_at DESC
                        LIMIT %s
                        """,
                        (term, term, term, int(limit)),
                    )
                else:
                    await cur.execute(
                        """
                        SELECT * FROM web_profiles
                        WHERE is_public = 1
                        ORDER BY views DESC, updated_at DESC
                        LIMIT %s
                        """,
                        (int(limit),),
                    )
                rows = await cur.fetchall()
                return [_deserialize_profile(r) for r in rows]

    # ===== SERVER CARDS (/s/:slug) =====

    async def get_server_by_slug(self, slug: str) -> Optional[Dict[str, Any]]:
        await self.ensure_connection()
        normalized = normalize_slug(slug)
        if not normalized:
            return None
        async with self.pool.acquire() as conn:
            await conn.commit()
            async with conn.cursor(aiomysql.DictCursor) as cur:
                await cur.execute("SELECT * FROM web_server_cards WHERE slug = %s", (normalized,))
                row = await cur.fetchone()
                return _deserialize_server(row)

    async def get_server_by_id(self, server_id: int) -> Optional[Dict[str, Any]]:
        await self.ensure_connection()
        async with self.pool.acquire() as conn:
            await conn.commit()
            async with conn.cursor(aiomysql.DictCursor) as cur:
                await cur.execute("SELECT * FROM web_server_cards WHERE id = %s", (int(server_id),))
                row = await cur.fetchone()
                return _deserialize_server(row)

    async def get_servers_by_owner(self, owner_user_id: str) -> List[Dict[str, Any]]:
        await self.ensure_connection()
        async with self.pool.acquire() as conn:
            await conn.commit()
            async with conn.cursor(aiomysql.DictCursor) as cur:
                await cur.execute(
                    "SELECT * FROM web_server_cards WHERE owner_user_id = %s ORDER BY id DESC",
                    (str(owner_user_id),),
                )
                rows = await cur.fetchall()
                return [_deserialize_server(r) for r in rows]

    async def is_server_slug_available(self, slug: str, exclude_id: Optional[int] = None) -> bool:
        await self.ensure_connection()
        normalized = normalize_slug(slug)
        if not is_valid_slug(normalized):
            return False
        async with self.pool.acquire() as conn:
            await conn.commit()
            async with conn.cursor() as cur:
                if exclude_id is not None:
                    await cur.execute(
                        "SELECT id FROM web_server_cards WHERE slug = %s AND id != %s",
                        (normalized, int(exclude_id)),
                    )
                else:
                    await cur.execute("SELECT id FROM web_server_cards WHERE slug = %s", (normalized,))
                return (await cur.fetchone()) is None

    async def create_server_card(
        self, owner_user_id: str, payload: Dict[str, Any], is_admin: bool = False
    ) -> Dict[str, Any]:
        await self.ensure_connection()
        slug = normalize_slug(payload.get("slug", ""))
        if not is_valid_slug(slug):
            raise ValueError("Ungültiger Server-Slug. Erlaubt sind 2-32 Zeichen (a-z, 0-9, -, _).")
        if not await self.is_server_slug_available(slug):
            raise ValueError("Dieser Server-Slug (/s/...) ist bereits vergeben.")

        now = datetime.now(timezone.utc).isoformat()
        name = str(payload.get("name", "") or "").strip()[:80]
        if not name:
            raise ValueError("Server-Name ist erforderlich.")

        badges, granted_out = sanitize_server_badges(payload.get("badges"), [], is_admin)

        async with self.pool.acquire() as conn:
            async with conn.cursor() as cur:
                await cur.execute(
                    """
                    INSERT INTO web_server_cards (
                        slug, owner_user_id, guild_id, name, subtitle, description,
                        icon_url, invite_url, accent_color, card_color, card_opacity,
                        bg_type, bg_value, bg_blur, bg_darken, bg_effect,
                        badges_json, granted_badges_json, links_json,
                        is_public, views, created_at, updated_at
                    ) VALUES (
                        %s, %s, %s, %s, %s, %s,
                        %s, %s, %s, %s, %s,
                        %s, %s, %s, %s, %s,
                        %s, %s, %s,
                        %s, %s, %s, %s
                    )
                    """,
                    (
                        slug,
                        str(owner_user_id),
                        str(payload.get("guild_id", "") or "")[:64],
                        name,
                        str(payload.get("subtitle", "") or "")[:80],
                        str(payload.get("description", "") or "")[:600],
                        str(payload.get("icon_url", "") or "")[:500],
                        str(payload.get("invite_url", "") or "")[:500],
                        str(payload.get("accent_color", "#8b5cf6") or "#8b5cf6")[:20],
                        str(payload.get("card_color", "#14111f") or "#14111f")[:20],
                        max(0, min(100, int(payload.get("card_opacity", 72)))),
                        str(payload.get("bg_type", "preset") or "preset")[:20],
                        str(payload.get("bg_value", "crimson-night") or "crimson-night")[:1000],
                        max(0, min(32, int(payload.get("bg_blur", 16)))),
                        max(0, min(90, int(payload.get("bg_darken", 55)))),
                        str(payload.get("bg_effect", "sparkles") or "sparkles")[:30],
                        json.dumps(badges),
                        json.dumps(granted_out),
                        json.dumps(payload.get("links", []) if isinstance(payload.get("links"), list) else []),
                        1 if payload.get("is_public", True) else 0,
                        0,
                        now,
                        now,
                    ),
                )
                server_id = cur.lastrowid
            await conn.commit()

        saved = await self.get_server_by_id(server_id)
        if saved is None:
            logger.error("create_server_card: Karte id=%s nach dem Speichern nicht lesbar", server_id)
            raise RuntimeError("Server-Karte wurde gespeichert, konnte aber nicht gelesen werden.")
        return saved

    async def update_server_card(
        self, server_id: int, owner_user_id: str, payload: Dict[str, Any], is_admin: bool = False
    ) -> Optional[Dict[str, Any]]:
        await self.ensure_connection()
        existing = await self.get_server_by_id(server_id)
        if not existing:
            return None
        if not is_admin and str(existing["owner_user_id"]) != str(owner_user_id):
            raise PermissionError("Keine Berechtigung für diese Server-Karte.")

        slug = normalize_slug(payload.get("slug", existing["slug"]))
        if not is_valid_slug(slug):
            raise ValueError("Ungültiger Server-Slug. Erlaubt sind 2-32 Zeichen (a-z, 0-9, -, _).")
        if not await self.is_server_slug_available(slug, exclude_id=server_id):
            raise ValueError("Dieser Server-Slug (/s/...) ist bereits vergeben.")

        name = str(payload.get("name", existing["name"]) or "").strip()[:80]
        if not name:
            raise ValueError("Server-Name ist erforderlich.")

        badges, granted_out = sanitize_server_badges(
            payload.get("badges", existing["badges"]), existing["granted_badges"], is_admin
        )

        now = datetime.now(timezone.utc).isoformat()
        async with self.pool.acquire() as conn:
            async with conn.cursor() as cur:
                await cur.execute(
                    """
                    UPDATE web_server_cards
                    SET slug = %s,
                        guild_id = %s,
                        name = %s,
                        subtitle = %s,
                        description = %s,
                        icon_url = %s,
                        invite_url = %s,
                        accent_color = %s,
                        card_color = %s,
                        card_opacity = %s,
                        bg_type = %s,
                        bg_value = %s,
                        bg_blur = %s,
                        bg_darken = %s,
                        bg_effect = %s,
                        badges_json = %s,
                        granted_badges_json = %s,
                        links_json = %s,
                        is_public = %s,
                        updated_at = %s
                    WHERE id = %s
                    """,
                    (
                        slug,
                        str(payload.get("guild_id", existing["guild_id"]) or "")[:64],
                        name,
                        str(payload.get("subtitle", existing["subtitle"]) or "")[:80],
                        str(payload.get("description", existing["description"]) or "")[:600],
                        str(payload.get("icon_url", existing["icon_url"]) or "")[:500],
                        str(payload.get("invite_url", existing["invite_url"]) or "")[:500],
                        str(payload.get("accent_color", existing["accent_color"]) or "#8b5cf6")[:20],
                        str(payload.get("card_color", existing["card_color"]) or "#14111f")[:20],
                        max(0, min(100, int(payload.get("card_opacity", existing["card_opacity"])))),
                        str(payload.get("bg_type", existing["bg_type"]) or "preset")[:20],
                        str(payload.get("bg_value", existing["bg_value"]) or "crimson-night")[:1000],
                        max(0, min(32, int(payload.get("bg_blur", existing["bg_blur"])))),
                        max(0, min(90, int(payload.get("bg_darken", existing["bg_darken"])))),
                        str(payload.get("bg_effect", existing["bg_effect"]) or "sparkles")[:30],
                        json.dumps(badges),
                        json.dumps(granted_out),
                        json.dumps(payload.get("links", existing["links"]) if isinstance(payload.get("links", existing["links"]), list) else []),
                        1 if payload.get("is_public", existing["is_public"]) else 0,
                        now,
                        int(server_id),
                    ),
                )
            await conn.commit()
        return await self.get_server_by_id(server_id)

    async def delete_server_card(self, server_id: int, owner_user_id: str, is_admin: bool = False) -> bool:
        await self.ensure_connection()
        existing = await self.get_server_by_id(server_id)
        if not existing:
            return False
        if not is_admin and str(existing["owner_user_id"]) != str(owner_user_id):
            raise PermissionError("Keine Berechtigung für diese Server-Karte.")
        async with self.pool.acquire() as conn:
            async with conn.cursor() as cur:
                await cur.execute("DELETE FROM web_server_cards WHERE id = %s", (int(server_id),))
                deleted = cur.rowcount > 0
            await conn.commit()
        return deleted

    async def set_server_granted_badges(self, slug: str, badge_ids: List[str]) -> bool:
        await self.ensure_connection()
        normalized = normalize_slug(slug)
        now = datetime.now(timezone.utc).isoformat()
        async with self.pool.acquire() as conn:
            async with conn.cursor() as cur:
                await cur.execute(
                    "UPDATE web_server_cards SET granted_badges_json = %s, updated_at = %s WHERE slug = %s",
                    (json.dumps(badge_ids), now, normalized),
                )
                updated = cur.rowcount > 0
            await conn.commit()
        return updated

    async def increment_server_views(self, slug: str) -> None:
        await self.ensure_connection()
        normalized = normalize_slug(slug)
        if not normalized:
            return
        async with self.pool.acquire() as conn:
            async with conn.cursor() as cur:
                await cur.execute(
                    "UPDATE web_server_cards SET views = views + 1 WHERE slug = %s",
                    (normalized,),
                )
            await conn.commit()

    async def list_public_servers(self, search: Optional[str] = None, limit: int = 24) -> List[Dict[str, Any]]:
        await self.ensure_connection()
        async with self.pool.acquire() as conn:
            await conn.commit()
            async with conn.cursor(aiomysql.DictCursor) as cur:
                if search and search.strip():
                    term = f"%{search.strip().lower()}%"
                    await cur.execute(
                        """
                        SELECT * FROM web_server_cards
                        WHERE is_public = 1
                          AND (LOWER(slug) LIKE %s OR LOWER(name) LIKE %s OR LOWER(description) LIKE %s)
                        ORDER BY views DESC, updated_at DESC
                        LIMIT %s
                        """,
                        (term, term, term, int(limit)),
                    )
                else:
                    await cur.execute(
                        """
                        SELECT * FROM web_server_cards
                        WHERE is_public = 1
                        ORDER BY views DESC, updated_at DESC
                        LIMIT %s
                        """,
                        (int(limit),),
                    )
                rows = await cur.fetchall()
                return [_deserialize_server(r) for r in rows]

    async def list_all_profiles(self, limit: int = 200) -> List[Dict[str, Any]]:
        await self.ensure_connection()
        async with self.pool.acquire() as conn:
            await conn.commit()
            async with conn.cursor(aiomysql.DictCursor) as cur:
                await cur.execute(
                    "SELECT * FROM web_profiles ORDER BY updated_at DESC LIMIT %s",
                    (int(limit),),
                )
                rows = await cur.fetchall()
                return [_deserialize_profile(r) for r in rows]

    async def list_all_servers(self, limit: int = 200) -> List[Dict[str, Any]]:
        await self.ensure_connection()
        async with self.pool.acquire() as conn:
            await conn.commit()
            async with conn.cursor(aiomysql.DictCursor) as cur:
                await cur.execute(
                    "SELECT * FROM web_server_cards ORDER BY updated_at DESC LIMIT %s",
                    (int(limit),),
                )
                rows = await cur.fetchall()
                return [_deserialize_server(r) for r in rows]