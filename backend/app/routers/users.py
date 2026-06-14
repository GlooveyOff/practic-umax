"""Управление пользователями. Доступ — только администратор."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import models, schemas
from ..auth import hash_password
from ..database import get_db
from ..deps import ADMIN, require_roles

router = APIRouter(
    prefix="/api/users",
    tags=["users"],
    dependencies=[Depends(require_roles(ADMIN))],
)


@router.get("", response_model=list[schemas.UserOut])
def list_users(db: Session = Depends(get_db)):
    return db.query(models.User).order_by(models.User.id).all()


@router.get("/{user_id}", response_model=schemas.UserOut)
def get_user(user_id: int, db: Session = Depends(get_db)):
    user = db.get(models.User, user_id)
    if not user:
        raise HTTPException(404, "Пользователь не найден")
    return user


@router.post("", response_model=schemas.UserOut, status_code=201)
def create_user(data: schemas.UserCreate, db: Session = Depends(get_db)):
    if db.query(models.User).filter(models.User.login == data.login).first():
        raise HTTPException(400, "Логин уже занят")
    if not db.get(models.Role, data.role_id):
        raise HTTPException(400, "Указанная роль не существует")
    user = models.User(
        full_name=data.full_name,
        login=data.login,
        password_hash=hash_password(data.password),
        role_id=data.role_id,
        is_active=data.is_active,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@router.put("/{user_id}", response_model=schemas.UserOut)
def update_user(user_id: int, data: schemas.UserUpdate, db: Session = Depends(get_db)):
    user = db.get(models.User, user_id)
    if not user:
        raise HTTPException(404, "Пользователь не найден")
    if data.login and data.login != user.login:
        if db.query(models.User).filter(models.User.login == data.login).first():
            raise HTTPException(400, "Логин уже занят")
        user.login = data.login
    if data.full_name is not None:
        user.full_name = data.full_name
    if data.role_id is not None:
        if not db.get(models.Role, data.role_id):
            raise HTTPException(400, "Указанная роль не существует")
        user.role_id = data.role_id
    if data.is_active is not None:
        user.is_active = data.is_active
    if data.password:
        user.password_hash = hash_password(data.password)
    db.commit()
    db.refresh(user)
    return user


@router.delete("/{user_id}", status_code=204)
def delete_user(user_id: int, db: Session = Depends(get_db)):
    user = db.get(models.User, user_id)
    if not user:
        raise HTTPException(404, "Пользователь не найден")
    db.delete(user)
    db.commit()
