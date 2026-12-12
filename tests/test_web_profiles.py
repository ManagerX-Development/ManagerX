import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

from fastapi import HTTPException

from mxmariadb.connector import MariaConnector
from mxmariadb.sqlite_compat import SQLitePool
from mxmariadb.web_profile_db import WebProfileDB, is_valid_slug, normalize_slug
from src.api.dashboard.web_profile_routes import save_my_web_profile
from src.api.public.profiles import get_public_profile, get_public_server
from src.api.web_profile_catalog import sanitize_links, sanitize_profile_badges, sanitize_url


class WebProfileDBTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.old_pool = MariaConnector._pool
        self.old_backend = MariaConnector._backend
        self.old_initialized = set(MariaConnector._initialized)
        self.old_initializing = dict(MariaConnector._initializing)

        MariaConnector._pool = SQLitePool(Path(self.temp_dir.name) / "web_profiles.sqlite3")
        MariaConnector._backend = "sqlite"
        MariaConnector._initialized = {"WebProfileDB"}
        MariaConnector._initializing = {}
        self.db = WebProfileDB()
        await self.db.init_db()

    async def asyncTearDown(self):
        await MariaConnector._pool.close()
        MariaConnector._pool = self.old_pool
        MariaConnector._backend = self.old_backend
        MariaConnector._initialized = self.old_initialized
        MariaConnector._initializing = self.old_initializing
        self.temp_dir.cleanup()

    async def test_profile_crud_views_and_badges(self):
        created = await self.db.upsert_profile(
            "123456789",
            {
                "handle": "LennyPegauOfficial",
                "display_name": "LennyPegauOfficial",
                "location": "Pegau, Sachsen",
                "bio": "Founder @ ManagerX",
                "badges": ["creator", "developer"],
                "links": [
                    {"id": "1", "platform": "github", "label": "GitHub", "url": "https://github.com/example"}
                ],
                "bg_type": "preset",
                "bg_value": "crimson-night",
            },
        )
        self.assertEqual(created["handle"], "lennypegauofficial")
        self.assertEqual(created["views"], 0)
        self.assertEqual(created["badges"], ["creator", "developer"])

        await self.db.increment_profile_views("lennypegauofficial")
        await self.db.increment_profile_views("lennypegauofficial")
        fetched = await self.db.get_profile_by_handle("lennypegauofficial")
        self.assertEqual(fetched["views"], 2)

        self.assertTrue(await self.db.set_granted_badges("123456789", ["founder", "verified"]))
        fetched = await self.db.get_profile_by_user_id("123456789")
        self.assertEqual(fetched["granted_badges"], ["founder", "verified"])

        # Duplicate handle rejection
        with self.assertRaises(ValueError):
            await self.db.upsert_profile("999", {"handle": "lennypegauofficial"})

    async def test_server_card_lifecycle_and_ownership(self):
        server = await self.db.create_server_card(
            "123456789",
            {
                "slug": "LRP",
                "name": "Leipzig Roleplay | VC",
                "subtitle": "Leipzig Roleplay",
                "description": "Emergency Hamburg Roleplay Server",
                "invite_url": "https://discord.gg/lrp",
                "badges": ["roleplay", "germany"],
            },
        )
        self.assertEqual(server["slug"], "lrp")
        await self.db.increment_server_views("lrp")
        fetched = await self.db.get_server_by_slug("lrp")
        self.assertEqual(fetched["views"], 1)

        with self.assertRaises(PermissionError):
            await self.db.update_server_card(server["id"], "other-user", {"name": "Hijacked"})

        with self.assertRaises(PermissionError):
            await self.db.delete_server_card(server["id"], "other-user")

        self.assertTrue(await self.db.delete_server_card(server["id"], "123456789"))
        self.assertIsNone(await self.db.get_server_by_slug("lrp"))


