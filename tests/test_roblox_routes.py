import json
import unittest
from unittest.mock import AsyncMock, Mock, patch

import aiohttp
from fastapi import Request
from src.api.dashboard.roblox_routes import update_roblox_settings

from src.api.public.roblox import (
    _get_exact_group_rank,
    _get_role_ids_to_assign,
    _roblox_failure_message,
    roblox_oauth_callback,
)


class RobloxRouteTests(unittest.TestCase):
    def test_group_lookup_returns_only_the_matching_group_rank(self):
        groups = [
            {"group": {"id": 100}, "role": {"rank": 50}},
            {"group": {"id": 200}, "role": {"rank": 15}},
        ]

        self.assertEqual(_get_exact_group_rank(groups, 200), 15)
        self.assertIsNone(_get_exact_group_rank(groups, 300))
        self.assertIsNone(_get_exact_group_rank(
            [{"group": {"id": 200}, "role": {"rank": 0}}],
            200,
        ))

    def test_malformed_group_data_is_ignored(self):
        self.assertIsNone(_get_exact_group_rank([None, {"group": None}], 100))
        self.assertIsNone(_get_exact_group_rank({"group": {"id": 100}}, 100))

    def test_account_role_is_assigned_without_group_configuration(self):
        self.assertEqual(
            _get_role_ids_to_assign("account", 0, {}, 123),
            {123},
        )

    def test_group_verification_assigns_account_and_exact_rank_roles(self):
        self.assertEqual(
            _get_role_ids_to_assign("group", 25, {25: 456}, 123),
            {123, 456},
        )


class RobloxCallbackTests(unittest.IsolatedAsyncioTestCase):
    async def test_account_verification_assigns_configured_role_without_group(self):
        class FakeRole:
            id = 456
            name = "Roblox Verified"
            managed = False

            def __ge__(self, other):
                return False

        class FakeResponse:
            def __init__(self, payload):
                self.payload = payload

            async def __aenter__(self):
                return self

            async def __aexit__(self, exc_type, exc, traceback):
                return False

            def raise_for_status(self):
                return None

            async def json(self):
                return self.payload

        class FakeClient:
            def __init__(self):
                self.get_calls = []

            async def __aenter__(self):
                return self

            async def __aexit__(self, exc_type, exc, traceback):
                return False

            def post(self, *args, **kwargs):
                return FakeResponse({"access_token": "access-token"})

            def get(self, url, **kwargs):
                self.get_calls.append(url)
                return FakeResponse({
                    "sub": "12345",
                    "preferred_username": "RobloxUser",
                })

        role = FakeRole()
        member = Mock()
        member.roles = []
        member.add_roles = AsyncMock()
        member.remove_roles = AsyncMock()
        bot_member = Mock()
        bot_member.top_role = FakeRole()
        guild = Mock()
        guild.me = bot_member
        guild.get_member.return_value = member
        guild.get_role.return_value = role
        bot = Mock()
        bot.get_guild.return_value = guild

        database = Mock()
        database.ensure_connection = AsyncMock()
        database.consume_oauth_session = AsyncMock(return_value={
            "guild_id": 10,
            "discord_user_id": 20,
            "code_verifier": "verifier",
            "verification_mode": "account",
        })
        database.get_guild_config = AsyncMock(return_value={
            "group_id": None,
            "account_role_id": "456",
            "mappings": [],
        })
        database.save_verified_account = AsyncMock()
        client = FakeClient()

        with (
            patch.dict("os.environ", {
                "RBX_CLIENT_ID": "client",
                "RBX_SECRET": "secret",
                "RBX_REDIRECT_URI": "https://example.test/callback",
            }),
            patch("src.api.public.roblox.RobloxVerificationDatabase", return_value=database),
            patch("src.api.public.roblox.aiohttp.ClientSession", return_value=client),
        ):
            response = await roblox_oauth_callback(
                code="authorization-code",
                state="oauth-state",
                bot=bot,
            )

        database.save_verified_account.assert_awaited_once_with(
            10,
            20,
            12345,
            "RobloxUser",
            0,
        )
        member.add_roles.assert_awaited_once_with(
            role,
            reason="Roblox-Rangverifizierung",
        )
        self.assertEqual(
            client.get_calls,
            ["https://apis.roblox.com/oauth/v1/userinfo"],
        )
        self.assertIn("Roblox Verified", response.body.decode())

    async def test_token_exchange_failure_is_reported_before_account_save(self):
        class FailingResponse:
            async def __aenter__(self):
                return self

            async def __aexit__(self, exc_type, exc, traceback):
                return False

            def raise_for_status(self):
                raise aiohttp.ClientError("upstream unavailable")

        class FailingClient:
            async def __aenter__(self):
                return self

            async def __aexit__(self, exc_type, exc, traceback):
                return False

            def post(self, *args, **kwargs):
                return FailingResponse()

        database = Mock()
        database.ensure_connection = AsyncMock()
        database.consume_oauth_session = AsyncMock(return_value={
            "guild_id": 10,
            "discord_user_id": 20,
            "code_verifier": "verifier",
            "verification_mode": "account",
        })
        database.save_verified_account = AsyncMock()

        with (
            patch.dict("os.environ", {
                "RBX_CLIENT_ID": "client",
                "RBX_SECRET": "secret",
                "RBX_REDIRECT_URI": "https://example.test/callback",
            }),
            patch("src.api.public.roblox.RobloxVerificationDatabase", return_value=database),
            patch("src.api.public.roblox.aiohttp.ClientSession", return_value=FailingClient()),
        ):
            response = await roblox_oauth_callback(
                code="authorization-code",
                state="oauth-state",
                bot=Mock(),
            )

        self.assertIn("Token-Tausch", response.body.decode())
        database.save_verified_account.assert_not_awaited()

    def test_http_failure_message_includes_status_and_next_step(self):
        message = _roblox_failure_message("Token-Tausch", 401)

        self.assertIn("HTTP 401", message)
        self.assertIn("RBX_SECRET", message)


