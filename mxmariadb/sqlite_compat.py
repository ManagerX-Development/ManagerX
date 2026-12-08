import asyncio
import logging
import re
import sqlite3
from datetime import date, datetime
from pathlib import Path

import aiosqlite

logger = logging.getLogger(__name__)


def _convert_date(value):
    return date.fromisoformat(value.decode("utf-8"))


def _convert_datetime(value):
    return datetime.fromisoformat(value.decode("utf-8"))


sqlite3.register_converter("DATE", _convert_date)
sqlite3.register_converter("DATETIME", _convert_datetime)
sqlite3.register_converter("TIMESTAMP", _convert_datetime)


def _find_matching_paren(value: str, opening: int) -> int:
    depth = 0
    quote = None
    index = opening
    while index < len(value):
        char = value[index]
        if quote:
            if char == quote:
                if index + 1 < len(value) and value[index + 1] == quote:
                    index += 1
                else:
                    quote = None
            elif char == "\\":
                index += 1
        elif char in ("'", '"', "`"):
            quote = char
        elif char == "(":
            depth += 1
        elif char == ")":
            depth -= 1
            if depth == 0:
                return index
        index += 1
    raise ValueError("Unclosed parenthesis in SQL statement")


def _split_top_level(value: str) -> list:
    parts = []
    start = 0
    depth = 0
    quote = None
    index = 0
    while index < len(value):
        char = value[index]
        if quote:
            if char == quote:
                if index + 1 < len(value) and value[index + 1] == quote:
                    index += 1
                else:
                    quote = None
            elif char == "\\":
                index += 1
        elif char in ("'", '"', "`"):
            quote = char
        elif char == "(":
            depth += 1
        elif char == ")":
            depth -= 1
        elif char == "," and depth == 0:
            parts.append(value[start:index].strip())
            start = index + 1
        index += 1
    parts.append(value[start:].strip())
    return parts


def _normalize_ddl(query: str) -> str:
    query = re.sub(
        r"\b(?:BIGINT|MEDIUMINT|SMALLINT|TINYINT|INT)(?:\s*\(\s*\d+\s*\))?\s+AUTO_INCREMENT\s+PRIMARY\s+KEY\b",
        "INTEGER PRIMARY KEY AUTOINCREMENT",
        query,
        flags=re.IGNORECASE,
    )
    query = re.sub(r"\bENUM\s*\([^)]*\)", "TEXT", query, flags=re.IGNORECASE)
    query = re.sub(r"\b(?:LONGTEXT|MEDIUMTEXT|TINYTEXT)\b", "TEXT", query, flags=re.IGNORECASE)
    query = re.sub(
        r"\b(?:BIGINT|MEDIUMINT|SMALLINT|TINYINT|INT)(?:\s*\(\s*\d+\s*\))?\b",
        "INTEGER",
        query,
        flags=re.IGNORECASE,
    )
    query = re.sub(r"\b(?:FLOAT|DOUBLE)\b", "REAL", query, flags=re.IGNORECASE)
    query = re.sub(r"\bUNSIGNED\b", "", query, flags=re.IGNORECASE)
    query = re.sub(r"\s+ON\s+UPDATE\s+CURRENT_TIMESTAMP", "", query, flags=re.IGNORECASE)
    query = re.sub(
        r"\bDEFAULT\s+CURRENT_TIMESTAMP\b",
        "DEFAULT (datetime('now','localtime'))",
        query,
        flags=re.IGNORECASE,
    )
    return query


