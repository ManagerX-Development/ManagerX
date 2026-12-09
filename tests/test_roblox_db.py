import asyncio
import tempfile
import time
import unittest
from pathlib import Path

from mxmariadb.connector import MariaConnector
from mxmariadb.roblox_db import (
    RobloxAccountAlreadyLinkedError,
    RobloxVerificationDatabase,
)
from mxmariadb.sqlite_compat import SQLitePool


class RobloxVerificationDatabaseTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.old_pool = MariaConnector._pool
        self.old_backend = MariaConnector._backend
        self.old_initialized = set(MariaConnector._initialized)
        self.old_initializing = dict(MariaConnector._initializing)

        MariaConnector._pool = SQLitePool(Path(self.temp_dir.name) / "roblox.sqlite3")
        MariaConnector._backend = "sqlite"
        MariaConnector._initialized = {"RobloxVerificationDatabase"}
        MariaConnector._initializing = {}
        self.db = RobloxVerificationDatabase()
        await self.db.init_db()

    async def asyncTearDown(self):
        await MariaConnector._pool.close()
        MariaConnector._pool = self.old_pool
        MariaConnector._backend = self.old_backend
        MariaConnector._initialized = self.old_initialized
        MariaConnector._initializing = self.old_initializing
        self.temp_dir.cleanup()

    async def test_guild_settings_and_rank_mappings_are_persisted(self):
        await self.db.save_guild_config(
            10,
            123456,
            [{"rank": 20, "role_id": 987654321012345678}],
        )

        self.assertEqual(
            await self.db.get_guild_config(10),
            {
                "group_id": 123456,
                "account_role_id": None,
                "mappings": [{"rank": 20, "role_id": "987654321012345678"}],
            },
        )

        await self.db.save_guild_config(10, None, [], account_role_id=7654321)
        self.assertEqual(
            await self.db.get_guild_config(10),
            {
                "group_id": None,
                "account_role_id": "7654321",
                "mappings": [],
            },
        )

        await self.db.save_guild_config(10, None, [], account_role_id=None)
        self.assertEqual(
            await self.db.get_guild_config(10),
            {"group_id": None, "account_role_id": None, "mappings": []},
        )

    async def test_oauth_state_is_expiring_and_single_use(self):
        now = int(time.time())
        await self.db.create_oauth_session("state-once", 10, 20, "verifier", now + 60)

        session = await self.db.consume_oauth_session("state-once", now)
        self.assertEqual(session, {
            "guild_id": 10,
            "discord_user_id": 20,
            "code_verifier": "verifier",
            "verification_mode": "group",
        })
        self.assertIsNone(await self.db.consume_oauth_session("state-once", now))

        await self.db.create_oauth_session(
            "state-account",
            10,
            20,
            "verifier",
            now + 60,
            verification_mode="account",
        )
        account_session = await self.db.consume_oauth_session("state-account", now)
        self.assertEqual(account_session["verification_mode"], "account")

        await self.db.create_oauth_session("state-expired", 10, 20, "verifier", now - 1)
        self.assertIsNone(await self.db.consume_oauth_session("state-expired", now))

    async def test_oauth_state_can_only_be_consumed_once_concurrently(self):
        now = int(time.time())
        await self.db.create_oauth_session("state-race", 10, 20, "verifier", now + 60)

        results = await asyncio.gather(
            self.db.consume_oauth_session("state-race", now),
            self.db.consume_oauth_session("state-race", now),
        )

        self.assertEqual(sum(result is not None for result in results), 1)

    async def test_migrates_existing_oauth_sessions_to_group_mode(self):
        async with MariaConnector._pool.acquire() as connection:
            async with connection.cursor() as cursor:
                await cursor.execute("DROP TABLE roblox_oauth_sessions")
                await cursor.execute("""
                    CREATE TABLE roblox_oauth_sessions (
                        state VARCHAR(128) PRIMARY KEY,
                        guild_id BIGINT NOT NULL,
                        discord_user_id BIGINT NOT NULL,
                        code_verifier VARCHAR(128) NOT NULL,
                        expires_at BIGINT NOT NULL,
                        consumed TINYINT NOT NULL DEFAULT 0
                    )
                """)
                await cursor.execute(
                    "INSERT INTO roblox_oauth_sessions "
                    "(state, guild_id, discord_user_id, code_verifier, expires_at) "
                    "VALUES (%s, %s, %s, %s, %s)",
                    ("legacy-state", 10, 20, "verifier", int(time.time()) + 60),
                )
            await connection.commit()

        await self.db.init_db()
        session = await self.db.consume_oauth_session("legacy-state", int(time.time()))
        self.assertEqual(session["verification_mode"], "group")

    async def test_migrates_missing_oauth_cleanup_columns(self):
        async with MariaConnector._pool.acquire() as connection:
            async with connection.cursor() as cursor:
                await cursor.execute("DROP TABLE roblox_oauth_sessions")
                await cursor.execute("""
                    CREATE TABLE roblox_oauth_sessions (
                        state VARCHAR(128) PRIMARY KEY,
                        guild_id BIGINT NOT NULL,
                        discord_user_id BIGINT NOT NULL,
                        code_verifier VARCHAR(128) NOT NULL
                    )
                """)
            await connection.commit()

        await self.db.init_db()
        async with MariaConnector._pool.acquire() as connection:
            async with connection.cursor() as cursor:
                await cursor.execute("PRAGMA table_info(roblox_oauth_sessions)")
                columns = {column[1] for column in await cursor.fetchall()}

        self.assertTrue({"expires_at", "consumed", "verification_mode"}.issubset(columns))

        now = int(time.time())
        await self.db.create_oauth_session("new-state", 10, 20, "verifier", now + 60)
        self.assertEqual(
            (await self.db.consume_oauth_session("new-state", now))["verification_mode"],
            "group",
        )

    async def test_roblox_account_cannot_be_linked_to_two_members(self):
        await self.db.save_verified_account(10, 20, 30, "Example", 15)
        with self.assertRaises(RobloxAccountAlreadyLinkedError):
            await self.db.save_verified_account(10, 21, 30, "Example", 15)

        await self.db.save_verified_account(10, 20, 31, "Updated", 16)
        async with MariaConnector._pool.acquire() as connection:
            async with connection.cursor() as cursor:
                await cursor.execute(
                    "SELECT roblox_user_id, rank FROM roblox_linked_accounts "
                    "WHERE guild_id = %s AND discord_user_id = %s",
                    (10, 20),
                )
                row = await cursor.fetchone()
        self.assertEqual(tuple(row), (31, 16))

    async def test_privacy_export_and_deletion_include_roblox_data(self):
        await self.db.save_guild_config(10, 123456, [{"rank": 15, "role_id": 987654}])
        await self.db.save_verified_account(10, 20, 30, "Example", 15)
        now = int(time.time())
        await self.db.create_oauth_session("pending-state", 10, 20, "verifier", now + 60)

        self.assertEqual(await self.db.get_user_privacy_data(20), [{
            "guild_id": 10,
            "roblox_user_id": 30,
            "roblox_username": "Example",
            "verification_mode": "group",
            "rank": 15,
            "group_id": 123456,
            "discord_role_id": "987654",
        }])
        await self.db.save_verified_account(10, 21, 31, "BasicAccount", 0)
        self.assertEqual(await self.db.get_user_privacy_data(21), [{
            "guild_id": 10,
            "roblox_user_id": 31,
            "roblox_username": "BasicAccount",
            "verification_mode": "account",
            "group_id": None,
            "discord_role_id": None,
            "rank": None,
        }])
        self.assertTrue(await self.db.delete_user_data(20))
        self.assertEqual(await self.db.get_user_privacy_data(20), [])
        self.assertIsNone(await self.db.consume_oauth_session("pending-state", now))


if __name__ == "__main__":
    unittest.main()
