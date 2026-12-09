import unittest
from unittest.mock import Mock, patch

from src.bot.cogs.management.roblox_verification import (
    RobloxVerification,
    RobloxVerificationPanel,
    _get_verification_mode,
)


class RobloxPanelTests(unittest.IsolatedAsyncioTestCase):
    def test_group_check_is_enabled_only_when_group_is_configured(self):
        self.assertEqual(_get_verification_mode({"group_id": None}), "account")
        self.assertEqual(_get_verification_mode({"group_id": 123}), "group")

    def test_cog_load_does_not_create_view_before_event_loop(self):
        bot = Mock()
        with patch("src.bot.cogs.management.roblox_verification.RobloxVerificationDatabase"):
            cog = RobloxVerification(bot)

        self.assertIsNone(cog.panel_view)
        bot.add_view.assert_not_called()

    async def test_persistent_view_is_created_and_registered_when_ready(self):
        bot = Mock()
        with patch("src.bot.cogs.management.roblox_verification.RobloxVerificationDatabase"):
            cog = RobloxVerification(bot)

        await cog.on_ready()

        self.assertIsNotNone(cog.panel_view)
        bot.add_view.assert_called_once_with(cog.panel_view)

    async def test_panel_contains_only_one_verification_button(self):
        panel = RobloxVerificationPanel(Mock())

        self.assertEqual(len(panel.children), 1)
        self.assertEqual(panel.children[0].label, "Roblox verifizieren")


if __name__ == "__main__":
    unittest.main()
