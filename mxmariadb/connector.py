# Copyright (c) 2025 OPPRO.NET Network
import os
import aiomysql
import asyncio
import logging
import warnings
from dotenv import load_dotenv
from pathlib import Path
from mxmariadb.sqlite_compat import SQLitePool

env_path = (Path(__file__).parent.parent / 'config' / '.env').resolve()
if not env_path.exists():
    print(f"[CRITICAL] .env file not found at {env_path}")
load_dotenv(dotenv_path=env_path)

logger = logging.getLogger(__name__)


class MariaConnector:
    _pool = None
    _lock = asyncio.Lock()
    _initialized: set = set()
    _initializing: dict = {}
    _backend = None

    def __init__(self):
        from src.bot.core.config import BotConfig

        database_config = BotConfig.database
        self.backend = str(database_config.get("backend", "mariadb")).strip().lower()
        if self.backend not in {"mariadb", "sqlite"}:
            raise ValueError("database.backend in config.yaml must be 'mariadb' or 'sqlite'")
        sqlite_config = database_config.get("sqlite", {})
        if not isinstance(sqlite_config, dict):
            raise ValueError("database.sqlite in config.yaml must be a mapping")
        self.sqlite_path = Path(
            str(sqlite_config.get("path", "data/sqlite/managerx.sqlite3"))
        ).expanduser()
        if not self.sqlite_path.is_absolute():
            self.sqlite_path = (env_path.parent.parent / self.sqlite_path).resolve()
        # Hosting panels and Windows-written env files can leave a trailing CR/LF.
        # Strip it so DNS receives the hostname itself, not e.g. "db.example\r".
        self.host = (os.getenv("DB_HOST") or "127.0.0.1").strip()
        self.user = os.getenv("DB_USER")
        self.password = os.getenv("DB_PASSWORD")
        self.database = os.getenv("DB_NAME")
        self.port = int(os.getenv("DB_PORT", "3306").strip())

    @property
    def pool(self):
        return MariaConnector._pool

    async def connect(self):
        cls_name = type(self).__name__
        current_task = asyncio.current_task()
        initializing = MariaConnector._initializing.get(cls_name)
        if initializing is not None:
            if initializing is current_task:
                return
            await initializing
            return

        if MariaConnector._pool is None:
            if self.backend == "sqlite":
                MariaConnector._pool = SQLitePool(self.sqlite_path)
                logger.info("[DB] SQLite-Datenbank: %s", self.sqlite_path)
            else:
                if not self.user or not self.database:
                    logger.error(f"DB-Credentials fehlen in {env_path}")
                    raise RuntimeError("Datenbankzugangsdaten fehlen.")

                try:
                    logger.info(f"[DB] Verbinde zu {self.host}:{self.port} DB='{self.database}' als '{self.user}'...")
                    MariaConnector._pool = await aiomysql.create_pool(
                        host=self.host,
                        user=self.user,
                        password=self.password,
                        db=self.database,
                        port=self.port,
                        autocommit=False,
                        minsize=2,
                        maxsize=15,
                        echo=False,
                        pool_recycle=1800,        # Connections nach 30 Min recyclen
                        connect_timeout=10,       # Verbindungs-Timeout
                    )
                    logger.info("✅ MariaDB Pool erstellt.")
                except Exception as e:
                    logger.critical(f"❌ Pool-Erstellung fehlgeschlagen: {e}")
                    raise
            MariaConnector._backend = self.backend
        elif MariaConnector._backend != self.backend:
            raise RuntimeError(
                "The database backend cannot be changed while a connection pool is active"
            )

        if cls_name not in MariaConnector._initialized:
            MariaConnector._initializing[cls_name] = current_task
            try:
                with warnings.catch_warnings():
                    warnings.filterwarnings(
                        "ignore",
                        message=r"(?:Table .+ already exists|Duplicate column name .+|Duplicate key name .+)",
                        category=Warning,
                        module=r"aiomysql\.cursors",
                    )
                    await self.init_db()
                MariaConnector._initialized.add(cls_name)
                logger.info(f"[{cls_name}] init_db() erfolgreich.")
            except Exception as e:
                logger.critical(f"[{cls_name}] init_db() fehlgeschlagen: {e}")
                raise
            finally:
                MariaConnector._initializing.pop(cls_name, None)

    async def init_db(self):
        pass

    async def ensure_connection(self):
        cls_name = type(self).__name__
        if MariaConnector._pool is not None and cls_name in MariaConnector._initialized:
            return
        initializing = MariaConnector._initializing.get(cls_name)
        if initializing is asyncio.current_task():
            return
        if initializing is not None:
            await initializing
            return
        async with MariaConnector._lock:
            if MariaConnector._pool is None or cls_name not in MariaConnector._initialized:
                await self.connect()

    async def close(self):
        async with MariaConnector._lock:
            if MariaConnector._pool:
                if isinstance(MariaConnector._pool, SQLitePool):
                    await MariaConnector._pool.close()
                else:
                    MariaConnector._pool.close()
                    await MariaConnector._pool.wait_closed()
                MariaConnector._pool = None
                MariaConnector._backend = None
                MariaConnector._initialized.clear()
                MariaConnector._initializing.clear()
                logger.info("Datenbank-Pool geschlossen.")
