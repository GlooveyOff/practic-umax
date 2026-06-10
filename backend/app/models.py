"""Модели SQLAlchemy ORM. Структура полностью соответствует db/schema.sql."""
from datetime import date

from sqlalchemy import (
    Boolean, CheckConstraint, Column, Date, ForeignKey, Integer,
    Numeric, String, Text, UniqueConstraint,
)
from sqlalchemy.orm import relationship

from .database import Base


class Role(Base):
    __tablename__ = "roles"
    id = Column(Integer, primary_key=True)
    name = Column(String(50), nullable=False, unique=True)

    users = relationship("User", back_populates="role")


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    full_name = Column(String(150), nullable=False)
    login = Column(String(50), nullable=False, unique=True)
    password_hash = Column(String(255), nullable=False)
    role_id = Column(Integer, ForeignKey("roles.id"), nullable=False)
    is_active = Column(Boolean, nullable=False, default=True)

    role = relationship("Role", back_populates="users")
    applications = relationship("Application", back_populates="manager")


class Subject(Base):
    __tablename__ = "subjects"
    id = Column(Integer, primary_key=True)
    name = Column(String(80), nullable=False, unique=True)

    courses = relationship("Course", back_populates="subject")


class Source(Base):
    __tablename__ = "sources"
    id = Column(Integer, primary_key=True)
    name = Column(String(80), nullable=False, unique=True)

    applications = relationship("Application", back_populates="source")


class Status(Base):
    __tablename__ = "statuses"
    id = Column(Integer, primary_key=True)
    name = Column(String(50), nullable=False, unique=True)
    color = Column(String(9), nullable=False)
    is_closed = Column(Boolean, nullable=False, default=False)
    sort_order = Column(Integer, nullable=False, default=0)

    applications = relationship("Application", back_populates="status")


class Course(Base):
    __tablename__ = "courses"
    __table_args__ = (
        CheckConstraint("exam_type IN ('ОГЭ','ЕГЭ')", name="chk_exam_type"),
        CheckConstraint("grade BETWEEN 9 AND 11", name="chk_course_grade"),
        CheckConstraint("format IN ('Онлайн','Очно','Смешанный')", name="chk_format"),
        CheckConstraint("price >= 0", name="chk_price"),
        CheckConstraint("free_seats >= 0", name="chk_free_seats"),
    )
    id = Column(Integer, primary_key=True)
    name = Column(String(150), nullable=False)
    subject_id = Column(Integer, ForeignKey("subjects.id"), nullable=False)
    exam_type = Column(String(10), nullable=False)
    grade = Column(Integer, nullable=False)
    format = Column(String(20), nullable=False)
    price = Column(Numeric(10, 2), nullable=False)
    start_date = Column(Date)
    free_seats = Column(Integer, nullable=False, default=0)

    subject = relationship("Subject", back_populates="courses")
    applications = relationship("Application", back_populates="course")


class Application(Base):
    __tablename__ = "applications"
    __table_args__ = (
        CheckConstraint("grade BETWEEN 9 AND 11", name="chk_app_grade"),
        CheckConstraint(
            "next_contact_date IS NULL OR next_contact_date >= created_at",
            name="chk_next_contact",
        ),
    )
    id = Column(Integer, primary_key=True)
    created_at = Column(Date, nullable=False, default=date.today)
    student_full_name = Column(String(150), nullable=False)
    grade = Column(Integer, nullable=False)
    parent_full_name = Column(String(150))
    phone = Column(String(30), nullable=False)
    email = Column(String(120))
    course_id = Column(Integer, ForeignKey("courses.id", ondelete="SET NULL"))
    source_id = Column(Integer, ForeignKey("sources.id"))
    status_id = Column(Integer, ForeignKey("statuses.id"), nullable=False)
    manager_id = Column(Integer, ForeignKey("users.id"))
    next_contact_date = Column(Date)
    comment = Column(Text)

    course = relationship("Course", back_populates="applications")
    source = relationship("Source", back_populates="applications")
    status = relationship("Status", back_populates="applications")
    manager = relationship("User", back_populates="applications")

    @property
    def is_overdue(self) -> bool:
        """Заявка просрочена: дата контакта прошла и заявка не закрыта."""
        if self.status and self.status.is_closed:
            return False
        if self.next_contact_date is None:
            return False
        return self.next_contact_date < date.today()
