-- =====================================================================
--  CRM «Юмакс» — структура базы данных (PostgreSQL)
--  Нормализация: 3НФ. Справочники вынесены в отдельные таблицы,
--  в заявках и курсах хранятся только внешние ключи.
-- =====================================================================

DROP TABLE IF EXISTS applications CASCADE;
DROP TABLE IF EXISTS courses      CASCADE;
DROP TABLE IF EXISTS users        CASCADE;
DROP TABLE IF EXISTS roles        CASCADE;
DROP TABLE IF EXISTS sources      CASCADE;
DROP TABLE IF EXISTS statuses     CASCADE;
DROP TABLE IF EXISTS subjects     CASCADE;

-- ---------------------------------------------------------------------
-- Роли пользователей системы
-- ---------------------------------------------------------------------
CREATE TABLE roles (
    id    SERIAL PRIMARY KEY,
    name  VARCHAR(50) NOT NULL UNIQUE
);

-- ---------------------------------------------------------------------
-- Пользователи (сотрудники приёмной комиссии)
-- ---------------------------------------------------------------------
CREATE TABLE users (
    id             SERIAL PRIMARY KEY,
    full_name      VARCHAR(150) NOT NULL,
    login          VARCHAR(50)  NOT NULL UNIQUE,
    password_hash  VARCHAR(255) NOT NULL,
    role_id        INTEGER      NOT NULL REFERENCES roles(id),
    is_active      BOOLEAN      NOT NULL DEFAULT TRUE
);

-- ---------------------------------------------------------------------
-- Предметы подготовки
-- ---------------------------------------------------------------------
CREATE TABLE subjects (
    id    SERIAL PRIMARY KEY,
    name  VARCHAR(80) NOT NULL UNIQUE
);

-- ---------------------------------------------------------------------
-- Источники заявок
-- ---------------------------------------------------------------------
CREATE TABLE sources (
    id    SERIAL PRIMARY KEY,
    name  VARCHAR(80) NOT NULL UNIQUE
);

-- ---------------------------------------------------------------------
-- Статусы заявок (+ цвет индикации и признак «закрыта»)
--   is_closed = TRUE  -> заявка завершена (на просрочку не проверяется)
-- ---------------------------------------------------------------------
CREATE TABLE statuses (
    id          SERIAL PRIMARY KEY,
    name        VARCHAR(50) NOT NULL UNIQUE,
    color       VARCHAR(9)  NOT NULL,          -- HEX, напр. #DCEEFB
    is_closed   BOOLEAN     NOT NULL DEFAULT FALSE,
    sort_order  INTEGER     NOT NULL DEFAULT 0
);

-- ---------------------------------------------------------------------
-- Курсы подготовки
-- ---------------------------------------------------------------------
CREATE TABLE courses (
    id           SERIAL PRIMARY KEY,
    name         VARCHAR(150) NOT NULL,
    subject_id   INTEGER      NOT NULL REFERENCES subjects(id),
    exam_type    VARCHAR(10)  NOT NULL CHECK (exam_type IN ('ОГЭ','ЕГЭ')),
    grade        INTEGER      NOT NULL CHECK (grade BETWEEN 9 AND 11),
    format       VARCHAR(20)  NOT NULL CHECK (format IN ('Онлайн','Очно','Смешанный')),
    price        NUMERIC(10,2) NOT NULL CHECK (price >= 0),
    start_date   DATE,
    free_seats   INTEGER      NOT NULL DEFAULT 0 CHECK (free_seats >= 0)
);

-- ---------------------------------------------------------------------
-- Заявки (центральная сущность)
-- ---------------------------------------------------------------------
CREATE TABLE applications (
    id                 SERIAL PRIMARY KEY,
    created_at         DATE         NOT NULL DEFAULT CURRENT_DATE,
    student_full_name  VARCHAR(150) NOT NULL CHECK (length(trim(student_full_name)) > 0),
    grade              INTEGER      NOT NULL CHECK (grade BETWEEN 9 AND 11),
    parent_full_name   VARCHAR(150),
    phone              VARCHAR(30)  NOT NULL CHECK (length(trim(phone)) > 0),
    email              VARCHAR(120),
    course_id          INTEGER      REFERENCES courses(id) ON DELETE SET NULL,
    source_id          INTEGER      REFERENCES sources(id),
    status_id          INTEGER      NOT NULL REFERENCES statuses(id),
    manager_id         INTEGER      REFERENCES users(id),
    next_contact_date  DATE,
    comment            TEXT,
    -- дата следующего контакта не может быть раньше даты создания
    CONSTRAINT chk_next_contact CHECK (next_contact_date IS NULL OR next_contact_date >= created_at)
);

-- Индексы под типовые фильтры/поиск
CREATE INDEX idx_app_status   ON applications(status_id);
CREATE INDEX idx_app_manager  ON applications(manager_id);
CREATE INDEX idx_app_source   ON applications(source_id);
CREATE INDEX idx_app_course   ON applications(course_id);
CREATE INDEX idx_app_student  ON applications(lower(student_full_name));
