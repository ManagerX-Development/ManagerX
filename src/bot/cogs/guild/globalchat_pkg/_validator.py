import discord
import re
import unicodedata
from typing import Tuple, Dict
from mxmariadb import GlobalChatDatabase
from ._config import GlobalChatConfig
from ._media import MediaHandler

# Shared database instance for the validator
db = GlobalChatDatabase()

class MessageValidator:
    def __init__(self, config: GlobalChatConfig):
        self.config = config
        self.media_handler = MediaHandler(config)
        self._compile_patterns()

    def _compile_patterns(self):
        self.invite_pattern = re.compile(self.config.DISCORD_INVITE_PATTERN)
        self.blocked_patterns = [
            self._compile_keyword_pattern(keyword)
            for keyword in self.config.BLOCKED_KEYWORDS
        ]

    @staticmethod
    def _compile_keyword_pattern(keyword: str) -> re.Pattern:
        parts = [
            r"[\W_]*".join(re.escape(character) for character in part)
            for part in keyword.casefold().split()
        ]
        return re.compile(r"(?<!\w)" + r"[\W_]+".join(parts) + r"(?!\w)")

    @staticmethod
    def _normalize_content(content: str) -> str:
        content = unicodedata.normalize("NFKC", content).casefold()
        content = content.translate(str.maketrans({
            "0": "o",
            "1": "i",
            "3": "e",
            "4": "a",
            "5": "s",
            "7": "t",
            "@": "a",
            "$": "s",
        }))
        return content

    async def validate_message(self, message: discord.Message, settings: Dict) -> Tuple[bool, str]:
        if message.author.bot:
            return False, "Bot-Nachricht"

        if await db.is_blacklisted('user', message.author.id):
            return False, "User auf Blacklist"
        if await db.is_blacklisted('guild', message.guild.id):
            return False, "Guild auf Blacklist"

        if not message.content and not message.attachments and not message.stickers:
            return False, "Leere Nachricht"

        if message.content:
            content_length = len(message.content.strip())
            if content_length < self.config.MIN_MESSAGE_LENGTH and not message.attachments and not message.stickers:
                return False, "Zu kurze Nachricht"
            max_length = settings.get('max_message_length', self.config.DEFAULT_MAX_MESSAGE_LENGTH)
            if content_length > max_length:
                return False, f"Nachricht zu lang (max. {max_length} Zeichen)"

        if message.attachments:
            valid, reason, _ = self.media_handler.validate_attachments(message.attachments)
            if not valid:
                return False, f"Ungültige Anhänge: {reason}"

        is_filtered, filter_reason = self.check_filtered_content(message.content)
        if is_filtered:
            return False, f"Gefilterte Inhalte: {filter_reason}"

        if self.check_blocked_content(message.content):
            return False, "Gefilterte Inhalte: unzulässige Begriffe"

        return True, "OK"

    def check_filtered_content(self, content: str) -> Tuple[bool, str]:
        if not content:
            return False, ""
        normalized = self._normalize_content(content)
        if self.invite_pattern.search(normalized):
            return True, "Discord Invite"
        return False, ""

    def check_blocked_content(self, content: str) -> bool:
        if not content:
            return False
        normalized = self._normalize_content(content)
        return any(pattern.search(normalized) for pattern in self.blocked_patterns)

    def clean_content(self, content: str) -> str:
        if not content:
            return ""
        content = content.replace('@everyone', '＠everyone').replace('@here', '＠here')
        content = re.sub(r'<@&(\d+)>', r'＠role', content)
        return content