class WebProfileValidationAndRouteTests(unittest.IsolatedAsyncioTestCase):
    def test_slug_and_sanitization(self):
        self.assertEqual(normalize_slug(" @Lenny_Official "), "lenny_official")
        self.assertFalse(is_valid_slug("admin"))
        self.assertFalse(is_valid_slug("a"))
        self.assertTrue(is_valid_slug("lenny-01"))

        self.assertEqual(sanitize_url("javascript:alert(1)"), "")
        self.assertEqual(sanitize_url("https://youtube.com/@lenny"), "https://youtube.com/@lenny")
        self.assertEqual(
            sanitize_url("/uploads/webprofiles/test.png", allow_upload_path=True),
            "/uploads/webprofiles/test.png",
        )
        self.assertEqual(
            sanitize_url("/uploads/webprofiles/../secret.txt", allow_upload_path=True),
            "",
        )

        cleaned_links = sanitize_links(
            [
                {"platform": "youtube", "label": "YT", "url": "https://youtube.com"},
                {"platform": "website", "label": "Bad", "url": "javascript:void(0)"},
            ]
        )
        self.assertEqual(len(cleaned_links), 1)
        self.assertEqual(cleaned_links[0]["label"], "YT")

        # Cannot self-assign privileged badge without grant
        badges = sanitize_profile_badges(["founder", "creator", "team"], ["team"])
        self.assertEqual(badges, ["creator", "team"])

    async def test_save_and_public_fetch_flow(self):
        temp_dir = tempfile.TemporaryDirectory()
        old_pool = MariaConnector._pool
        old_backend = MariaConnector._backend
        old_initialized = set(MariaConnector._initialized)
        old_initializing = dict(MariaConnector._initializing)

        try:
            MariaConnector._pool = SQLitePool(Path(temp_dir.name) / "api.sqlite3")
            MariaConnector._backend = "sqlite"
            MariaConnector._initialized = {"WebProfileDB"}
            MariaConnector._initializing = {}
            db = WebProfileDB()
            await db.init_db()

            await db.create_server_card(
                "555",
                {
                    "slug": "lrp",
                    "name": "Leipzig Roleplay | VC",
                    "subtitle": "Leipzig Roleplay",
                    "invite_url": "https://discord.gg/lrp",
                },
            )

            with (
                patch("src.api.dashboard.web_profile_routes._is_bot_owner", return_value=False),
                patch("src.api.dashboard.web_profile_routes.StatsDB") as mock_stats,
            ):
                mock_stats.return_value.get_global_user_info = AsyncMock(return_value=None)
                res = await save_my_web_profile(
                    {
                        "handle": "lennypegauofficial",
                        "display_name": "LennyPegauOfficial",
                        "location": "Pegau, Sachsen",
                        "bio": "Founder @ ManagerX",
                        "badges": ["founder", "creator"],
                        "links": [{"platform": "github", "label": "GitHub", "url": "https://github.com"}],
                        "featured_server_slug": "lrp",
                    },
                    user={"id": "555", "username": "Lenny"},
                )

            self.assertTrue(res["success"])
            # Unprivileged user could not self-equip 'founder'
            self.assertEqual(res["profile"]["badges"], ["creator"])

            public_res = await get_public_profile("lennypegauofficial", preview=False)
            self.assertEqual(public_res["profile"]["views"], 1)
            self.assertEqual(len(public_res["my_servers"]), 1)
            self.assertEqual(public_res["featured_server"]["slug"], "lrp")

            srv_res = await get_public_server("lrp", preview=False)
            self.assertEqual(srv_res["server"]["views"], 1)
            self.assertEqual(srv_res["owner"]["handle"], "lennypegauofficial")

            with self.assertRaises(HTTPException) as ctx:
                await get_public_profile("nonexistent-handle", preview=False)
            self.assertEqual(ctx.exception.status_code, 404)
        finally:
            await MariaConnector._pool.close()
            MariaConnector._pool = old_pool
            MariaConnector._backend = old_backend
            MariaConnector._initialized = old_initialized
            MariaConnector._initializing = old_initializing
            temp_dir.cleanup()


if __name__ == "__main__":
    unittest.main()
