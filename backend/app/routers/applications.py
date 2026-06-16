"""Реестр заявок: CRUD, поиск, фильтры, сортировка, видимость по ролям."""
from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload

from .. import models, schemas
from ..database import get_db
from ..deps import ADMIN, SENIOR, MANAGER, get_current_user

router = APIRouter(prefix="/api/applications", tags=["applications"])


def _base_query(db: Session, user: models.User):
    """Менеджер видит только свои заявки, остальные роли — все."""
    q = db.query(models.Application).options(
        joinedload(models.Application.status),
        joinedload(models.Application.source),
        joinedload(models.Application.manager).joinedload(models.User.role),
        joinedload(models.Application.course).joinedload(models.Course.subject),
    )
    if user.role.name == MANAGER:
        q = q.filter(models.Application.manager_id == user.id)
    return q


def _can_edit(app: models.Application, user: models.User) -> bool:
    if user.role.name in (ADMIN, SENIOR):
        return True
    # менеджер редактирует только назначенные ему заявки
    return user.role.name == MANAGER and app.manager_id == user.id


@router.get("", response_model=list[schemas.ApplicationOut])
def list_applications(
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
    search: Optional[str] = Query(None, description="ФИО ученика, телефон или email"),
    status_id: Optional[int] = None,
    subject_id: Optional[int] = None,
    source_id: Optional[int] = None,
    manager_id: Optional[int] = None,
    only_overdue: bool = False,
    sort_by: str = Query("created_at", pattern="^(created_at|next_contact_date)$"),
    order: str = Query("desc", pattern="^(asc|desc)$"),
):
    q = _base_query(db, user)

    if search:
        like = f"%{search.strip()}%"
        q = q.filter(or_(
            models.Application.student_full_name.ilike(like),
            models.Application.phone.ilike(like),
            models.Application.email.ilike(like),
        ))
    if status_id:
        q = q.filter(models.Application.status_id == status_id)
    if source_id:
        q = q.filter(models.Application.source_id == source_id)
    if manager_id:
        q = q.filter(models.Application.manager_id == manager_id)
    if subject_id:
        q = q.join(models.Course).filter(models.Course.subject_id == subject_id)
    if only_overdue:
        q = q.join(models.Status, models.Application.status_id == models.Status.id).filter(
            models.Status.is_closed.is_(False),
            models.Application.next_contact_date.isnot(None),
            models.Application.next_contact_date < date.today(),
        )

    sort_col = getattr(models.Application, sort_by)
    q = q.order_by(sort_col.asc() if order == "asc" else sort_col.desc())
    return q.all()


@router.get("/{app_id}", response_model=schemas.ApplicationOut)
def get_application(app_id: int, db: Session = Depends(get_db),
                    user: models.User = Depends(get_current_user)):
    app = _base_query(db, user).filter(models.Application.id == app_id).first()
    if not app:
        raise HTTPException(404, "Заявка не найдена")
    return app


def _validate_refs(db: Session, *, status_id=None, course_id=None,
                   source_id=None, manager_id=None):
    if status_id is not None and not db.get(models.Status, status_id):
        raise HTTPException(400, "Статус не найден")
    if course_id is not None and not db.get(models.Course, course_id):
        raise HTTPException(400, "Курс не найден")
    if source_id is not None and not db.get(models.Source, source_id):
        raise HTTPException(400, "Источник не найден")
    if manager_id is not None and not db.get(models.User, manager_id):
        raise HTTPException(400, "Менеджер не найден")


@router.post("", response_model=schemas.ApplicationOut, status_code=201)
def create_application(data: schemas.ApplicationCreate, db: Session = Depends(get_db),
                       user: models.User = Depends(get_current_user)):
    _validate_refs(db, status_id=data.status_id, course_id=data.course_id,
                   source_id=data.source_id, manager_id=data.manager_id)
    payload = data.model_dump()
    if not payload.get("created_at"):
        payload["created_at"] = date.today()
    # дата контакта не раньше даты создания
    if payload.get("next_contact_date") and payload["next_contact_date"] < payload["created_at"]:
        raise HTTPException(400, "Дата следующего контакта не может быть раньше даты создания")
    # менеджер по умолчанию назначает заявку на себя
    if user.role.name == MANAGER:
        payload["manager_id"] = user.id
    app = models.Application(**payload)
    db.add(app)
    db.commit()
    db.refresh(app)
    return app


@router.put("/{app_id}", response_model=schemas.ApplicationOut)
def update_application(app_id: int, data: schemas.ApplicationUpdate,
                       db: Session = Depends(get_db),
                       user: models.User = Depends(get_current_user)):
    app = db.get(models.Application, app_id)
    if not app:
        raise HTTPException(404, "Заявка не найдена")
    if not _can_edit(app, user):
        raise HTTPException(403, "Нет прав на редактирование этой заявки")

    payload = data.model_dump(exclude_unset=True)

    # назначать ответственного менеджера могут только админ и старший менеджер
    if "manager_id" in payload and user.role.name == MANAGER:
        payload.pop("manager_id")

    _validate_refs(db,
                   status_id=payload.get("status_id"),
                   course_id=payload.get("course_id"),
                   source_id=payload.get("source_id"),
                   manager_id=payload.get("manager_id"))

    # проверки из ТЗ
    if payload.get("grade") is not None and not 9 <= payload["grade"] <= 11:
        raise HTTPException(400, "Класс ученика должен быть от 9 до 11")
    new_created = payload.get("created_at", app.created_at)
    new_next = payload.get("next_contact_date", app.next_contact_date)
    if new_next and new_created and new_next < new_created:
        raise HTTPException(400, "Дата следующего контакта не может быть раньше даты создания")

    for k, v in payload.items():
        setattr(app, k, v)
    db.commit()
    db.refresh(app)
    return app


@router.delete("/{app_id}", status_code=204)
def delete_application(app_id: int, db: Session = Depends(get_db),
                       user: models.User = Depends(get_current_user)):
    if user.role.name not in (ADMIN, SENIOR):
        raise HTTPException(403, "Удалять заявки могут администратор и старший менеджер")
    app = db.get(models.Application, app_id)
    if not app:
        raise HTTPException(404, "Заявка не найдена")
    db.delete(app)
    db.commit()
