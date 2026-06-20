/* Общий слой: запросы к API, хранение токена, утилиты. */
const TOKEN_KEY = "umax_token";
const USER_KEY = "umax_user";

function getToken() { return localStorage.getItem(TOKEN_KEY); }
function getUser() {
    try { return JSON.parse(localStorage.getItem(USER_KEY)); } catch { return null; }
}
function setSession(token, user) {
    localStorage.setItem(TOKEN_KEY, token);
    localStorage.setItem(USER_KEY, JSON.stringify(user));
}
function clearSession() {
    localStorage.removeItem(TOKEN_KEY);
    localStorage.removeItem(USER_KEY);
}

/* Базовый запрос к API. Бросает {status, detail} при ошибке. */
async function api(path, { method = "GET", body = null, form = null } = {}) {
    const headers = {};
    const token = getToken();
    if (token) headers["Authorization"] = "Bearer " + token;

    let payload;
    if (form) {
        payload = new URLSearchParams(form).toString();
        headers["Content-Type"] = "application/x-www-form-urlencoded";
    } else if (body != null) {
        payload = JSON.stringify(body);
        headers["Content-Type"] = "application/json";
    }

    const res = await fetch(path, { method, headers, body: payload });

    if (res.status === 401) {           // токен протух — на вход
        clearSession();
        if (!location.pathname.endsWith("/index.html") && location.pathname !== "/") {
            location.href = "/index.html";
        }
        throw { status: 401, detail: "Требуется авторизация" };
    }
    if (res.status === 204) return null;

    let data = null;
    try { data = await res.json(); } catch { /* пустой ответ */ }

    if (!res.ok) {
        let detail = data && data.detail;
        if (Array.isArray(detail)) detail = detail.map(e => e.msg).join("; ");
        throw { status: res.status, detail: detail || "Ошибка запроса" };
    }
    return data;
}

/* Перенаправляет на вход, если нет токена. Возвращает текущего пользователя. */
function requireAuth() {
    if (!getToken()) { location.href = "/index.html"; return null; }
    return getUser();
}

const ROLE_ADMIN = "Администратор";
const ROLE_SENIOR = "Старший менеджер";
const ROLE_MANAGER = "Менеджер";

function isAdmin(u)  { return u && u.role && u.role.name === ROLE_ADMIN; }
function isSenior(u) { return u && u.role && u.role.name === ROLE_SENIOR; }
function canManageCourses(u) { return isAdmin(u); }
function canAssignManager(u) { return isAdmin(u) || isSenior(u); }
function canDeleteApp(u)     { return isAdmin(u) || isSenior(u); }

/* ----------------------------- утилиты ---------------------------------- */
function esc(s) {
    if (s == null) return "";
    return String(s).replace(/[&<>"']/g, c => (
        { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]
    ));
}
function initials(fio) {
    if (!fio) return "?";
    const p = fio.trim().split(/\s+/);
    return ((p[0]?.[0] || "") + (p[1]?.[0] || "")).toUpperCase();
}
function fmtDate(d) {
    if (!d) return "—";
    const [y, m, day] = d.split("-");
    return `${day}.${m}.${y}`;
}
function fmtMoney(v) {
    return Number(v).toLocaleString("ru-RU") + " ₽";
}

/* Тосты */
function toast(msg, type = "") {
    let box = document.querySelector(".toasts");
    if (!box) { box = document.createElement("div"); box.className = "toasts"; document.body.appendChild(box); }
    const t = document.createElement("div");
    t.className = "toast " + type;
    t.textContent = msg;
    box.appendChild(t);
    setTimeout(() => t.remove(), 3200);
}
