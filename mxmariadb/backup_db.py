import json

import aiomysql

from mxmariadb.connector import MariaConnector


class GuildBackupDatabase(MariaConnector):
    """Stores Discord guild structure snapshots in MariaDB."""

    async def init_db(self):
        async with self.pool.acquire() as conn:
            async with conn.cursor() as cur:
                await cur.execute("""
                    CREATE TABLE IF NOT EXISTS guild_backups (
                        id BIGINT AUTO_INCREMENT PRIMARY KEY,
                        guild_id BIGINT NOT NULL,
                        name VARCHAR(80) NOT NULL,
                        created_by BIGINT NOT NULL,
                        role_count INT NOT NULL DEFAULT 0,
                        channel_count INT NOT NULL DEFAULT 0,
                        payload LONGTEXT NOT NULL,
                        created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                        INDEX idx_guild_backups_guild_created (guild_id, created_at)
                    )
                """)
            await conn.commit()

    async def create_backup(
        self,
        guild_id: int,
        name: str,
        created_by: int,
        role_count: int,
        channel_count: int,
        payload: dict,
    ) -> int:
        await self.ensure_connection()
        async with self.pool.acquire() as conn:
            async with conn.cursor() as cur:
                await cur.execute(
                    """
                    INSERT INTO guild_backups
                        (guild_id, name, created_by, role_count, channel_count, payload)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    """,
                    (
                        guild_id,
                        name,
                        created_by,
                        role_count,
                        channel_count,
                        json.dumps(payload, ensure_ascii=True, separators=(",", ":")),
                    ),
                )
                backup_id = cur.lastrowid
            await conn.commit()
        return backup_id

    async def list_backups(self, guild_id: int, limit: int = 20) -> list:
        await self.ensure_connection()
        async with self.pool.acquire() as conn:
            async with conn.cursor(aiomysql.DictCursor) as cur:
                await cur.execute(
                    """
                    SELECT id, name, created_by, role_count, channel_count, created_at
                    FROM guild_backups
                    WHERE guild_id = %s
                    ORDER BY created_at DESC, id DESC
                    LIMIT %s
                    """,
                    (guild_id, limit),
                )
                return [dict(row) for row in await cur.fetchall()]

    async def get_backup(self, guild_id: int, backup_id: int):
        await self.ensure_connection()
        async with self.pool.acquire() as conn:
            async with conn.cursor(aiomysql.DictCursor) as cur:
                await cur.execute(
                    """
                    SELECT id, name, payload
                    FROM guild_backups
                    WHERE guild_id = %s AND id = %s
                    """,
                    (guild_id, backup_id),
                )
                row = await cur.fetchone()
        if not row:
            return None

        backup = dict(row)
        backup["payload"] = json.loads(backup["payload"])
        return backup

    async def delete_backup(self, guild_id: int, backup_id: int) -> bool:
        await self.ensure_connection()
        async with self.pool.acquire() as conn:
            async with conn.cursor() as cur:
                await cur.execute(
                    "DELETE FROM guild_backups WHERE guild_id = %s AND id = %s",
                    (guild_id, backup_id),
                )
                deleted = cur.rowcount > 0
            await conn.commit()
        return deleted
