"""
Импорт данных из выгрузок Excel в PostgreSQL.

Что делает скрипт:
  1. (опц.) накатывает структуру из db/schema.sql;
  2. читает 5 выгрузок (managers, sources, statuses, courses, applications);
  3. нормализует данные к 3НФ: справочники → отдельные таблицы,
     дубликаты источников схлопываются ("Сайт"/"сайт" → "Сайт"),
     текстовые названия в заявках заменяются на внешние ключи;
  4. хеширует пароли менеджеров (bcrypt).

Запуск:
    python import_data.py                 # с пересозданием структуры
    python import_data.py --no-schema     # только данные (структура уже есть)
    python import_data.py --data-dir ./sample_data
"""
import argparse
import os
import sys

import pandas as pd
from sqlalchemy import text

# импортируем app как пакет (запуск из каталога backend/)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from app.auth import hash_password
from app.database import SessionLocal, engine
from app import models

HERE = os.path.dirname(os.path.abspath(__file__))
SCHEMA_SQL = os.path.abspath(os.path.join(HERE, "..", "db", "schema.sql"))

# Цвет, признак закрытия и порядок сортировки для статусов (по ТЗ).
STATUS_META = {
    "Новая":           ("#DBEAFE", False, 1),
    "В работе":        ("#E0E7FF", False, 2),
    "Ожидает звонка":  ("#FEF3C7", False, 3),
    "Записан на курс": ("#DCFCE7", True,  4),
    "Отказ":           ("#E5E7EB", True,  5),
    "Просрочена":      ("#FEE2E2", False, 6),
}
DEFAULT_STATUS_COLOR = "#E5E7EB"


def canon_source(name: str) -> str:
    """Канонический вид источника: первая буква заглавная (схлопывает 'Сайт'/'сайт')."""
    name = str(name).strip()
    return name[:1].upper() + name[1:] if name else name


def apply_schema():
    print("→ Накатываю структуру из schema.sql ...")
    with open(SCHEMA_SQL, encoding="utf-8") as f:
        ddl = f.read()
    with engine.begin() as conn:
        conn.exec_driver_sql(ddl)
    print("  структура создана.")


def load(data_dir: str):
    rd = lambda n: pd.read_excel(os.path.join(data_dir, n))
    managers = rd("managers.xlsx")
    sources = rd("sources.xlsx")
    statuses = rd("statuses.xlsx")
    courses = rd("courses.xlsx")
    applications = rd("applications.xlsx")

    db = SessionLocal()
    try:
        # ---------- Роли ----------
        role_names = list(dict.fromkeys(managers["Role"].astype(str).str.strip()))
        roles = {}
        for rn in role_names:
            r = models.Role(name=rn)
            db.add(r)
            roles[rn] = r
        db.flush()
        print(f"  роли: {len(roles)}")

        # ---------- Пользователи ----------
        for _, m in managers.iterrows():
            db.add(models.User(
                full_name=str(m["FullName"]).strip(),
                login=str(m["Login"]).strip(),
                password_hash=hash_password(str(m["Password"]).strip()),
                role_id=roles[str(m["Role"]).strip()].id,
                is_active=True,
            ))
        db.flush()
        users_by_name = {u.full_name: u for u in db.query(models.User).all()}
        print(f"  пользователи: {len(users_by_name)}")

        # ---------- Предметы (из курсов) ----------
        subj_names = list(dict.fromkeys(courses["Subject"].astype(str).str.strip()))
        subjects = {}
        for sn in subj_names:
            s = models.Subject(name=sn)
            db.add(s)
            subjects[sn] = s
        db.flush()
        print(f"  предметы: {len(subjects)}")

        # ---------- Источники (с нормализацией дубликатов) ----------
        src_map = {}          # исходное значение -> объект Source
        canon_to_obj = {}     # канон -> объект Source
        for raw in sources["SourceName"].astype(str):
            c = canon_source(raw)
            if c not in canon_to_obj:
                obj = models.Source(name=c)
                db.add(obj)
                canon_to_obj[c] = obj
            src_map[raw.strip()] = canon_to_obj[c]
        db.flush()
        print(f"  источники: {len(canon_to_obj)} (из {len(sources)} строк выгрузки)")

        # ---------- Статусы ----------
        statuses_by_name = {}
        for _, st in statuses.iterrows():
            nm = str(st["StatusName"]).strip()
            color, closed, order = STATUS_META.get(nm, (DEFAULT_STATUS_COLOR, False, 99))
            obj = models.Status(name=nm, color=color, is_closed=closed, sort_order=order)
            db.add(obj)
            statuses_by_name[nm] = obj
        db.flush()
        print(f"  статусы: {len(statuses_by_name)}")

        # ---------- Курсы ----------
        courses_by_name = {}
        for _, c in courses.iterrows():
            start = c.get("StartDate")
            obj = models.Course(
                name=str(c["CourseName"]).strip(),
                subject_id=subjects[str(c["Subject"]).strip()].id,
                exam_type=str(c["ExamType"]).strip(),
                grade=int(c["Grade"]),
                format=str(c["Format"]).strip(),
                price=float(c["Price"]),
                start_date=None if pd.isna(start) else pd.to_datetime(start).date(),
                free_seats=int(c["FreeSeats"]),
            )
            db.add(obj)
            courses_by_name[obj.name] = obj
        db.flush()
        print(f"  курсы: {len(courses_by_name)}")

        # ---------- Заявки ----------
        def val(x):
            return None if pd.isna(x) else x

        imported = 0
        for _, a in applications.iterrows():
            course = courses_by_name.get(str(a["CourseName"]).strip())
            src_raw = str(a["Source"]).strip()
            source = src_map.get(src_raw) or canon_to_obj.get(canon_source(src_raw))
            status = statuses_by_name.get(str(a["Status"]).strip())
            mgr = users_by_name.get(str(a["ManagerFullName"]).strip())
            email = val(a.get("Email"))
            db.add(models.Application(
                created_at=pd.to_datetime(a["CreatedAt"]).date(),
                student_full_name=str(a["StudentFullName"]).strip(),
                grade=int(a["Grade"]),
                parent_full_name=None if pd.isna(a.get("ParentFullName")) else str(a["ParentFullName"]).strip(),
                phone=str(a["Phone"]).strip(),
                email=None if email is None else str(email).strip(),
                course_id=course.id if course else None,
                source_id=source.id if source else None,
                status_id=status.id,
                manager_id=mgr.id if mgr else None,
                next_contact_date=None if pd.isna(a.get("NextContactDate")) else pd.to_datetime(a["NextContactDate"]).date(),
                comment=None if pd.isna(a.get("Comment")) else str(a["Comment"]).strip(),
            ))
            imported += 1
        db.commit()
        print(f"  заявки: {imported}")
        print("✓ Импорт завершён успешно.")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def main():
    ap = argparse.ArgumentParser(description="Импорт данных CRM «Юмакс» из Excel.")
    ap.add_argument("--data-dir", default=os.path.join(HERE, "sample_data"),
                    help="папка с xlsx-выгрузками")
    ap.add_argument("--no-schema", action="store_true",
                    help="не пересоздавать структуру БД")
    args = ap.parse_args()

    if not args.no_schema:
        apply_schema()
    load(args.data_dir)


if __name__ == "__main__":
    main()
