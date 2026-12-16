"""
ManagerX Discord Bot - Main Entry Point
========================================

Copyright (c) 2025 OPPRO.NET Network
Version: 2.1.0
"""

# =============================================================================
# IMPORTS
# =============================================================================
import asyncio
import os
from pathlib import Path
from pathlib import PurePosixPath
from datetime import datetime
import subprocess
import sys
import stat
import zipfile

BASEDIR = Path(__file__).resolve().parent


def limit_installer_resources() -> None:
    """Begrenzt pip und Paket-Builds auf maximal etwa 50 Prozent der CPUs."""
    try:
        os.nice(10)
    except (AttributeError, OSError, PermissionError):
        pass

    try:
        available = os.sched_getaffinity(0)
        if available:
            cpu_limit = max(1, len(available) // 2)
            os.sched_setaffinity(0, sorted(available)[:cpu_limit])
    except (AttributeError, OSError):
        pass


def ensure_requirements() -> None:
    """Installiert die Projektabhängigkeiten vor dem Laden externer Module."""
    requirements_file = next(
        (
            candidate
            for candidate in (
                BASEDIR / "requirements" / "req.txt",
                BASEDIR / "req.txt",
            )
            if candidate.is_file()
        ),
        None,
    )
    if os.environ.get("MANAGERX_SKIP_REQUIREMENTS") == "1":
        return
    if requirements_file is None:
        raise RuntimeError(
            "Requirements-Datei nicht gefunden: "
            f"{BASEDIR / 'requirements' / 'req.txt'} oder {BASEDIR / 'req.txt'}"
        )

    print("ManagerX: Prüfe Python-Abhängigkeiten...")
    installer_env = os.environ.copy()
    installer_env.update(
        {
            "PIP_DISABLE_PIP_VERSION_CHECK": "1",
            "PIP_PREFER_BINARY": "1",
            "MAKEFLAGS": "-j1",
            "CMAKE_BUILD_PARALLEL_LEVEL": "1",
            "MAX_CONCURRENCY": "1",
        }
    )
    subprocess.run(
        [
            sys.executable,
            "-m",
            "pip",
            "install",
            "-r",
            str(requirements_file),
            "--disable-pip-version-check",
        ],
        check=True,
        cwd=str(BASEDIR),
        env=installer_env,
        preexec_fn=limit_installer_resources if os.name == "posix" else None,
    )


ensure_requirements()

import discord
from discord.ext import commands
from colorama import Fore, Style, init as colorama_init
from dotenv import load_dotenv
import yaml
import ezcord
from ezcord import CogLog
from fastapi import FastAPI, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import PlainTextResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException
from uvicorn import Server, Config

# Logger (muss existieren!)
from logger import logger

# =============================================================================
# SETUP
# =============================================================================
# =============================================================================
# SETUP & CONFIG
# =============================================================================
CONFIG_PATH = BASEDIR / 'config' / 'config.yaml'
with open(CONFIG_PATH, 'r', encoding='utf-8') as config_file:
    startup_config = yaml.safe_load(config_file) or {}
runtime_config = startup_config.get('runtime', {})
environment = os.environ.get(
    'MANAGERX_ENVIRONMENT',
    runtime_config.get('environment', 'production'),
)
if not isinstance(environment, str) or environment.strip().lower() not in ('production', 'test'):
    raise RuntimeError("MANAGERX_ENVIRONMENT/runtime.environment muss 'production' oder 'test' sein.")
environment = environment.strip().lower()
os.environ['MANAGERX_ENVIRONMENT'] = environment
env_path = BASEDIR / 'config' / f'.env.{environment}'
if not env_path.is_file():
    raise FileNotFoundError(f"Umgebungsdatei fehlt: {env_path}")
load_dotenv(dotenv_path=env_path)

# Lokale Module aus src/bot/core
from src.bot.core.config import ConfigLoader, BotConfig
from src.bot.core.bot_setup import BotSetup
from src.bot.core.cog_manager import CogManager
from src.bot.core.database import DatabaseManager
from src.bot.core.dashboard import DashboardTask
from src.bot.core.utils import print_logo

# Early config load (must happen before module-level usage)
config_loader = ConfigLoader(BASEDIR)
config = config_loader.load()


def resolve_api_port() -> int:
    """Nutzt zuerst den vom Hosting-Panel zugewiesenen Port."""
    port_value = (
        os.environ.get("SERVER_PORT")
        or os.environ.get("PORT")
        or os.environ.get("MANAGERX_API_PORT")
        or BotConfig.api.port
    )
    try:
        port = int(port_value)
    except (TypeError, ValueError) as exc:
        raise RuntimeError(f"Ungültiger API-Port: {port_value!r}") from exc
    if not 1 <= port <= 65535:
        raise RuntimeError(f"API-Port muss zwischen 1 und 65535 liegen, erhalten: {port}")
    return port


API_PORT = resolve_api_port()

# API Routes & Translation
from src.api.dashboard.routes import set_bot_instance, dashboard_main_router
from src.api.public.routes import router as public_router
from src.api.admin.routes import router as admin_router
from fastapi import APIRouter
from mxmariadb import TranslationHandler, BlacklistDatabase

colorama_init(autoreset=True)

print(f"[{Fore.BLUE}DEBUG{Style.RESET_ALL}] Translation Config: {BotConfig.translation}")
print(f"[{Fore.BLUE}DEBUG{Style.RESET_ALL}] Translation Path: {BotConfig.translation.path} (Type: {type(BotConfig.translation.path)})")

TranslationHandler.settings(
    path=str(BotConfig.translation.path) if BotConfig.translation.path else "translation/messages",
    default_lang=BotConfig.translation.default_lang,
    fallback_langs=tuple(BotConfig.translation.fallback_langs),
    logging=False,
    colored=False,
    log_level="DEBUG"
)

# Sys-Path
if str(BASEDIR) not in sys.path:
    sys.path.append(str(BASEDIR))

# =============================================================================
# FASTAPI SETUP
# =============================================================================
app = FastAPI(
    title="ManagerX Dashboard API",
    description="Live Bot Status & Statistiken API",
    version=BotConfig.VERSION
)

# CORS aktivieren
app.add_middleware(
    CORSMiddleware,
    allow_origins=BotConfig.api.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# API v1 Router erstellen und Sub-Router einbinden
api_v1 = APIRouter(prefix="/v1")
api_v1.include_router(dashboard_main_router) # /v1/dashboard/...
api_v1.include_router(public_router)         # /v1/public/...
api_v1.include_router(admin_router)          # /v1/admin/...

app.include_router(api_v1)

# CMS Media Uploads als statische Dateien bereitstellen
_uploads_dir = BASEDIR / "public" / "uploads" / "cms"
_uploads_dir.mkdir(parents=True, exist_ok=True)
app.mount("/uploads/cms", StaticFiles(directory=str(_uploads_dir)), name="cms_uploads")

_ticket_uploads_dir = BASEDIR / "public" / "uploads" / "tickets"
_ticket_uploads_dir.mkdir(parents=True, exist_ok=True)
app.mount(
    "/uploads/tickets",
    StaticFiles(directory=str(_ticket_uploads_dir)),
    name="ticket_uploads",
)

_webprofile_uploads_dir = BASEDIR / "public" / "uploads" / "webprofiles"
_webprofile_uploads_dir.mkdir(parents=True, exist_ok=True)
app.mount(
    "/uploads/webprofiles",
    StaticFiles(directory=str(_webprofile_uploads_dir)),
    name="webprofile_uploads",
)


class DashboardStaticFiles(StaticFiles):
    async def get_response(self, path: str, scope):
        async def html_response(file_path: str):
            response = await super(DashboardStaticFiles, self).get_response(file_path, scope)
            response.headers["Cache-Control"] = "no-cache, must-revalidate"
            return response

        accept = dict(scope.get("headers", [])).get(b"accept", b"")
        request_path = scope.get("path", "")
        is_reserved_path = (
            request_path in {"/v1", "/uploads"}
            or request_path.startswith(("/v1/", "/uploads/"))
        )
        if is_reserved_path or b"text/html" not in accept:
            return await super().get_response(path, scope)

        try:
            response = await super().get_response(path, scope)
        except StarletteHTTPException as exc:
            if exc.status_code != 404:
                raise
            response = None

        if response is None or response.status_code == 404:
            return await html_response("index.html")
        response.headers["Cache-Control"] = "no-cache, must-revalidate"
        return response


@app.get("/robots.txt", response_class=PlainTextResponse)
async def robots():
    """Disallow all crawlers for the API."""
    return "User-agent: *\nDisallow: /"


_web_build_dir = BASEDIR / "build"


def ensure_web_build() -> None:
    """Stellt den vorgebauten Dashboard-Build ohne Node.js bereit."""
    index_file = _web_build_dir / "index.html"
    archive_path = BASEDIR / "build.zip"
    should_extract = not index_file.is_file()
    if archive_path.is_file() and index_file.is_file():
        should_extract = archive_path.stat().st_mtime > index_file.stat().st_mtime

    if should_extract:
        if not archive_path.is_file():
            raise RuntimeError(
                f"Dashboard-Build fehlt ({index_file}) und {archive_path} wurde nicht gefunden."
            )

        with zipfile.ZipFile(archive_path) as archive:
            members = []
            build_root = _web_build_dir.resolve()
            for member in archive.infolist():
                normalized_name = member.filename.replace("\\", "/")
                member_path = PurePosixPath(normalized_name)
                parts = member_path.parts
                if (
                    not parts
                    or member_path.is_absolute()
                    or ".." in parts
                    or any(":" in part for part in parts)
                ):
                    raise RuntimeError(f"Ungültiger Dateipfad im Dashboard-Archiv: {member.filename}")
                # Dashboard archives are commonly packaged with build contents
                # at the ZIP root; older archives may contain a leading build/.
                if parts[0] == "build":
                    parts = parts[1:]
                    if not parts and normalized_name.rstrip("/") == "build":
                        continue
                if not parts:
                    raise RuntimeError(f"Ungültiger Dateipfad im Dashboard-Archiv: {member.filename}")
                if stat.S_ISLNK(member.external_attr >> 16):
                    raise RuntimeError(f"Symlinks sind im Dashboard-Archiv nicht erlaubt: {member.filename}")
                target = build_root.joinpath(*parts).resolve()
                if not target.is_relative_to(build_root):
                    raise RuntimeError(f"Dateipfad liegt außerhalb des Dashboard-Builds: {member.filename}")
                member.filename = "/".join(parts) + ("/" if normalized_name.endswith("/") else "")
                members.append(member)

            archive.extractall(_web_build_dir, members=members)
        index_file.touch()
        logger.info("API", f"Dashboard-Build aus {archive_path} bereitgestellt")

    if not index_file.is_file():
        raise RuntimeError(f"Dashboard-Build konnte nicht bereitgestellt werden: {index_file}")


ensure_web_build()
app.mount("/", DashboardStaticFiles(directory=str(_web_build_dir), html=True), name="web")
logger.info("API", f"Dashboard-Webseite aus {_web_build_dir} wird bereitgestellt")


async def start_webserver():
    """Startet den FastAPI Webserver"""
    server_config = Config(
        app=app, 
        host=BotConfig.api.host, 
        port=API_PORT,
        log_level=BotConfig.api.log_level
    )
    server = Server(server_config)
    logger.success("API", f"FastAPI-Server läuft auf http://{BotConfig.api.host}:{API_PORT}")
    await server.serve()

# =============================================================================
# MAIN EXECUTION
# =============================================================================
if __name__ == '__main__':
    # Logo ausgeben
    print_logo()
    
    logger.info("BOT", "Konfiguration bereits geladen (Early Load)")
    
    # Bot erstellen
    logger.info("BOT", "Initialisiere Bot...")
    bot_setup = BotSetup(config)
    bot = bot_setup.create_bot()
    
    # Speichere Bot Start-Zeit für Uptime-Berechnung
    bot.start_time = discord.utils.utcnow()
    
    # Übergebe Bot-Instanz an die API-Routes
    set_bot_instance(bot)
    logger.info("API", "Bot-Instanz an Dashboard-API übergeben")
    
    # Datenbank initialisieren
    db_manager = DatabaseManager()
    if not db_manager.initialize(bot):
        logger.warn("DATABASE", "Bot läuft ohne Datenbank weiter...")
    else:
        logger.success("DATABASE", "Datenbank erfolgreich initialisiert")
    
    # Dashboard-Task registrieren
    dashboard = DashboardTask(bot, BASEDIR)
    dashboard.register()
    
    # Dashboard starten
    dashboard.start()
    
    # --- NEU: Webserver direkt beim Start in den Loop hängen ---
    # Wir starten den Webserver, bevor der Bot den Loop blockiert
    bot.loop.create_task(start_webserver())
    logger.info("API", "Webserver-Task im Hintergrund gestartet")
    
    @bot.event
    async def on_ready():
        logger.success("BOT", f"Logged in as {bot.user.name}")
        
        # Bot-Status
        if BotConfig.features.get('bot_status', True):
            status_text = str(BotConfig.bot.status_text).replace("{version}", BotConfig.VERSION)
            status_type = str(BotConfig.bot.status_type).lower()
            activity_types = {
                "playing": discord.ActivityType.playing,
                "listening": discord.ActivityType.listening,
                "watching": discord.ActivityType.watching,
                "competing": discord.ActivityType.competing,
            }
            await bot.change_presence(
                activity=discord.Activity(
                    type=activity_types.get(status_type, discord.ActivityType.watching),
                    name=status_text
                )
            )
            
        # --- LIMIT CHECK START ---
        all_cmds = bot.pending_application_commands
        # Wir zählen nur die echten Top-Level Slash Commands (Slots)
        root_slots = [c for c in all_cmds if isinstance(c, discord.SlashCommand)]
            
        logger.info("LIMITS", f"EzCord zählt (alle Funktionen): {len(bot.commands)}")
        logger.info("LIMITS", f"Discord-API Slots belegt: {len(root_slots)} / 100")
        # --- LIMIT CHECK ENDE ---

    @bot.check
    async def global_blacklist_check(ctx: discord.ApplicationContext):
        """Checks if the user is on the global blacklist."""
        # Bot owners are always exempt
        if ctx.author.id in BotConfig.security.bot_owners:
            return True
            
        try:
            db = BlacklistDatabase()
            await db.ensure_connection()
            ban_info = await db.is_blacklisted(str(ctx.author.id))
            
            if ban_info:
                embed = discord.Embed(
                    title="🚫 Globaler Ausschluss",
                    description=(
                        f"Du wurdest von der Nutzung von **{bot.user.name}** ausgeschlossen.\n\n"
                        f"**Grund:** `{ban_info['reason']}`\n"
                        f"**Datum:** `{ban_info['created_at'].strftime('%d.%m.%Y')}`\n\n"
                        "Solltest du glauben, dass dies ein Fehler ist, wende dich bitte an unseren Support."
                    ),
                    color=discord.Color.from_rgb(244, 63, 94) # Rose-500
                )
                embed.set_footer(text="System: Global Blacklist")
                await ctx.respond(embed=embed, ephemeral=True)
                return False
        except Exception as e:
            logger.error("BLACKLIST", f"Fehler beim Blacklist-Check: {e}")
            
        return True

    @bot.before_invoke
    async def maintenance_check(ctx: discord.ApplicationContext):
        """Global check for maintenance mode."""
        if BotConfig.bot.maintenance_mode:
            # Owners are exempt
            if ctx.author.id in BotConfig.security.bot_owners:
                return
            
            embed = discord.Embed(
                title="🔧 Wartungsmodus",
                description="Der Bot befindet sich aktuell im Wartungsmodus.\nBitte versuche es später erneut.",
                color=discord.Color.from_rgb(*BotConfig.ui.colors.warning)
            )
            embed.add_field(name="Support", value=BotConfig.links.support)
            await ctx.respond(embed=embed, ephemeral=True)
            raise commands.CheckFailure("Maintenance Mode Active")

    @bot.event
    async def on_application_command_completion(ctx: discord.ApplicationContext):
        """Track command usage across all guilds."""
        if ctx.guild and hasattr(bot, 'stats_db'):
            try:
                await bot.stats_db.log_command(ctx.guild.id, ctx.command.qualified_name)
            except Exception as e:
                logger.error("STATS", f"Fehler beim Loggen des Commands: {e}")

    # Minimaler KeepAlive Cog
    class KeepAlive(discord.ext.commands.Cog):
        def __init__(self, bot):
            self.bot = bot
        
        @discord.ext.commands.Cog.listener()
        async def on_ready(self):
            logger.info("KEEPALIVE", "KeepAlive Cog aktiv - Bot bleibt online")
    
    bot.add_cog(KeepAlive(bot))
    logger.success("BOT", "KeepAlive Cog geladen")
    
    # Cogs laden
    logger.info("BOT", "Lade Cogs...")
    cog_manager = CogManager(BotConfig.features.get('cogs', {}))
    ignored = cog_manager.get_ignored_cogs()
    
    bot.load_cogs(
        "src/bot/cogs",
        subdirectories=True,
        ignored_cogs=ignored,
    )
    logger.success("BOT", "Cogs geladen")
    
    # Token prüfen
    if not BotConfig.TOKEN:
        logger.critical("DEBUG", "Kein TOKEN in .env gefunden!")
        sys.exit(1)
    
    # Bot starten
    logger.info("BOT", "Starte Bot...")
    try:
        bot.run(BotConfig.TOKEN)
    except discord.LoginFailure:
        logger.critical("BOT", "Ungültiger Token!")
        sys.exit(1)
    except Exception as e:
        logger.critical("BOT", f"Bot-Start fehlgeschlagen: {e}")
        sys.exit(1)