class RobloxDashboardSettingsTests(unittest.IsolatedAsyncioTestCase):
    async def test_account_role_saves_without_group_id(self):
        class FakeRole:
            def __init__(self, role_id, position):
                self.id = role_id
                self.position = position
                self.managed = False

            def is_default(self):
                return False

            def __ge__(self, other):
                return self.position >= other.position

        selected_role = FakeRole(456, 2)
        bot_member = Mock()
        bot_member.guild_permissions.manage_roles = True
        bot_member.top_role = FakeRole(999, 10)
        guild = Mock()
        guild.me = bot_member
        guild.get_role = lambda role_id: selected_role if role_id == selected_role.id else None

        database = Mock()
        database.ensure_connection = AsyncMock()
        database.save_guild_config = AsyncMock()
        body = json.dumps({
            "group_id": "",
            "account_role_id": "456",
            "mappings": [],
        }).encode()

        async def receive():
            return {"type": "http.request", "body": body, "more_body": False}

        request = Request(
            {"type": "http", "method": "PUT", "path": "/", "headers": []},
            receive,
        )
        with (
            patch(
                "src.api.dashboard.roblox_routes.check_guild_perms",
                new=AsyncMock(return_value=(guild, None)),
            ),
            patch(
                "src.api.dashboard.roblox_routes.RobloxVerificationDatabase",
                return_value=database,
            ),
        ):
            result = await update_roblox_settings(
                guild_id=10,
                request=request,
                user={"id": "20"},
                bot=Mock(),
            )

        database.save_guild_config.assert_awaited_once_with(
            10,
            None,
            [],
            account_role_id=456,
        )
        self.assertEqual(result["data"]["account_role_id"], "456")


if __name__ == "__main__":
    unittest.main()
