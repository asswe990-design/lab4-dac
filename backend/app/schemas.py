"""Схемы запросов/ответов и валидация логина и пароля."""
import re

from pydantic import BaseModel, Field, field_validator

LOGIN_RE = re.compile(r"^[A-Za-z0-9._-]{3,32}$")


class RegisterIn(BaseModel):
    login: str
    password: str = Field(max_length=128)

    @field_validator("login")
    @classmethod
    def check_login(cls, v: str) -> str:
        if not LOGIN_RE.fullmatch(v):
            raise ValueError("логин: 3–32 символа, латинские буквы, цифры, точка, подчёркивание и дефис")
        return v

    @field_validator("password")
    @classmethod
    def check_password(cls, v: str) -> str:
        problems = []
        if len(v) < 8:
            problems.append("не менее 8 символов")
        if not re.search(r"[A-Z]", v):
            problems.append("заглавная буква")
        if not re.search(r"[a-z]", v):
            problems.append("строчная буква")
        if not re.search(r"\d", v):
            problems.append("цифра")
        if not re.search(r"[^A-Za-z0-9]", v):
            problems.append("специальный символ")
        if problems:
            raise ValueError("пароль слишком слабый, нужно: " + ", ".join(problems))
        return v


class LoginIn(BaseModel):
    login: str = Field(max_length=64)
    password: str = Field(max_length=128)


class ResourceIn(BaseModel):
    title: str = Field(min_length=1, max_length=120)
    content: str = Field(default="", max_length=10000)


class PermissionIn(BaseModel):
    login: str = Field(max_length=32)
    can_read: bool = False
    can_update: bool = False
    can_delete: bool = False
