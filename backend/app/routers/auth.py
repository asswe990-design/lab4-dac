from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .. import security
from ..db import get_db
from ..logging_conf import log
from ..models import User
from ..schemas import LoginIn, RegisterIn

router = APIRouter(prefix="/api", tags=["auth"])


@router.post("/register", status_code=201)
def register(data: RegisterIn, db: Session = Depends(get_db)):
    if db.scalar(select(User).where(User.login == data.login)):
        log.info("register_duplicate_login", extra={"user": data.login})
        raise HTTPException(status_code=409, detail="логин уже занят")
    user = User(login=data.login, password_hash=security.hash_password(data.password))
    db.add(user)
    try:
        db.commit()
    except IntegrityError:  # одновременный запрос с тем же логином
        db.rollback()
        log.info("register_duplicate_login", extra={"user": data.login})
        raise HTTPException(status_code=409, detail="логин уже занят")
    log.info("register_success", extra={"user": data.login, "user_id": user.id})
    return {"message": "user создан"}


@router.post("/login")
def login(data: LoginIn, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.login == data.login))
    # Если пользователя нет — сверяем с фиктивным хэшем: одинаковые время и ошибка.
    ok = security.verify_password(data.password, user.password_hash if user else None)
    if not user or not ok:
        log.info("login_failed", extra={"user": data.login})
        raise HTTPException(status_code=401, detail="неверный логин или пароль")
    if security.needs_rehash(user.password_hash):
        user.password_hash = security.hash_password(data.password)
        db.commit()
    log.info("login_success", extra={"user": user.login, "user_id": user.id})
    return {
        "access_token": security.create_token(user.id, user.login),
        "token_type": "bearer",
        "login": user.login,
    }


@router.get("/users")
def users(db: Session = Depends(get_db)):
    """Список логинов нужен интерфейсу для выбора получателя права."""
    return [u.login for u in db.scalars(select(User).order_by(User.login))]
