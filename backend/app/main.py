"""Точка входа FastAPI: подключение роутеров и раздача статики фронтенда."""
import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .database import Base, engine
from .routers import applications, auth, courses, lookups, users

# На случай первого запуска без накатанного schema.sql — создаём таблицы по моделям.
Base.metadata.create_all(bind=engine)

app = FastAPI(title="CRM «Юмакс»", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(lookups.router)
app.include_router(users.router)
app.include_router(courses.router)
app.include_router(applications.router)


@app.get("/api/health", tags=["health"])
def health():
    return {"status": "ok"}


# ---- Раздача фронтенда (frontend/) ----
FRONTEND_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "frontend")
FRONTEND_DIR = os.path.abspath(FRONTEND_DIR)

if os.path.isdir(FRONTEND_DIR):
    @app.get("/")
    def index():
        return FileResponse(os.path.join(FRONTEND_DIR, "index.html"))

    app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