def _translate_create_table(query: str):
    match = re.match(
        r"(?P<prefix>\s*CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?)(?P<table>`?[A-Za-z_]\w*`?)\s*\(",
        query,
        flags=re.IGNORECASE,
    )
    if not match:
        return _normalize_ddl(query), []

    opening = match.end() - 1
    closing = _find_matching_paren(query, opening)
    table = match.group("table").strip("`")
    columns = []
    indexes = []
    update_columns = []

    for definition in _split_top_level(query[opening + 1:closing]):
        index_match = re.match(
            r"^(?P<unique>UNIQUE\s+)?(?:KEY|INDEX)(?:\s+(?P<name>`?[A-Za-z_]\w*`?))?\s*\((?P<columns>.+)\)$",
            definition,
            flags=re.IGNORECASE | re.DOTALL,
        )
        if index_match:
            index_columns = index_match.group("columns").strip()
            index_name = index_match.group("name")
            if index_name:
                index_name = index_name.strip("`")
            else:
                safe_columns = re.sub(r"[^A-Za-z0-9_]+", "_", index_columns).strip("_")
                index_name = "idx_{}_{}".format(table, safe_columns)
            index_name = "mxm_{}_{}".format(table, index_name)
            unique = "UNIQUE " if index_match.group("unique") else ""
            indexes.append(
                'CREATE {}INDEX IF NOT EXISTS "{}" ON "{}" ({})'.format(
                    unique, index_name, table, index_columns
                )
            )
            continue

        if re.search(r"\bON\s+UPDATE\s+CURRENT_TIMESTAMP\b", definition, re.IGNORECASE):
            column_match = re.match(r"`?([A-Za-z_]\w*)`?\s+", definition)
            if column_match:
                update_columns.append(column_match.group(1))
        columns.append(_normalize_ddl(definition))

    create_statement = "{}{} ({}){}".format(
        match.group("prefix"),
        match.group("table"),
        ", ".join(columns),
        query[closing + 1:],
    ).strip()
    triggers = []
    for column in update_columns:
        trigger_name = "mxm_{}_{}_update".format(table, column)
        triggers.append(
            'CREATE TRIGGER IF NOT EXISTS "{0}" AFTER UPDATE ON "{1}" '
            'FOR EACH ROW WHEN NEW."{2}" IS OLD."{2}" '
            'BEGIN UPDATE "{1}" SET "{2}" = datetime(\'now\',\'localtime\') '
            'WHERE rowid = NEW.rowid; END'.format(trigger_name, table, column)
        )
    return create_statement, indexes + triggers


def _translate_mysql_syntax(query: str) -> str:
    query = re.sub(r"\bINSERT\s+IGNORE\s+INTO\b", "INSERT OR IGNORE INTO", query, flags=re.IGNORECASE)
    query = re.sub(
        r"\s+ON\s+DUPLICATE\s+KEY\s+UPDATE\s+",
        " ON CONFLICT DO UPDATE SET ",
        query,
        flags=re.IGNORECASE,
    )
    query = re.sub(
        r"\bVALUES\s*\(\s*(`?[A-Za-z_]\w*`?)\s*\)",
        r"excluded.\1",
        query,
        flags=re.IGNORECASE,
    )
    query = re.sub(
        r"DATE_FORMAT\(\s*([^,]+?)\s*,\s*'%%Y-%%m-%%d'\s*\)",
        r"strftime('%Y-%m-%d', \1)",
        query,
        flags=re.IGNORECASE,
    )

    def translate_interval(match, operation):
        value = match.group("value")
        unit = match.group("unit").lower()
        expression = match.group("expression").strip()
        if expression.upper() == "NOW()":
            expression = "datetime('now','localtime')"
        elif expression.upper() == "CURDATE()":
            expression = "date('now','localtime')"
        modifier_sign = "-" if operation == "SUB" else "+"
        function = "date" if unit.startswith("day") and expression.startswith("date(") else "datetime"
        return "{}({}, '{}' || {} || ' {}')".format(
            function, expression, modifier_sign, value, unit.rstrip("s")
        )

    query = re.sub(
        r"DATE_SUB\(\s*(?P<expression>.+?)\s*,\s*INTERVAL\s+(?P<value>%s|\d+)\s+(?P<unit>DAY|HOUR|MINUTE|SECOND)\s*\)",
        lambda match: translate_interval(match, "SUB"),
        query,
        flags=re.IGNORECASE,
    )
    query = re.sub(
        r"DATE_ADD\(\s*(?P<expression>.+?)\s*,\s*INTERVAL\s+(?P<value>%s|\d+)\s+(?P<unit>DAY|HOUR|MINUTE|SECOND)\s*\)",
        lambda match: translate_interval(match, "ADD"),
        query,
        flags=re.IGNORECASE,
    )
    query = re.sub(r"\bNOW\s*\(\s*\)", "datetime('now','localtime')", query, flags=re.IGNORECASE)
    query = re.sub(r"\bCURDATE\s*\(\s*\)", "date('now','localtime')", query, flags=re.IGNORECASE)
    query = query.replace("%%", "%")
    return re.sub(r"%s", "?", query)


