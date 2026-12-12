from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import access
from ..db import get_db
from ..deps import current_user
from ..logging_conf import log
from ..models import Resource, ResourcePermission, User
from ..schemas import PermissionIn, ResourceIn

router = APIRouter(prefix="/api/resources", tags=["resources"])


def _get_resource(db: Session, resource_id: int) -> Resource:
    resource = db.get(Resource, resource_id)
    if resource is None:
        raise HTTPException(status_code=404, detail="ресурс не найден")
    return resource


@router.get("")
def catalog(user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Каталог: название, владелец и права текущего пользователя. Содержимое не отдаётся."""
    items = []
    for r in db.scalars(select(Resource).order_by(Resource.id)):
        items.append({"id": r.id, "title": r.title, "owner": r.owner.login, "rights": access.my_rights(db, user, r)})
    return items


@router.post("", status_code=201)
def create(data: ResourceIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    resource = Resource(title=data.title, content=data.content, owner_id=user.id)
    db.add(resource)
    db.commit()
    log.info("resource_created", extra={"user": user.login, "resource_id": resource.id})
    return {"id": resource.id, "title": resource.title, "owner": user.login}


@router.get("/{resource_id}")
def read(resource_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    resource = _get_resource(db, resource_id)
    access.authorize(db, user, resource, "read")
    return {"id": resource.id, "title": resource.title, "content": resource.content, "owner": resource.owner.login}


@router.put("/{resource_id}")
def update(resource_id: int, data: ResourceIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    resource = _get_resource(db, resource_id)
    access.authorize(db, user, resource, "update")
    resource.title, resource.content = data.title, data.content
    db.commit()
    return {"id": resource.id, "title": resource.title}


@router.delete("/{resource_id}")
def delete(resource_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    resource = _get_resource(db, resource_id)
    access.authorize(db, user, resource, "delete")
    db.delete(resource)
    db.commit()
    return {"message": "ресурс удалён"}


@router.get("/{resource_id}/permissions")
def list_permissions(resource_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    resource = _get_resource(db, resource_id)
    access.authorize(db, user, resource, "grant")
    perms = db.scalars(select(ResourcePermission).where(ResourcePermission.resource_id == resource_id))
    return [
        {"login": p.user.login, "read": p.can_read, "update": p.can_update, "delete": p.can_delete}
        for p in perms
    ]


@router.put("/{resource_id}/permissions")
def grant(
    resource_id: int, data: PermissionIn, user: User = Depends(current_user), db: Session = Depends(get_db)
):
    resource = _get_resource(db, resource_id)
    access.authorize(db, user, resource, "grant")
    target = db.scalar(select(User).where(User.login == data.login))
    if target is None:
        raise HTTPException(status_code=404, detail="пользователь не найден")
    if target.id == resource.owner_id:
        raise HTTPException(status_code=400, detail="владельцу права выдавать не нужно")
    perm = access.get_permission(db, target.id, resource.id)
    flags = [n for n, v in (("read", data.can_read), ("update", data.can_update), ("delete", data.can_delete)) if v]
    if not flags:  # все флаги false = полный отзыв
        if perm:
            db.delete(perm)
            db.commit()
        log.info("permission_revoked", extra={"user": user.login, "target": target.login, "resource_id": resource.id})
        return {"message": "права отозваны"}
    if perm is None:
        perm = ResourcePermission(user_id=target.id, resource_id=resource.id, granted_by=user.id)
        db.add(perm)
    perm.can_read, perm.can_update, perm.can_delete = data.can_read, data.can_update, data.can_delete
    perm.granted_by = user.id
    db.commit()
    log.info(
        "permission_granted",
        extra={"user": user.login, "target": target.login, "resource_id": resource.id, "rights": ",".join(flags)},
    )
    return {"message": "выданы права: " + ", ".join(flags)}


@router.delete("/{resource_id}/permissions/{login}")
def revoke(resource_id: int, login: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    resource = _get_resource(db, resource_id)
    access.authorize(db, user, resource, "grant")
    target = db.scalar(select(User).where(User.login == login))
    perm = access.get_permission(db, target.id, resource.id) if target else None
    if perm is None:
        raise HTTPException(status_code=404, detail="у пользователя нет прав на этот ресурс")
    db.delete(perm)
    db.commit()
    log.info("permission_revoked", extra={"user": user.login, "target": login, "resource_id": resource.id})
    return {"message": "права отозваны"}
