"""Справочники для выпадающих списков: роли, предметы, источники, статусы."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db
from ..deps import ADMIN, SENIOR, get_current_user, require_roles

router = APIRouter(prefix="/api", tags=["lookups"], dependencies=[Depends(get_current_user)])


@router.get("/managers", response_model=list[schemas.UserOut],
            dependencies=[Depends(require_roles(ADMIN, SENIOR))])
def managers(db: Session = Depends(get_db)):
    """Список сотрудников для назначения ответственных и фильтра по менеджеру."""
    return db.query(models.User).filter(models.User.is_active.is_(True)) \
        .order_by(models.User.full_name).all()


@router.get("/roles", response_model=list[schemas.RoleOut])
def roles(db: Session = Depends(get_db)):
    return db.query(models.Role).order_by(models.Role.id).all()


@router.get("/subjects", response_model=list[schemas.LookupOut])
def subjects(db: Session = Depends(get_db)):
    return db.query(models.Subject).order_by(models.Subject.name).all()


@router.get("/sources", response_model=list[schemas.LookupOut])
def sources(db: Session = Depends(get_db)):
    return db.query(models.Source).order_by(models.Source.name).all()


@router.get("/statuses", response_model=list[schemas.StatusOut])
def statuses(db: Session = Depends(get_db)):
    return db.query(models.Status).order_by(models.Status.sort_order).all()