class SQLiteCursor:
    def __init__(self, connection):
        self._connection = connection
        self._context = None
        self._cursor = None

    async def __aenter__(self):
        self._context = self._connection.cursor()
        self._cursor = await self._context.__aenter__()
        return self

    async def __aexit__(self, exc_type, exc_value, traceback):
        return await self._context.__aexit__(exc_type, exc_value, traceback)

    async def _translate(self, query: str):
        query = query.strip().rstrip(";")
        constraint_match = re.match(
            r"ALTER\s+TABLE\s+`?([A-Za-z_]\w*)`?\s+ADD\s+CONSTRAINT\b",
            query,
            flags=re.IGNORECASE,
        )
        if constraint_match:
            foreign_key = re.search(
                r"FOREIGN\s+KEY\s*\(\s*`?([A-Za-z_]\w*)`?\s*\)\s*"
                r"REFERENCES\s+`?([A-Za-z_]\w*)`?\s*"
                r"\(\s*`?([A-Za-z_]\w*)`?\s*\)",
                query,
                flags=re.IGNORECASE,
            )
            table = constraint_match.group(1)
            safe_table = table.replace('"', '""')
            await self._cursor.execute('PRAGMA foreign_key_list("{}")'.format(safe_table))
            existing_keys = await self._cursor.fetchall()
            if foreign_key and any(
                row["from"].lower() == foreign_key.group(1).lower()
                and row["table"].lower() == foreign_key.group(2).lower()
                and row["to"].lower() == foreign_key.group(3).lower()
                for row in existing_keys
            ):
                return []
            logger.warning(
                "SQLite cannot add foreign-key constraints to an existing table (%s); "
                "new tables should define them in CREATE TABLE.",
                table,
            )
            return []

        alter_match = re.match(
            r"ALTER\s+TABLE\s+`?(?P<table>[A-Za-z_]\w*)`?\s+ADD\s+(?:COLUMN\s+)?"
            r"(?:IF\s+NOT\s+EXISTS\s+)?`?(?P<column>[A-Za-z_]\w*)`?",
            query,
            flags=re.IGNORECASE,
        )
        if alter_match:
            table = alter_match.group("table")
            column = alter_match.group("column")
            safe_table = table.replace('"', '""')
            await self._cursor.execute('PRAGMA table_info("{}")'.format(safe_table))
            existing_columns = await self._cursor.fetchall()
            if any(row["name"].lower() == column.lower() for row in existing_columns):
                return []
            query = re.sub(
                r"\bADD\s+(?:COLUMN\s+)?(?:IF\s+NOT\s+EXISTS\s+)?",
                "ADD COLUMN ",
                query,
                count=1,
                flags=re.IGNORECASE,
            )
            query = re.sub(r"\s+AFTER\s+`?[A-Za-z_]\w*`?\s*$", "", query, flags=re.IGNORECASE)
            if re.search(r"\bNOT\s+NULL\b", query, re.IGNORECASE) and not re.search(
                r"\bDEFAULT\b", query, re.IGNORECASE
            ):
                query = re.sub(r"\bNOT\s+NULL\b", "NOT NULL DEFAULT 0", query, count=1, flags=re.IGNORECASE)
            return [_normalize_ddl(query)]

        if re.match(r"\s*CREATE\s+TABLE\b", query, re.IGNORECASE):
            create_statement, additional_statements = _translate_create_table(query)
            existing_table = re.match(
                r"CREATE\s+TABLE\s+IF\s+NOT\s+EXISTS\s+`?([A-Za-z_]\w*)`?",
                query,
                flags=re.IGNORECASE,
            )
            if existing_table:
                await self._cursor.execute(
                    "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?",
                    (existing_table.group(1),),
                )
                if await self._cursor.fetchone():
                    return [_translate_mysql_syntax(create_statement)]
            statements = [create_statement] + additional_statements
            return [_translate_mysql_syntax(statement) for statement in statements]
        return [_translate_mysql_syntax(query)]

    async def execute(self, query, parameters=None):
        statements = await self._translate(query)
        for index, statement in enumerate(statements):
            await self._cursor.execute(
                statement,
                parameters if index == 0 and parameters is not None else (),
            )
        return self

    async def executemany(self, query, parameters):
        statements = await self._translate(query)
        if statements:
            if len(statements) != 1:
                raise ValueError("executemany does not support multiple translated SQL statements")
            await self._cursor.executemany(statements[0], parameters)
        return self

    async def fetchone(self):
        return await self._cursor.fetchone()

    async def fetchall(self):
        return await self._cursor.fetchall()

    async def fetchmany(self, size=None):
        if size is None:
            return await self._cursor.fetchmany()
        return await self._cursor.fetchmany(size)

    @property
    def rowcount(self):
        return self._cursor.rowcount

    @property
    def lastrowid(self):
        return self._cursor.lastrowid

    @property
    def description(self):
        return self._cursor.description

    async def close(self):
        await self._cursor.close()


