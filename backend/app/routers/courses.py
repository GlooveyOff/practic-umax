"""Каталог курсов. Просмотр — все авторизованные, изменение — администратор."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db
from ..deps import ADMIN, get_current_user, require_roles

router = APIRouter(prefix="/api/courses", tags=["courses"])


@router.get("", response_model=list[schemas.CourseOut], dependencies=[Depends(get_current_user)])
def list_courses(db: Session = Depends(get_db)):
    return db.query(models.Course).order_by(models.Course.name).all()


@router.get("/{course_id}", response_model=schemas.CourseOut, dependencies=[Depends(get_current_user)])
def get_course(course_id: int, db: Session = Depends(get_db)):
    course = db.get(models.Course, course_id)
    if not course:
        raise HTTPException(404, "Курс не найден")
    return course


@router.post("", response_model=schemas.CourseOut, status_code=201,
             dependencies=[Depends(require_roles(ADMIN))])
def create_course(data: schemas.CourseCreate, db: Session = Depends(get_db)):
    if not db.get(models.Subject, data.subject_id):
        raise HTTPException(400, "Предмет не найден")
    course = models.Course(**data.model_dump())
    db.add(course)
    db.commit()
    db.refresh(course)
    return course


@router.put("/{course_id}", response_model=schemas.CourseOut,
            dependencies=[Depends(require_roles(ADMIN))])
def update_course(course_id: int, data: schemas.CourseUpdate, db: Session = Depends(get_db)):
    course = db.get(models.Course, course_id)
    if not course:
        raise HTTPException(404, "Курс не найден")
    payload = data.model_dump(exclude_unset=True)
    if "subject_id" in payload and not db.get(models.Subject, payload["subject_id"]):
        raise HTTPException(400, "Предмет не найден")
    # ограничения из ТЗ
    if payload.get("price") is not None and payload["price"] < 0:
        raise HTTPException(400, "Стоимость не может быть отрицательной")
    if payload.get("free_seats") is not None and payload["free_seats"] < 0:
        raise HTTPException(400, "Количество мест не может быть отрицательным")
    if payload.get("grade") is not None and not 9 <= payload["grade"] <= 11:
        raise HTTPException(400, "Класс должен быть от 9 до 11")
    for k, v in payload.items():
        setattr(course, k, v)
    db.commit()
    db.refresh(course)
    return course


@router.delete("/{course_id}", status_code=204,
               dependencies=[Depends(require_roles(ADMIN))])
def delete_course(course_id: int, db: Session = Depends(get_db)):
    course = db.get(models.Course, course_id)
    if not course:
        raise HTTPException(404, "Курс не найден")
    db.delete(course)
    db.commit()
