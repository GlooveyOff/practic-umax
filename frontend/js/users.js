/* Управление пользователями. Доступ — только администратор. */
(async function () {
    const user = mountShell("users", "Пользователи");
    if (!user) return;
    const content = document.getElementById("content");
    const $ = id => document.getElementById(id);

    if (!isAdmin(user)) {
        content.innerHTML = `<div class="card"><div class="empty"><b>Нет доступа</b>Раздел доступен только администратору.</div></div>`;
        return;
    }

    let roles = [];
    try { roles = await api("/api/roles"); }
    catch (e) { toast(e.detail || "Ошибка загрузки ролей", "err"); }
    const roleById = Object.fromEntries(roles.map(r => [r.id, r.name]));

    content.innerHTML = `
        <div class="toolbar">
            <div class="spacer"></div>
            <button class="btn" id="btnNew">+ Пользователь</button>
        </div>
        <div class="card"><div class="table-scroll"><table class="grid">
            <thead><tr><th>№</th><th>ФИО</th><th>Логин</th><th>Роль</th><th>Статус</th><th></th></tr></thead>
            <tbody id="rows"><tr><td colspan="6" class="empty">Загрузка…</td></tr></tbody>
        </table></div></div>
        <div class="count-line" id="countLine"></div>`;

    let allUsers = [];

    function rowHtml(u) {
        const active = u.is_active
            ? `<span class="badge" style="background:#DCFCE7"><span class="dot"></span>активен</span>`
            : `<span class="badge" style="background:#E5E7EB"><span class="dot"></span>заблокирован</span>`;
        const self = u.id === user.id;
        return `<tr>
            <td class="id-cell">${u.id}</td>
            <td class="student">${esc(u.full_name)}${self ? ' <span class="muted" style="font-weight:400">(вы)</span>' : ""}</td>
            <td class="muted">${esc(u.login)}</td>
            <td>${esc(u.role.name)}</td>
            <td>${active}</td>
            <td><div class="row-actions">
                <button class="icon-btn" data-edit="${u.id}" title="Редактировать">✎</button>
                ${self ? "" : `<button class="icon-btn danger" data-del="${u.id}" title="Удалить">🗑</button>`}
            </div></td>
        </tr>`;
    }

    async function reload() {
        const tbody = $("rows");
        try {
            allUsers = await api("/api/users");
            tbody.innerHTML = allUsers.map(rowHtml).join("");
            $("countLine").textContent = `Всего пользователей: ${allUsers.length}`;
            tbody.querySelectorAll("[data-edit]").forEach(b => b.onclick = () => openEdit(+b.dataset.edit));
            tbody.querySelectorAll("[data-del]").forEach(b => b.onclick = () => openDelete(+b.dataset.del));
        } catch (e) { tbody.innerHTML = `<tr><td colspan="6" class="empty">${esc(e.detail || "Ошибка")}</td></tr>`; }
    }

    // ---- модалка ----
    const modal = document.getElementById("userModal");
    const fErr = document.getElementById("userFormError");
    let editingId = null;

    $("u_role").innerHTML = roles.map(r => `<option value="${r.id}">${esc(r.name)}</option>`).join("");
    const open = (t) => { $("userModalTitle").textContent = t; fErr.style.display = "none"; modal.classList.add("open"); };
    const close = () => modal.classList.remove("open");
    modal.querySelectorAll("[data-close]").forEach(b => b.onclick = close);
    modal.addEventListener("click", e => { if (e.target === modal) close(); });

    $("btnNew").onclick = () => {
        editingId = null;
        $("u_name").value = ""; $("u_login").value = ""; $("u_role").selectedIndex = 0;
        $("u_pwd").value = ""; $("u_active").checked = true;
        $("u_pwd_label").textContent = "Пароль *";
        open("Новый пользователь");
    };

    function openEdit(id) {
        const u = allUsers.find(x => x.id === id);
        if (!u) return;
        editingId = id;
        $("u_name").value = u.full_name; $("u_login").value = u.login;
        $("u_role").value = u.role_id; $("u_active").checked = u.is_active;
        $("u_pwd").value = ""; $("u_pwd_label").textContent = "Новый пароль (оставьте пустым — без изменений)";
        open("Пользователь: " + u.full_name);
    }

    $("userSave").onclick = async () => {
        fErr.style.display = "none";
        const name = $("u_name").value.trim();
        const login = $("u_login").value.trim();
        const pwd = $("u_pwd").value;
        if (!name || !login) { fErr.textContent = "Заполните ФИО и логин"; fErr.style.display = "block"; return; }
        if (!editingId && pwd.length < 4) { fErr.textContent = "Пароль должен быть не короче 4 символов"; fErr.style.display = "block"; return; }

        const btn = $("userSave"); btn.disabled = true; btn.textContent = "Сохранение…";
        try {
            if (editingId) {
                const body = { full_name: name, login, role_id: +$("u_role").value, is_active: $("u_active").checked };
                if (pwd) body.password = pwd;
                await api("/api/users/" + editingId, { method: "PUT", body });
            } else {
                await api("/api/users", { method: "POST", body: {
                    full_name: name, login, role_id: +$("u_role").value,
                    is_active: $("u_active").checked, password: pwd,
                }});
            }
            close(); toast(editingId ? "Пользователь обновлён" : "Пользователь создан", "ok"); reload();
        } catch (e) { fErr.textContent = e.detail || "Не удалось сохранить"; fErr.style.display = "block"; }
        finally { btn.disabled = false; btn.textContent = "Сохранить"; }
    };

    // ---- удаление ----
    const confirmModal = document.getElementById("confirmModal");
    let deleteId = null;
    confirmModal.querySelectorAll("[data-close]").forEach(b => b.onclick = () => confirmModal.classList.remove("open"));
    function openDelete(id) {
        const u = allUsers.find(x => x.id === id);
        deleteId = id;
        $("confirmText").textContent = `Удалить пользователя «${u ? u.full_name : ""}»? Действие необратимо.`;
        confirmModal.classList.add("open");
    }
    $("confirmYes").onclick = async () => {
        try {
            await api("/api/users/" + deleteId, { method: "DELETE" });
            confirmModal.classList.remove("open"); toast("Пользователь удалён", "ok"); reload();
        } catch (e) { toast(e.detail || "Не удалось удалить", "err"); }
    };

    reload();
})();
