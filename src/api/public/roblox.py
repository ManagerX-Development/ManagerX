import html
import logging
import os
import time

import aiohttp
import discord
from fastapi import APIRouter, Depends
from fastapi.responses import HTMLResponse

from mxmariadb.roblox_db import (
    ACCOUNT_ONLY_RANK,
    RobloxAccountAlreadyLinkedError,
    RobloxVerificationDatabase,
)
from src.api.dashboard.dependencies import get_bot

logger = logging.getLogger(__name__)
router = APIRouter()


def _result_page(title: str, message: str, success: bool) -> HTMLResponse:
    color = "#34d399" if success else "#fb7185"
    return HTMLResponse(
        f"""<!doctype html>
<html lang="de">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)} · ManagerX</title>
<style>
body{{margin:0;min-height:100vh;display:grid;place-items:center;background:#08090d;color:#f8fafc;
font:16px system-ui,sans-serif}}main{{max-width:34rem;margin:1.5rem;padding:2.5rem;border:1px solid #ffffff1a;
border-radius:1.5rem;background:#ffffff08}}h1{{color:{color}}}p{{line-height:1.6;color:#cbd5e1}}
a{{color:#f87171}}
</style></head>
<body><main><h1>{html.escape(title)}</h1><p>{html.escape(message)}</p>
<p>Du kannst dieses Fenster jetzt schließen und zu Discord zurückkehren.</p></main></body></html>"""
    )


def _roblox_failure_message(stage: str, status: int | None = None) -> str:
    guidance = {
        "Token-Tausch": (
            "Prüfe RBX_CLIENT_ID, RBX_SECRET und ob die Redirect-URI in Roblox exakt "
            "mit RBX_REDIRECT_URI übereinstimmt."
        ),
        "Profilabruf": (
            "Prüfe, ob die Roblox-OAuth-App die Scopes openid und profile freigibt."
        ),
        "Gruppenprüfung": (
            "Prüfe die konfigurierte Roblox-Gruppe und versuche es später erneut."
        ),
    }
    status_text = f" (HTTP {status})" if status is not None else ""
    return (
        f"Roblox hat den Schritt „{stage}“ abgelehnt{status_text}. "
        f"{guidance[stage]}"
    )


def _get_exact_group_rank(groups: list, group_id: int) -> int | None:
    if not isinstance(groups, list):
        return None
    for membership in groups:
        if not isinstance(membership, dict):
            continue
        group = membership.get("group") or {}
        role = membership.get("role") or {}
        if not isinstance(group, dict) or not isinstance(role, dict):
            continue
        try:
            if int(group.get("id", 0)) == group_id:
                rank = int(role.get("rank", 0))
                return rank if 1 <= rank <= 255 else None
        except (TypeError, ValueError):
            continue
    return None


def _get_role_ids_to_assign(
    verification_mode: str,
    rank: int,
    mappings: dict[int, int],
    account_role_id: int | None,
) -> set[int]:
    role_ids = {account_role_id} if account_role_id is not None else set()
    if verification_mode == "group" and rank in mappings:
        role_ids.add(mappings[rank])
    return role_ids


