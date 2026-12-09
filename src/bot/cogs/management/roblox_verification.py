import base64
import hashlib
import logging
import os
import secrets
import time
from urllib.parse import urlencode

import discord
from discord.ext import commands

from mxmariadb import RobloxVerificationDatabase

logger = logging.getLogger(__name__)


def _get_verification_mode(settings: dict) -> str:
    return "group" if settings.get("group_id") else "account"


class RobloxVerificationPanel(discord.ui.View):
    def __init__(self, cog):
        super().__init__(timeout=None)
        self.cog = cog

    @discord.ui.button(
        label="Roblox verifizieren",
        style=discord.ButtonStyle.primary,
        custom_id="managerx_roblox:account",
        emoji="✅",
    )
    async def verify_account(self, button: discord.ui.Button, interaction: discord.Interaction):
        await self.cog.start_verification(interaction)


class RobloxVerification(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.db = RobloxVerificationDatabase()
        self.panel_view: RobloxVerificationPanel | None = None
        self._panel_view_registered = False

    @commands.Cog.listener()
    async def on_ready(self):
        if not self._panel_view_registered:
            self.panel_view = RobloxVerificationPanel(self)
            self.bot.add_view(self.panel_view)
            self._panel_view_registered = True

    async def publish_panel(self, channel: discord.TextChannel):
        embed = discord.Embed(
            title="Roblox-Verifizierung",
            description=(
                "Verknüpfe dein Roblox-Konto sicher mit Discord. Wenn die Server-Administration eine "
                "Roblox-Gruppe eingerichtet hat, werden Gruppenmitgliedschaft und Rang automatisch "
                "mitgeprüft. Andernfalls genügt die Kontoverifizierung."
            ),
            color=discord.Color.from_rgb(239, 68, 68),
        )
        embed.set_footer(text="ManagerX • Roblox OAuth")
        return await channel.send(embed=embed, view=RobloxVerificationPanel(self))

    async def start_verification(self, interaction: discord.Interaction):
        if interaction.guild is None:
            return await interaction.response.send_message(
                "Roblox-Verifizierung ist nur auf einem Server verfügbar.",
                ephemeral=True,
            )

        client_id = os.getenv("RBX_CLIENT_ID")
        client_secret = os.getenv("RBX_SECRET")
        dashboard_url = os.getenv("DASHBOARD_URL", "https://managerx-bot.de").rstrip("/")
        redirect_uri = os.getenv(
            "RBX_REDIRECT_URI",
            f"{dashboard_url}/v1/public/roblox/callback",
        )
        if not client_id or not client_secret:
            logger.error("Roblox OAuth credentials are not configured")
            return await interaction.response.send_message(
                "Die Roblox-Verifizierung ist momentan nicht verfügbar. Bitte kontaktiere die Server-Administration.",
                ephemeral=True,
            )

        try:
            await self.db.ensure_connection()
            settings = await self.db.get_guild_config(interaction.guild.id)
            verification_mode = _get_verification_mode(settings)

            state = secrets.token_urlsafe(32)
            code_verifier = secrets.token_urlsafe(64)
            challenge = base64.urlsafe_b64encode(
                hashlib.sha256(code_verifier.encode("ascii")).digest()
            ).rstrip(b"=").decode("ascii")
            await self.db.create_oauth_session(
                state,
                interaction.guild.id,
                interaction.user.id,
                code_verifier,
                int(time.time()) + 600,
                verification_mode=verification_mode,
            )
        except Exception:
            logger.exception("Could not start Roblox verification for guild %s", interaction.guild.id)
            return await interaction.response.send_message(
                "Die Roblox-Verifizierung konnte gerade nicht gestartet werden. Bitte versuche es später erneut.",
                ephemeral=True,
            )

        params = {
            "client_id": client_id,
            "redirect_uri": redirect_uri,
            "scope": "openid profile",
            "response_type": "code",
            "state": state,
            "code_challenge": challenge,
            "code_challenge_method": "S256",
        }
        authorization_url = (
            "https://apis.roblox.com/oauth/v1/authorize?"
            + urlencode(params)
        )
        embed = discord.Embed(
            title="Roblox-Konto verifizieren",
            description=(
                "Öffne Roblox über die Schaltfläche und bestätige den Zugriff auf dein Profil. "
                + (
                    "Die vom Server eingerichtete Roblox-Gruppe und dein Rang werden zusätzlich geprüft. "
                    if verification_mode == "group"
                    else "Für diesen Server ist keine Gruppe eingerichtet; eine Gruppenmitgliedschaft ist daher nicht erforderlich. "
                )
                + "Der Link ist 10 Minuten gültig und kann nur einmal verwendet werden."
            ),
            color=discord.Color.from_rgb(239, 68, 68),
        )
        view = discord.ui.View(timeout=600)
        view.add_item(
            discord.ui.Button(
                label="Mit Roblox verbinden",
                url=authorization_url,
                style=discord.ButtonStyle.link,
            )
        )
        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)


def setup(bot):
    bot.add_cog(RobloxVerification(bot))
