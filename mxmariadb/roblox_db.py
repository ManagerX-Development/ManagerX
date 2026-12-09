import aiomysql
import logging
import time

from mxmariadb.connector import MariaConnector


ACCOUNT_ONLY_RANK = 0
logger = logging.getLogger(__name__)


class RobloxAccountAlreadyLinkedError(Exception):
    """Raised when a Roblox account is linked to another member in the same guild."""


class RobloxVerificationDatabase(MariaConnector):
    """Stores per-guild Roblox verification settings, links, and OAuth state."""

    async def init_db(self):
        async with self.pool.acquire() as conn:
            async with conn.cursor() as cur:
                await cur.execute("""
                    CREATE TABLE IF NOT EXISTS roblox_verification_settings (
                        guild_id BIGINT PRIMARY KEY,
                        group_id BIGINT NOT NULL
                    )
                """)
                await cur.execute("""
                    CREATE TABLE IF NOT EXISTS roblox_role_mappings (
                        guild_id BIGINT NOT NULL,
                        rank INT NOT NULL,
                        discord_role_id BIGINT NOT NULL,
                        PRIMARY KEY (guild_id, rank)
                    )
                """)
                await cur.execute("""
                    CREATE TABLE IF NOT EXISTS roblox_linked_accounts (
                        guild_id BIGINT NOT NULL,
                        discord_user_id BIGINT NOT NULL,
                        roblox_user_id BIGINT NOT NULL,
                        roblox_username VARCHAR(100) NOT NULL,
                        rank INT NOT NULL,
                        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                        PRIMARY KEY (guild_id, discord_user_id),
                        UNIQUE KEY uq_roblox_guild_user (guild_id, roblox_user_id)
                    )
                """)
                await cur.execute("""
                    CREATE TABLE IF NOT EXISTS roblox_oauth_sessions (
                        state VARCHAR(128) PRIMARY KEY,
                        guild_id BIGINT NOT NULL,
                        discord_user_id BIGINT NOT NULL,
                        code_verifier VARCHAR(128) NOT NULL,
                        verification_mode VARCHAR(16) NOT NULL DEFAULT 'group',
                        expires_at BIGINT NOT NULL,
                        consumed TINYINT NOT NULL DEFAULT 0
                    )
                """)
                if MariaConnector._backend == "sqlite":
                    await cur.execute("PRAGMA table_info(roblox_oauth_sessions)")
                    columns = {column[1] for column in await cur.fetchall()}
                else:
                    await cur.execute(
                        "SHOW TABLE STATUS LIKE %s",
                        ("roblox_oauth_sessions",),
                    )
                    table_status = await cur.fetchone()
                    if table_status and str(table_status[1]).lower() != "innodb":
                        await cur.execute(
                            "ALTER TABLE roblox_oauth_sessions ENGINE=InnoDB"
                        )
                    await cur.execute("SHOW COLUMNS FROM roblox_oauth_sessions")
                    columns = {column[0] for column in await cur.fetchall()}

                required_columns = {
                    "expires_at": "BIGINT NOT NULL DEFAULT 0",
                    "consumed": "TINYINT NOT NULL DEFAULT 0",
                    "verification_mode": "VARCHAR(16) NOT NULL DEFAULT 'group'",
                }
                for column_name, definition in required_columns.items():
                    if column_name not in columns:
                        await cur.execute(
                            f"ALTER TABLE roblox_oauth_sessions "
                            f"ADD COLUMN {column_name} {definition}"
                        )
            await conn.commit()

    async def get_guild_config(self, guild_id: int) -> dict:
        await self.ensure_connection()
        async with self.pool.acquire() as conn:
            async with conn.cursor(aiomysql.DictCursor) as cur:
                await cur.execute(
                    "SELECT group_id FROM roblox_verification_settings WHERE guild_id = %s",
                    (guild_id,),
                )
                settings = await cur.fetchone()
                await cur.execute(
                    "SELECT rank, discord_role_id FROM roblox_role_mappings WHERE guild_id = %s ORDER BY rank",
                    (guild_id,),
                )
                rows = await cur.fetchall()
        return {
            "group_id": int(settings["group_id"]) if settings else None,
            "account_role_id": next(
                (
                    str(row["discord_role_id"])
                    for row in rows
                    if int(row["rank"]) == ACCOUNT_ONLY_RANK
                ),
                None,
            ),
            "mappings": [
                {"rank": int(row["rank"]), "role_id": str(row["discord_role_id"])}
                for row in rows
                if int(row["rank"]) > ACCOUNT_ONLY_RANK
            ],
        }

    async def save_guild_config(
        self,
        guild_id: int,
        group_id: int | None,
        mappings: list[dict],
        account_role_id: int | None = None,
    ):
        await self.ensure_connection()
        async with self.pool.acquire() as conn:
            try:
                async with conn.cursor() as cur:
                    if group_id is None:
                        await cur.execute(
                            "DELETE FROM roblox_verification_settings WHERE guild_id = %s",
                            (guild_id,),
                        )
                    else:
                        await cur.execute(
                            "SELECT guild_id FROM roblox_verification_settings WHERE guild_id = %s",
                            (guild_id,),
                        )
                        if await cur.fetchone():
                            await cur.execute(
                                "UPDATE roblox_verification_settings SET group_id = %s WHERE guild_id = %s",
                                (group_id, guild_id),
                            )
                        else:
                            await cur.execute(
                                "INSERT INTO roblox_verification_settings (guild_id, group_id) VALUES (%s, %s)",
                                (guild_id, group_id),
                            )
                    await cur.execute(
                        "DELETE FROM roblox_role_mappings WHERE guild_id = %s",
                        (guild_id,),
                    )
                    if account_role_id is not None:
                        await cur.execute(
                            "INSERT INTO roblox_role_mappings (guild_id, rank, discord_role_id) "
                            "VALUES (%s, %s, %s)",
                            (guild_id, ACCOUNT_ONLY_RANK, account_role_id),
                        )
                    for mapping in mappings:
                        await cur.execute(
                            "INSERT INTO roblox_role_mappings (guild_id, rank, discord_role_id) VALUES (%s, %s, %s)",
                            (guild_id, mapping["rank"], mapping["role_id"]),
                        )
                await conn.commit()
            except Exception:
                await conn.rollback()
                raise

    async def create_oauth_session(
        self,
        state: str,
        guild_id: int,
        discord_user_id: int,
        code_verifier: str,
        expires_at: int,
        verification_mode: str = "group",
    ):
        if verification_mode not in {"account", "group"}:
            raise ValueError("verification_mode must be 'account' or 'group'")
        await self.ensure_connection()
        async with self.pool.acquire() as conn:
            async with conn.cursor() as cur:
                await cur.execute(
                    "DELETE FROM roblox_oauth_sessions WHERE expires_at < %s",
                    (int(time.time()),),
                )
                await cur.execute(
                    """
                    INSERT INTO roblox_oauth_sessions
                    (state, guild_id, discord_user_id, code_verifier, verification_mode, expires_at)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    """,
                    (state, guild_id, discord_user_id, code_verifier, verification_mode, expires_at),
                )
            await conn.commit()

    async def consume_oauth_session(self, state: str, now: int) -> dict | None:
        await self.ensure_connection()
        for attempt in range(2):
            async with self.pool.acquire() as conn:
                try:
                    async with conn.cursor(aiomysql.DictCursor) as cur:
                        await cur.execute(
                            """
                            UPDATE roblox_oauth_sessions
                            SET consumed = 1
                            WHERE state = %s AND consumed = 0 AND expires_at >= %s
                            """,
                            (state, now),
                        )
                        if cur.rowcount != 1:
                            await conn.commit()
                            return None
                        await cur.execute(
                            """
                            SELECT guild_id, discord_user_id, code_verifier, verification_mode
                            FROM roblox_oauth_sessions WHERE state = %s
                            """,
                            (state,),
                        )
                        row = await cur.fetchone()
                    await conn.commit()
                    break
                except aiomysql.OperationalError as exc:
                    await conn.rollback()
                    if not exc.args or exc.args[0] != 1020 or attempt == 1:
                        raise
                    logger.warning("Retrying a concurrent Roblox OAuth session consume.")
        if not row:
            return None
        return {
            "guild_id": int(row["guild_id"]),
            "discord_user_id": int(row["discord_user_id"]),
            "code_verifier": row["code_verifier"],
            "verification_mode": row["verification_mode"],
        }

    async def save_verified_account(
        self,
        guild_id: int,
        discord_user_id: int,
        roblox_user_id: int,
        roblox_username: str,
        rank: int,
    ):
        await self.ensure_connection()
        async with self.pool.acquire() as conn:
            try:
                async with conn.cursor(aiomysql.DictCursor) as cur:
                    await cur.execute(
                        """
                        SELECT discord_user_id FROM roblox_linked_accounts
                        WHERE guild_id = %s AND roblox_user_id = %s AND discord_user_id != %s
                        """,
                        (guild_id, roblox_user_id, discord_user_id),
                    )
                    if await cur.fetchone():
                        raise RobloxAccountAlreadyLinkedError(
                            "Dieses Roblox-Konto ist bereits mit einem anderen Mitglied auf diesem Server verknüpft."
                        )
                    await cur.execute(
                        """
                        SELECT discord_user_id FROM roblox_linked_accounts
                        WHERE guild_id = %s AND discord_user_id = %s
                        """,
                        (guild_id, discord_user_id),
                    )
                    exists = await cur.fetchone()
                    if exists:
                        await cur.execute(
                            """
                            UPDATE roblox_linked_accounts
                            SET roblox_user_id = %s, roblox_username = %s, rank = %s
                            WHERE guild_id = %s AND discord_user_id = %s
                            """,
                            (roblox_user_id, roblox_username, rank, guild_id, discord_user_id),
                        )
                    else:
                        await cur.execute(
                            """
                            INSERT INTO roblox_linked_accounts
                            (guild_id, discord_user_id, roblox_user_id, roblox_username, rank)
                            VALUES (%s, %s, %s, %s, %s)
                            """,
                            (guild_id, discord_user_id, roblox_user_id, roblox_username, rank),
                        )
                await conn.commit()
            except Exception:
                await conn.rollback()
                raise

    async def get_user_privacy_data(self, discord_user_id: int) -> list[dict]:
        await self.ensure_connection()
        async with self.pool.acquire() as conn:
            async with conn.cursor(aiomysql.DictCursor) as cur:
                await cur.execute(
                    """
                    SELECT linked.guild_id, linked.roblox_user_id, linked.roblox_username,
                           linked.rank, settings.group_id, mappings.discord_role_id
                    FROM roblox_linked_accounts AS linked
                    LEFT JOIN roblox_verification_settings AS settings
                        ON settings.guild_id = linked.guild_id
                    LEFT JOIN roblox_role_mappings AS mappings
                        ON mappings.guild_id = linked.guild_id AND mappings.rank = linked.rank
                    WHERE linked.discord_user_id = %s
                    """,
                    (discord_user_id,),
                )
                rows = await cur.fetchall()
        return [
            {
                "guild_id": int(row["guild_id"]),
                "roblox_user_id": int(row["roblox_user_id"]),
                "roblox_username": row["roblox_username"],
                "verification_mode": "group" if int(row["rank"]) > ACCOUNT_ONLY_RANK else "account",
                "group_id": (
                    int(row["group_id"])
                    if int(row["rank"]) > ACCOUNT_ONLY_RANK and row["group_id"] is not None
                    else None
                ),
                "discord_role_id": (
                    str(row["discord_role_id"])
                    if int(row["rank"]) > ACCOUNT_ONLY_RANK and row["discord_role_id"] is not None
                    else None
                ),
                "rank": int(row["rank"]) if int(row["rank"]) > ACCOUNT_ONLY_RANK else None,
            }
            for row in rows
        ]

    async def delete_user_data(self, discord_user_id: int) -> bool:
        try:
            await self.ensure_connection()
            async with self.pool.acquire() as conn:
                async with conn.cursor() as cur:
                    await cur.execute(
                        "DELETE FROM roblox_linked_accounts WHERE discord_user_id = %s",
                        (discord_user_id,),
                    )
                    await cur.execute(
                        "DELETE FROM roblox_oauth_sessions WHERE discord_user_id = %s",
                        (discord_user_id,),
                    )
                await conn.commit()
            return True
        except Exception:
            return False
