"""Монитор обращений дискреционной модели (DAC).

Правило решения:
  а) владелец имеет read, update, delete и один может выдавать/отзывать права;
  б) другой пользователь — только если в resource_permissions есть строка с нужным флагом;
  в) иначе отказ 403 (запрещено всё, что явно не разрешено);
  г) право нельзя передать дальше: выдаёт только владелец.
"""
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from .logging_conf import log
from .models import Resource, ResourcePermission, User

ACTIONS = {"read": "can_read", "update": "can_update", "delete": "can_delete"}


def get_permission(db: Session, user_id: int, resource_id: int) -> ResourcePermission | None:
    return db.scalar(
        select(ResourcePermission).where(
            ResourcePermission.user_id == user_id, ResourcePermission.resource_id == resource_id
        )
    )


def my_rights(db: Session, user: User, resource: Resource) -> dict:
    """Права текущего пользователя на ресурс (для каталога)."""
    if resource.owner_id == user.id:
        return {"owner": True, "read": True, "update": True, "delete": True}
    perm = get_permission(db, user.id, resource.id)
    return {
        "owner": False,
        "read": bool(perm and perm.can_read),
        "update": bool(perm and perm.can_update),
        "delete": bool(perm and perm.can_delete),
    }


def authorize(db: Session, user: User, resource: Resource, action: str) -> None:
    """Вызывается перед КАЖДОЙ операцией над ресурсом. action: read|update|delete|grant."""
    if resource.owner_id == user.id:
        allowed = True
    elif action == "grant":
        allowed = False  # передача и выдача прав — только владелец
    else:
        perm = get_permission(db, user.id, resource.id)
        allowed = bool(perm and getattr(perm, ACTIONS[action]))

    extra = {"user": user.login, "resource_id": resource.id, "action": action}
    if allowed:
        log.info("access_granted", extra=extra)
        return
    log.info("access_denied", extra=extra)
    detail = "только владелец может управлять правами" if action == "grant" else f"нет права {action} на ресурс #{resource.id}"
    raise HTTPException(status_code=403, detail=detail)
