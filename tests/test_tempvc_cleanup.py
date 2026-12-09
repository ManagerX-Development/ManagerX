import unittest
from unittest.mock import AsyncMock, patch

from src.bot.cogs.guild.tempvc import TempVC


class FakeVoiceChannel:
    def __init__(self, channel_id, members=None):
        self.id = channel_id
        self.members = members or []
        self.delete = AsyncMock()


class TempVCCleanupTests(unittest.IsolatedAsyncioTestCase):
    async def test_empty_non_temp_channel_is_not_deleted(self):
        channel = FakeVoiceChannel(123)
        cog = TempVC.__new__(TempVC)

        with patch("src.bot.cogs.guild.tempvc.db") as database:
            database.is_temp_channel = AsyncMock(return_value=False)
            database.remove_temp_channel = AsyncMock()

            await cog.handle_channel_leave(channel)

        database.is_temp_channel.assert_awaited_once_with(channel.id)
        database.remove_temp_channel.assert_not_awaited()
        channel.delete.assert_not_awaited()

    async def test_empty_registered_temp_channel_is_deleted(self):
        channel = FakeVoiceChannel(456)
        cog = TempVC.__new__(TempVC)

        with patch("src.bot.cogs.guild.tempvc.db") as database:
            database.is_temp_channel = AsyncMock(return_value=True)
            database.remove_temp_channel = AsyncMock()

            await cog.handle_channel_leave(channel)

        database.remove_temp_channel.assert_awaited_once_with(channel.id)
        channel.delete.assert_awaited_once_with(
            reason="Temp channel cleanup - channel empty"
        )


if __name__ == "__main__":
    unittest.main()
