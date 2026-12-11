/* LibTrack frontend - vanilla JS SPA, komunikasi ke backend via HTTP (fetch + JSON) */
const API = window.API_BASE ?? "";
const $ = (s, r = document) => r.querySelector(s);
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const rp = n => "Rp" + Number(n || 0).toLocaleString("id-ID");
const session = { get token() { return sessionStorage.getItem("lt_token"); },
  get user() { return JSON.parse(sessionStorage.getItem("lt_user") || "null"); },
  set(t, u) { sessionStorage.setItem("lt_token", t); sessionStorage.setItem("lt_user", JSON.stringify(u)); },
  clear() { sessionStorage.clear(); } };
const isStaff = () => session.user?.role === "Petugas";

async function api(path, method = "GET", body) {
  const res = await fetch(API + path, { method,
    headers: { "Content-Type": "application/json", ...(session.token ? { Authorization: "Bearer " + session.token } : {}) },
    body: body ? JSON.stringify(body) : undefined });
  const data = await res.json().catch(() => ({}));
  if (res.status === 401 && session.token) { session.clear(); location.hash = "#/login"; }
  if (!res.ok) throw new Error(data.error || "Terjadi kesalahan (" + res.status + ")");
  return data;
}
function toast(msg, type = "") {
  const t = $("#toast"); t.textContent = msg; t.className = "toast " + type; t.hidden = false;
  clearTimeout(toast.t); toast.t = setTimeout(() => t.hidden = true, 3000);
}
const run = async fn => { try { await fn(); } catch (e) { toast(e.message, "err"); } };
const form = el => Object.fromEntries(new FormData(el).entries());

/* ---------- komponen reusable ---------- */
const badge = (text, kind) => `<span class="badge b-${kind}">${esc(text)}</span>`;
const statusBadge = l => l.status === "returned" ? badge("returned", "ok") : l.overdue ? badge("OVERDUE", "bad") : badge("borrowed", "info");
function layout(active, content) {
  const links = [["dashboard", "Dashboard"], ["books", "Buku"], ["members", "Anggota"], ["loans", "Peminjaman"], ["overdue", "Keterlambatan"], ["tim", "Tim"]];
  return `<nav class="nav"><div class="brand">Lib<span>Track</span></div>
    ${links.map(([k, t]) => `<a href="#/${k}" class="${k === active ? "active" : ""}">${t}</a>`).join("")}
    <div class="spacer"></div><span class="who">${esc(session.user.name)} · ${esc(session.user.role)}</span>
    <button class="btn sec sm" id="logout">Keluar</button></nav><main class="container">${content}</main>`;
}
const table = (heads, rows) => `<table><thead><tr>${heads.map(h => `<th>${h}</th>`).join("")}</tr></thead>
  <tbody>${rows.length ? rows.join("") : `<tr><td colspan="${heads.length}" class="empty">Belum ada data</td></tr>`}</tbody></table>`;
function modal(html) {
  const m = document.createElement("div"); m.className = "modal-bg";
  m.innerHTML = `<div class="modal">${html}<div style="margin-top:14px;text-align:right"><button class="btn ghost" id="mclose">Tutup</button></div></div>`;
  m.onclick = e => { if (e.target === m || e.target.id === "mclose") m.remove(); };
  document.body.appendChild(m);
}