class SQLiteConnection:
    def __init__(self, connection):
        self._connection = connection

    def cursor(self, *args, **kwargs):
        return SQLiteCursor(self._connection)

    async def commit(self):
        await self._connection.commit()

    async def rollback(self):
        await self._connection.rollback()


class _SQLiteAcquire:
    def __init__(self, pool):
        self._pool = pool
        self._connection = None

    async def __aenter__(self):
        await self._pool._semaphore.acquire()
        try:
            if self._pool._closed:
                raise RuntimeError("SQLite connection pool is closed")
            self._connection = await self._pool._open_connection()
            return SQLiteConnection(self._connection)
        except Exception:
            self._pool._semaphore.release()
            raise

    async def __aexit__(self, exc_type, exc_value, traceback):
        try:
            if self._connection is not None:
                self._pool._connections.discard(self._connection)
                await self._connection.close()
        finally:
            self._pool._semaphore.release()


class SQLitePool:
    def __init__(self, path: Path, maxsize: int = 15):
        self.path = Path(path)
        self._semaphore = asyncio.Semaphore(maxsize)
        self._journal_lock = asyncio.Lock()
        self._journal_ready = False
        self._connections = set()
        self._closed = False

    def acquire(self):
        return _SQLiteAcquire(self)

    async def _open_connection(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        connection = await aiosqlite.connect(
            str(self.path),
            timeout=30,
            detect_types=sqlite3.PARSE_DECLTYPES | sqlite3.PARSE_COLNAMES,
        )
        try:
            connection.row_factory = sqlite3.Row
            async with connection.execute("PRAGMA busy_timeout = 30000"):
                pass
            async with connection.execute("PRAGMA foreign_keys = ON"):
                pass
            async with self._journal_lock:
                if not self._journal_ready:
                    async with connection.execute("PRAGMA journal_mode = WAL"):
                        pass
                    self._journal_ready = True
        except Exception:
            await connection.close()
            raise
        self._connections.add(connection)
        return connection

    async def close(self):
        self._closed = True
        connections = list(self._connections)
        self._connections.clear()
        for connection in connections:
            await connection.close()
