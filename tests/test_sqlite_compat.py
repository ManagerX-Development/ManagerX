import tempfile
import unittest
from datetime import datetime
from pathlib import Path

from mxmariadb.sqlite_compat import SQLitePool


class SQLiteCompatibilityTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.pool = SQLitePool(Path(self.temp_dir.name) / "managerx.sqlite3")

    async def asyncTearDown(self):
        await self.pool.close()
        self.temp_dir.cleanup()

    async def test_mariadb_schema_upsert_and_ignore(self):
        async with self.pool.acquire() as connection:
            async with connection.cursor() as cursor:
                await cursor.execute(
                    """
                    CREATE TABLE IF NOT EXISTS sample (
                        id BIGINT AUTO_INCREMENT PRIMARY KEY,
                        user_id BIGINT NOT NULL,
                        value LONGTEXT NOT NULL,
                        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                        UNIQUE KEY uq_sample_user (user_id),
                        INDEX(value)
                    )
                    """
                )
                await cursor.execute(
                    "INSERT INTO sample (user_id, value) VALUES (%s, %s)",
                    (7, "first"),
                )
                await cursor.execute(
                    """
                    INSERT INTO sample (user_id, value) VALUES (%s, %s)
                    ON DUPLICATE KEY UPDATE value = VALUES(value)
                    """,
                    (7, "updated"),
                )
                await cursor.execute(
                    "INSERT IGNORE INTO sample (user_id, value) VALUES (%s, %s)",
                    (7, "ignored"),
                )
                await cursor.execute("SELECT value, updated_at FROM sample WHERE user_id = %s", (7,))
                row = await cursor.fetchone()
                await cursor.execute('PRAGMA index_list("sample")')
                indexes = await cursor.fetchall()

        self.assertEqual(row["value"], "updated")
        self.assertIsInstance(row["updated_at"], datetime)
        self.assertGreaterEqual(len(indexes), 2)

    async def test_add_column_migration_is_idempotent(self):
        async with self.pool.acquire() as connection:
            async with connection.cursor() as cursor:
                await cursor.execute("CREATE TABLE sample (user_id BIGINT PRIMARY KEY)")
                await cursor.execute("INSERT INTO sample (user_id) VALUES (%s)", (7,))
                await cursor.execute(
                    "ALTER TABLE sample ADD COLUMN IF NOT EXISTS guild_id BIGINT NOT NULL AFTER user_id"
                )
                await cursor.execute(
                    "ALTER TABLE sample ADD COLUMN IF NOT EXISTS guild_id BIGINT NOT NULL AFTER user_id"
                )
                await cursor.execute("SELECT guild_id FROM sample WHERE user_id = %s", (7,))
                row = await cursor.fetchone()

        self.assertEqual(row["guild_id"], 0)

    async def test_mysql_date_functions(self):
        async with self.pool.acquire() as connection:
            async with connection.cursor() as cursor:
                await cursor.execute(
                    "SELECT DATE_FORMAT(CURDATE(), '%%Y-%%m-%%d') AS today, "
                    "DATE_SUB(CURDATE(), INTERVAL %s DAY) AS yesterday, "
                    "DATE_ADD('2024-01-01 00:00:00', INTERVAL %s MINUTE) AS later",
                    (1, 5),
                )
                row = await cursor.fetchone()

        self.assertRegex(row["today"], r"^\d{4}-\d{2}-\d{2}$")
        self.assertRegex(row["yesterday"], r"^\d{4}-\d{2}-\d{2}$")
        self.assertEqual(row["later"], "2024-01-01 00:05:00")


if __name__ == "__main__":
    unittest.main()
