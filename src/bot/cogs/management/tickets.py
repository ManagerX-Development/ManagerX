import io
import json
import logging
import re
import asyncio
from datetime import datetime, timedelta
from urllib.parse import urljoin

import discord
import ezcord
from discord.ext import tasks

from mxmariadb import TicketDatabase
from src.bot.core.config import BotConfig


logger = logging.getLogger(__name__)


class TicketPanelView(discord.ui.View):
    """Panel mit Kategorie-Dropdown (persistent)."""

    def __init__(self, cog, categories=None):
        super().__init__(timeout=None)
        self.cog = cog

        if categories:
            options = [
                discord.SelectOption(
                    label=category["name"][:100],
                    value=str(category["id"]),
                    description=(category["description"] or "")[:100] or None,
                )
                for category in categories[:25]
            ]
        else:
            # Platzhalter für die persistente Registrierung beim Start
            options = [discord.SelectOption(label="Kategorien", value="0")]

        select = discord.ui.Select(
            placeholder="Wähle eine Kategorie ...",
            min_values=1,
            max_values=1,
            options=options,
            custom_id="managerx_tickets:category",
        )
        select.callback = self.select_category
        self.add_item(select)

    async def _reset_panel(self, interaction: discord.Interaction):
        """Setzt die Auswahl im Panel zurück und aktualisiert die Optionen."""
        try:
            categories = await self.cog.db.get_categories(interaction.guild.id)
            if categories and interaction.message is not None:
                await interaction.message.edit(view=TicketPanelView(self.cog, categories))
        except Exception:
            logger.warning("Ticket-Panel konnte nicht zurückgesetzt werden.", exc_info=True)

    async def select_category(self, interaction: discord.Interaction):
        if interaction.guild is None:
            return await interaction.response.send_message(
                "Tickets können nur auf einem Server erstellt werden.",
                ephemeral=True,
            )

        try:
            category_id = int(interaction.data["values"][0])
            categories = await self.cog.db.get_categories(interaction.guild.id)
        except Exception:
            logger.exception("Ticket-Kategorien konnten nicht geladen werden.")
            return await interaction.response.send_message(
                "Die Ticket-Kategorien konnten gerade nicht geladen werden.",
                ephemeral=True,
            )

        category = next(
            (item for item in categories if int(item["id"]) == category_id),
            None,
        )
        if category is None:
            await interaction.response.send_message(
                "Diese Ticket-Kategorie ist nicht mehr verfügbar.",
                ephemeral=True,
            )
            await self._reset_panel(interaction)
            return

        try:
            questions = json.loads(category["questions"])
        except (TypeError, json.JSONDecodeError):
            logger.exception("Ungültige Fragen für Ticket-Kategorie %s.", category_id)
            await interaction.response.send_message(
                "Die Fragen dieser Kategorie konnten nicht geladen werden.",
                ephemeral=True,
            )
            await self._reset_panel(interaction)
            return

        if questions:
            await interaction.response.send_modal(
                TicketIntakeModal(self.cog, category, questions)
            )
            await self._reset_panel(interaction)
            return

        await interaction.response.defer(ephemeral=True)
        await self._reset_panel(interaction)
        await self.cog.open_ticket(interaction, category, [])


class TicketIntakeModal(discord.ui.Modal):
    def __init__(self, cog, category, questions):
        super().__init__(title=f"Ticket: {category['name'][:35]}")
        self.cog = cog
        self.category = category
        self.questions = questions[:5]
        self.inputs = []

        for question in self.questions:
            text_input = discord.ui.InputText(
                label=question[:45],
                style=discord.InputTextStyle.paragraph,
                required=True,
                max_length=1000,
            )
            self.inputs.append(text_input)
            self.add_item(text_input)

    async def callback(self, interaction: discord.Interaction):
        answers = [
            (question, text_input.value.strip())
            for question, text_input in zip(self.questions, self.inputs)
        ]
        await interaction.response.defer(ephemeral=True)
        await self.cog.open_ticket(interaction, self.category, answers)