@router.get("/roblox/callback", response_class=HTMLResponse)
async def roblox_oauth_callback(
    code: str | None = None,
    state: str | None = None,
    error: str | None = None,
    bot=Depends(get_bot),
):
    if error:
        return _result_page("Verifizierung abgebrochen", "Roblox hat die Anmeldung nicht bestätigt.", False)
    if not code or not state:
        return _result_page("Verifizierung fehlgeschlagen", "Der OAuth-Callback war unvollständig.", False)

    client_id = os.getenv("RBX_CLIENT_ID")
    client_secret = os.getenv("RBX_SECRET")
    dashboard_url = os.getenv("DASHBOARD_URL", "https://managerx-bot.de").rstrip("/")
    redirect_uri = os.getenv(
        "RBX_REDIRECT_URI",
        f"{dashboard_url}/v1/public/roblox/callback",
    )
    if not client_id or not client_secret:
        logger.error("Roblox OAuth credentials are not configured")
        return _result_page("Verifizierung nicht verfügbar", "Roblox OAuth ist auf dem Bot nicht eingerichtet.", False)

    db = RobloxVerificationDatabase()
    await db.ensure_connection()
    session = await db.consume_oauth_session(state, int(time.time()))
    if not session:
        return _result_page("Verifizierung abgelaufen", "Der Link ist ungültig oder abgelaufen. Starte die Verifizierung erneut über das Roblox-Panel auf dem Discord-Server.", False)

    stage = "Token-Tausch"
    try:
        timeout = aiohttp.ClientTimeout(total=20)
        async with aiohttp.ClientSession(timeout=timeout) as client:
            async with client.post(
                "https://apis.roblox.com/oauth/v1/token",
                data={
                    "client_id": client_id,
                    "client_secret": client_secret,
                    "grant_type": "authorization_code",
                    "code": code,
                    "code_verifier": session["code_verifier"],
                    "redirect_uri": redirect_uri,
                },
                headers={"Content-Type": "application/x-www-form-urlencoded"},
            ) as token_response:
                token_response.raise_for_status()
                token_data = await token_response.json()
            if not isinstance(token_data, dict):
                raise ValueError("Roblox returned an invalid token response")
            access_token = token_data.get("access_token")
            if not access_token:
                raise ValueError("Roblox did not return an access token")

            stage = "Profilabruf"
            async with client.get(
                "https://apis.roblox.com/oauth/v1/userinfo",
                headers={"Authorization": f"Bearer {access_token}"},
            ) as user_response:
                user_response.raise_for_status()
                roblox_user = await user_response.json()
            if not isinstance(roblox_user, dict):
                raise ValueError("Roblox returned an invalid user profile")
            roblox_user_id = int(roblox_user["sub"])
            roblox_username = str(
                roblox_user.get("preferred_username")
                or roblox_user.get("nickname")
                or roblox_user.get("name")
                or roblox_user_id
            )

            settings = await db.get_guild_config(session["guild_id"])
            if session["verification_mode"] == "group":
                group_id = settings["group_id"]
                if not group_id:
                    return _result_page("Verifizierung nicht eingerichtet", "Für diesen Discord-Server ist noch keine Roblox-Gruppe konfiguriert.", False)

                stage = "Gruppenprüfung"
                async with client.get(
                    f"https://groups.roblox.com/v2/users/{roblox_user_id}/groups/roles"
                ) as groups_response:
                    groups_response.raise_for_status()
                    groups_data = await groups_response.json()
                if not isinstance(groups_data, dict):
                    raise ValueError("Roblox returned invalid group data")
                rank = _get_exact_group_rank(groups_data.get("data", []), group_id)
                if rank is None:
                    return _result_page(
                        "Gruppenmitgliedschaft fehlt",
                        "Dein Roblox-Konto wurde erkannt, ist aber nicht Mitglied der für diesen Discord-Server konfigurierten Gruppe.",
                        False,
                    )
            elif session["verification_mode"] == "account":
                rank = ACCOUNT_ONLY_RANK
            else:
                logger.error("Unknown Roblox verification mode in OAuth session")
                return _result_page("Verifizierung fehlgeschlagen", "Der Verifizierungsmodus ist ungültig.", False)
    except aiohttp.ClientResponseError as exc:
        logger.warning("Roblox %s failed with HTTP %s", stage, exc.status)
        return _result_page(
            "Verifizierung fehlgeschlagen",
            _roblox_failure_message(stage, exc.status),
            False,
        )
    except (aiohttp.ClientError, TimeoutError, KeyError, TypeError, ValueError) as exc:
        logger.warning("Roblox %s failed (%s)", stage, type(exc).__name__)
        return _result_page(
            "Verifizierung fehlgeschlagen",
            _roblox_failure_message(stage),
            False,
        )

    guild = bot.get_guild(session["guild_id"])
    if guild is None:
        return _result_page("Server nicht verfügbar", "Der Bot ist nicht mehr auf dem Discord-Server.", False)
    try:
        member = guild.get_member(session["discord_user_id"]) or await guild.fetch_member(session["discord_user_id"])
    except discord.HTTPException as exc:
        logger.warning("Could not find Discord member for Roblox verification: %s", exc)
        return _result_page("Discord-Mitglied nicht gefunden", "Bitte starte die Verifizierung erneut, während du noch auf dem Server bist.", False)

    mappings = {item["rank"]: int(item["role_id"]) for item in settings["mappings"]}
    account_role_id = (
        int(settings["account_role_id"])
        if settings.get("account_role_id")
        else None
    )
    managed_role_ids = set(mappings.values())
    target_role_ids = _get_role_ids_to_assign(
        session["verification_mode"],
        rank,
        mappings,
        account_role_id,
    )
    if account_role_id is not None:
        managed_role_ids.add(account_role_id)

    bot_member = guild.me
    target_roles = {}
    for role_id in target_role_ids:
        role = guild.get_role(role_id)
        if (
            role is None
            or role.managed
            or bot_member is None
            or role >= bot_member.top_role
        ):
            return _result_page(
                "Rolle nicht verfügbar",
                "Eine zugeordnete Discord-Rolle fehlt oder liegt über der Bot-Rolle.",
                False,
            )
        target_roles[role_id] = role

    try:
        await db.save_verified_account(
            session["guild_id"],
            session["discord_user_id"],
            roblox_user_id,
            roblox_username,
            rank,
        )

        roles_to_remove = [
            role for role in member.roles
            if role.id in managed_role_ids and role.id not in target_role_ids
        ]
        if roles_to_remove:
            await member.remove_roles(*roles_to_remove, reason="Roblox-Rangverifizierung aktualisiert")
        roles_to_add = [
            role for role in target_roles.values()
            if role not in member.roles
        ]
        if roles_to_add:
            await member.add_roles(*roles_to_add, reason="Roblox-Rangverifizierung")
    except RobloxAccountAlreadyLinkedError as exc:
        return _result_page("Konto bereits verknüpft", str(exc), False)
    except (discord.Forbidden, discord.HTTPException) as exc:
        logger.exception("Could not assign Roblox verification role: %s", exc)
        return _result_page("Rolle konnte nicht vergeben werden", "Die Roblox-Identität wurde bestätigt, aber Discord konnte die Rolle nicht ändern.", False)

    if target_roles:
        role_names = ", ".join(role.name for role in target_roles.values())
        message = f"Roblox-Konto {roblox_username} bestätigt. Zugeordnete Discord-Rolle(n): {role_names}."
    elif session["verification_mode"] == "account":
        message = (
            f"Roblox-Konto {roblox_username} erfolgreich verifiziert und mit Discord verknüpft. "
            "Eine Gruppenrang-Rolle wird bei dieser Verifizierungsart nicht vergeben."
        )
    else:
        message = f"Roblox-Konto {roblox_username} bestätigt. Für den Roblox-Rang {rank} ist noch keine Discord-Rolle zugeordnet."
    return _result_page("Roblox-Verifizierung erfolgreich", message, True)
