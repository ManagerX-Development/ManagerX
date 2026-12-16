# Copyright (c) 2025 OPPRO.NET Network
# MariaDB version of SettingsDB
import aiomysql
import logging
from typing import Dict
from mxmariadb.connector import MariaConnector

logger = logging.getLogger(__name__)


class SettingsDB(MariaConnector):
    """MariaDB-backed settings database. Same API as the aiosqlite version."""

    def __init__(self):
        super().__init__()

    async def init_db(self):
        """Create tables."""
        async with self.pool.acquire() as conn:
            async with conn.cursor() as cur:
                await cur.execute("""
                    CREATE TABLE IF NOT EXISTS user_settings (
                        user_id BIGINT PRIMARY KEY,
                        language VARCHAR(10) NOT NULL DEFAULT 'en'
                    )
                """)
                await cur.execute("""
                    CREATE TABLE IF NOT EXISTS guild_settings_core (
                        guild_id BIGINT PRIMARY KEY,
                        user_role_id BIGINT,
                        team_role_id BIGINT,
                        language VARCHAR(10) NOT NULL DEFAULT 'de'
                    )
                """)
                await cur.execute("""
                    CREATE TABLE IF NOT EXISTS guild_captcha_verification (
                        guild_id BIGINT PRIMARY KEY,
                        enabled BOOLEAN NOT NULL DEFAULT FALSE,
                        verified_role_id BIGINT NULL,
                        pending_role_id BIGINT NULL,
                        panel_channel_id BIGINT NULL
                    )
                """)
                await cur.execute("""
                    CREATE TABLE IF NOT EXISTS guild_antiraid_settings (
                        guild_id BIGINT PRIMARY KEY,
                        enabled BOOLEAN NOT NULL DEFAULT FALSE,
                        join_threshold INT NOT NULL DEFAULT 8,
                        join_window_seconds INT NOT NULL DEFAULT 10,
                        min_account_age_days INT NOT NULL DEFAULT 7,
                        timeout_seconds INT NOT NULL DEFAULT 0,
                        log_channel_id BIGINT NULL
                    )
                """)
                if MariaConnector._backend == "sqlite":
                    await cur.execute("SELECT name FROM sqlite_master WHERE type='table'")
                    table_names = {row[0] for row in await cur.fetchall()}
                else:
                    await cur.execute("SHOW TABLES")
                    table_names = {row[0] for row in await cur.fetchall()}

                if "guild_role_features" in table_names:
                    if MariaConnector._backend == "sqlite":
                        await cur.execute("PRAGMA table_info(guild_role_features)")
                        columns = {row[1] for row in await cur.fetchall()}
                    else:
                        await cur.execute("SHOW COLUMNS FROM guild_role_features")
                        columns = {row[0] for row in await cur.fetchall()}
                    if "guild_id" not in columns:
                        legacy_name = "guild_role_features_legacy"
                        suffix = 2
                        while legacy_name in table_names:
                            legacy_name = f"guild_role_features_legacy_{suffix}"
                            suffix += 1
                        if MariaConnector._backend == "sqlite":
                            await cur.execute(f"ALTER TABLE guild_role_features RENAME TO {legacy_name}")
                        else:
                            await cur.execute(f"RENAME TABLE guild_role_features TO {legacy_name}")
                        logger.warning(
                            "Legacy guild_role_features schema preserved as %s; initializing the per-server schema.",
                            legacy_name,
                        )
                    else:
                        feature_columns = {
                            "nametag_enabled": "BOOLEAN NOT NULL DEFAULT FALSE",
                            "nametag_mappings": "LONGTEXT NULL",
                            "role_sync_enabled": "BOOLEAN NOT NULL DEFAULT FALSE",
                            "role_sync_mappings": "LONGTEXT NULL",
                        }
                        for column, definition in feature_columns.items():
                            if column not in columns:
                                await cur.execute(
                                    f"ALTER TABLE guild_role_features ADD COLUMN {column} {definition}"
                                )
                await cur.execute("""
                    CREATE TABLE IF NOT EXISTS guild_role_features (
                        guild_id BIGINT PRIMARY KEY,
                        nametag_enabled BOOLEAN NOT NULL DEFAULT FALSE,
                        nametag_mappings LONGTEXT NOT NULL,
                        role_sync_enabled BOOLEAN NOT NULL DEFAULT FALSE,
                        role_sync_mappings LONGTEXT NOT NULL
                    )
                """)
            await conn.commit()
        logger.info("MariaDB settings tables initialized")

    async def set_user_language(self, user_id: int, lang_code: str):
        await self.ensure_connection()
        async with self.pool.acquire() as conn:
            async with conn.cursor() as cur:
                await cur.execute("""
                    INSERT INTO user_settings (user_id, language) VALUES (%s, %s)
                    ON DUPLICATE KEY UPDATE language = VALUES(language)
                """, (user_id, lang_code))
            await conn.commit()

    async def get_user_language(self, user_id: int) -> str:
        await self.ensure_connection()
        async with self.pool.acquire() as conn:
            async with conn.cursor() as cur:
                await cur.execute(
                    "SELECT language FROM user_settings WHERE user_id = %s", (user_id,))
                result = await cur.fetchone()
                return result[0] if result else 'en'

    # --- Guild Settings ---

    async def get_guild_settings(self, guild_id: int) -> Dict:
        async with self.pool.acquire() as conn:
            async with conn.cursor(aiomysql.DictCursor) as cur:
                await cur.execute(
                    "SELECT user_role_id, team_role_id, language FROM guild_settings_core WHERE guild_id = %s",
                    (guild_id,))
                result = await cur.fetchone()
                if result:
                    return dict(result)
                return {"user_role_id": None, "team_role_id": None, "language": "de"}

    async def update_guild_settings(self, guild_id: int, **kwargs):
        async with self.pool.acquire() as conn:
            async with conn.cursor() as cur:
                await cur.execute(
                    "SELECT guild_id FROM guild_settings_core WHERE guild_id = %s", (guild_id,))
                if not await cur.fetchone():
                    await cur.execute(
                        "INSERT INTO guild_settings_core (guild_id) VALUES (%s)", (guild_id,))
                for key, value in kwargs.items():
                    if key in ["user_role_id", "team_role_id", "language"]:
                        await cur.execute(
                            f"UPDATE guild_settings_core SET {key} = %s WHERE guild_id = %s",
                            (value, guild_id))
            await conn.commit()

    async def get_role_feature_settings(self, guild_id: int) -> Dict:
        import json
        await self.ensure_connection()
        async with self.pool.acquire() as conn:
            async with conn.cursor(aiomysql.DictCursor) as cur:
                await cur.execute(
                    "SELECT nametag_enabled, nametag_mappings, role_sync_enabled, role_sync_mappings "
                    "FROM guild_role_features WHERE guild_id = %s", (guild_id,))
                row = await cur.fetchone()
        if not row:
            return {"nametag_enabled": False, "nametag_mappings": [], "role_sync_enabled": False, "role_sync_mappings": []}
        for key in ("nametag_mappings", "role_sync_mappings"):
            try:
                row[key] = json.loads(row[key] or "[]")
            except (TypeError, ValueError):
                row[key] = []
        return dict(row)

    async def update_role_feature_settings(self, guild_id: int, **kwargs):
        import json
        allowed = {"nametag_enabled", "nametag_mappings", "role_sync_enabled", "role_sync_mappings"}
        updates = {key: value for key, value in kwargs.items() if key in allowed}
        if not updates:
            return
        # Only update the feature that was submitted. Filling in defaults here
        # silently disabled the other feature whenever either settings page was saved.
        values = updates.copy()
        values = {key: (json.dumps(value) if key.endswith("_mappings") else value) for key, value in values.items()}
        await self.ensure_connection()
        async with self.pool.acquire() as conn:
            async with conn.cursor() as cur:
                columns = ["guild_id", *values]
                params = [guild_id, *values.values()]
                await cur.execute("SELECT guild_id FROM guild_role_features WHERE guild_id = %s", (guild_id,))
                if await cur.fetchone():
                    assignments = ", ".join(f"{key} = %s" for key in values)
                    await cur.execute(
                        f"UPDATE guild_role_features SET {assignments} WHERE guild_id = %s",
                        [*values.values(), guild_id])
                else:
                    # The mappings columns are NOT NULL and may not have a SQL
                    # default, so provide defaults only for a brand-new row.
                    insert_values = {
                        "nametag_enabled": False,
                        "nametag_mappings": [],
                        "role_sync_enabled": False,
                        "role_sync_mappings": [],
                    }
                    insert_values.update(updates)
                    insert_values = {
                        key: (json.dumps(value) if key.endswith("_mappings") else value)
                        for key, value in insert_values.items()
                    }
                    columns = ["guild_id", *insert_values]
                    params = [guild_id, *insert_values.values()]
                    await cur.execute(
                        f"INSERT INTO guild_role_features ({', '.join(columns)}) "
                        f"VALUES ({', '.join(['%s'] * len(columns))})", params)
            await conn.commit()

    async def get_captcha_verification_settings(self, guild_id: int) -> Dict:
        await self.ensure_connection()
        async with self.pool.acquire() as conn:
            async with conn.cursor(aiomysql.DictCursor) as cur:
                await cur.execute(
                    "SELECT enabled, verified_role_id, pending_role_id, panel_channel_id "
                    "FROM guild_captcha_verification WHERE guild_id = %s",
                    (guild_id,),
                )
                row = await cur.fetchone()
        if not row:
            return {
                "enabled": False,
                "verified_role_id": None,
                "pending_role_id": None,
                "panel_channel_id": None,
            }
        return dict(row)

    async def update_captcha_verification_settings(
        self,
        guild_id: int,
        *,
        enabled: bool,
        verified_role_id: int | None,
        pending_role_id: int | None,
        panel_channel_id: int | None,
    ):
        await self.ensure_connection()
        async with self.pool.acquire() as conn:
            async with conn.cursor() as cur:
                await cur.execute(
                    "SELECT guild_id FROM guild_captcha_verification WHERE guild_id = %s",
                    (guild_id,),
                )
                values = (enabled, verified_role_id, pending_role_id, panel_channel_id)
                if await cur.fetchone():
                    await cur.execute(
                        "UPDATE guild_captcha_verification SET enabled = %s, verified_role_id = %s, "
                        "pending_role_id = %s, panel_channel_id = %s WHERE guild_id = %s",
                        (*values, guild_id),
                    )
                else:
                    await cur.execute(
                        "INSERT INTO guild_captcha_verification "
                        "(guild_id, enabled, verified_role_id, pending_role_id, panel_channel_id) "
                        "VALUES (%s, %s, %s, %s, %s)",
                        (guild_id, *values),
                    )
            await conn.commit()

    async def get_antiraid_settings(self, guild_id: int) -> Dict:
        await self.ensure_connection()
        async with self.pool.acquire() as conn:
            async with conn.cursor(aiomysql.DictCursor) as cur:
                await cur.execute(
                    "SELECT enabled, join_threshold, join_window_seconds, min_account_age_days, "
                    "timeout_seconds, log_channel_id FROM guild_antiraid_settings WHERE guild_id = %s",
                    (guild_id,),
                )
                row = await cur.fetchone()
        if not row:
            return {
                "enabled": False,
                "join_threshold": 8,
                "join_window_seconds": 10,
                "min_account_age_days": 7,
                "timeout_seconds": 0,
                "log_channel_id": None,
            }
        return dict(row)

    async def update_antiraid_settings(
        self,
        guild_id: int,
        *,
        enabled: bool,
        join_threshold: int,
        join_window_seconds: int,
        min_account_age_days: int,
        timeout_seconds: int,
        log_channel_id: int | None,
    ):
        await self.ensure_connection()
        async with self.pool.acquire() as conn:
            async with conn.cursor() as cur:
                values = (enabled, join_threshold, join_window_seconds, min_account_age_days, timeout_seconds, log_channel_id)
                await cur.execute("SELECT guild_id FROM guild_antiraid_settings WHERE guild_id = %s", (guild_id,))
                if await cur.fetchone():
                    await cur.execute(
                        "UPDATE guild_antiraid_settings SET enabled = %s, join_threshold = %s, "
                        "join_window_seconds = %s, min_account_age_days = %s, timeout_seconds = %s, "
                        "log_channel_id = %s WHERE guild_id = %s",
                        (*values, guild_id),
                    )
                else:
                    await cur.execute(
                        "INSERT INTO guild_antiraid_settings "
                        "(guild_id, enabled, join_threshold, join_window_seconds, min_account_age_days, timeout_seconds, log_channel_id) "
                        "VALUES (%s, %s, %s, %s, %s, %s, %s)",
                        (guild_id, *values),
                    )
            await conn.commit()

    async def get_guild_language(self, guild_id: int) -> str:
        settings = await self.get_guild_settings(guild_id)
        return settings.get("language", "de")

    async def set_guild_language(self, guild_id: int, lang_code: str):
        await self.update_guild_settings(guild_id, language=lang_code)

    # --- Maintenance ---

    async def delete_user_data(self, user_id: int) -> bool:
        try:
            async with self.pool.acquire() as conn:
                async with conn.cursor() as cur:
                    await cur.execute("DELETE FROM user_settings WHERE user_id = %s", (user_id,))
                await conn.commit()
            return True
        except Exception:
            return False

    def close(self):
        pass
