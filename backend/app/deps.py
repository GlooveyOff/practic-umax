"""Зависимости авторизации и проверки ролей."""
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from . import models
from .auth import decode_access_token
from .database import get_db

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="api/auth/login")

# Названия ролей (как в справочнике roles)
ADMIN = "Администратор"
SENIOR = "Старший менеджер"
MANAGER = "Менеджер"


def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> models.User:
    cred_exc = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Недействительный или просроченный токен",
        headers={"WWW-Authenticate": "Bearer"},
    )
    payload = decode_access_token(token)
    if payload is None or "sub" not in payload:
        raise cred_exc
    user = db.get(models.User, int(payload["sub"]))
    if user is None or not user.is_active:
        raise cred_exc
    return user


def require_roles(*roles: str):
    """Фабрика зависимостей: доступ только для указанных ролей."""
    def checker(user: models.User = Depends(get_current_user)) -> models.User:
        if user.role.name not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Недостаточно прав для этого действия",
            )
        return user
    return checker
