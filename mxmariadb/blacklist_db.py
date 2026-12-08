import aiomysql
from .connector import MariaConnector
from typing import List, Dict, Any

class BlacklistDatabase(MariaConnector):
    async def init_db(self):
        """Initialisiert die Blacklist-Tabelle."""
        async with self.pool.acquire() as conn:
            async with conn.cursor() as cur:
                await cur.execute("""
                    CREATE TABLE IF NOT EXISTS global_blacklist (
                        user_id VARCHAR(25) PRIMARY KEY,
                        reason TEXT,
                        admin_id VARCHAR(25),
                        admin_name VARCHAR(100),
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """)
            await conn.commit()

    async def add_to_blacklist(self, user_id: str, reason: str, admin_id: str, admin_name: str) -> bool:
        await self.ensure_connection()
        query = "INSERT INTO global_blacklist (user_id, reason, admin_id, admin_name) VALUES (%s, %s, %s, %s) ON DUPLICATE KEY UPDATE reason=%s"
        async with self.pool.acquire() as conn:
            async with conn.cursor() as cur:
                await cur.execute(query, (user_id, reason, admin_id, admin_name, reason))
            await conn.commit()
        return True

    async def remove_from_blacklist(self, user_id: str) -> bool:
        await self.ensure_connection()
        query = "DELETE FROM global_blacklist WHERE user_id = %s"
        async with self.pool.acquire() as conn:
            async with conn.cursor() as cur:
                await cur.execute(query, (user_id,))
                removed = cur.rowcount > 0
            await conn.commit()
        return removed

    async def is_blacklisted(self, user_id: str) -> Dict[str, Any]:
        await self.ensure_connection()
        query = "SELECT * FROM global_blacklist WHERE user_id = %s"
        async with self.pool.acquire() as conn:
            async with conn.cursor(aiomysql.DictCursor) as cur:
                await cur.execute(query, (user_id,))
                return await cur.fetchone()

    async def get_all_blacklisted(self) -> List[Dict[str, Any]]:
        await self.ensure_connection()
        query = "SELECT * FROM global_blacklist ORDER BY created_at DESC"
        async with self.pool.acquire() as conn:
            async with conn.cursor(aiomysql.DictCursor) as cur:
                await cur.execute(query)
                return await cur.fetchall()
