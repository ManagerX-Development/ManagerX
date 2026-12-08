import tempfile
import unittest
from datetime import datetime
from pathlib import Path

from mxmariadb.connector import MariaConnector
from mxmariadb.sqlite_compat import SQLitePool
from mxmariadb.ticket_db import TicketDatabase


class TicketDatabaseTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.old_pool = MariaConnector._pool
        self.old_backend = MariaConnector._backend
        self.old_initialized = set(MariaConnector._initialized)
        self.old_initializing = dict(MariaConnector._initializing)

        MariaConnector._pool = SQLitePool(Path(self.temp_dir.name) / "tickets.sqlite3")
        MariaConnector._backend = "sqlite"
        MariaConnector._initialized = {"TicketDatabase"}
        MariaConnector._initializing = {}
        self.db = TicketDatabase()
        await self.db.init_db()

    async def asyncTearDown(self):
        await MariaConnector._pool.close()
        MariaConnector._pool = self.old_pool
        MariaConnector._backend = self.old_backend
        MariaConnector._initialized = self.old_initialized
        MariaConnector._initializing = self.old_initializing
        self.temp_dir.cleanup()

    async def test_ticket_setup_lifecycle_and_category_deactivation(self):
        await self.db.set_settings(10, 20, 30, 40, 2, 12)
        settings = await self.db.get_settings(10)
        self.assertEqual(settings["parent_category_id"], 20)
        self.assertEqual(settings["max_open_per_user"], 2)
        self.assertEqual(settings["reminder_after_hours"], 12)

        category_id = await self.db.add_category(
            10,
            "Support",
            "Allgemeine Hilfe",
            '["Wobei brauchst du Hilfe?"]',
        )
        categories = await self.db.get_categories(10)
        self.assertEqual(categories[0]["id"], category_id)

        await self.db.create_ticket(10, 200, 300, category_id)
        self.assertEqual(await self.db.count_open_tickets(10, 300), 1)
        self.assertEqual(await self.db.list_ticket_channels(), {200})
        self.assertEqual(len(await self.db.get_reminder_candidates()), 1)
        self.assertTrue(await self.db.claim_ticket(200, 301))
        self.assertFalse(await self.db.claim_ticket(200, 302))
        self.assertFalse(await self.db.release_ticket(200, 302))
        self.assertTrue(await self.db.release_ticket(200, 301))
        self.assertTrue(await self.db.set_priority(200, "urgent"))

        self.assertTrue(await self.db.add_participant(200, 400, 301))
        self.assertFalse(await self.db.add_participant(200, 400, 301))
        self.assertEqual(await self.db.get_participants(200), [400])
        self.assertTrue(await self.db.remove_participant(200, 400))

        await self.db.add_template(10, "greeting", "Hallo {user}")
        template = await self.db.get_template(10, "GREETING")
        self.assertEqual(template["content"], "Hallo {user}")
        self.assertEqual(len(await self.db.get_templates(10)), 1)

        await self.db.add_ticket_event(10, 200, 301, "claimed", "Support")
        events = await self.db.get_ticket_events(200)
        self.assertEqual(events[0]["event_type"], "claimed")

        await self.db.set_ticket_status(200, "closed", 301, "Erledigt")
        ticket = await self.db.get_ticket(200)
        self.assertEqual(ticket["status"], "closed")
        self.assertEqual(ticket["closed_by"], 301)
        self.assertEqual(ticket["close_reason"], "Erledigt")
        self.assertEqual(await self.db.count_open_tickets(10, 300), 0)

        stats = await self.db.get_ticket_stats(10)
        self.assertEqual(stats[0]["priority"], "urgent")
        closed_times = await self.db.get_closed_ticket_times(10)
        self.assertEqual(len(closed_times), 1)

        await self.db.set_ticket_status(200, "open")
        self.assertEqual(await self.db.count_open_tickets(10, 300), 1)

        await self.db.remove_category(10, category_id)
        self.assertEqual(await self.db.get_categories(10), [])
        self.assertIsNotNone(await self.db.get_ticket(200))

        self.assertTrue(await self.db.remove_template(10, "Greeting"))
        await self.db.delete_ticket(200)
        self.assertIsNone(await self.db.get_ticket(200))
        self.assertEqual(await self.db.get_ticket_events(200), [])

    async def test_migrates_existing_ticket_table(self):
        async with MariaConnector._pool.acquire() as connection:
            async with connection.cursor() as cursor:
                await cursor.execute("DROP TABLE tickets")
                await cursor.execute("DROP TABLE ticket_settings")
                await cursor.execute("""
                    CREATE TABLE ticket_settings (
                        guild_id BIGINT PRIMARY KEY,
                        parent_category_id BIGINT NOT NULL,
                        support_role_id BIGINT NOT NULL,
                        log_channel_id BIGINT NOT NULL,
                        max_open_per_user INT NOT NULL DEFAULT 1
                    )
                """)
                await cursor.execute(
                    "INSERT INTO ticket_settings "
                    "(guild_id, parent_category_id, support_role_id, log_channel_id) "
                    "VALUES (%s, %s, %s, %s)",
                    (10, 20, 30, 40),
                )
                await cursor.execute("""
                    CREATE TABLE tickets (
                        id BIGINT AUTO_INCREMENT PRIMARY KEY,
                        guild_id BIGINT NOT NULL,
                        channel_id BIGINT NOT NULL UNIQUE,
                        owner_id BIGINT NOT NULL,
                        category_id INT NOT NULL,
                        status VARCHAR(20) NOT NULL DEFAULT 'open',
                        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                        closed_at DATETIME NULL,
                        closed_by BIGINT NULL,
                        INDEX idx_tickets_guild_owner_status (guild_id, owner_id, status)
                    )
                """)
                await cursor.execute(
                    "INSERT INTO tickets "
                    "(guild_id, channel_id, owner_id, category_id, created_at) "
                    "VALUES (%s, %s, %s, %s, %s)",
                    (10, 200, 300, 1, "2026-01-02 03:04:05"),
                )
            await connection.commit()

        await self.db.init_db()
        ticket = await self.db.get_ticket(200)
        settings = await self.db.get_settings(10)
        self.assertEqual(ticket["priority"], "normal")
        self.assertIsNone(ticket["assigned_to"])
        self.assertIsNone(ticket["close_reason"])
        self.assertEqual(ticket["last_activity"], datetime(2026, 1, 2, 3, 4, 5))
        self.assertEqual(settings["reminder_after_hours"], 0)
        self.assertEqual(settings["panel_title"], "Support-Ticket")
        self.assertEqual(settings["panel_color"], "#5865F2")
        self.assertIsNone(settings["banner_url"])

    async def test_ticket_panel_settings_are_persisted(self):
        await self.db.set_settings(10, 20, 30, 40, 2, 12)
        self.assertTrue(await self.db.set_panel_settings(
            10,
            "Hilfe benötigt?",
            "Beschreibe dein Anliegen.",
            "#123ABC",
            "/uploads/tickets/ticket-banner-0123456789abcdef0123456789abcdef.png",
        ))

        settings = await self.db.get_settings(10)
        self.assertEqual(settings["panel_title"], "Hilfe benötigt?")
        self.assertEqual(settings["panel_description"], "Beschreibe dein Anliegen.")
        self.assertEqual(settings["panel_color"], "#123ABC")
        self.assertEqual(
            settings["banner_url"],
            "/uploads/tickets/ticket-banner-0123456789abcdef0123456789abcdef.png",
        )


if __name__ == "__main__":
    unittest.main()