class TicketCloseModal(discord.ui.Modal):
    def __init__(self, cog):
        super().__init__(title="Ticket schließen")
        self.cog = cog
        self.reason_input = discord.ui.InputText(
            label="Schließgrund (optional)",
            style=discord.InputTextStyle.paragraph,
            required=False,
            max_length=500,
        )
        self.add_item(self.reason_input)

    async def callback(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        await self.cog.close_ticket(interaction, (self.reason_input.value or "").strip())


class TicketActionsView(discord.ui.View):
    def __init__(self, cog):
        super().__init__(timeout=None)
        self.cog = cog

    @discord.ui.button(
        label="Übernehmen",
        style=discord.ButtonStyle.primary,
        emoji="🙋",
        custom_id="managerx_tickets:claim",
    )
    async def claim_ticket(self, button: discord.ui.Button, interaction: discord.Interaction):
        await self.cog.claim_ticket(interaction)

    @discord.ui.button(
        label="Freigeben",
        style=discord.ButtonStyle.secondary,
        emoji="↩️",
        custom_id="managerx_tickets:unclaim",
    )
    async def unclaim_ticket(self, button: discord.ui.Button, interaction: discord.Interaction):
        await self.cog.unclaim_ticket(interaction)

    @discord.ui.button(
        label="Schließen",
        style=discord.ButtonStyle.secondary,
        emoji="🔒",
        custom_id="managerx_tickets:close",
    )
    async def close_ticket(self, button: discord.ui.Button, interaction: discord.Interaction):
        await interaction.response.send_modal(TicketCloseModal(self.cog))

    @discord.ui.button(
        label="Wieder öffnen",
        style=discord.ButtonStyle.success,
        emoji="🔓",
        custom_id="managerx_tickets:reopen",
    )
    async def reopen_ticket(self, button: discord.ui.Button, interaction: discord.Interaction):
        await self.cog.reopen_ticket(interaction)

    @discord.ui.button(
        label="Ticket löschen",
        style=discord.ButtonStyle.danger,
        emoji="🗑️",
        custom_id="managerx_tickets:delete",
    )
    async def delete_ticket(self, button: discord.ui.Button, interaction: discord.Interaction):
        await self.cog.delete_ticket(interaction)


class TicketSystem(ezcord.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.db = TicketDatabase()
        self._views_registered = False
        self._open_locks = {}
        self._ticket_channel_ids = set()

    tickets = discord.SlashCommandGroup("tickets", "Verwalte das Ticket-System")

    @ezcord.Cog.listener()
    async def on_ready(self):
        await self.db.ensure_connection()
        self._ticket_channel_ids = await self.db.list_ticket_channels()
        if not self._views_registered:
            self.bot.add_view(TicketPanelView(self))
            self.bot.add_view(TicketActionsView(self))
            self._views_registered = True
        if not self.reminder_loop.is_running():
            self.reminder_loop.start()

    @ezcord.Cog.listener()
    async def on_message(self, message: discord.Message):
        if (
            message.guild is None
            or message.author.bot
            or message.channel.id not in self._ticket_channel_ids
        ):
            return
        try:
            await self.db.update_ticket_activity(message.channel.id)
        except Exception:
            logger.exception(
                "Ticket-Aktivität für Kanal %s konnte nicht aktualisiert werden.",
                message.channel.id,
            )

    @tasks.loop(minutes=15)
    async def reminder_loop(self):
        now = datetime.now()
        try:
            candidates = await self.db.get_reminder_candidates()
        except Exception:
            logger.exception("Ticket-Erinnerungen konnten nicht geladen werden.")
            return
        for ticket in candidates:
            try:
                last_activity = self._as_datetime(ticket["last_activity"])
                last_reminded = (
                    self._as_datetime(ticket["last_reminded_at"])
                    if ticket["last_reminded_at"] is not None
                    else None
                )
                if last_activity is None or now - last_activity < timedelta(
                    hours=int(ticket["reminder_after_hours"])
                ):
                    continue
                if last_reminded is not None and last_reminded >= last_activity:
                    continue

                channel = self.bot.get_channel(int(ticket["channel_id"]))
                if not isinstance(channel, discord.TextChannel):
                    continue
                await channel.send(
                    f"<@&{ticket['support_role_id']}> <@{ticket['owner_id']}> "
                    "Dieses Ticket wartet noch auf eine Antwort. Bitte prüft den aktuellen Stand.",
                    allowed_mentions=discord.AllowedMentions(users=True, roles=True),
                )
                await self.db.mark_ticket_reminded(channel.id)
            except Exception:
                logger.exception(
                    "Ticket-Erinnerung für Kanal %s konnte nicht verarbeitet werden.",
                    ticket.get("channel_id"),
                )

    @reminder_loop.before_loop
    async def before_reminder_loop(self):
        await self.bot.wait_until_ready()

    @staticmethod
    def _as_datetime(value):
        if isinstance(value, datetime):
            return value.replace(tzinfo=None)
        if isinstance(value, str):
            try:
                return datetime.fromisoformat(value).replace(tzinfo=None)
            except ValueError:
                logger.warning("Ungültiger Ticket-Zeitstempel: %s", value)
        return None

    async def _require_manager(self, ctx) -> bool:
        if ctx.guild is None:
            await ctx.respond("Dieser Befehl funktioniert nur auf einem Server.", ephemeral=True)
            return False
        if not ctx.author.guild_permissions.manage_guild:
            await ctx.respond(
                "Du benötigst die Berechtigung **Server verwalten**.",
                ephemeral=True,
            )
            return False
        return True

    @staticmethod
    def _is_staff(member, settings) -> bool:
        return (
            member.guild_permissions.manage_guild
            or (
                settings is not None
                and any(
                    role.id == int(settings["support_role_id"])
                    for role in member.roles
                )
            )
        )

    async def _get_context_ticket(self, ctx, staff_only=False):
        if ctx.guild is None:
            await ctx.respond("Dieser Befehl funktioniert nur auf einem Server.", ephemeral=True)
            return None
        ticket = await self.db.get_ticket(ctx.channel.id)
        if ticket is None or int(ticket["guild_id"]) != ctx.guild.id:
            await ctx.respond("Dieser Befehl funktioniert nur in einem Ticket-Kanal.", ephemeral=True)
            return None
        settings = await self.db.get_settings(ctx.guild.id)
        is_staff = self._is_staff(ctx.author, settings)
        is_owner = int(ticket["owner_id"]) == ctx.author.id
        if not is_staff and not (not staff_only and is_owner):
            await ctx.respond("Du hast keine Berechtigung für diese Ticket-Aktion.", ephemeral=True)
            return None
        return ticket, settings, is_staff, is_owner

    async def _require_ticket_staff(self, ctx) -> bool:
        if ctx.guild is None:
            await ctx.respond("Dieser Befehl funktioniert nur auf einem Server.", ephemeral=True)
            return False
        settings = await self.db.get_settings(ctx.guild.id)
        if not self._is_staff(ctx.author, settings):
            await ctx.respond("Du benötigst die Support-Rolle oder **Server verwalten**.", ephemeral=True)
            return False
        return True

    async def _record_event(self, guild_id, channel_id, actor_id, event_type, details=None):
        try:
            await self.db.add_ticket_event(
                guild_id,
                channel_id,
                actor_id,
                event_type,
                details,
            )
        except Exception:
            logger.exception(
                "Ticket-Ereignis %s für Kanal %s konnte nicht gespeichert werden.",
                event_type,
                channel_id,
            )

    @tickets.command(name="setup", description="Richtet Kategorie, Team und Ticket-Logs ein.")
    async def setup_tickets(
        self,
        ctx: discord.ApplicationContext,
        parent_category: discord.Option(
            discord.CategoryChannel,
            "Kategorie, in der private Ticket-Kanäle erstellt werden",
        ),
        support_role: discord.Option(discord.Role, "Rolle des Support-Teams"),
        log_channel: discord.Option(discord.TextChannel, "Kanal für Logs und Transkripte"),
        max_open_per_user: discord.Option(
            int,
            "Maximal offene Tickets pro Nutzer (1 bis 10)",
            min_value=1,
            max_value=10,
            default=1,
        ),
        reminder_after_hours: discord.Option(
            int,
            "Support-Erinnerung nach Inaktivität; 0 deaktiviert sie (0 bis 168)",
            min_value=0,
            max_value=168,
            default=0,
        ),
    ):
        if not await self._require_manager(ctx):
            return
        await self.db.set_settings(
            ctx.guild.id,
            parent_category.id,
            support_role.id,
            log_channel.id,
            max_open_per_user,
            reminder_after_hours,
        )
        reminder_label = (
            f"{reminder_after_hours} Std."
            if reminder_after_hours
            else "deaktiviert"
        )
        await ctx.respond(
            "✅ Ticket-System eingerichtet.\n"
            f"• Ticket-Kategorie: {parent_category.name}\n"
            f"• Support-Team: {support_role.mention}\n"
            f"• Logs: {log_channel.mention}\n"
            f"• Offene Tickets pro Nutzer: {max_open_per_user}\n"
            f"• Erinnerungen nach Inaktivität: {reminder_label}",
            ephemeral=True,
        )

    @tickets.command(name="add-category", description="Fügt eine Ticket-Kategorie mit optionalen Fragen hinzu.")
    async def add_category(
        self,
        ctx: discord.ApplicationContext,
        name: discord.Option(str, "Name der Kategorie"),
        description: discord.Option(str, "Kurze Beschreibung für das Auswahlmenü"),
        questions: discord.Option(
            str,
            "Optionale Fragen, jeweils eine pro Zeile (maximal 5)",
            required=False,
            default=None,
        ),
    ):
        if not await self._require_manager(ctx):
            return
        if not 1 <= len(name.strip()) <= 80:
            return await ctx.respond("Der Kategoriename muss 1 bis 80 Zeichen lang sein.", ephemeral=True)
        if len(description.strip()) > 1000:
            return await ctx.respond("Die Beschreibung darf höchstens 1000 Zeichen lang sein.", ephemeral=True)

        question_list = [line.strip() for line in (questions or "").splitlines() if line.strip()]
        if len(question_list) > 5:
            return await ctx.respond("Pro Kategorie sind höchstens 5 Fragen möglich.", ephemeral=True)
        if any(len(question) > 45 for question in question_list):
            return await ctx.respond("Jede Frage darf höchstens 45 Zeichen lang sein.", ephemeral=True)

        categories = await self.db.get_categories(ctx.guild.id)
        if len(categories) >= 25:
            return await ctx.respond("Es können höchstens 25 Ticket-Kategorien eingerichtet werden.", ephemeral=True)
        if any(category["name"].casefold() == name.strip().casefold() for category in categories):
            return await ctx.respond("Diese Ticket-Kategorie existiert bereits.", ephemeral=True)

        try:
            await self.db.add_category(
                ctx.guild.id,
                name.strip(),
                description.strip(),
                json.dumps(question_list, ensure_ascii=False),
            )
        except Exception:
            logger.exception("Ticket-Kategorie konnte nicht gespeichert werden.")
            return await ctx.respond("Die Kategorie konnte nicht gespeichert werden.", ephemeral=True)

        await ctx.respond(
            f"✅ Ticket-Kategorie **{name.strip()}** wurde hinzugefügt.\n"
            "Poste das Panel mit `/tickets panel` neu, damit sie im Dropdown erscheint.",
            ephemeral=True,
        )

    @tickets.command(name="remove-category", description="Deaktiviert eine Ticket-Kategorie anhand ihres Namens.")
    async def remove_category(
        self,
        ctx: discord.ApplicationContext,
        name: discord.Option(str, "Name der Kategorie"),
    ):
        if not await self._require_manager(ctx):
            return
        categories = await self.db.get_categories(ctx.guild.id)
        category = next(
            (item for item in categories if item["name"].casefold() == name.strip().casefold()),
            None,
        )
        if category is None:
            return await ctx.respond("Diese Ticket-Kategorie wurde nicht gefunden.", ephemeral=True)
        await self.db.remove_category(ctx.guild.id, int(category["id"]))
        await ctx.respond(f"✅ Ticket-Kategorie **{category['name']}** wurde deaktiviert.", ephemeral=True)

    @tickets.command(name="categories", description="Zeigt die eingerichteten Ticket-Kategorien.")
    async def list_categories(self, ctx: discord.ApplicationContext):
        if not await self._require_manager(ctx):
            return
        categories = await self.db.get_categories(ctx.guild.id)
        if not categories:
            return await ctx.respond("Es sind noch keine Ticket-Kategorien eingerichtet.", ephemeral=True)
        embed = discord.Embed(title="🎫 Ticket-Kategorien", color=discord.Color.blurple())
        for category in categories:
            try:
                question_count = len(json.loads(category["questions"]))
            except (TypeError, json.JSONDecodeError):
                question_count = 0
                logger.exception("Ungültige Fragen für Ticket-Kategorie %s.", category["id"])
            embed.add_field(
                name=category["name"][:256],
                value=f"{category['description'][:150]}\nFragen: {question_count}",
                inline=False,
            )
        await ctx.respond(embed=embed, ephemeral=True)

    @tickets.command(name="list", description="Zeigt offene oder geschlossene Tickets des Servers.")
    async def list_tickets(
        self,
        ctx: discord.ApplicationContext,
        status: discord.Option(
            str,
            "Welche Tickets angezeigt werden sollen",
            choices=["open", "closed", "all"],
            default="open",
        ),
    ):
        if not await self._require_ticket_staff(ctx):
            return
        rows = await self.db.get_tickets(
            ctx.guild.id,
            None if status == "all" else status,
            limit=25,
        )
        if not rows:
            return await ctx.respond("Keine Tickets für diese Auswahl gefunden.", ephemeral=True)

        embed = discord.Embed(
            title="🎫 Ticket-Übersicht",
            description=f"Anzeige: **{status}** · maximal 25 Einträge",
            color=discord.Color.blurple(),
        )
        priority_labels = {
            "low": "🟢 Niedrig",
            "normal": "🔵 Normal",
            "high": "🟠 Hoch",
            "urgent": "🔴 Dringend",
        }
        for ticket in rows:
            channel = self.bot.get_channel(int(ticket["channel_id"]))
            channel_label = channel.mention if channel else f"`{ticket['channel_id']}` (nicht gefunden)"
            assignee = (
                f"<@{ticket['assigned_to']}>"
                if ticket["assigned_to"] is not None
                else "Nicht übernommen"
            )
            activity = self._as_datetime(ticket["last_activity"])
            activity_label = (
                f"<t:{int(activity.timestamp())}:R>" if activity else "unbekannt"
            )
            embed.add_field(
                name=f"#{ticket['id']} · {priority_labels.get(ticket['priority'], ticket['priority'])}",
                value=(
                    f"{channel_label} · **{ticket['category_name'] or 'Kategorie entfernt'}**\n"
                    f"Ersteller: <@{ticket['owner_id']}> · Bearbeiter: {assignee}\n"
                    f"Status: **{ticket['status']}** · Aktivität: {activity_label}"
                ),
                inline=False,
            )
        await ctx.respond(embed=embed, ephemeral=True)

    @tickets.command(name="priority", description="Setzt die Priorität des aktuellen Tickets.")
    async def set_priority(
        self,
        ctx: discord.ApplicationContext,
        priority: discord.Option(
            str,
            "Neue Priorität",
            choices=["Niedrig", "Normal", "Hoch", "Dringend"],
        ),
    ):
        authorized = await self._get_context_ticket(ctx, staff_only=True)
        if authorized is None:
            return
        ticket, _, _, _ = authorized
        if ticket["status"] != "open":
            return await ctx.respond("Die Priorität kann nur bei offenen Tickets geändert werden.", ephemeral=True)
        priority_value = {
            "Niedrig": "low",
            "Normal": "normal",
            "Hoch": "high",
            "Dringend": "urgent",
        }[priority]
        if not await self.db.set_priority(ctx.channel.id, priority_value):
            return await ctx.respond("Die Ticket-Priorität konnte nicht aktualisiert werden.", ephemeral=True)
        await self._record_event(
            ctx.guild.id,
            ctx.channel.id,
            ctx.author.id,
            "priority",
            priority_value,
        )
        await ctx.channel.send(
            f"📌 Ticket-Priorität wurde auf **{priority}** gesetzt.",
            allowed_mentions=discord.AllowedMentions.none(),
        )
        await ctx.respond("✅ Priorität aktualisiert.", ephemeral=True)

    @tickets.command(name="add-user", description="Fügt ein Mitglied zum aktuellen Ticket hinzu.")
    async def add_ticket_user(
        self,
        ctx: discord.ApplicationContext,
        member: discord.Option(discord.Member, "Mitglied, das Zugriff erhalten soll"),
    ):
        authorized = await self._get_context_ticket(ctx)
        if authorized is None:
            return
        ticket, settings, _, _ = authorized
        if ticket["status"] != "open":
            return await ctx.respond("Teilnehmer können nur offenen Tickets hinzugefügt werden.", ephemeral=True)
        support_role_id = int(settings["support_role_id"])
        if member.id == int(ticket["owner_id"]) or any(
            role.id == support_role_id for role in member.roles
        ):
            return await ctx.respond("Dieses Mitglied hat bereits Ticket-Zugriff.", ephemeral=True)
        participants = await self.db.get_participants(ctx.channel.id)
        if member.id in participants:
            return await ctx.respond("Dieses Mitglied ist bereits im Ticket.", ephemeral=True)
        if len(participants) >= 20:
            return await ctx.respond("Pro Ticket sind höchstens 20 zusätzliche Teilnehmer möglich.", ephemeral=True)

        overwrite = discord.PermissionOverwrite(
            view_channel=True,
            send_messages=True,
            read_message_history=True,
            attach_files=True,
            embed_links=True,
        )
        await ctx.channel.set_permissions(
            member,
            overwrite=overwrite,
            reason=f"Ticket-Zugriff hinzugefügt von {ctx.author}",
        )
        try:
            added = await self.db.add_participant(ctx.channel.id, member.id, ctx.author.id)
            if not added:
                await ctx.channel.set_permissions(member, overwrite=None)
                return await ctx.respond("Dieses Mitglied wurde bereits hinzugefügt.", ephemeral=True)
            await self._record_event(
                ctx.guild.id,
                ctx.channel.id,
                ctx.author.id,
                "participant_added",
                str(member.id),
            )
        except Exception:
            try:
                await ctx.channel.set_permissions(member, overwrite=None)
            except (discord.Forbidden, discord.HTTPException):
                logger.exception("Teilnehmer-Berechtigung konnte nicht zurückgesetzt werden.")
            logger.exception("Ticket-Teilnehmer konnte nicht gespeichert werden.")
            return await ctx.respond("Der Teilnehmer konnte nicht hinzugefügt werden.", ephemeral=True)

        await ctx.channel.send(
            f"👥 {member.mention} wurde von {ctx.author.mention} zum Ticket hinzugefügt.",
            allowed_mentions=discord.AllowedMentions(users=True),
        )
        await ctx.respond("✅ Teilnehmer hinzugefügt.", ephemeral=True)

    @tickets.command(name="remove-user", description="Entfernt einen hinzugefügten Teilnehmer aus dem Ticket.")
    async def remove_ticket_user(
        self,
        ctx: discord.ApplicationContext,
        member: discord.Option(discord.Member, "Mitglied, dessen Zugriff entfernt wird"),
    ):
        authorized = await self._get_context_ticket(ctx)
        if authorized is None:
            return
        ticket, settings, _, _ = authorized
        if ticket["status"] != "open":
            return await ctx.respond("Teilnehmer können nur aus offenen Tickets entfernt werden.", ephemeral=True)
        support_role_id = int(settings["support_role_id"])
        if member.id == int(ticket["owner_id"]) or any(
            role.id == support_role_id for role in member.roles
        ):
            return await ctx.respond("Ersteller und Support-Team können nicht entfernt werden.", ephemeral=True)
        participants = await self.db.get_participants(ctx.channel.id)
        if member.id not in participants:
            return await ctx.respond("Dieses Mitglied ist kein zusätzlicher Ticket-Teilnehmer.", ephemeral=True)

        await ctx.channel.set_permissions(
            member,
            overwrite=None,
            reason=f"Ticket-Zugriff entfernt von {ctx.author}",
        )
        try:
            removed = await self.db.remove_participant(ctx.channel.id, member.id)
            if not removed:
                raise RuntimeError("The participant record was already removed")
            await self._record_event(
                ctx.guild.id,
                ctx.channel.id,
                ctx.author.id,
                "participant_removed",
                str(member.id),
            )
        except Exception:
            try:
                await ctx.channel.set_permissions(
                    member,
                    overwrite=discord.PermissionOverwrite(
                        view_channel=True,
                        send_messages=True,
                        read_message_history=True,
                    ),
                )
            except (discord.Forbidden, discord.HTTPException):
                logger.exception("Teilnehmer-Berechtigung konnte nicht wiederhergestellt werden.")
            logger.exception("Ticket-Teilnehmer konnte nicht entfernt werden.")
            return await ctx.respond("Der Teilnehmer konnte nicht entfernt werden.", ephemeral=True)

        await ctx.channel.send(
            f"👥 {member.mention} wurde aus dem Ticket entfernt.",
            allowed_mentions=discord.AllowedMentions(users=True),
        )
        await ctx.respond("✅ Teilnehmer entfernt.", ephemeral=True)

    @tickets.command(name="participants", description="Zeigt zusätzliche Teilnehmer des aktuellen Tickets.")
    async def list_ticket_participants(self, ctx: discord.ApplicationContext):
        authorized = await self._get_context_ticket(ctx)
        if authorized is None:
            return
        ticket, _, _, _ = authorized
        participants = await self.db.get_participants(ctx.channel.id)
        names = [f"<@{user_id}>" for user_id in participants]
        if not names:
            return await ctx.respond("Es wurden keine zusätzlichen Teilnehmer hinzugefügt.", ephemeral=True)
        await ctx.respond(
            f"Ersteller: <@{ticket['owner_id']}>\n"
            f"Zusätzliche Teilnehmer: {', '.join(names)}",
            ephemeral=True,
        )

    @tickets.command(name="template-add", description="Speichert eine Support-Antwortvorlage.")
    async def add_template(
        self,
        ctx: discord.ApplicationContext,
        name: discord.Option(str, "Kurzname der Vorlage"),
        content: discord.Option(str, "Antworttext; {user} und {ticket_id} sind Platzhalter"),
    ):
        if not await self._require_manager(ctx):
            return
        name = name.strip()
        content = content.strip()
        if not 1 <= len(name) <= 80 or not 1 <= len(content) <= 1800:
            return await ctx.respond("Name (1–80) und Text (1–1800 Zeichen) sind erforderlich.", ephemeral=True)
        templates = await self.db.get_templates(ctx.guild.id)
        if len(templates) >= 25:
            return await ctx.respond("Es können höchstens 25 Antwortvorlagen gespeichert werden.", ephemeral=True)
        if any(template["name"].casefold() == name.casefold() for template in templates):
            return await ctx.respond("Eine Vorlage mit diesem Namen existiert bereits.", ephemeral=True)
        try:
            await self.db.add_template(ctx.guild.id, name, content)
        except Exception:
            logger.exception("Ticket-Antwortvorlage konnte nicht gespeichert werden.")
            return await ctx.respond("Die Antwortvorlage konnte nicht gespeichert werden.", ephemeral=True)
        await ctx.respond(f"✅ Vorlage **{name}** gespeichert.", ephemeral=True)

    @tickets.command(name="template-remove", description="Löscht eine Antwortvorlage.")
    async def remove_template(
        self,
        ctx: discord.ApplicationContext,
        name: discord.Option(str, "Name der Vorlage"),
    ):
        if not await self._require_manager(ctx):
            return
        if not await self.db.remove_template(ctx.guild.id, name.strip()):
            return await ctx.respond("Diese Vorlage wurde nicht gefunden.", ephemeral=True)
        await ctx.respond(f"✅ Vorlage **{name.strip()}** gelöscht.", ephemeral=True)

    @tickets.command(name="template-list", description="Zeigt die gespeicherten Antwortvorlagen.")
    async def list_templates(self, ctx: discord.ApplicationContext):
        if not await self._require_manager(ctx):
            return
        templates = await self.db.get_templates(ctx.guild.id)
        if not templates:
            return await ctx.respond("Es sind keine Antwortvorlagen gespeichert.", ephemeral=True)
        embed = discord.Embed(title="💬 Ticket-Antwortvorlagen", color=discord.Color.blurple())
        for template in templates:
            embed.add_field(name=template["name"][:256], value=template["content"][:120], inline=False)
        await ctx.respond(embed=embed, ephemeral=True)

    @tickets.command(name="reply", description="Sendet eine Antwortvorlage im aktuellen Ticket.")
    async def reply_template(
        self,
        ctx: discord.ApplicationContext,
        name: discord.Option(str, "Name der gespeicherten Vorlage"),
    ):
        authorized = await self._get_context_ticket(ctx, staff_only=True)
        if authorized is None:
            return
        ticket, _, _, _ = authorized
        if ticket["status"] != "open":
            return await ctx.respond("In geschlossenen Tickets kann nicht geantwortet werden.", ephemeral=True)
        template = await self.db.get_template(ctx.guild.id, name.strip())
        if template is None:
            return await ctx.respond("Diese Antwortvorlage wurde nicht gefunden.", ephemeral=True)
        content = (
            template["content"]
            .replace("{user}", f"<@{ticket['owner_id']}>")
            .replace("{ticket_id}", str(ticket["id"]))
        )
        await ctx.channel.send(content, allowed_mentions=discord.AllowedMentions.none())
        await self._record_event(
            ctx.guild.id,
            ctx.channel.id,
            ctx.author.id,
            "template_reply",
            template["name"],
        )
        await ctx.respond("✅ Vorlage gesendet.", ephemeral=True)

    @tickets.command(name="stats", description="Zeigt Ticket- und Bearbeitungsstatistiken.")
    async def ticket_stats(self, ctx: discord.ApplicationContext):
        if not await self._require_manager(ctx):
            return
        rows = await self.db.get_ticket_stats(ctx.guild.id)
        totals = {"open": 0, "closed": 0}
        priorities = {"low": 0, "normal": 0, "high": 0, "urgent": 0}
        for row in rows:
            totals[row["status"]] = totals.get(row["status"], 0) + int(row["total"])
            priorities[row["priority"]] = priorities.get(row["priority"], 0) + int(row["total"])

        durations = []
        for row in await self.db.get_closed_ticket_times(ctx.guild.id):
            created = self._as_datetime(row["created_at"])
            closed = self._as_datetime(row["closed_at"])
            if created is not None and closed is not None:
                seconds = (closed - created).total_seconds()
                if seconds >= 0:
                    durations.append(seconds)
        average = (
            f"{sum(durations) / len(durations) / 3600:.1f} Stunden"
            if durations
            else "keine Daten"
        )
        embed = discord.Embed(title="📊 Ticket-Statistiken", color=discord.Color.blurple())
        embed.add_field(name="Offen", value=str(totals["open"]), inline=True)
        embed.add_field(name="Geschlossen", value=str(totals["closed"]), inline=True)
        embed.add_field(name="Gesamt", value=str(sum(totals.values())), inline=True)
        embed.add_field(
            name="Prioritäten (offen und geschlossen)",
            value=(
                f"🟢 Niedrig: {priorities['low']} · 🔵 Normal: {priorities['normal']}\n"
                f"🟠 Hoch: {priorities['high']} · 🔴 Dringend: {priorities['urgent']}"
            ),
            inline=False,
        )
        embed.add_field(name="Ø Bearbeitungszeit", value=average, inline=False)
        await ctx.respond(embed=embed, ephemeral=True)

    @tickets.command(name="panel", description="Postet das Ticket-Panel mit Kategorie-Dropdown in diesem Kanal.")
    async def post_panel(self, ctx: discord.ApplicationContext):
        if not await self._require_manager(ctx):
            return
        settings = await self.db.get_settings(ctx.guild.id)
        categories = await self.db.get_categories(ctx.guild.id)
        if settings is None:
            return await ctx.respond("Richte zuerst `/tickets setup` ein.", ephemeral=True)
        if not categories:
            return await ctx.respond("Füge zuerst mindestens eine Kategorie mit `/tickets add-category` hinzu.", ephemeral=True)

        embed = discord.Embed(
            title=settings.get("panel_title") or "Support-Ticket",
            description=settings.get("panel_description") or (
                "Wähle unten im Dropdown den passenden Bereich aus, "
                "um ein privates Ticket zu erstellen."
            ),
            color=discord.Color(int((settings.get("panel_color") or "#5865F2").lstrip("#"), 16)),
        )
        embed.set_footer(text="ManagerX Ticket-System")
        banner_url = settings.get("banner_url")
        if banner_url:
            website_url = BotConfig.links.get("website", "").rstrip("/") + "/"
            embed.set_image(url=urljoin(website_url, banner_url.lstrip("/")))
        try:
            await ctx.channel.send(embed=embed, view=TicketPanelView(self, categories))
        except (discord.Forbidden, discord.HTTPException):
            logger.exception("Ticket-Panel konnte nicht gepostet werden.")
            return await ctx.respond("Das Panel konnte in diesem Kanal nicht gepostet werden.", ephemeral=True)
        await ctx.respond("✅ Ticket-Panel wurde gepostet.", ephemeral=True)

    async def open_ticket(self, interaction, category, answers):
        guild = interaction.guild
        if guild is None:
            return await interaction.followup.send(
                "Tickets können nur auf einem Server erstellt werden.",
                ephemeral=True,
            )

        lock_key = (guild.id, interaction.user.id)
        lock = self._open_locks.setdefault(lock_key, asyncio.Lock())
        async with lock:
            try:
                settings = await self.db.get_settings(guild.id)
                if settings is None:
                    return await interaction.followup.send(
                        "Das Ticket-System wurde noch nicht eingerichtet.",
                        ephemeral=True,
                    )

                current_category = next(
                    (
                        item
                        for item in await self.db.get_categories(guild.id)
                        if int(item["id"]) == int(category["id"])
                    ),
                    None,
                )
                if current_category is None:
                    return await interaction.followup.send(
                        "Diese Ticket-Kategorie ist nicht mehr verfügbar.",
                        ephemeral=True,
                    )

                open_count = await self.db.count_open_tickets(guild.id, interaction.user.id)
                if open_count >= int(settings["max_open_per_user"]):
                    return await interaction.followup.send(
                        f"Du hast bereits die maximale Anzahl offener Tickets "
                        f"({settings['max_open_per_user']}).",
                        ephemeral=True,
                    )

                parent_id = current_category.get("discord_category_id") or settings["parent_category_id"]
                parent = guild.get_channel(int(parent_id))
                support_role = guild.get_role(int(settings["support_role_id"]))
                if not isinstance(parent, discord.CategoryChannel) or support_role is None:
                    return await interaction.followup.send(
                        "Die Ticket-Kategorie oder Support-Rolle ist nicht mehr verfügbar. "
                        "Bitte informiere die Server-Administration.",
                        ephemeral=True,
                    )

                user_slug = re.sub(r"[^a-z0-9-]+", "-", interaction.user.name.lower()).strip("-")
                category_slug = re.sub(
                    r"[^a-z0-9-]+", "-", current_category["name"].lower()
                ).strip("-")
                channel_name = f"ticket-{category_slug[:20]}-{user_slug[:40]}".strip("-")
                overwrites = {
                    guild.default_role: discord.PermissionOverwrite(view_channel=False),
                    interaction.user: discord.PermissionOverwrite(
                        view_channel=True,
                        send_messages=True,
                        read_message_history=True,
                        attach_files=True,
                        embed_links=True,
                    ),
                    support_role: discord.PermissionOverwrite(
                        view_channel=True,
                        send_messages=True,
                        read_message_history=True,
                        manage_messages=True,
                    ),
                }
                bot_member = guild.me
                if bot_member is not None:
                    overwrites[bot_member] = discord.PermissionOverwrite(
                        view_channel=True,
                        send_messages=True,
                        read_message_history=True,
                        manage_channels=True,
                        manage_messages=True,
                    )
                channel = await guild.create_text_channel(
                    name=channel_name[:100],
                    category=parent,
                    overwrites=overwrites,
                    topic=f"Ticket für {interaction.user.id} · {current_category['name']}",
                    reason=f"Ticket erstellt von {interaction.user}",
                )

                ticket_id = None
                try:
                    ticket_id = await self.db.create_ticket(
                        guild.id,
                        channel.id,
                        interaction.user.id,
                        int(current_category["id"]),
                    )
                    embed = discord.Embed(
                        title=f"🎫 Ticket #{ticket_id} · {current_category['name']}",
                        description=(
                            f"Hallo {interaction.user.mention}! Das Support-Team meldet sich hier.\n"
                            "Du kannst das Ticket mit dem Button unten schließen."
                        ),
                        color=discord.Color.blurple(),
                        timestamp=discord.utils.utcnow(),
                    )
                    for question, answer in answers:
                        embed.add_field(name=question[:256], value=answer[:1024], inline=False)
                    await channel.send(
                        content=f"{interaction.user.mention} {support_role.mention}",
                        embed=embed,
                        view=TicketActionsView(self),
                        allowed_mentions=discord.AllowedMentions(users=True, roles=True),
                    )
                    await self._record_event(
                        guild.id,
                        channel.id,
                        interaction.user.id,
                        "created",
                        current_category["name"],
                    )
                except Exception:
                    try:
                        if ticket_id is not None:
                            await self.db.delete_ticket(channel.id)
                    except Exception:
                        logger.exception(
                            "Ticket-Datensatz konnte nach Erstellungsfehler nicht entfernt werden."
                        )
                    try:
                        await channel.delete(reason="Ticket-Erstellung ist fehlgeschlagen")
                    except (discord.Forbidden, discord.HTTPException):
                        logger.exception("Fehlerhafter Ticket-Kanal konnte nicht aufgeräumt werden.")
                    raise

                self._ticket_channel_ids.add(channel.id)
                logged = await self._send_ticket_log(
                    settings,
                    f"🎫 Ticket #{ticket_id} erstellt",
                    f"Von: {interaction.user.mention}\n"
                    f"Kategorie: **{current_category['name']}**\n"
                    f"Kanal: {channel.mention}",
                    guild,
                )
                message = f"✅ Dein Ticket wurde erstellt: {channel.mention}"
                if not logged:
                    message += "\n⚠️ Der Log-Kanal ist nicht erreichbar; die Administration sollte ihn prüfen."
                await interaction.followup.send(message, ephemeral=True)
            except (discord.Forbidden, discord.HTTPException):
                logger.exception("Discord konnte den Ticket-Kanal nicht erstellen.")
                await interaction.followup.send(
                    "Der Ticket-Kanal konnte nicht erstellt werden. Prüfe die Bot-Berechtigungen.",
                    ephemeral=True,
                )
            except Exception:
                logger.exception("Ticket konnte nicht erstellt werden.")
                await interaction.followup.send(
                    "Beim Erstellen des Tickets ist ein Fehler aufgetreten. "
                    "Die Administration wurde im Bot-Log informiert.",
                    ephemeral=True,
                )

    async def _send_ticket_log(self, settings, title, description, guild, file=None):
        channel = guild.get_channel(int(settings["log_channel_id"]))
        if not isinstance(channel, discord.TextChannel):
            logger.warning("Ticket-Log-Kanal %s ist nicht verfügbar.", settings["log_channel_id"])
            return False
        embed = discord.Embed(
            title=title,
            description=description,
            color=discord.Color.blurple(),
            timestamp=discord.utils.utcnow(),
        )
        try:
            await channel.send(embed=embed, file=file)
            return True
        except (discord.Forbidden, discord.HTTPException):
            logger.exception("Ticket-Log konnte nicht gesendet werden.")
            return False

    async def _get_authorized_ticket(self, interaction, allow_owner=True):
        if interaction.guild is None or interaction.channel is None:
            await interaction.followup.send("Ticket-Aktionen sind nur im Ticket-Kanal verfügbar.", ephemeral=True)
            return None
        ticket = await self.db.get_ticket(interaction.channel.id)
        if ticket is None or int(ticket["guild_id"]) != interaction.guild.id:
            await interaction.followup.send("Dieser Kanal ist kein registriertes Ticket.", ephemeral=True)
            return None
        settings = await self.db.get_settings(interaction.guild.id)
        member = interaction.user
        is_staff = self._is_staff(member, settings)
        is_owner = int(ticket["owner_id"]) == interaction.user.id
        if not is_staff and not (allow_owner and is_owner):
            await interaction.followup.send("Du hast keine Berechtigung für diese Ticket-Aktion.", ephemeral=True)
            return None
        return ticket, settings, is_staff, is_owner

    async def _set_ticket_user_access(self, interaction, ticket, can_send):
        """Setzt Schreibrechte für Ersteller und eingeladene Teilnehmer gemeinsam."""
        user_ids = {int(ticket["owner_id"])}
        user_ids.update(int(user_id) for user_id in await self.db.get_participants(interaction.channel.id))
        previous_overwrites = {}
        try:
            for user_id in user_ids:
                member = interaction.guild.get_member(user_id) or discord.Object(id=user_id)
                previous_overwrites[user_id] = interaction.channel.overwrites_for(member)
                overwrite = interaction.channel.overwrites_for(member)
                overwrite.view_channel = True
                overwrite.send_messages = can_send
                await interaction.channel.set_permissions(
                    member,
                    overwrite=overwrite,
                    reason=("Ticket wieder geöffnet" if can_send else "Ticket geschlossen"),
                )
        except Exception:
            for user_id, overwrite in previous_overwrites.items():
                member = interaction.guild.get_member(user_id) or discord.Object(id=user_id)
                try:
                    await interaction.channel.set_permissions(member, overwrite=overwrite)
                except (discord.Forbidden, discord.HTTPException):
                    logger.exception("Ticket-Rechte für User %s konnten nicht zurückgesetzt werden.", user_id)
            raise

    async def claim_ticket(self, interaction):
        await interaction.response.defer(ephemeral=True)
        try:
            authorized = await self._get_authorized_ticket(interaction, allow_owner=False)
            if authorized is None:
                return
            ticket, _, is_staff, _ = authorized
            if not is_staff:
                return await interaction.followup.send("Nur das Support-Team kann Tickets übernehmen.", ephemeral=True)
            if ticket["status"] != "open":
                return await interaction.followup.send("Geschlossene Tickets können nicht übernommen werden.", ephemeral=True)
            if ticket["assigned_to"] is not None:
                return await interaction.followup.send(
                    f"Dieses Ticket wurde bereits von <@{ticket['assigned_to']}> übernommen.",
                    ephemeral=True,
                )
            if not await self.db.claim_ticket(interaction.channel.id, interaction.user.id):
                return await interaction.followup.send(
                    "Das Ticket wurde zwischenzeitlich von jemand anderem übernommen.",
                    ephemeral=True,
                )
            await self._record_event(
                interaction.guild.id,
                interaction.channel.id,
                interaction.user.id,
                "claimed",
            )
            await interaction.channel.send(
                f"🙋 {interaction.user.mention} übernimmt dieses Ticket.",
                allowed_mentions=discord.AllowedMentions(users=True),
            )
            await interaction.followup.send("✅ Ticket übernommen.", ephemeral=True)
        except Exception:
            logger.exception("Ticket konnte nicht übernommen werden.")
            await interaction.followup.send("Beim Übernehmen des Tickets ist ein Fehler aufgetreten.", ephemeral=True)

    async def unclaim_ticket(self, interaction):
        await interaction.response.defer(ephemeral=True)
        try:
            authorized = await self._get_authorized_ticket(interaction, allow_owner=False)
            if authorized is None:
                return
            ticket, _, is_staff, _ = authorized
            if not is_staff:
                return await interaction.followup.send("Nur das Support-Team kann Tickets freigeben.", ephemeral=True)
            assigned_to = ticket["assigned_to"]
            if assigned_to is None:
                return await interaction.followup.send("Dieses Ticket ist nicht übernommen.", ephemeral=True)
            can_release = (
                int(assigned_to) == interaction.user.id
                or interaction.user.guild_permissions.manage_guild
            )
            if not can_release:
                return await interaction.followup.send(
                    "Nur die zuständige Person oder eine Server-Administration kann dieses Ticket freigeben.",
                    ephemeral=True,
                )
            expected_user_id = (
                None
                if interaction.user.guild_permissions.manage_guild
                and int(assigned_to) != interaction.user.id
                else interaction.user.id
            )
            if not await self.db.release_ticket(interaction.channel.id, expected_user_id):
                return await interaction.followup.send("Das Ticket konnte nicht freigegeben werden.", ephemeral=True)
            await self._record_event(
                interaction.guild.id,
                interaction.channel.id,
                interaction.user.id,
                "unclaimed",
            )
            await interaction.channel.send(
                f"↩️ Ticket wurde von {interaction.user.mention} freigegeben.",
                allowed_mentions=discord.AllowedMentions(users=True),
            )
            await interaction.followup.send("✅ Ticket freigegeben.", ephemeral=True)
        except Exception:
            logger.exception("Ticket konnte nicht freigegeben werden.")
            await interaction.followup.send("Beim Freigeben des Tickets ist ein Fehler aufgetreten.", ephemeral=True)

    async def close_ticket(self, interaction, reason=""):
        try:
            authorized = await self._get_authorized_ticket(interaction)
            if authorized is None:
                return
            ticket, settings, _, _ = authorized
            if ticket["status"] != "open":
                return await interaction.followup.send("Dieses Ticket ist bereits geschlossen.", ephemeral=True)

            await self._set_ticket_user_access(interaction, ticket, can_send=False)
            try:
                await self.db.set_ticket_status(
                    interaction.channel.id,
                    "closed",
                    interaction.user.id,
                    reason or None,
                )
            except Exception:
                await self._set_ticket_user_access(interaction, ticket, can_send=True)
                raise

            ticket["close_reason"] = reason or None
            await self._record_event(
                interaction.guild.id,
                interaction.channel.id,
                interaction.user.id,
                "closed",
                reason or None,
            )
            close_embed = discord.Embed(
                title="🔒 Ticket geschlossen",
                description=f"Geschlossen von {interaction.user.mention}",
                color=discord.Color.orange(),
            )
            if reason:
                close_embed.add_field(name="Schließgrund", value=reason[:1024], inline=False)
            try:
                await interaction.channel.send(
                    embed=close_embed,
                    allowed_mentions=discord.AllowedMentions.none(),
                )
            except (discord.Forbidden, discord.HTTPException):
                logger.exception("Ticket wurde geschlossen, aber die Abschlussnotiz konnte nicht gesendet werden.")
            response = "✅ Ticket geschlossen."
            try:
                transcript = await self._create_transcript(interaction.channel, ticket)
                logged = await self._send_ticket_log(
                    settings,
                    f"🔒 Ticket #{ticket['id']} geschlossen",
                    f"Geschlossen von: {interaction.user.mention}\n"
                    f"Erstellt von: <@{ticket['owner_id']}>\n"
                    f"Schließgrund: {reason or 'Kein Grund angegeben'}\n"
                    f"Kanal: {interaction.channel.mention}",
                    interaction.guild,
                    transcript,
                )
            except Exception:
                logger.exception("Ticket geschlossen, aber Transkript/Log konnte nicht erstellt werden.")
                logged = False
            if not logged:
                response += " ⚠️ Log oder Transkript konnte nicht gesendet werden."
            await interaction.followup.send(response, ephemeral=True)
        except (discord.Forbidden, discord.HTTPException):
            logger.exception("Ticket konnte in Discord nicht geschlossen werden.")
            await interaction.followup.send(
                "Das Ticket konnte wegen fehlender Discord-Berechtigungen nicht geschlossen werden.",
                ephemeral=True,
            )
        except Exception:
            logger.exception("Fehler beim Schließen eines Tickets.")
            await interaction.followup.send("Beim Schließen des Tickets ist ein Fehler aufgetreten.", ephemeral=True)

    async def reopen_ticket(self, interaction):
        await interaction.response.defer(ephemeral=True)
        try:
            authorized = await self._get_authorized_ticket(interaction)
            if authorized is None:
                return
            ticket, settings, _, _ = authorized
            if ticket["status"] != "closed":
                return await interaction.followup.send("Dieses Ticket ist bereits offen.", ephemeral=True)

            await self._set_ticket_user_access(interaction, ticket, can_send=True)
            try:
                await self.db.set_ticket_status(interaction.channel.id, "open")
            except Exception:
                await self._set_ticket_user_access(interaction, ticket, can_send=False)
                raise
            await self._send_ticket_log(
                settings,
                f"🔓 Ticket #{ticket['id']} wieder geöffnet",
                f"Wieder geöffnet von: {interaction.user.mention}\n"
                f"Kanal: {interaction.channel.mention}",
                interaction.guild,
            )
            await self._record_event(
                interaction.guild.id,
                interaction.channel.id,
                interaction.user.id,
                "reopened",
            )
            await interaction.followup.send("✅ Ticket wurde wieder geöffnet.", ephemeral=True)
        except (discord.Forbidden, discord.HTTPException):
            logger.exception("Ticket konnte in Discord nicht wieder geöffnet werden.")
            await interaction.followup.send(
                "Das Ticket konnte wegen fehlender Discord-Berechtigungen nicht wieder geöffnet werden.",
                ephemeral=True,
            )
        except Exception:
            logger.exception("Fehler beim Wiederöffnen eines Tickets.")
            await interaction.followup.send("Beim Wiederöffnen des Tickets ist ein Fehler aufgetreten.", ephemeral=True)

    async def delete_ticket(self, interaction):
        await interaction.response.defer(ephemeral=True)
        try:
            authorized = await self._get_authorized_ticket(interaction, allow_owner=False)
            if authorized is None:
                return
            ticket, settings, is_staff, _ = authorized
            if not is_staff:
                return await interaction.followup.send(
                    "Nur das Support-Team kann Tickets löschen.",
                    ephemeral=True,
                )
            if ticket["status"] != "closed":
                return await interaction.followup.send(
                    "Schließe das Ticket zuerst, bevor du es löschst.",
                    ephemeral=True,
                )

            await self._send_ticket_log(
                settings,
                f"🗑️ Ticket #{ticket['id']} gelöscht",
                f"Gelöscht von: {interaction.user.mention}\n"
                f"Erstellt von: <@{ticket['owner_id']}>",
                interaction.guild,
            )
            await self._record_event(
                interaction.guild.id,
                interaction.channel.id,
                interaction.user.id,
                "deleted",
            )
            await interaction.channel.delete(reason=f"Ticket gelöscht von {interaction.user}")
            try:
                await self.db.delete_ticket(interaction.channel.id)
            except Exception:
                logger.exception("Ticket-Kanal gelöscht, aber Datenbankeintrag konnte nicht entfernt werden.")
                return await interaction.followup.send(
                    "Der Kanal wurde gelöscht, aber der Datenbankeintrag blieb bestehen. "
                    "Bitte informiere die Administration.",
                    ephemeral=True,
                )
            self._ticket_channel_ids.discard(interaction.channel.id)
            await interaction.followup.send("✅ Ticket-Kanal wurde gelöscht.", ephemeral=True)
        except (discord.Forbidden, discord.HTTPException):
            logger.exception("Ticket-Kanal konnte nicht gelöscht werden.")
            await interaction.followup.send(
                "Der Ticket-Kanal konnte wegen fehlender Discord-Berechtigungen nicht gelöscht werden.",
                ephemeral=True,
            )
        except Exception:
            logger.exception("Ticket-Datensatz konnte nicht gelöscht werden.")
            await interaction.followup.send(
                "Beim Löschen des Tickets ist ein Fehler aufgetreten. Prüfe das Bot-Log.",
                ephemeral=True,
            )

    async def _create_transcript(self, channel, ticket):
        messages = [message async for message in channel.history(limit=500)]
        messages.reverse()
        lines = [
            f"Ticket #{ticket['id']} · Kanal #{channel.name}",
            f"Erstellt von User-ID {ticket['owner_id']}",
        ]
        if ticket.get("close_reason"):
            lines.append(f"Schließgrund: {ticket['close_reason']}")
        lines.append("")
        for message in messages:
            timestamp = message.created_at.strftime("%Y-%m-%d %H:%M:%S UTC")
            lines.append(f"[{timestamp}] {message.author} ({message.author.id}):")
            if message.content:
                lines.append(message.content)
            for attachment in message.attachments:
                lines.append(f"Anhang: {attachment.url}")
            lines.append("")

        events = await self.db.get_ticket_events(channel.id)
        if events:
            lines.extend(["", "Ticket-Aktivitäten:"])
            for event in events:
                timestamp = self._as_datetime(event["created_at"])
                stamp = timestamp.strftime("%Y-%m-%d %H:%M:%S") if timestamp else "unbekannt"
                details = f" — {event['details']}" if event["details"] else ""
                lines.append(
                    f"[{stamp}] {event['event_type']} von User-ID "
                    f"{event['actor_id']}{details}"
                )

        data = "\n".join(lines).encode("utf-8")
        return discord.File(
            io.BytesIO(data),
            filename=f"ticket-{ticket['id']}-transcript.txt",
        )


def setup(bot):
    bot.add_cog(TicketSystem(bot))