/* ---------- halaman ---------- */
const pages = {
  login() {
    $("#app").innerHTML = `<div class="auth"><form class="box" id="f"><div class="brand">Lib<span>Track</span></div>
      <p class="sub">Masuk ke akun Anda</p><div class="hint">Demo petugas: admin@libtrack.com / admin123</div>
      <div class="field"><label>Email</label><input name="email" type="email" required></div>
      <div class="field"><label>Password</label><input name="password" type="password" required></div>
      <button class="btn" style="width:100%">Masuk</button>
      <div class="foot">Belum punya akun? <a href="#/register">Daftar di sini</a></div>
      <div class="foot"><a href="#/tim">👥 Lihat Tim Pengembang</a></div></form></div>`;
    $("#f").onsubmit = e => { e.preventDefault(); run(async () => {
      const r = await api("/api/auth/login", "POST", form(e.target)); session.set(r.token, r.user); location.hash = "#/dashboard"; }); };
  },
  register() {
    $("#app").innerHTML = `<div class="auth"><form class="box" id="f"><div class="brand">Lib<span>Track</span></div>
      <p class="sub">Pendaftaran akun baru</p>
      <div class="field"><label>Nama lengkap</label><input name="name" required></div>
      <div class="field"><label>Email</label><input name="email" type="email" required></div>
      <div class="field"><label>Password</label><input name="password" type="password" minlength="6" required></div>
      <div class="field"><label>Ulangi password</label><input name="confirm" type="password" required></div>
      <div class="field"><label>Peran</label><select name="role"><option>Anggota</option><option>Petugas</option></select></div>
      <button class="btn" style="width:100%">Daftar</button>
      <div class="foot">Sudah punya akun? <a href="#/login">Masuk</a></div></form></div>`;
    $("#f").onsubmit = e => { e.preventDefault(); run(async () => {
      const d = form(e.target); if (d.password !== d.confirm) throw new Error("Password tidak sama");
      delete d.confirm; await api("/api/auth/register", "POST", d); toast("Pendaftaran berhasil, silakan masuk", "ok"); location.hash = "#/login"; }); };
  },
  tim() {
    const M = window.TEAM_MEMBERS || [];
    const initials = n => n.split(" ").filter(Boolean).slice(0, 2).map(w => w[0]).join("").toUpperCase();
    const body = `<section class="hero"><span class="chip">${esc(window.TEAM_INFO.course)}</span>
        <h1>Tim Pengembang ${esc(window.TEAM_INFO.project)}</h1>
        <p>${esc(window.TEAM_INFO.desc)}</p>
        <div class="hero-meta"><span><b>${M.length}</b> Anggota</span><span><b>${esc(window.TEAM_INFO.group)}</b></span><span>Kelas ${esc(window.TEAM_INFO.kelas)}</span><span>${esc(window.TEAM_INFO.campus)}</span></div></section>
      <div class="team-grid">${M.map((m, i) => `<article class="member">
        <div class="avatar a${i % 4}">${m.photo ? `<img src="${esc(m.photo)}" alt="${esc(m.name)}">` : esc(initials(m.name))}</div>
        <h3>${esc(m.name)}</h3><div class="nim">NIM ${esc(m.nim)}</div>
        <span class="role">${esc(m.role)}</span>
        <p class="bio">${esc(m.bio)}</p>
        <div class="links">${m.email ? `<a href="mailto:${esc(m.email)}">✉ Email</a>` : ""}${m.github ? `<a href="https://github.com/${esc(m.github)}" target="_blank" rel="noopener">GitHub</a>` : ""}${m.linkedin ? `<a href="${esc(m.linkedin)}" target="_blank" rel="noopener">LinkedIn</a>` : ""}</div>
      </article>`).join("")}</div>
      <footer class="pagefoot">© ${new Date().getFullYear()} LibTrack · Dideploy di Vercel</footer>`;
    $("#app").innerHTML = session.token ? layout("tim", body) :
      `<nav class="nav"><div class="brand">Lib<span>Track</span></div><div class="spacer"></div><a href="#/login">Masuk</a><a href="#/register">Daftar</a></nav><main class="container">${body}</main>`;
  },
  async dashboard() {
    const d = await api("/api/dashboard");
    $("#app").innerHTML = layout("dashboard", `<h1>Dashboard</h1><div class="stats">
      <div class="stat"><div class="n">${d.total_books}</div><div class="l">Total Buku</div></div>
      <div class="stat sec"><div class="n">${d.total_members}</div><div class="l">Total Anggota</div></div>
      <div class="stat ok"><div class="n">${d.borrowed}</div><div class="l">Sedang Dipinjam</div></div>
      <div class="stat warn"><div class="n">${d.overdue}</div><div class="l">Terlambat</div></div></div>
      <div class="card"><h2>Peminjaman Terbaru</h2>${table(["Anggota", "Buku", "Jatuh Tempo", "Status"],
        d.recent_loans.map(l => `<tr><td>${esc(l.member_name)}</td><td>${esc(l.book_title)}</td><td>${l.due_date}</td><td>${statusBadge(l)}</td></tr>`))}
      ${isStaff() ? `<div class="row" style="margin-top:16px"><a class="btn" href="#/loans">+ Pinjam Buku</a><a class="btn ghost" href="#/books">+ Tambah Buku</a><a class="btn ghost" href="#/members">+ Tambah Anggota</a></div>` : ""}</div>`);
  },
  async books() {
    const q = new URLSearchParams(location.hash.split("?")[1] || "").get("q") || "";
    const list = await api("/api/books?q=" + encodeURIComponent(q));
    $("#app").innerHTML = layout("books", `<h1>Kelola Buku</h1>
      ${isStaff() ? `<div class="card"><h2 id="ft">Tambah Buku</h2><form id="f" class="form"><input type="hidden" name="id">
        <div><label>Judul</label><input name="title" required></div><div><label>Penulis</label><input name="author" required></div>
        <div><label>Kategori</label><input name="category" required></div><div><label>Tahun</label><input name="year" type="number" required></div>
        <div><label>Stok</label><input name="stock" type="number" min="0" required></div>
        <div class="row"><button class="btn">Simpan</button><button type="reset" class="btn ghost" id="cancel">Batal</button></div></form></div>` : ""}
      <div class="card"><form id="s" class="search"><input name="q" placeholder="Cari judul / penulis / kategori..." value="${esc(q)}"><button class="btn">Cari</button></form>
      ${table(["ID", "Judul", "Penulis", "Kategori", "Tahun", "Stok", ...(isStaff() ? ["Aksi"] : [])], list.map(b =>
        `<tr><td>${b.id}</td><td><b>${esc(b.title)}</b></td><td>${esc(b.author)}</td><td>${badge(b.category, "gray")}</td><td>${b.year}</td>
        <td>${b.stock > 0 ? b.stock : badge("habis", "bad")}</td>${isStaff() ? `<td class="actions"><button class="btn ghost sm" data-edit="${b.id}">Ubah</button><button class="btn danger sm" data-del="${b.id}">Hapus</button></td>` : ""}</tr>`))}</div>`);
    $("#s").onsubmit = e => { e.preventDefault(); location.hash = "#/books?q=" + encodeURIComponent(form(e.target).q); };
    if (!isStaff()) return;
    const f = $("#f");
    f.onsubmit = e => { e.preventDefault(); run(async () => { const d = form(f), id = d.id; delete d.id;
      id ? await api("/api/books/" + id, "PUT", d) : await api("/api/books", "POST", d);
      toast("Buku disimpan", "ok"); render(); }); };
    document.querySelectorAll("[data-edit]").forEach(b => b.onclick = () => { const x = list.find(i => i.id == b.dataset.edit);
      Object.entries(x).forEach(([k, v]) => { if (f.elements[k]) f.elements[k].value = v; }); $("#ft").textContent = "Ubah Buku"; scrollTo(0, 0); });
    document.querySelectorAll("[data-del]").forEach(b => b.onclick = () => confirm("Hapus buku ini?") &&
      run(async () => { await api("/api/books/" + b.dataset.del, "DELETE"); toast("Buku dihapus", "ok"); render(); }));
  },
  async members() {
    const list = await api("/api/members");
    $("#app").innerHTML = layout("members", `<h1>Kelola Anggota</h1>
      ${isStaff() ? `<div class="card"><h2 id="ft">Tambah Anggota</h2><form id="f" class="form"><input type="hidden" name="id">
        <div><label>Nama</label><input name="name" required></div><div><label>Email</label><input name="email" type="email" required></div>
        <div><label>Telepon</label><input name="phone"></div><div><label>Status</label><select name="status"><option>active</option><option>inactive</option></select></div>
        <div class="row"><button class="btn">Simpan</button><button type="reset" class="btn ghost">Batal</button></div></form></div>` : ""}
      <div class="card">${table(["ID", "Nama", "Email", "Telepon", "Status", "Aksi"], list.map(m =>
        `<tr><td>${m.id}</td><td><b>${esc(m.name)}</b></td><td>${esc(m.email)}</td><td>${esc(m.phone)}</td><td>${badge(m.status, m.status === "active" ? "ok" : "gray")}</td>
        <td class="actions">${isStaff() ? `<button class="btn ghost sm" data-edit="${m.id}">Ubah</button><button class="btn danger sm" data-del="${m.id}">Hapus</button>` : ""}<button class="btn ghost sm" data-hist="${m.id}">Riwayat</button></td></tr>`))}</div>`);
    document.querySelectorAll("[data-hist]").forEach(b => b.onclick = () => run(async () => {
      const h = await api(`/api/members/${b.dataset.hist}/loans`), m = list.find(i => i.id == b.dataset.hist);
      modal(`<h2>Riwayat Pinjam - ${esc(m.name)}</h2>${table(["Buku", "Pinjam", "Jatuh Tempo", "Kembali", "Status", "Denda"],
        h.map(l => `<tr><td>${esc(l.book_title)}</td><td>${l.loan_date}</td><td>${l.due_date}</td><td>${l.return_date || "-"}</td><td>${statusBadge(l)}</td><td>${rp(l.fine)}</td></tr>`))}`); }));
    if (!isStaff()) return;
    const f = $("#f");
    f.onsubmit = e => { e.preventDefault(); run(async () => { const d = form(f), id = d.id; delete d.id;
      id ? await api("/api/members/" + id, "PUT", d) : await api("/api/members", "POST", d); toast("Anggota disimpan", "ok"); render(); }); };
    document.querySelectorAll("[data-edit]").forEach(b => b.onclick = () => { const x = list.find(i => i.id == b.dataset.edit);
      Object.entries(x).forEach(([k, v]) => { if (f.elements[k]) f.elements[k].value = v; }); $("#ft").textContent = "Ubah Anggota"; scrollTo(0, 0); });
    document.querySelectorAll("[data-del]").forEach(b => b.onclick = () => confirm("Hapus anggota ini?") &&
      run(async () => { await api("/api/members/" + b.dataset.del, "DELETE"); toast("Anggota dihapus", "ok"); render(); }));
  },
  async loans() {
    const [loans, books, members] = await Promise.all([api("/api/loans"), api("/api/books"), api("/api/members")]);
    $("#app").innerHTML = layout("loans", `<h1>Peminjaman</h1>
      ${isStaff() ? `<div class="card"><h2>Pinjam Buku</h2><form id="f" class="form">
        <div><label>Anggota</label><select name="member_id">${members.filter(m => m.status === "active").map(m => `<option value="${m.id}">${esc(m.name)}</option>`).join("")}</select></div>
        <div><label>Buku</label><select name="book_id">${books.map(b => `<option value="${b.id}" ${b.stock < 1 ? "disabled" : ""}>${esc(b.title)} (stok ${b.stock})</option>`).join("")}</select></div>
        <div><button class="btn">Pinjam</button></div></form></div>` : ""}
      <div class="card">${table(["ID", "Anggota", "Buku", "Jatuh Tempo", "Status", "Denda", ...(isStaff() ? ["Aksi"] : [])], loans.map(l =>
        `<tr><td>${l.id}</td><td>${esc(l.member_name)}</td><td>${esc(l.book_title)}</td><td>${l.due_date}</td><td>${statusBadge(l)}</td><td>${rp(l.fine)}</td>
        ${isStaff() ? `<td class="actions">${l.status === "borrowed" ? `<button class="btn sm" data-ret="${l.id}">Kembalikan</button>` : ""}<button class="btn danger sm" data-del="${l.id}">Hapus</button></td>` : ""}</tr>`))}</div>`);
    if (!isStaff()) return;
    $("#f").onsubmit = e => { e.preventDefault(); run(async () => { await api("/api/loans/borrow", "POST", form(e.target)); toast("Peminjaman dicatat", "ok"); render(); }); };
    document.querySelectorAll("[data-ret]").forEach(b => b.onclick = () => run(async () => { const l = await api(`/api/loans/${b.dataset.ret}/return`, "POST");
      toast(l.fine ? "Dikembalikan. Denda " + rp(l.fine) : "Buku dikembalikan", "ok"); render(); }));
    document.querySelectorAll("[data-del]").forEach(b => b.onclick = () => confirm("Hapus catatan ini?") &&
      run(async () => { await api("/api/loans/" + b.dataset.del, "DELETE"); toast("Dihapus", "ok"); render(); }));
  },
  async overdue() {
    const list = await api("/api/loans/overdue");
    $("#app").innerHTML = layout("overdue", `<h1>Laporan Keterlambatan</h1><div class="card">
      ${table(["Anggota", "Buku", "Jatuh Tempo", "Terlambat", "Denda"], list.map(l =>
        `<tr><td>${esc(l.member_name)}</td><td>${esc(l.book_title)}</td><td>${l.due_date}</td><td>${badge(l.days_late + " hari", "bad")}</td><td><b>${rp(l.fine)}</b></td></tr>`))}
      <p style="color:var(--muted)">Total denda: <b>${rp(list.reduce((s, l) => s + l.fine, 0))}</b> (Rp1.000/hari)</p></div>`);
  },
};

/* ---------- router ---------- */
async function render() {
  const route = (location.hash.replace("#/", "").split("?")[0]) || "dashboard";
  const open = ["login", "register"], publicPages = ["tim"];
  if (!session.token && !open.includes(route) && !publicPages.includes(route)) return location.hash = "#/login";
  if (session.token && open.includes(route)) return location.hash = "#/dashboard";
  const page = pages[route] || pages.dashboard;
  try { await page(); } catch (e) { toast(e.message, "err"); }
  const lo = $("#logout"); if (lo) lo.onclick = () => { session.clear(); location.hash = "#/login"; };
}
window.addEventListener("hashchange", render);
render();
