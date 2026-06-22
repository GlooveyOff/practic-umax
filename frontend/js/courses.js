/* Каталог курсов. Создание/редактирование/удаление — только администратор. */
(async function () {
    const user = mountShell("courses", "Курсы подготовки");
    if (!user) return;
    const content = document.getElementById("content");
    const admin = canManageCourses(user);
    const $ = id => document.getElementById(id);

    let subjects = [];
    try { subjects = await api("/api/subjects"); }
    catch (e) { toast(e.detail || "Ошибка загрузки предметов", "err"); }
    const subjById = Object.fromEntries(subjects.map(s => [s.id, s.name]));

    content.innerHTML = `
        <div class="toolbar">
            <div class="search" style="flex:0 0 auto">
                <span class="si">⌕</span>
                <input id="c_search" type="text" placeholder="Поиск по названию">
            </div>
            <div class="spacer"></div>
            ${admin ? `<button class="btn" id="btnNew">+ Курс</button>` : ""}
        </div>
        <div class="cards-grid" id="grid"></div>
        <div class="count-line" id="countLine"></div>`;

    let allCourses = [];

    function cardHtml(c) {
        const seats = c.free_seats === 0
            ? `<span class="seats-0">Мест нет</span>`
            : `${c.free_seats} мест`;
        const actions = admin ? `
            <div class="row-actions">
                <button class="icon-btn" data-edit="${c.id}" title="Редактировать">✎</button>
                <button class="icon-btn danger" data-del="${c.id}" title="Удалить">🗑</button>
            </div>` : "";
        return `<div class="course-card">
            <h3>${esc(c.name)}</h3>
            <div class="course-meta">
                <span class="tag">${esc(c.subject.name)}</span>
                <span class="tag">${esc(c.exam_type)}</span>
                <span class="tag">${c.grade} класс</span>
                <span class="tag">${esc(c.format)}</span>
            </div>
            <div class="muted" style="font-size:12.5px">
                ${c.start_date ? "Старт: " + fmtDate(c.start_date) + " · " : ""}${seats}
            </div>
            <div class="course-foot">
                <span class="price">${fmtMoney(c.price)}</span>
                ${actions}
            </div>
        </div>`;
    }

    function render(list) {
        const grid = $("grid");
        if (!list.length) {
            grid.innerHTML = `<div class="empty" style="grid-column:1/-1"><b>Курсов нет</b>${admin ? "Добавьте первый курс." : ""}</div>`;
        } else {
            grid.innerHTML = list.map(cardHtml).join("");
        }
        $("countLine").textContent = `Всего курсов: ${list.length}`;
        if (admin) {
            grid.querySelectorAll("[data-edit]").forEach(b => b.onclick = () => openEdit(+b.dataset.edit));
            grid.querySelectorAll("[data-del]").forEach(b => b.onclick = () => openDelete(+b.dataset.del));
        }
    }

    async function reload() {
        try {
            allCourses = await api("/api/courses");
            applyFilter();
        } catch (e) { $("grid").innerHTML = `<div class="empty">${esc(e.detail || "Ошибка")}</div>`; }
    }
    function applyFilter() {
        const q = $("c_search").value.trim().toLowerCase();
        render(q ? allCourses.filter(c => c.name.toLowerCase().includes(q)) : allCourses);
    }
    $("c_search").addEventListener("input", applyFilter);

    // ---- модалка (только админ) ----
    if (admin) {
        const modal = document.getElementById("courseModal");
        const fErr = document.getElementById("courseFormError");
        let editingId = null;

        $("c_subject").innerHTML = subjects.map(s => `<option value="${s.id}">${esc(s.name)}</option>`).join("");

        const open = (t) => { $("courseModalTitle").textContent = t; fErr.style.display = "none"; modal.classList.add("open"); };
        const close = () => modal.classList.remove("open");
        modal.querySelectorAll("[data-close]").forEach(b => b.onclick = close);
        modal.addEventListener("click", e => { if (e.target === modal) close(); });

        $("btnNew").onclick = () => {
            editingId = null;
            $("c_name").value = ""; $("c_subject").selectedIndex = 0;
            $("c_exam").value = "ОГЭ"; $("c_grade").value = "9"; $("c_format").value = "Онлайн";
            $("c_price").value = ""; $("c_seats").value = ""; $("c_start").value = "";
            open("Новый курс");
        };

        window.__openEditCourse = (id) => {
            const c = allCourses.find(x => x.id === id);
            if (!c) return;
            editingId = id;
            $("c_name").value = c.name; $("c_subject").value = c.subject_id;
            $("c_exam").value = c.exam_type; $("c_grade").value = c.grade; $("c_format").value = c.format;
            $("c_price").value = c.price; $("c_seats").value = c.free_seats; $("c_start").value = c.start_date || "";
            open("Курс: " + c.name);
        };

        $("courseSave").onclick = async () => {
            fErr.style.display = "none";
            const body = {
                name: $("c_name").value.trim(),
                subject_id: +$("c_subject").value,
                exam_type: $("c_exam").value,
                grade: +$("c_grade").value,
                format: $("c_format").value,
                price: parseFloat($("c_price").value),
                free_seats: parseInt($("c_seats").value, 10),
                start_date: $("c_start").value || null,
            };
            if (!body.name) { fErr.textContent = "Укажите название курса"; fErr.style.display = "block"; return; }
            if (isNaN(body.price) || body.price < 0) { fErr.textContent = "Стоимость не может быть отрицательной"; fErr.style.display = "block"; return; }
            if (isNaN(body.free_seats) || body.free_seats < 0) { fErr.textContent = "Количество мест не может быть отрицательным"; fErr.style.display = "block"; return; }
            const btn = $("courseSave"); btn.disabled = true; btn.textContent = "Сохранение…";
            try {
                if (editingId) await api("/api/courses/" + editingId, { method: "PUT", body });
                else await api("/api/courses", { method: "POST", body });
                close(); toast(editingId ? "Курс обновлён" : "Курс создан", "ok"); reload();
            } catch (e) { fErr.textContent = e.detail || "Не удалось сохранить"; fErr.style.display = "block"; }
            finally { btn.disabled = false; btn.textContent = "Сохранить"; }
        };

        // удаление
        const confirmModal = document.getElementById("confirmModal");
        let deleteId = null;
        confirmModal.querySelectorAll("[data-close]").forEach(b => b.onclick = () => confirmModal.classList.remove("open"));
        window.__openDeleteCourse = (id) => {
            const c = allCourses.find(x => x.id === id);
            deleteId = id;
            document.getElementById("confirmText").textContent = `Удалить курс «${c ? c.name : ""}»? Действие необратимо.`;
            confirmModal.classList.add("open");
        };
        document.getElementById("confirmYes").onclick = async () => {
            try {
                await api("/api/courses/" + deleteId, { method: "DELETE" });
                confirmModal.classList.remove("open"); toast("Курс удалён", "ok"); reload();
            } catch (e) { toast(e.detail || "Не удалось удалить", "err"); }
        };
    }

    // прокидываем обработчики на кнопки карточек
    function openEdit(id) { window.__openEditCourse && window.__openEditCourse(id); }
    function openDelete(id) { window.__openDeleteCourse && window.__openDeleteCourse(id); }

    reload();
})();
