import aiomysql

from mxmariadb.connector import MariaConnector


class TicketDatabase(MariaConnector):
    async def init_db(self):
        async with self.pool.acquire() as conn:
            async with conn.cursor() as cur:
                await cur.execute("""
                    CREATE TABLE IF NOT EXISTS ticket_settings (
                        guild_id BIGINT PRIMARY KEY,
                        parent_category_id BIGINT NOT NULL,
                        support_role_id BIGINT NOT NULL,
                        log_channel_id BIGINT NOT NULL,
                        max_open_per_user INT NOT NULL DEFAULT 1,
                        reminder_after_hours INT NOT NULL DEFAULT 0,
                        panel_title VARCHAR(100) NOT NULL DEFAULT 'Support-Ticket',
                        panel_description TEXT NULL,
                        panel_color VARCHAR(7) NOT NULL DEFAULT '#5865F2',
                        banner_url VARCHAR(500) NULL,
                        panel_channel_id BIGINT NULL,
                        panel_message_id BIGINT NULL
                    )
                """)
                await cur.execute("""
                    CREATE TABLE IF NOT EXISTS ticket_categories (
                        id INT AUTO_INCREMENT PRIMARY KEY,
                        guild_id BIGINT NOT NULL,
                        name VARCHAR(80) NOT NULL,
                        description VARCHAR(1000) NOT NULL,
                        questions TEXT NOT NULL,
                        discord_category_id BIGINT NULL,
                        is_active TINYINT(1) NOT NULL DEFAULT 1,
                        UNIQUE KEY uq_ticket_category_name (guild_id, name),
                        INDEX idx_ticket_categories_guild (guild_id, is_active)
                    )
                """)
                await cur.execute("""
                    CREATE TABLE IF NOT EXISTS tickets (
                        id BIGINT AUTO_INCREMENT PRIMARY KEY,
                        guild_id BIGINT NOT NULL,
                        channel_id BIGINT NOT NULL UNIQUE,
                        owner_id BIGINT NOT NULL,
                        category_id INT NOT NULL,
                        status VARCHAR(20) NOT NULL DEFAULT 'open',
                        assigned_to BIGINT NULL,
                        priority VARCHAR(20) NOT NULL DEFAULT 'normal',
                        close_reason TEXT NULL,
                        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                        closed_at DATETIME NULL,
                        closed_by BIGINT NULL,
                        last_activity DATETIME DEFAULT CURRENT_TIMESTAMP,
                        last_reminded_at DATETIME NULL,
                        INDEX idx_tickets_guild_owner_status (guild_id, owner_id, status),
                        INDEX idx_tickets_guild_status (guild_id, status)
                    )
                """)
                await cur.execute("""
                    CREATE TABLE IF NOT EXISTS ticket_participants (
                        id BIGINT AUTO_INCREMENT PRIMARY KEY,
                        channel_id BIGINT NOT NULL,
                        user_id BIGINT NOT NULL,
                        added_by BIGINT NOT NULL,
                        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                        UNIQUE KEY uq_ticket_participant (channel_id, user_id),
                        INDEX idx_ticket_participants_channel (channel_id)
                    )
                """)
                await cur.execute("""
                    CREATE TABLE IF NOT EXISTS ticket_templates (
                        id BIGINT AUTO_INCREMENT PRIMARY KEY,
                        guild_id BIGINT NOT NULL,
                        name VARCHAR(80) NOT NULL,
                        content TEXT NOT NULL,
                        UNIQUE KEY uq_ticket_template_name (guild_id, name)
                    )
                """)
                await cur.execute("""
                    CREATE TABLE IF NOT EXISTS ticket_events (
                        id BIGINT AUTO_INCREMENT PRIMARY KEY,
                        guild_id BIGINT NOT NULL,
                        channel_id BIGINT NOT NULL,
                        actor_id BIGINT NOT NULL,
                        event_type VARCHAR(50) NOT NULL,
                        details TEXT NULL,
                        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                        INDEX idx_ticket_events_channel (channel_id, id)
                    )
                """)

                await cur.execute(
                    "ALTER TABLE ticket_settings ADD COLUMN IF NOT EXISTS "
                    "reminder_after_hours INT NOT NULL DEFAULT 0"
                )
                await cur.execute(
                    "ALTER TABLE ticket_settings ADD COLUMN IF NOT EXISTS "
                    "panel_title VARCHAR(100) NOT NULL DEFAULT 'Support-Ticket'"
                )
                await cur.execute(
                    "ALTER TABLE ticket_settings ADD COLUMN IF NOT EXISTS "
                    "panel_description TEXT NULL"
                )
                await cur.execute(
                    "ALTER TABLE ticket_settings ADD COLUMN IF NOT EXISTS "
                    "panel_color VARCHAR(7) NOT NULL DEFAULT '#5865F2'"
                )
                await cur.execute(
                    "ALTER TABLE ticket_settings ADD COLUMN IF NOT EXISTS "
                    "banner_url VARCHAR(500) NULL"
                )
                await cur.execute(
                    "ALTER TABLE ticket_settings ADD COLUMN IF NOT EXISTS "
                    "panel_channel_id BIGINT NULL"
                )
                await cur.execute(
                    "ALTER TABLE ticket_settings ADD COLUMN IF NOT EXISTS "
                    "panel_message_id BIGINT NULL"
                )
                await cur.execute(
                    "ALTER TABLE ticket_categories ADD COLUMN IF NOT EXISTS "
                    "discord_category_id BIGINT NULL"
                )
                for column_definition in (
                    "assigned_to BIGINT NULL",
                    "priority VARCHAR(20) NOT NULL DEFAULT 'normal'",
                    "close_reason TEXT NULL",
                    "last_activity DATETIME NULL",
                    "last_reminded_at DATETIME NULL",
                ):
                    column_name = column_definition.split()[0]
                    await cur.execute(
                        f"ALTER TABLE tickets ADD COLUMN IF NOT EXISTS {column_definition}"
                    )
                    if column_name == "last_activity":
                        await cur.execute(
                            "UPDATE tickets SET last_activity = created_at "
                            "WHERE last_activity IS NULL"
                        )
            await conn.commit()

    async def get_settings(self, guild_id: int):
        await self.ensure_connection()
        async with self.pool.acquire() as conn:
            async with conn.cursor(aiomysql.DictCursor) as cur:
                await cur.execute(
                    "SELECT parent_category_id, support_role_id, log_channel_id, "
                    "max_open_per_user, reminder_after_hours, panel_title, "
                    "panel_description, panel_color, banner_url, "
                    "panel_channel_id, panel_message_id "
                    "FROM ticket_settings WHERE guild_id = %s",
                    (guild_id,),
                )
                row = await cur.fetchone()
                return dict(row) if row else None

    async def set_settings(
        self,
        guild_id: int,
        parent_category_id: int,
        support_role_id: int,
        log_channel_id: int,
        max_open_per_user: int,
        reminder_after_hours: int = 0,
    ):
        await self.ensure_connection()
        async with self.pool.acquire() as conn:
            async with conn.cursor() as cur:
                await cur.execute(
                    """
                    INSERT INTO ticket_settings
                        (guild_id, parent_category_id, support_role_id, log_channel_id,
                         max_open_per_user, reminder_after_hours)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    ON DUPLICATE KEY UPDATE
                        parent_category_id = VALUES(parent_category_id),
                        support_role_id = VALUES(support_role_id),
                        log_channel_id = VALUES(log_channel_id),
                        max_open_per_user = VALUES(max_open_per_user),
                        reminder_after_hours = VALUES(reminder_after_hours)
                    """,
                    (
                        guild_id,
                        parent_category_id,
                        support_role_id,
                        log_channel_id,
                        max_open_per_user,
                        reminder_after_hours,
                    ),
                )
            await conn.commit()

    async def set_panel_settings(
        self,
        guild_id: int,
        title: str,
        description: str,
        color: str,
        banner_url: str = None,
    ):
        await self.ensure_connection()
        async with self.pool.acquire() as conn:
            async with conn.cursor() as cur:
                await cur.execute(
                    "UPDATE ticket_settings SET panel_title = %s, panel_description = %s, "
                    "panel_color = %s, banner_url = %s WHERE guild_id = %s",
                    (title, description, color, banner_url, guild_id),
                )
                updated = cur.rowcount > 0
            await conn.commit()
        return updated

    async def set_panel_message(self, guild_id: int, channel_id: int, message_id: int):
        await self.ensure_connection()
        async with self.pool.acquire() as conn:
            async with conn.cursor() as cur:
                await cur.execute(
                    "UPDATE ticket_settings SET panel_channel_id = %s, panel_message_id = %s "
                    "WHERE guild_id = %s",
                    (channel_id, message_id, guild_id),
                )
            await conn.commit()

    async def get_categories(self, guild_id: int):
        await self.ensure_connection()
        async with self.pool.acquire() as conn:
            async with conn.cursor(aiomysql.DictCursor) as cur:
                await cur.execute(
                    "SELECT id, name, description, questions, discord_category_id FROM ticket_categories "
                    "WHERE guild_id = %s AND is_active = 1 ORDER BY id",
                    (guild_id,),
                )
                return [dict(row) for row in await cur.fetchall()]

    async def add_category(
        self, guild_id: int, name: str, description: str, questions: str,
        discord_category_id: int = None,
    ) -> int:
        await self.ensure_connection()
        async with self.pool.acquire() as conn:
            async with conn.cursor() as cur:
                await cur.execute(
                    "INSERT INTO ticket_categories "
                    "(guild_id, name, description, questions, discord_category_id) "
                    "VALUES (%s, %s, %s, %s, %s)",
                    (guild_id, name, description, questions, discord_category_id),
                )
                category_id = cur.lastrowid
            await conn.commit()
        return category_id

    async def update_category(
        self, guild_id: int, category_id: int, name: str, description: str,
        questions: str, discord_category_id: int = None,
    ) -> bool:
        await self.ensure_connection()
        async with self.pool.acquire() as conn:
            async with conn.cursor() as cur:
                await cur.execute(
                    "UPDATE ticket_categories SET name = %s, description = %s, "
                    "questions = %s, discord_category_id = %s "
                    "WHERE guild_id = %s AND id = %s AND is_active = 1",
                    (name, description, questions, discord_category_id, guild_id, category_id),
                )
                updated = cur.rowcount > 0
            await conn.commit()
        return updated

    async def remove_category(self, guild_id: int, category_id: int):
        await self.ensure_connection()
        async with self.pool.acquire() as conn:
            async with conn.cursor() as cur:
                await cur.execute(
                    "UPDATE ticket_categories SET is_active = 0 "
                    "WHERE guild_id = %s AND id = %s",
                    (guild_id, category_id),
                )
            await conn.commit()

    async def count_open_tickets(self, guild_id: int, owner_id: int) -> int:
        await self.ensure_connection()
        async with self.pool.acquire() as conn:
            async with conn.cursor(aiomysql.DictCursor) as cur:
                await cur.execute(
                    "SELECT COUNT(*) AS total FROM tickets "
                    "WHERE guild_id = %s AND owner_id = %s AND status = 'open'",
                    (guild_id, owner_id),
                )
                row = await cur.fetchone()
                return int(row["total"])

    async def create_ticket(
        self,
        guild_id: int,
        channel_id: int,
        owner_id: int,
        category_id: int,
    ) -> int:
        await self.ensure_connection()
        async with self.pool.acquire() as conn:
            async with conn.cursor() as cur:
                await cur.execute(
                    "INSERT INTO tickets "
                    "(guild_id, channel_id, owner_id, category_id, last_activity) "
                    "VALUES (%s, %s, %s, %s, NOW())",
                    (guild_id, channel_id, owner_id, category_id),
                )
                ticket_id = cur.lastrowid
            await conn.commit()
        return ticket_id

    async def get_ticket(self, channel_id: int):
        await self.ensure_connection()
        async with self.pool.acquire() as conn:
            async with conn.cursor(aiomysql.DictCursor) as cur:
                await cur.execute(
                    "SELECT id, guild_id, channel_id, owner_id, category_id, status, "
                    "assigned_to, priority, close_reason, created_at, closed_at, "
                    "closed_by, last_activity FROM tickets WHERE channel_id = %s",
                    (channel_id,),
                )
                row = await cur.fetchone()
                return dict(row) if row else None

    async def set_ticket_status(
        self,
        channel_id: int,
        status: str,
        closed_by: int = None,
        close_reason: str = None,
    ):
        if status not in {"open", "closed"}:
            raise ValueError("Ticket status must be 'open' or 'closed'")
        await self.ensure_connection()
        async with self.pool.acquire() as conn:
            async with conn.cursor() as cur:
                if status == "closed":
                    await cur.execute(
                        "UPDATE tickets SET status = 'closed', closed_at = NOW(), "
                        "closed_by = %s, close_reason = %s, last_activity = NOW() "
                        "WHERE channel_id = %s",
                        (closed_by, close_reason, channel_id),
                    )
                else:
                    await cur.execute(
                        "UPDATE tickets SET status = 'open', closed_at = NULL, "
                        "closed_by = NULL, close_reason = NULL, last_activity = NOW(), "
                        "last_reminded_at = NULL WHERE channel_id = %s",
                        (channel_id,),
                    )
            await conn.commit()

    async def claim_ticket(self, channel_id: int, user_id: int):
        await self.ensure_connection()
        async with self.pool.acquire() as conn:
            async with conn.cursor() as cur:
                await cur.execute(
                    "UPDATE tickets SET assigned_to = %s WHERE channel_id = %s "
                    "AND status = 'open' AND assigned_to IS NULL",
                    (user_id, channel_id),
                )
                changed = cur.rowcount > 0
            await conn.commit()
        return changed

    async def release_ticket(self, channel_id: int, expected_user_id: int = None):
        await self.ensure_connection()
        async with self.pool.acquire() as conn:
            async with conn.cursor() as cur:
                if expected_user_id is None:
                    await cur.execute(
                        "UPDATE tickets SET assigned_to = NULL "
                        "WHERE channel_id = %s AND status = 'open'",
                        (channel_id,),
                    )
                else:
                    await cur.execute(
                        "UPDATE tickets SET assigned_to = NULL "
                        "WHERE channel_id = %s AND status = 'open' AND assigned_to = %s",
                        (channel_id, expected_user_id),
                    )
                changed = cur.rowcount > 0
            await conn.commit()
        return changed

    async def set_priority(self, channel_id: int, priority: str):
        if priority not in {"low", "normal", "high", "urgent"}:
            raise ValueError("Unsupported ticket priority")
        await self.ensure_connection()
        async with self.pool.acquire() as conn:
            async with conn.cursor() as cur:
                await cur.execute(
                    "UPDATE tickets SET priority = %s WHERE channel_id = %s AND status = 'open'",
                    (priority, channel_id),
                )
                changed = cur.rowcount > 0
            await conn.commit()
        return changed

    async def get_tickets(self, guild_id: int, status: str = None, limit: int = 25):
        if status not in {None, "open", "closed"}:
            raise ValueError("Ticket status must be open or closed")
        limit = max(1, min(int(limit), 100))
        query = (
            "SELECT t.id, t.channel_id, t.owner_id, t.status, t.assigned_to, "
            "t.priority, t.created_at, t.last_activity, c.name AS category_name "
            "FROM tickets t LEFT JOIN ticket_categories c ON c.id = t.category_id "
            "WHERE t.guild_id = %s"
        )
        parameters = [guild_id]
        if status is not None:
            query += " AND t.status = %s"
            parameters.append(status)
        query += " ORDER BY CASE WHEN t.status = 'open' THEN 0 ELSE 1 END, t.created_at DESC LIMIT %s"
        parameters.append(limit)

        await self.ensure_connection()
        async with self.pool.acquire() as conn:
            async with conn.cursor(aiomysql.DictCursor) as cur:
                await cur.execute(query, tuple(parameters))
                return [dict(row) for row in await cur.fetchall()]

    async def get_ticket_stats(self, guild_id: int):
        await self.ensure_connection()
        async with self.pool.acquire() as conn:
            async with conn.cursor(aiomysql.DictCursor) as cur:
                await cur.execute(
                    "SELECT status, priority, COUNT(*) AS total FROM tickets "
                    "WHERE guild_id = %s GROUP BY status, priority",
                    (guild_id,),
                )
                return [dict(row) for row in await cur.fetchall()]

    async def get_closed_ticket_times(self, guild_id: int):
        await self.ensure_connection()
        async with self.pool.acquire() as conn:
            async with conn.cursor(aiomysql.DictCursor) as cur:
                await cur.execute(
                    "SELECT created_at, closed_at FROM tickets "
                    "WHERE guild_id = %s AND closed_at IS NOT NULL",
                    (guild_id,),
                )
                return [dict(row) for row in await cur.fetchall()]

    async def list_ticket_channels(self):
        await self.ensure_connection()
        async with self.pool.acquire() as conn:
            async with conn.cursor() as cur:
                await cur.execute("SELECT channel_id FROM tickets")
                return {int(row[0]) for row in await cur.fetchall()}

    async def update_ticket_activity(self, channel_id: int):
        await self.ensure_connection()
        async with self.pool.acquire() as conn:
            async with conn.cursor() as cur:
                await cur.execute(
                    "UPDATE tickets SET last_activity = NOW(), last_reminded_at = NULL "
                    "WHERE channel_id = %s AND status = 'open'",
                    (channel_id,),
                )
            await conn.commit()

    async def get_reminder_candidates(self):
        await self.ensure_connection()
        async with self.pool.acquire() as conn:
            async with conn.cursor(aiomysql.DictCursor) as cur:
                await cur.execute(
                    """
                    SELECT t.guild_id, t.channel_id, t.owner_id, t.last_activity,
                           t.last_reminded_at, s.support_role_id, s.reminder_after_hours
                    FROM tickets t
                    JOIN ticket_settings s ON s.guild_id = t.guild_id
                    WHERE t.status = 'open' AND s.reminder_after_hours > 0
                    """
                )
                return [dict(row) for row in await cur.fetchall()]

    async def mark_ticket_reminded(self, channel_id: int):
        await self.ensure_connection()
        async with self.pool.acquire() as conn:
            async with conn.cursor() as cur:
                await cur.execute(
                    "UPDATE tickets SET last_reminded_at = NOW() "
                    "WHERE channel_id = %s AND status = 'open'",
                    (channel_id,),
                )
            await conn.commit()

    async def add_participant(self, channel_id: int, user_id: int, added_by: int):
        await self.ensure_connection()
        async with self.pool.acquire() as conn:
            async with conn.cursor() as cur:
                await cur.execute(
                    "INSERT IGNORE INTO ticket_participants "
                    "(channel_id, user_id, added_by) VALUES (%s, %s, %s)",
                    (channel_id, user_id, added_by),
                )
                added = cur.rowcount > 0
            await conn.commit()
        return added

    async def remove_participant(self, channel_id: int, user_id: int):
        await self.ensure_connection()
        async with self.pool.acquire() as conn:
            async with conn.cursor() as cur:
                await cur.execute(
                    "DELETE FROM ticket_participants WHERE channel_id = %s AND user_id = %s",
                    (channel_id, user_id),
                )
                removed = cur.rowcount > 0
            await conn.commit()
        return removed

    async def get_participants(self, channel_id: int):
        await self.ensure_connection()
        async with self.pool.acquire() as conn:
            async with conn.cursor() as cur:
                await cur.execute(
                    "SELECT user_id FROM ticket_participants WHERE channel_id = %s ORDER BY id",
                    (channel_id,),
                )
                return [int(row[0]) for row in await cur.fetchall()]

    async def add_template(self, guild_id: int, name: str, content: str):
        await self.ensure_connection()
        async with self.pool.acquire() as conn:
            async with conn.cursor() as cur:
                await cur.execute(
                    "INSERT INTO ticket_templates (guild_id, name, content) VALUES (%s, %s, %s)",
                    (guild_id, name, content),
                )
            await conn.commit()

    async def remove_template(self, guild_id: int, name: str):
        await self.ensure_connection()
        async with self.pool.acquire() as conn:
            async with conn.cursor() as cur:
                await cur.execute(
                    "DELETE FROM ticket_templates WHERE guild_id = %s AND LOWER(name) = LOWER(%s)",
                    (guild_id, name),
                )
                removed = cur.rowcount > 0
            await conn.commit()
        return removed

    async def get_template(self, guild_id: int, name: str):
        await self.ensure_connection()
        async with self.pool.acquire() as conn:
            async with conn.cursor(aiomysql.DictCursor) as cur:
                await cur.execute(
                    "SELECT name, content FROM ticket_templates "
                    "WHERE guild_id = %s AND LOWER(name) = LOWER(%s)",
                    (guild_id, name),
                )
                row = await cur.fetchone()
                return dict(row) if row else None

    async def get_templates(self, guild_id: int):
        await self.ensure_connection()
        async with self.pool.acquire() as conn:
            async with conn.cursor(aiomysql.DictCursor) as cur:
                await cur.execute(
                    "SELECT name, content FROM ticket_templates WHERE guild_id = %s ORDER BY name",
                    (guild_id,),
                )
                return [dict(row) for row in await cur.fetchall()]

    async def add_ticket_event(
        self,
        guild_id: int,
        channel_id: int,
        actor_id: int,
        event_type: str,
        details: str = None,
    ):
        await self.ensure_connection()
        async with self.pool.acquire() as conn:
            async with conn.cursor() as cur:
                await cur.execute(
                    "INSERT INTO ticket_events "
                    "(guild_id, channel_id, actor_id, event_type, details) "
                    "VALUES (%s, %s, %s, %s, %s)",
                    (guild_id, channel_id, actor_id, event_type, details),
                )
            await conn.commit()

    async def get_ticket_events(self, channel_id: int):
        await self.ensure_connection()
        async with self.pool.acquire() as conn:
            async with conn.cursor(aiomysql.DictCursor) as cur:
                await cur.execute(
                    "SELECT actor_id, event_type, details, created_at "
                    "FROM ticket_events WHERE channel_id = %s ORDER BY id",
                    (channel_id,),
                )
                return [dict(row) for row in await cur.fetchall()]

    async def delete_ticket(self, channel_id: int):
        await self.ensure_connection()
        async with self.pool.acquire() as conn:
            async with conn.cursor() as cur:
                await cur.execute("DELETE FROM ticket_events WHERE channel_id = %s", (channel_id,))
                await cur.execute("DELETE FROM ticket_participants WHERE channel_id = %s", (channel_id,))
                await cur.execute("DELETE FROM tickets WHERE channel_id = %s", (channel_id,))
            await conn.commit()
