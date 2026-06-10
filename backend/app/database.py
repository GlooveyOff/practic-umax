"""Подключение к PostgreSQL и фабрика сессий SQLAlchemy."""
import os
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

load_dotenv()

# Строка подключения берётся из переменной окружения, иначе — значение по умолчанию.
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg2://umax:umax@localhost:5432/umax_crm",
)

engine = create_engine(DATABASE_URL, pool_pre_ping=True, future=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)
Base = declarative_base()


def get_db():
    """Зависимость FastAPI: открывает сессию на запрос и закрывает её."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
