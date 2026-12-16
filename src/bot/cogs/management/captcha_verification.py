import logging
import random

import discord
from discord.ext import commands


logger = logging.getLogger(__name__)


class CaptchaPanelView(discord.ui.View):
    def __init__(self, cog):
        super().__init__(timeout=None)
        self.cog = cog

    @discord.ui.button(
        label="Jetzt verifizieren",
        emoji="✅",
        style=discord.ButtonStyle.primary,
        custom_id="managerx_captcha:verify",
    )
    async def verify(self, button: discord.ui.Button, interaction: discord.Interaction):
        await self.cog.start_challenge(interaction)


class CaptchaAnswerModal(discord.ui.Modal):
    def __init__(self, challenge):
        super().__init__(title="Captcha lösen")
        self.challenge = challenge
        self.answer = discord.ui.InputText(
            label="Ergebnis",
            placeholder="Zahl eingeben",
            min_length=1,
            max_length=3,
        )
        self.add_item(self.answer)

    async def callback(self, interaction: discord.Interaction):
        if interaction.user.id != self.challenge.user_id:
            await interaction.response.send_message("Dieses Captcha gehört einer anderen Person.", ephemeral=True)
            return
        if self.challenge.expired:
            await interaction.response.send_message("Das Captcha ist abgelaufen. Bitte starte es erneut.", ephemeral=True)
            return

        try:
            correct = int(self.answer.value.strip()) == self.challenge.expected
        except ValueError:
            correct = False

        if correct:
            await self.challenge.cog.complete_verification(interaction, self.challenge)
            return

        self.challenge.attempts += 1
        if self.challenge.attempts >= 3:
            self.challenge.expired = True
            for item in self.challenge.children:
                item.disabled = True
            await interaction.response.send_message("Das Captcha war dreimal falsch. Starte die Verifizierung erneut.", ephemeral=True)
            if self.challenge.message:
                await self.challenge.message.edit(content="❌ Captcha abgebrochen. Klicke erneut auf **Jetzt verifizieren**, um neu zu starten.", view=self.challenge)
            return

        await interaction.response.send_message(
            f"Das war leider falsch. Noch {3 - self.challenge.attempts} Versuche.",
            ephemeral=True,
        )


class CaptchaChallengeView(discord.ui.View):
    def __init__(self, cog, user_id: int, first: int, second: int, operation: str, expected: int):
        super().__init__(timeout=180)
        self.cog = cog
        self.user_id = user_id
        self.expected = expected
        self.attempts = 0
        self.expired = False
        self.message = None
        self.prompt = f"{first} {operation} {second} = ?"

    @discord.ui.button(label="Antwort eingeben", emoji="⌨️", style=discord.ButtonStyle.success)
    async def answer(self, button: discord.ui.Button, interaction: discord.Interaction):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("Dieses Captcha gehört einer anderen Person.", ephemeral=True)
            return
        if self.expired:
            await interaction.response.send_message("Das Captcha ist abgelaufen. Bitte starte es erneut.", ephemeral=True)
            return
        await interaction.response.send_modal(CaptchaAnswerModal(self))

    async def on_timeout(self):
        self.expired = True
        for item in self.children:
            item.disabled = True
        if self.message:
            try:
                await self.message.edit(content="⌛ Captcha abgelaufen. Klicke erneut auf **Jetzt verifizieren**, um neu zu starten.", view=self)
            except discord.HTTPException:
                pass


