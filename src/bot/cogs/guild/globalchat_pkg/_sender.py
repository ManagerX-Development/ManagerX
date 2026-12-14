import discord
import asyncio
import io
import aiohttp
import logging
import hashlib
from typing import List, Tuple, Optional
from mxmariadb import GlobalChatDatabase
from ._config import GlobalChatConfig
from ._embeds import EmbedBuilder

logger = logging.getLogger(__name__)
db = GlobalChatDatabase()

class GlobalChatSender:
    def __init__(self, bot, config: GlobalChatConfig, embed_builder: EmbedBuilder):
        self.bot = bot
        self.config = config
        self.embed_builder = embed_builder
        self._cached_channels: Optional[List[int]] = None
        self._network_webhooks = {}

    async def _get_all_active_channels(self) -> List[int]:
        if self._cached_channels is None:
            self._cached_channels = await self._fetch_all_channels()
        return self._cached_channels

    async def _fetch_all_channels(self) -> List[int]:
        try:
            return await db.get_all_channels()
        except Exception as e:
            logger.error(f"❌ Fehler beim Abrufen aller Channel-IDs: {e}", exc_info=True)
            return []

    async def _send_to_channel(self, channel_id: int, embed: discord.Embed, attachment_bytes: List[Tuple[str, bytes]]) -> bool:
        try:
            channel = self.bot.get_channel(channel_id)
            if not channel:
                try:
                    channel = await self.bot.fetch_channel(channel_id)
                except Exception:
                    logger.warning(f"⚠️ Channel {channel_id} konnte nicht abgerufen werden.")
                    return False

            is_nsfw = getattr(channel, "is_nsfw", None)
            if callable(is_nsfw) and is_nsfw():
                logger.debug("GlobalChat-Zielkanal %s ist NSFW-markiert; Nachricht wird nicht gesendet.", channel_id)
                return False

            if hasattr(channel, 'guild') and channel.guild:
                perms = channel.permissions_for(channel.guild.me)
                if not perms.send_messages or not perms.embed_links:
                    logger.warning(f"⚠️ Keine Permissions in {channel_id} ({channel.guild.name})")
                    return False

            files = []
            if attachment_bytes:
                for filename, data in attachment_bytes:
                    try:
                        files.append(discord.File(io.BytesIO(data), filename=filename))
                    except Exception as e:
                        logger.warning(f"⚠️ Error creating file {filename}: {e}")

            max_retries = 3
            for attempt in range(max_retries):
                try:
                    if files:
                        await channel.send(embed=embed, files=files)
                    else:
                        await channel.send(embed=embed)
                    return True
                except (ConnectionResetError, aiohttp.ClientConnectorError, asyncio.TimeoutError) as e:
                    logger.warning(f"❌ Sendefehler (Retry {attempt+1}/{max_retries}) in {channel_id}: {e}")
                    await asyncio.sleep(1 + attempt * 2)
                except discord.Forbidden:
                    logger.warning(f"❌ Bot hat Senderechte in {channel_id} verloren.")
                    if self._cached_channels and channel_id in self._cached_channels:
                        self._cached_channels.remove(channel_id)
                    return False
                except Exception as e:
                    logger.error(f"❌ Unerwarteter Sendefehler in {channel_id}: {e}")
                    return False

            logger.error(f"❌ Senden nach {max_retries} Retries in {channel_id} fehlgeschlagen.")
            return False
        except Exception as e:
            logger.error(f"❌ Generischer Fehler im _send_to_channel: {e}", exc_info=True)
            return False

    async def send_global_message(self, message: discord.Message, attachment_data: List[Tuple[str, bytes, str]] = None) -> Tuple[int, int]:
        settings = await db.get_guild_settings(message.guild.id)
        embed, files_to_upload = await self.embed_builder.create_message_embed(message, settings, attachment_data)
        active_channels = await self._get_all_active_channels()
        successful_sends, failed_sends = 0, 0

        # Batching (split into groups of 10 to reduce lag)
        batch_size = 10
        for i in range(0, len(active_channels), batch_size):
            current_batch = active_channels[i:i + batch_size]
            task_list = [self._send_to_channel(channel_id, embed, files_to_upload) for channel_id in current_batch]
            results = await asyncio.gather(*task_list, return_exceptions=True)
            
            for result in results:
                if result is True:
                    successful_sends += 1
                else:
                    failed_sends += 1
            
            await asyncio.sleep(0.1) # Prevents hitting rate limits too hard

        return successful_sends, failed_sends

    async def send_global_broadcast_message(self, embed: discord.Embed) -> Tuple[int, int]:
        active_channels = await self._get_all_active_channels()
        successful_sends, failed_sends = 0, 0
        task_list = [self._send_to_channel(channel_id, embed, []) for channel_id in active_channels]
        results = await asyncio.gather(*task_list, return_exceptions=True)
        for result in results:
            if result is True:
                successful_sends += 1
            else:
                failed_sends += 1
        return successful_sends, failed_sends

    @staticmethod
    def network_key_hash(network_key: str) -> str:
        return hashlib.sha256(network_key.strip().encode("utf-8")).hexdigest()

    async def _get_network_webhook(self, channel):
        webhook = self._network_webhooks.get(channel.id)
        if webhook:
            return webhook
        for existing in await channel.webhooks():
            if existing.user and self.bot.user and existing.user.id == self.bot.user.id and existing.name == "ManagerX Netzwerkchat":
                self._network_webhooks[channel.id] = existing
                return existing
        webhook = await channel.create_webhook(
            name="ManagerX Netzwerkchat",
            reason="Nachrichten im privaten ManagerX Netzwerkchat",
        )
        self._network_webhooks[channel.id] = webhook
        return webhook

    async def _send_network_message(self, channel_id: int, content: str, username: str, avatar_url: str, attachment_bytes):
        try:
            channel = self.bot.get_channel(channel_id) or await self.bot.fetch_channel(channel_id)
            if channel.is_nsfw():
                return False
            perms = channel.permissions_for(channel.guild.me)
            if not perms.send_messages or not perms.attach_files or not perms.manage_webhooks:
                return False
            webhook = await self._get_network_webhook(channel)
            files = [discord.File(io.BytesIO(data), filename=filename) for filename, data in attachment_bytes]
            await webhook.send(
                content=content[:2000],
                username=username[:80],
                avatar_url=avatar_url,
                files=files or None,
                allowed_mentions=discord.AllowedMentions.none(),
            )
            return True
        except Exception as e:
            logger.warning("NetworkChat-Nachricht konnte nicht nach %s gesendet werden: %s", channel_id, e)
            return False

    async def send_network_message(self, message: discord.Message, network_key_hash: str, attachment_data=None):
        _, files_to_upload = await self.embed_builder.create_message_embed(
            message, await db.get_guild_settings(message.guild.id), attachment_data
        )
        text = self.embed_builder._clean_content(message.content)
        if not text and (attachment_data or message.attachments or message.stickers):
            text = "📎 Medien-Nachricht"
        content = f" {text[:1800]}\n\n-# — {message.guild.name}" if text else f"-# — {message.guild.name}"
        destinations = await db.get_networkchat_channels(network_key_hash)
        results = await asyncio.gather(*[
            self._send_network_message(
                channel_id, content, message.author.display_name,
                message.author.display_avatar.url, files_to_upload,
            )
            for channel_id in destinations
        ], return_exceptions=True)
        return sum(result is True for result in results), sum(result is not True for result in results)
