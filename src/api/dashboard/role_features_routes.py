from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from .dependencies import get_bot, get_current_user
from .guild_routes import check_guild_perms

router = APIRouter(prefix="/role-features", tags=["role-features"], dependencies=[Depends(get_current_user)])


class RoleFeatureSettings(BaseModel):
    enabled: bool = False
    mappings: list[dict] = Field(default_factory=list)


def _validate_mappings(guild, mappings, mode):
    if len(mappings) > 100:
        raise HTTPException(status_code=400, detail="Maximal 100 Zuordnungen erlaubt.")
    seen = set()
    cleaned = []
    for item in mappings:
        if not isinstance(item, dict):
            raise HTTPException(status_code=400, detail="Ungültige Rollenzuordnung.")
        try:
            source_id = int(item["role_id"] if mode == "nametag" else item["source_role_id"])
            targets = [] if mode == "nametag" else [int(value) for value in item.get("target_role_ids", [])]
        except (KeyError, TypeError, ValueError) as exc:
            raise HTTPException(status_code=400, detail="Ungültige Rollenzuordnung.") from exc
        role = guild.get_role(source_id)
        if role is None or role.is_default() or role.managed or source_id in seen:
            raise HTTPException(status_code=400, detail="Eine Quellrolle ist ungültig oder doppelt.")
        seen.add(source_id)
        if mode == "nametag":
            name = item.get("name")
            if not isinstance(name, str) or not name.strip() or len(name.strip()) > 100:
                raise HTTPException(status_code=400, detail="Nametag-Vorlage muss 1 bis 100 Zeichen lang sein.")
            cleaned.append({"role_id": source_id, "name": name.strip()})
        else:
            if len(targets) > 50 or source_id in targets or len(set(targets)) != len(targets):
                raise HTTPException(status_code=400, detail="Ungültige Zielrollen-Auswahl.")
            for target_id in targets:
                target = guild.get_role(target_id)
                if target is None or target.is_default() or target.managed:
                    raise HTTPException(status_code=400, detail="Eine Zielrolle ist ungültig.")
            cleaned.append({"source_role_id": source_id, "target_role_ids": targets})
    return cleaned


@router.get("/{guild_id}")
async def get_role_features(guild_id: int, user: dict = Depends(get_current_user), bot=Depends(get_bot)):
    await check_guild_perms(guild_id, int(user["id"]), bot)
    if not hasattr(bot, "settings_db"):
        raise HTTPException(status_code=503, detail="Bot-Datenbank nicht bereit.")
    await bot.settings_db.ensure_connection()
    return {"success": True, "data": await bot.settings_db.get_role_feature_settings(guild_id)}


@router.put("/{guild_id}/{feature}")
async def update_role_feature(guild_id: int, feature: str, data: RoleFeatureSettings, user: dict = Depends(get_current_user), bot=Depends(get_bot)):
    guild, actor = await check_guild_perms(guild_id, int(user["id"]), bot)
    if feature not in ("nametag", "role-sync"):
        raise HTTPException(status_code=404, detail="Modul nicht gefunden.")
    if not hasattr(bot, "settings_db"):
        raise HTTPException(status_code=503, detail="Bot-Datenbank nicht bereit.")
    if not (actor.guild_permissions.manage_roles or actor.guild_permissions.administrator):
        raise HTTPException(status_code=403, detail="Du benötigst 'Rollen verwalten', um dieses Modul zu ändern.")
    mappings = _validate_mappings(guild, data.mappings, feature)
    if data.enabled and not mappings:
        raise HTTPException(status_code=400, detail="Füge zuerst mindestens eine Zuordnung hinzu.")
    if feature == "nametag":
        if data.enabled and not guild.me.guild_permissions.manage_nicknames:
            raise HTTPException(status_code=400, detail="Der Bot benötigt die Berechtigung 'Spitznamen verwalten'.")
        kwargs = {"nametag_enabled": data.enabled, "nametag_mappings": mappings}
    else:
        if data.enabled:
            if not guild.me.guild_permissions.manage_roles:
                raise HTTPException(status_code=400, detail="Der Bot benötigt die Berechtigung 'Rollen verwalten'.")
            bot_member = guild.me
            for mapping in mappings:
                for role_id in mapping["target_role_ids"]:
                    target = guild.get_role(role_id)
                    if target and target >= bot_member.top_role:
                        raise HTTPException(status_code=400, detail=f"Bot-Rolle muss über '{target.name}' stehen.")
        kwargs = {"role_sync_enabled": data.enabled, "role_sync_mappings": mappings}
    await bot.settings_db.update_role_feature_settings(guild_id, **kwargs)
    role_features = bot.get_cog("RoleFeatures")
    if role_features:
        bot.loop.create_task(role_features.reconcile_guild(guild))
    return {"success": True, "message": "Einstellungen gespeichert."}
