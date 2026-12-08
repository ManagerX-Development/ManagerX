from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException

from .dependencies import get_bot, get_current_user
from .guild_routes import check_guild_perms
from .schemas import BackupCreateRequest, BackupRestoreRequest

router = APIRouter(
    prefix="/guilds",
    tags=["guild-backups"],
    dependencies=[Depends(get_current_user)],
)


def get_backup_cog(bot):
    cog = bot.get_cog("Backup")
    if cog is None:
        raise HTTPException(status_code=503, detail="Backup-Modul ist nicht geladen")
    return cog


@router.get("/{guild_id}/backups")
async def list_backups(
    guild_id: int,
    user: dict = Depends(get_current_user),
    bot=Depends(get_bot),
):
    await check_guild_perms(guild_id, int(user["id"]), bot)
    cog = get_backup_cog(bot)
    items = await cog.db.list_backups(guild_id, limit=100)

    return {
        "success": True,
        "data": [
            {
                **item,
                "created_at": (
                    item["created_at"].isoformat()
                    if isinstance(item["created_at"], datetime)
                    else str(item["created_at"])
                ),
            }
            for item in items
        ],
    }


@router.post("/{guild_id}/backups")
async def create_backup(
    guild_id: int,
    data: BackupCreateRequest,
    user: dict = Depends(get_current_user),
    bot=Depends(get_bot),
):
    guild, _ = await check_guild_perms(guild_id, int(user["id"]), bot)
    name = data.name.strip()
    if not name or len(name) > 80:
        raise HTTPException(status_code=422, detail="Backup-Name muss 1 bis 80 Zeichen lang sein")

    cog = get_backup_cog(bot)
    backup = await cog.create_guild_backup(guild, name, int(user["id"]))
    return {"success": True, "data": backup}


@router.post("/{guild_id}/backups/{backup_id}/restore")
async def restore_backup(
    guild_id: int,
    backup_id: int,
    data: BackupRestoreRequest,
    user: dict = Depends(get_current_user),
    bot=Depends(get_bot),
):
    guild, _ = await check_guild_perms(guild_id, int(user["id"]), bot)
    if not data.confirm_guild_replacement:
        raise HTTPException(
            status_code=400,
            detail="Wiederherstellung wurde nicht bestätigt",
        )

    cog = get_backup_cog(bot)
    try:
        result = await cog.restore_guild(guild, backup_id)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc

    return {"success": True, "data": result}


@router.delete("/{guild_id}/backups/{backup_id}")
async def delete_backup(
    guild_id: int,
    backup_id: int,
    user: dict = Depends(get_current_user),
    bot=Depends(get_bot),
):
    await check_guild_perms(guild_id, int(user["id"]), bot)
    cog = get_backup_cog(bot)
    deleted = await cog.db.delete_backup(guild_id, backup_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Backup wurde nicht gefunden")
    return {"success": True}
