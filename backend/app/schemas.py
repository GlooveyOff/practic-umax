"""Pydantic-схемы (валидация запросов и формат ответов API)."""
import re
from datetime import date
from typing import Optional

from pydantic import BaseModel, ConfigDict, EmailStr, field_validator

PHONE_RE = re.compile(r"^[\d\s\+\-\(\)]{6,20}$")


# ----------------------------- Справочники -----------------------------
class RoleOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str


class LookupOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str


class StatusOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    color: str
    is_closed: bool


# ----------------------------- Авторизация -----------------------------
class LoginIn(BaseModel):
    login: str
    password: str


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: "UserOut"


# ----------------------------- Пользователи ----------------------------
class UserBase(BaseModel):
    full_name: str
    login: str
    role_id: int
    is_active: bool = True


class UserCreate(UserBase):
    password: str

    @field_validator("full_name", "login")
    @classmethod
    def not_blank(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("Поле не может быть пустым")
        return v.strip()

    @field_validator("password")
    @classmethod
    def pwd_len(cls, v: str) -> str:
        if len(v) < 4:
            raise ValueError("Пароль должен быть не короче 4 символов")
        return v


class UserUpdate(BaseModel):
    full_name: Optional[str] = None
    login: Optional[str] = None
    role_id: Optional[int] = None
    is_active: Optional[bool] = None
    password: Optional[str] = None


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    full_name: str
    login: str
    role_id: int
    role: RoleOut
    is_active: bool


# ------------------------------- Курсы ---------------------------------
class CourseBase(BaseModel):
    name: str
    subject_id: int
    exam_type: str
    grade: int
    format: str
    price: float
    start_date: Optional[date] = None
    free_seats: int = 0

    @field_validator("name")
    @classmethod
    def name_not_blank(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("Название курса не может быть пустым")
        return v.strip()

    @field_validator("exam_type")
    @classmethod
    def exam_ok(cls, v: str) -> str:
        if v not in ("ОГЭ", "ЕГЭ"):
            raise ValueError("Тип экзамена: ОГЭ или ЕГЭ")
        return v

    @field_validator("format")
    @classmethod
    def format_ok(cls, v: str) -> str:
        if v not in ("Онлайн", "Очно", "Смешанный"):
            raise ValueError("Формат: Онлайн, Очно или Смешанный")
        return v

    @field_validator("grade")
    @classmethod
    def grade_ok(cls, v: int) -> int:
        if not 9 <= v <= 11:
            raise ValueError("Класс должен быть от 9 до 11")
        return v

    @field_validator("price")
    @classmethod
    def price_ok(cls, v: float) -> float:
        if v < 0:
            raise ValueError("Стоимость не может быть отрицательной")
        return v

    @field_validator("free_seats")
    @classmethod
    def seats_ok(cls, v: int) -> int:
        if v < 0:
            raise ValueError("Количество мест не может быть отрицательным")
        return v


class CourseCreate(CourseBase):
    pass


class CourseUpdate(BaseModel):
    name: Optional[str] = None
    subject_id: Optional[int] = None
    exam_type: Optional[str] = None
    grade: Optional[int] = None
    format: Optional[str] = None
    price: Optional[float] = None
    start_date: Optional[date] = None
    free_seats: Optional[int] = None


class CourseOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    subject_id: int
    subject: LookupOut
    exam_type: str
    grade: int
    format: str
    price: float
    start_date: Optional[date]
    free_seats: int


# ------------------------------- Заявки --------------------------------
class ApplicationBase(BaseModel):
    student_full_name: str
    grade: int
    parent_full_name: Optional[str] = None
    phone: str
    email: Optional[str] = None
    course_id: Optional[int] = None
    source_id: Optional[int] = None
    status_id: int
    manager_id: Optional[int] = None
    created_at: Optional[date] = None
    next_contact_date: Optional[date] = None
    comment: Optional[str] = None

    @field_validator("student_full_name")
    @classmethod
    def student_not_blank(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("ФИО ученика не может быть пустым")
        return v.strip()

    @field_validator("grade")
    @classmethod
    def grade_ok(cls, v: int) -> int:
        if not 9 <= v <= 11:
            raise ValueError("Класс ученика должен быть от 9 до 11")
        return v

    @field_validator("phone")
    @classmethod
    def phone_ok(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("Телефон обязателен")
        if not PHONE_RE.match(v.strip()):
            raise ValueError("Некорректный формат телефона")
        return v.strip()

    @field_validator("email")
    @classmethod
    def email_ok(cls, v):
        if v is None or v == "":
            return None
        # лёгкая проверка формата без обязательной зависимости
        if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", v):
            raise ValueError("Некорректный формат email")
        return v


class ApplicationCreate(ApplicationBase):
    pass


class ApplicationUpdate(BaseModel):
    student_full_name: Optional[str] = None
    grade: Optional[int] = None
    parent_full_name: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    course_id: Optional[int] = None
    source_id: Optional[int] = None
    status_id: Optional[int] = None
    manager_id: Optional[int] = None
    next_contact_date: Optional[date] = None
    comment: Optional[str] = None


class ApplicationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    created_at: date
    student_full_name: str
    grade: int
    parent_full_name: Optional[str]
    phone: str
    email: Optional[str]
    course: Optional[CourseOut]
    source: Optional[LookupOut]
    status: StatusOut
    manager: Optional[UserOut]
    next_contact_date: Optional[date]
    comment: Optional[str]
    is_overdue: bool


TokenOut.model_rebuild()