class CaptchaVerification(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self._panel_registered = False

    @commands.Cog.listener()
    async def on_ready(self):
        if not self._panel_registered:
            self.bot.add_view(CaptchaPanelView(self))
            self._panel_registered = True

    async def _settings(self, guild_id: int):
        if not hasattr(self.bot, "settings_db"):
            return {}
        return await self.bot.settings_db.get_captcha_verification_settings(guild_id)

    async def publish_panel(self, channel: discord.abc.Messageable):
        embed = discord.Embed(
            title="Server-Verifizierung",
            description=(
                "Bestätige kurz, dass du kein automatisiertes Konto bist. "
                "Nach dem Captcha erhältst du Zugriff auf den Server."
            ),
            color=discord.Color.from_rgb(59, 130, 246),
        )
        embed.set_footer(text="ManagerX • Captcha-Verifizierung")
        return await channel.send(embed=embed, view=CaptchaPanelView(self))

    async def start_challenge(self, interaction: discord.Interaction):
        if interaction.guild is None or not isinstance(interaction.user, discord.Member):
            await interaction.response.send_message("Die Verifizierung ist nur auf einem Server verfügbar.", ephemeral=True)
            return
        try:
            settings = await self._settings(interaction.guild.id)
        except Exception:
            logger.exception("Could not load captcha verification settings for guild %s", interaction.guild.id)
            await interaction.response.send_message("Die Verifizierung ist gerade nicht verfügbar. Bitte versuche es später erneut.", ephemeral=True)
            return
        if not settings.get("enabled") or not settings.get("verified_role_id"):
            await interaction.response.send_message("Die Verifizierung ist auf diesem Server momentan nicht eingerichtet.", ephemeral=True)
            return

        if interaction.user.id == interaction.guild.owner_id:
            await interaction.response.send_message("Als Serverinhaber bist du bereits verifiziert.", ephemeral=True)
            return

        first = random.randint(2, 10)
        second = random.randint(2, 10)
        operation = random.choice(("+", "×"))
        expected = first + second if operation == "+" else first * second
        view = CaptchaChallengeView(self, interaction.user.id, first, second, operation, expected)
        await interaction.response.send_message(
            f"Löse das Captcha: **{view.prompt}**",
            view=view,
            ephemeral=True,
        )
        view.message = await interaction.original_response()

    async def complete_verification(self, interaction: discord.Interaction, challenge: CaptchaChallengeView):
        guild = interaction.guild
        member = interaction.user
        if guild is None or not isinstance(member, discord.Member):
            await interaction.response.send_message("Die Verifizierung ist nur auf einem Server verfügbar.", ephemeral=True)
            return

        try:
            settings = await self._settings(guild.id)
            if not settings.get("enabled"):
                await interaction.response.send_message("Die Verifizierung wurde gerade deaktiviert.", ephemeral=True)
                return
            verified_role_id = settings.get("verified_role_id")
            verified_role = guild.get_role(int(verified_role_id)) if verified_role_id else None
            if verified_role is None:
                await interaction.response.send_message("Die Verifizierungsrolle ist nicht mehr verfügbar. Bitte melde dich beim Serverteam.", ephemeral=True)
                return
            if verified_role in member.roles:
                await interaction.response.send_message("Du bist bereits verifiziert.", ephemeral=True)
                challenge.expired = True
                for item in challenge.children:
                    item.disabled = True
                if challenge.message:
                    await challenge.message.edit(content="✅ Du bist bereits verifiziert.", view=challenge)
                return

            await member.add_roles(verified_role, reason="ManagerX Captcha-Verifizierung abgeschlossen")
            pending_role_id = settings.get("pending_role_id")
            pending_role = guild.get_role(int(pending_role_id)) if pending_role_id else None
            if pending_role and pending_role in member.roles:
                try:
                    await member.remove_roles(pending_role, reason="ManagerX Captcha-Verifizierung abgeschlossen")
                except discord.HTTPException:
                    logger.warning("Could not remove pending role from member %s in guild %s", member.id, guild.id)
        except discord.Forbidden:
            await interaction.response.send_message("Der Bot kann die Verifizierungsrolle nicht vergeben. Bitte informiere das Serverteam.", ephemeral=True)
            return
        except discord.HTTPException:
            logger.exception("Could not assign captcha verification role in guild %s", guild.id)
            await interaction.response.send_message("Die Rolle konnte gerade nicht vergeben werden. Bitte versuche es erneut.", ephemeral=True)
            return

        challenge.expired = True
        for item in challenge.children:
            item.disabled = True
        await interaction.response.send_message("✅ Captcha bestanden! Du bist jetzt verifiziert.", ephemeral=True)
        if challenge.message:
            await challenge.message.edit(content="✅ Verifizierung abgeschlossen.", view=challenge)

    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member):
        try:
            settings = await self._settings(member.guild.id)
            if not settings.get("enabled") or not settings.get("pending_role_id"):
                return
            pending_role = member.guild.get_role(int(settings["pending_role_id"]))
            bot_member = member.guild.me
            if not pending_role or pending_role.managed or not bot_member or pending_role >= bot_member.top_role:
                return
            if not bot_member.guild_permissions.manage_roles:
                return
            await member.add_roles(pending_role, reason="ManagerX: Verifizierung ausstehend")
        except discord.HTTPException:
            logger.exception("Could not assign pending verification role to member %s", member.id)
        except Exception:
            logger.exception("Could not load verification settings for guild %s", member.guild.id)


def setup(bot):
    bot.add_cog(CaptchaVerification(bot))
