import tempfile
import unittest
from pathlib import Path

from mxmariadb.connector import MariaConnector
from mxmariadb.sqlite_compat import SQLitePool
from mxmariadb.stats_db import StatsDB


class StatsDatabaseMigrationTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.old_pool = MariaConnector._pool
        self.old_backend = MariaConnector._backend
        self.old_initialized = set(MariaConnector._initialized)
        self.old_initializing = dict(MariaConnector._initializing)

        MariaConnector._pool = SQLitePool(Path(self.temp_dir.name) / "stats.sqlite3")
        MariaConnector._backend = "sqlite"
        MariaConnector._initialized = {"StatsDB"}
        MariaConnector._initializing = {}
        self.db = StatsDB()
        async with MariaConnector._pool.acquire() as connection:
            async with connection.cursor() as cursor:
                await cursor.execute("""
                    CREATE TABLE daily_stats (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        guild_id BIGINT NOT NULL,
                        date DATE NOT NULL,
                        voice_minutes REAL DEFAULT 0
                    )
                """)
            await connection.commit()

    async def asyncTearDown(self):
        await MariaConnector._pool.close()
        MariaConnector._pool = self.old_pool
        MariaConnector._backend = self.old_backend
        MariaConnector._initialized = self.old_initialized
        MariaConnector._initializing = self.old_initializing
        self.temp_dir.cleanup()

    async def test_old_daily_stats_table_gains_message_count_column(self):
        await self.db.init_db()

        async with MariaConnector._pool.acquire() as connection:
            async with connection.cursor() as cursor:
                await cursor.execute("PRAGMA table_info(daily_stats)")
                columns = {column[1] for column in await cursor.fetchall()}

        self.assertIn("messages_count", columns)
        self.assertEqual(await self.db.get_daily_messages(10, "2026-12-09"), 0)


if __name__ == "__main__":
    unittest.main()
