/* Рисует боковое меню и верхнюю панель. Пункт «Пользователи» — только админу. */
function mountShell(active, title) {
    const user = requireAuth();
    if (!user) return null;

    const nav = [
        { id: "applications", label: "Заявки", ic: "▤", href: "/pages/applications.html" },
        { id: "courses", label: "Курсы", ic: "▦", href: "/pages/courses.html" },
    ];
    if (isAdmin(user)) {
        nav.push({ id: "users", label: "Пользователи", ic: "◑", href: "/pages/users.html" });
    }

    const navHtml = nav.map(n => `
        <a href="${n.href}" class="${n.id === active ? "active" : ""}">
            <span class="ic">${n.ic}</span><span>${n.label}</span>
        </a>`).join("");

    document.getElementById("shell").innerHTML = `
        <aside class="sidebar">
            <div class="brand">
                <div class="mark">Ю</div>
                <div class="name">Юмакс·CRM</div>
            </div>
            <nav class="nav">${navHtml}</nav>
            <div class="sidebar-foot">Приёмная комиссия<br>образовательного центра</div>
        </aside>
        <div class="main">
            <header class="topbar">
                <h1>${esc(title)}</h1>
                <div class="userbox">
                    <div class="who">
                        <b>${esc(user.full_name)}</b>
                        <span>${esc(user.role.name)}</span>
                    </div>
                    <div class="avatar">${initials(user.full_name)}</div>
                    <button class="btn btn-ghost btn-sm" id="logoutBtn">Выйти</button>
                </div>
            </header>
            <div class="content" id="content"></div>
        </div>`;

    document.getElementById("logoutBtn").onclick = () => {
        clearSession();
        location.href = "/index.html";
    };
    return user;
}
