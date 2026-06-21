/* Реестр заявок: фильтры, поиск, сортировка, создание/редактирование/удаление. */
(async function () {
    const user = mountShell("applications", "Заявки");
    if (!user) return;

    const content = document.getElementById("content");
    const showManagerCol = canAssignManager(user);

    // справочники
    let statuses = [], subjects = [], sources = [], managers = [], courses = [];
    try {
        [statuses, subjects, sources, courses] = await Promise.all([
            api("/api/statuses"), api("/api/subjects"), api("/api/sources"), api("/api/courses"),
        ]);
        if (showManagerCol) managers = await api("/api/managers");
    } catch (e) { toast(e.detail || "Не удалось загрузить справочники", "err"); }

    const statusById = Object.fromEntries(statuses.map(s => [s.id, s]));

    // ---- тулбар ----
    const opt = (v, t, sel = false) => `<option value="${v}" ${sel ? "selected" : ""}>${esc(t)}</option>`;
    const managerFilter = showManagerCol ? `
        <select id="flt_manager">
            <option value="">Все менеджеры</option>
            ${managers.map(m => opt(m.id, m.full_name)).join("")}
        </select>` : "";

    content.innerHTML = `
        <div class="toolbar">
            <div class="search">
                <span class="si">⌕</span>
                <input id="flt_search" type="text" placeholder="Поиск: ФИО, телефон или email">
            </div>
            <select id="flt_status"><option value="">Все статусы</option>${statuses.map(s => opt(s.id, s.name)).join("")}</select>
            <select id="flt_subject"><option value="">Все предметы</option>${subjects.map(s => opt(s.id, s.name)).join("")}</select>
            <select id="flt_source"><option value="">Все источники</option>${sources.map(s => opt(s.id, s.name)).join("")}</select>
            ${managerFilter}
            <label class="chk"><input type="checkbox" id="flt_overdue"> Только просроченные</label>
            <select id="flt_sort">
                <option value="created_at|desc">Сначала новые</option>
                <option value="created_at|asc">Сначала старые</option>
                <option value="next_contact_date|asc">Контакт: ближайшие</option>
                <option value="next_contact_date|desc">Контакт: поздние</option>
            </select>
            <div class="spacer"></div>
            <button class="btn" id="btnNew">+ Заявка</button>
        </div>
        <div class="card"><div class="table-scroll"><table class="grid">
            <thead><tr>
                <th>№</th><th>Ученик</th><th>Кл.</th><th>Курс</th><th>Источник</th>
                <th>Статус</th><th>Менеджер</th><th>Создана</th><th>Контакт</th><th></th>
            </tr></thead>
            <tbody id="rows"><tr><td colspan="10" class="empty">Загрузка…</td></tr></tbody>
        </table></div></div>
        <div class="count-line" id="countLine"></div>`;

    // ---- загрузка/отрисовка ----
    function buildQuery() {
        const p = new URLSearchParams();
        const s = document.getElementById("flt_search").value.trim();
        if (s) p.set("search", s);
        const st = document.getElementById("flt_status").value; if (st) p.set("status_id", st);
        const su = document.getElementById("flt_subject").value; if (su) p.set("subject_id", su);
        const so = document.getElementById("flt_source").value; if (so) p.set("source_id", so);
        const mg = document.getElementById("flt_manager"); if (mg && mg.value) p.set("manager_id", mg.value);
        if (document.getElementById("flt_overdue").checked) p.set("only_overdue", "true");
        const [by, ord] = document.getElementById("flt_sort").value.split("|");
        p.set("sort_by", by); p.set("order", ord);
        return p.toString();
    }

    function canEditRow(a) {
        if (isAdmin(user) || isSenior(user)) return true;
        return a.manager && a.manager.id === user.id;
    }

    function rowHtml(a) {
        const st = a.status;
        const leftColor = a.is_overdue ? "#d6453f" : (st ? st.color : "transparent");
        const badge = `<span class="badge" style="background:${st.color}"><span class="dot"></span>${esc(st.name)}</span>`;
        const overdueFlag = a.is_overdue
            ? `<div class="flag-overdue">⏱ просрочена</div>` : "";
        const editBtn = canEditRow(a)
            ? `<button class="icon-btn" title="Редактировать" data-edit="${a.id}">✎</button>` : "";
        const delBtn = canDeleteApp(user)
            ? `<button class="icon-btn danger" title="Удалить" data-del="${a.id}">🗑</button>` : "";
        return `<tr class="${a.is_overdue ? "overdue" : ""}">
            <td class="id-cell" style="border-left:3px solid ${leftColor}">${a.id}</td>
            <td>
                <div class="student">${esc(a.student_full_name)}</div>
                ${a.parent_full_name ? `<div class="muted" style="font-size:12px">${esc(a.parent_full_name)}</div>` : ""}
                <div class="muted" style="font-size:12px">${esc(a.phone)}${a.email ? " · " + esc(a.email) : ""}</div>
            </td>
            <td>${a.grade}</td>
            <td>${a.course ? esc(a.course.name) : '<span class="muted">—</span>'}</td>
            <td>${a.source ? esc(a.source.name) : '<span class="muted">—</span>'}</td>
            <td>${badge}${overdueFlag}</td>
            <td>${a.manager ? esc(a.manager.full_name) : '<span class="muted">не назначен</span>'}</td>
            <td class="nowrap muted">${fmtDate(a.created_at)}</td>
            <td class="nowrap ${a.is_overdue ? "" : "muted"}">${fmtDate(a.next_contact_date)}</td>
            <td><div class="row-actions">${editBtn}${delBtn}</div></td>
        </tr>`;
    }

    async function reload() {
        const tbody = document.getElementById("rows");
        try {
            const list = await api("/api/applications?" + buildQuery());
            if (!list.length) {
                tbody.innerHTML = `<tr><td colspan="10" class="empty"><b>Заявок не найдено</b>Измените условия поиска или создайте новую заявку.</td></tr>`;
            } else {
                tbody.innerHTML = list.map(rowHtml).join("");
            }
            const overdue = list.filter(a => a.is_overdue).length;
            document.getElementById("countLine").textContent =
                `Показано заявок: ${list.length}` + (overdue ? ` · из них просрочено: ${overdue}` : "");
            tbody.querySelectorAll("[data-edit]").forEach(b => b.onclick = () => openEdit(+b.dataset.edit, list));
            tbody.querySelectorAll("[data-del]").forEach(b => b.onclick = () => openDelete(+b.dataset.del, list));
        } catch (e) {
            tbody.innerHTML = `<tr><td colspan="10" class="empty">${esc(e.detail || "Ошибка загрузки")}</td></tr>`;
        }
    }

    // фильтры
    let searchTimer;
    document.getElementById("flt_search").addEventListener("input", () => {
        clearTimeout(searchTimer); searchTimer = setTimeout(reload, 300);
    });
    ["flt_status", "flt_subject", "flt_source", "flt_manager", "flt_sort"].forEach(id => {
        const el = document.getElementById(id); if (el) el.addEventListener("change", reload);
    });
    document.getElementById("flt_overdue").addEventListener("change", reload);

    // ---- модалка ----
    const modal = document.getElementById("appModal");
    const fErr = document.getElementById("appFormError");
    let editingId = null;

    const $ = id => document.getElementById(id);

    function fillSelect(el, items, { blank = null, value = "" } = {}) {
        el.innerHTML = (blank ? `<option value="">${blank}</option>` : "") +
            items.map(i => opt(i.id, i.name, String(i.id) === String(value))).join("");
    }

    if (!showManagerCol) $("f_manager_wrap").style.display = "none";

    function openModal(title) {
        $("appModalTitle").textContent = title;
        fErr.style.display = "none";
        modal.classList.add("open");
    }
    function closeModal() { modal.classList.remove("open"); }
    modal.querySelectorAll("[data-close]").forEach(b => b.onclick = closeModal);
    modal.addEventListener("click", e => { if (e.target === modal) closeModal(); });

    function openNew() {
        editingId = null;
        fillSelect($("f_status"), statuses, { value: statuses[0]?.id });
        fillSelect($("f_source"), sources, { blank: "— не выбран —" });
        fillSelect($("f_course"), courses, { blank: "— не выбран —" });
        if (showManagerCol) fillSelect($("f_manager"), managers, { blank: "— не назначен —" });
        $("f_student").value = ""; $("f_grade").value = "9"; $("f_phone").value = "";
        $("f_parent").value = ""; $("f_email").value = ""; $("f_comment").value = "";
        $("f_created").value = new Date().toISOString().slice(0, 10);
        $("f_next").value = "";
        openModal("Новая заявка");
    }

    function openEdit(id, list) {
        const a = list.find(x => x.id === id);
        if (!a) return;
        editingId = id;
        fillSelect($("f_status"), statuses, { value: a.status.id });
        fillSelect($("f_source"), sources, { blank: "— не выбран —", value: a.source?.id || "" });
        fillSelect($("f_course"), courses, { blank: "— не выбран —", value: a.course?.id || "" });
        if (showManagerCol) fillSelect($("f_manager"), managers, { blank: "— не назначен —", value: a.manager?.id || "" });
        $("f_student").value = a.student_full_name;
        $("f_grade").value = a.grade;
        $("f_phone").value = a.phone;
        $("f_parent").value = a.parent_full_name || "";
        $("f_email").value = a.email || "";
        $("f_comment").value = a.comment || "";
        $("f_created").value = a.created_at || "";
        $("f_next").value = a.next_contact_date || "";
        openModal("Заявка №" + id);
    }

    // предупреждение о нехватке мест
    $("f_course").addEventListener("change", () => {
        const c = courses.find(x => String(x.id) === $("f_course").value);
        if (c && c.free_seats === 0) toast(`На курсе «${c.name}» нет свободных мест`, "err");
    });

    async function save() {
        fErr.style.display = "none";
        const body = {
            student_full_name: $("f_student").value.trim(),
            grade: parseInt($("f_grade").value, 10),
            phone: $("f_phone").value.trim(),
            parent_full_name: $("f_parent").value.trim() || null,
            email: $("f_email").value.trim() || null,
            course_id: $("f_course").value ? +$("f_course").value : null,
            source_id: $("f_source").value ? +$("f_source").value : null,
            status_id: +$("f_status").value,
            created_at: $("f_created").value || null,
            next_contact_date: $("f_next").value || null,
            comment: $("f_comment").value.trim() || null,
        };
        if (showManagerCol) body.manager_id = $("f_manager").value ? +$("f_manager").value : null;

        const btn = $("appSave"); btn.disabled = true; btn.textContent = "Сохранение…";
        try {
            if (editingId) await api("/api/applications/" + editingId, { method: "PUT", body });
            else await api("/api/applications", { method: "POST", body });
            closeModal();
            toast(editingId ? "Заявка обновлена" : "Заявка создана", "ok");
            reload();
        } catch (e) {
            fErr.textContent = e.detail || "Не удалось сохранить";
            fErr.style.display = "block";
        } finally {
            btn.disabled = false; btn.textContent = "Сохранить";
        }
    }
    $("appSave").onclick = save;
    $("btnNew").onclick = openNew;

    // ---- удаление ----
    const confirmModal = document.getElementById("confirmModal");
    let deleteId = null;
    confirmModal.querySelectorAll("[data-close]").forEach(b => b.onclick = () => confirmModal.classList.remove("open"));
    function openDelete(id, list) {
        const a = list.find(x => x.id === id);
        deleteId = id;
        document.getElementById("confirmText").textContent =
            `Удалить заявку №${id} (${a ? a.student_full_name : ""})? Действие необратимо.`;
        confirmModal.classList.add("open");
    }
    document.getElementById("confirmYes").onclick = async () => {
        try {
            await api("/api/applications/" + deleteId, { method: "DELETE" });
            confirmModal.classList.remove("open");
            toast("Заявка удалена", "ok");
            reload();
        } catch (e) { toast(e.detail || "Не удалось удалить", "err"); }
    };

    reload();
})();
