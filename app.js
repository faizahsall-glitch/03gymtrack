const $ = (s) => document.querySelector(s);
const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const fmt = (n) => Number(n).toLocaleString("id-ID");

async function api(url, method = "GET", body) {
  const res = await fetch(url, { method, headers: { "Content-Type": "application/json" }, body: body ? JSON.stringify(body) : undefined });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.error || "Terjadi kesalahan");
  return data;
}

const S = { tab: "gyms", filter: "Semua", gyms: [], sum: {}, rewards: { vouchers: [], redeemed: [] }, acts: [], detail: null, ownerId: null, sheet: null };

let toastTimer;
function toast(msg, err) {
  const t = $("#toast");
  t.textContent = msg; t.className = "toast on" + (err ? " err" : "");
  clearTimeout(toastTimer); toastTimer = setTimeout(() => (t.className = "toast"), 2400);
}
async function run(fn, okMsg) {
  try { const r = await fn(); if (okMsg) toast(okMsg); return r; }
  catch (e) { toast(e.message, true); }
}

/* ---------- data ---------- */
async function loadAll() {
  const [gyms, sum] = await Promise.all([api("/api/gyms"), api("/api/summary")]);
  S.gyms = gyms; S.sum = sum;
  if (!S.gyms.find((g) => g.id === S.ownerId)) S.ownerId = S.gyms.length ? S.gyms[0].id : null;
  if (S.tab === "reward") S.rewards = await api("/api/rewards");
  if (S.tab === "history") S.acts = await api("/api/activities");
  if (S.sheet && S.sheet.type === "detail") S.detail = await api("/api/gyms/" + S.sheet.id).catch(() => null);
}
async function refresh() { await loadAll(); render(); }

/* ---------- shared bits ---------- */
function hoursChart(profile, nowHour, bestHour) {
  return `<div class="hours">${profile.map((p) => {
    const c = p.hour === bestHour ? "var(--lime)" : p.hour === nowHour ? "var(--orange)" : "";
    return `<div><i style="height:${Math.round(p.value * 100)}%;${c ? "background:" + c : ""}"></i><u>${p.hour}</u></div>`;
  }).join("")}</div>`;
}
function eqBadge(s) {
  return s === "tersedia" ? '<span class="pill low">TERSEDIA</span>'
    : s === "dipakai" ? '<span class="pill" style="background:#7b8794;color:#fff">DIPAKAI</span>'
    : '<span class="pill high">NEEDS CLEANING</span>';
}

/* ---------- views ---------- */
function viewGyms() {
  const f = S.filter;
  const list = S.gyms.filter((g) => f === "Semua" || (f === "Sepi" && g.level_class === "low") || (f === "Ramai" && g.level_class === "high"));
  const pct = Math.round((S.sum.progress || 0) * 100), C = 2 * Math.PI * 32;
  const today = new Date().toLocaleDateString("id-ID", { weekday: "long", day: "numeric", month: "short", year: "numeric" });
  return `
  <section class="hero glass">
    <div class="row"><div>
      <span class="date">${esc(today)}</span>
      <h1>Gym Hari Ini</h1><div class="mut">Know Before You Go</div></div>
      <div class="ring"><svg width="78" height="78" viewBox="0 0 78 78"><circle cx="39" cy="39" r="32" fill="none" stroke="rgba(255,255,255,.14)" stroke-width="8"/>
        <circle cx="39" cy="39" r="32" fill="none" stroke="var(--lime)" stroke-width="8" stroke-linecap="round" stroke-dasharray="${C}" stroke-dashoffset="${C * (1 - (S.sum.progress || 0))}"/></svg><b>${pct}%</b></div>
    </div>
    <div class="stats">
      <div class="stat"><b>${S.sum.total_gyms ?? 0}</b><span>Total gym</span></div>
      <div class="stat"><b>${S.sum.low_gyms ?? 0}</b><span>Sedang sepi</span></div>
      <div class="stat"><b>${fmt(S.sum.points ?? 0)}</b><span>Muscle Points</span></div>
    </div>
    <div class="mut" style="font-size:11px;margin-top:10px">Lingkaran = progres poin menuju voucher berikutnya (${fmt(S.sum.goal ?? 0)} poin)</div>
  </section>
  <div class="section">Daftar Gym</div>
  <div class="chips">${["Semua", "Sepi", "Ramai"].map((x) => `<button class="chip" data-a="filter" data-v="${x}" aria-pressed="${f === x}">${x === "Semua" ? "Semua gym" : x === "Sepi" ? "Sedang sepi" : "Sedang ramai"}</button>`).join("")}</div>
  ${list.map(gymCard).join("") || '<div class="empty glass card">Belum ada gym di filter ini. Tekan + untuk menambah gym.</div>'}`;
}
function gymCard(g) {
  const w = Math.round((g.users / g.capacity) * 100);
  return `<article class="glass card">
    <div class="row"><h3>${esc(g.name)}</h3><span class="pill ${g.level_class}">${g.level}</span></div>
    <div class="mut" style="font-size:12px;margin-top:2px">${esc(g.area || "–")} · ${g.users}/${g.capacity} orang · ★ ${g.rating.toFixed(1)}</div>
    <div class="bar"><i class="${g.level_class}" style="width:${Math.min(100, w)}%"></i></div>
    <div class="mini"><span>Bersih ${g.clean}%</span><span>Alat tersedia ${g.avail}%</span></div>
    <div class="btns">
      <button class="b primary" data-a="detail" data-id="${g.id}">Lihat detail</button>
      <button class="b ${g.checked_in ? "" : "accent"}" data-a="${g.checked_in ? "checkout" : "checkin"}" data-id="${g.id}">${g.checked_in ? "Check-out" : "Check-in +10"}</button>
      <button class="b" data-a="edit" data-id="${g.id}">Edit</button>
      <button class="b danger" data-a="del" data-id="${g.id}">Hapus</button>
    </div></article>`;
}

function viewReward() {
  const { vouchers, redeemed } = S.rewards;
  return `
  <section class="hero glass"><div class="mut">Muscle Points kamu</div><div class="ptsbig">${fmt(S.sum.points ?? 0)}</div>
    <div class="mut" style="margin-top:6px">Dapat dari check-in (+10), lapor atau konfirmasi alat kotor (+5).</div></section>
  <div class="section">Tukar voucher</div>
  ${vouchers.map((v) => `<div class="glass card row"><div><b>${esc(v.name)}</b><div class="mut" style="font-size:12px">${fmt(v.cost)} poin</div></div>
    <button class="b sm ${S.sum.points >= v.cost ? "primary" : ""}" style="flex:none" data-a="redeem" data-id="${v.id}" ${S.sum.points < v.cost ? "disabled" : ""}>Tukar</button></div>`).join("")}
  ${redeemed.length ? `<div class="section">Voucher kamu</div>${redeemed.map((r) => `<div class="glass card">✓ ${esc(r.name)}<div class="mut" style="font-size:11px">${esc(r.created_at.replace("T", " "))}</div></div>`).join("")}` : ""}
  <div class="section">Premium</div>
  <div class="glass card"><b>GYMTRACK Premium · Rp29.000/bulan</b>
    <div class="mut" style="font-size:12px;margin:4px 0 12px">Prediksi AI jam sepi, data historis, dan equipment tracking. Simulasi: tidak ada pembayaran sungguhan.</div>
    <button class="b ${S.sum.premium ? "" : "primary"}" data-a="premium">${S.sum.premium ? "Premium aktif · nonaktifkan" : "Coba Premium"}</button></div>`;
}

function viewHistory() {
  if (!S.acts.length) return '<div class="section">Riwayat</div><div class="glass card empty">Belum ada aktivitas. Coba check-in di salah satu gym.</div>';
  return `<div class="section">Riwayat aktivitas</div><div class="glass card">${S.acts.map((a) =>
    `<div class="act"><div>${esc(a.text)}<br><small>${esc(a.created_at.replace("T", " "))}</small></div>${a.points ? `<span class="pts ${a.points < 0 ? "neg" : ""}">${a.points > 0 ? "+" : ""}${a.points}</span>` : ""}</div>`).join("")}</div>`;
}

function viewOwner() {
  if (!S.gyms.length) return '<div class="section">Dashboard Owner</div><div class="glass card empty">Tambahkan gym dulu dengan tombol +.</div>';
  const g = S.gyms.find((x) => x.id === S.ownerId) || S.gyms[0];
  const d = S.detail && S.detail.id === g.id ? S.detail : null;
  const dirty = d ? d.equipment.filter((e) => e.status === "kotor") : [];
  return `
  <div class="section">Dashboard Owner</div>
  <div class="glass card"><div class="field" style="margin-top:0"><label for="ownerSel">Pilih gym</label>
    <select id="ownerSel" data-a="owner">${S.gyms.map((x) => `<option value="${x.id}" ${x.id === g.id ? "selected" : ""}>${esc(x.name)}</option>`).join("")}</select></div></div>
  <div class="grid2" style="margin-bottom:12px">
    <div class="tile glass"><b>${g.users}</b><span>Pengunjung sekarang</span><br><span class="pill ${g.level_class}" style="margin-top:6px">${g.level}</span></div>
    <div class="tile glass"><b>${S.sum.checkins_today ?? 0}</b><span>Check-in hari ini (semua gym)</span></div>
    <div class="tile glass"><b>${g.clean}%</b><span>Kebersihan alat</span></div>
    <div class="tile glass"><b>${g.avail}%</b><span>Alat tersedia</span></div></div>
  <div class="glass card"><h3 style="font-size:15px">Alat perlu dibersihkan (${dirty.length})</h3>
    ${dirty.length ? dirty.map((e) => `<div class="eq"><div class="nm">${esc(e.name)}</div><button class="b sm primary" data-a="eq" data-act="clean" data-id="${e.id}">Scan QR · bersih</button></div>`).join("") : '<div class="mut" style="margin-top:8px">Semua alat bersih.</div>'}</div>
  <div class="glass card"><h3 style="font-size:15px">Kepadatan per jam</h3>${d ? hoursChart(d.profile, d.now_hour, d.best_hour) : ""}</div>
  <div class="glass card row"><div><b>Langganan B2B</b><div class="mut" style="font-size:12px">Rp500.000 per bulan</div></div><span class="pill low">AKTIF</span></div>`;
}

/* ---------- sheets ---------- */
function sheetDetail(g) {
  if (!g) return "";
  const acts = (e) => {
    if (e.status === "tersedia") return `<button class="b sm primary" data-a="eq" data-act="use" data-id="${e.id}">Mulai pakai</button><button class="b sm" data-a="eq" data-act="report" data-id="${e.id}">Lapor kotor +5</button>`;
    if (e.status === "dipakai") return `<button class="b sm accent" data-a="eq" data-act="done" data-id="${e.id}">Selesai</button>`;
    return `<button class="b sm" data-a="eq" data-act="confirm" data-id="${e.id}">Konfirmasi +5</button>`;
  };
  return `<div class="row"><div><h2>${esc(g.name)}</h2><div class="mut" style="font-size:12px">${esc(g.area || "–")} · ★ ${g.rating.toFixed(1)}</div></div><button class="b sm" data-a="close">Tutup</button></div>
  <div class="crowd ${g.level_class}"><small>CROWD LEVEL</small><b>${g.level}</b><span>${g.users} dari ${g.capacity} orang sedang latihan</span></div>
  <div class="grid2"><div class="tile"><b>${g.clean}%</b><span>Kebersihan</span></div><div class="tile"><b>${g.avail}%</b><span>Alat tersedia</span></div></div>
  <div class="glass card" style="margin-top:12px"><div class="row"><b>Jam terbaik hari ini</b><span class="pill low">${g.best_hour}.00</span></div>
    <div class="mut" style="font-size:11px">Hijau = jam sepi · oranye = sekarang</div>${hoursChart(g.profile, g.now_hour, g.best_hour)}</div>
  <div class="lockbox ${g.premium ? "" : "locked"}"><b>Prediksi AI untuk besok</b>
    <div class="mut" style="font-size:12px;margin-top:4px">Jam tersepi: ${g.ai_tomorrow.map((h) => h + ".00").join(" · ")}</div>
    ${g.premium ? "" : '<div class="veil">Fitur Premium<button class="b sm primary" data-a="premium">Coba Premium</button></div>'}</div>
  <div class="glass card" style="margin-top:12px"><b>Status alat</b>
    ${g.equipment.map((e) => `<div class="eq"><div class="nm">${esc(e.name)}</div>${eqBadge(e.status)}<div class="acts">${acts(e)}</div></div>`).join("")}</div>
  <div class="btns"><button class="b primary" style="padding:14px" data-a="${g.checked_in ? "checkout" : "checkin"}" data-id="${g.id}">${g.checked_in ? "CHECK-OUT" : "CHECK-IN +10 poin"}</button></div>`;
}
function sheetForm(g) {
  return `<div class="row"><h2>${g ? "Edit gym" : "Tambah gym"}</h2><button class="b sm" data-a="close">Batal</button></div>
  <form id="gymForm" data-id="${g ? g.id : ""}">
    <div class="field"><label for="fName">Nama gym</label><input id="fName" required maxlength="60" value="${g ? esc(g.name) : ""}" placeholder="Contoh: Iron Barn Gym"></div>
    <div class="field"><label for="fArea">Area</label><input id="fArea" maxlength="60" value="${g ? esc(g.area) : ""}" placeholder="Contoh: Jatinangor"></div>
    <div class="field"><label for="fCap">Kapasitas (orang)</label><input id="fCap" type="number" min="5" max="500" required value="${g ? g.capacity : 50}"></div>
    ${g ? "" : '<div class="mut" style="font-size:12px;margin-top:10px">Gym baru otomatis diberi 6 alat standar (semua berstatus tersedia).</div>'}
    <div class="btns"><button class="b primary" style="padding:14px" type="submit">${g ? "Simpan perubahan" : "Tambah gym"}</button></div>
  </form>`;
}

/* ---------- render ---------- */
function render() {
  const views = { gyms: viewGyms, reward: viewReward, history: viewHistory, owner: viewOwner };
  const sel = document.activeElement && document.activeElement.id === "ownerSel";
  $("#app").innerHTML = views[S.tab]();
  document.querySelectorAll(".nav [data-tab]").forEach((b) => b.setAttribute("aria-current", b.dataset.tab === S.tab));
  $("#topStat").textContent = `${S.sum.low_gyms ?? 0} gym sepi`;
  if (S.sheet) {
    const ov = $("#overlay");
    if (S.sheet.type === "detail") $("#sheet").innerHTML = sheetDetail(S.detail);
    ov.hidden = false;
  } else $("#overlay").hidden = true;
}

/* ---------- events ---------- */
async function openDetail(id) { S.sheet = { type: "detail", id }; S.detail = await api("/api/gyms/" + id); render(); }
function closeSheet() { S.sheet = null; render(); }

document.addEventListener("click", async (e) => {
  if (e.target.id === "overlay") return closeSheet();
  if (e.target.id === "fab") { S.sheet = { type: "form" }; $("#sheet").innerHTML = sheetForm(null); $("#overlay").hidden = false; return; }
  const tab = e.target.closest("[data-tab]");
  if (tab) { S.tab = tab.dataset.tab; S.sheet = null; if (S.tab === "owner" && S.ownerId) S.detail = await api("/api/gyms/" + S.ownerId); await refresh(); window.scrollTo(0, 0); return; }
  const el = e.target.closest("[data-a]");
  if (!el || el.tagName === "SELECT") return;
  const a = el.dataset.a, id = el.dataset.id;
  if (a === "filter") { S.filter = el.dataset.v; render(); }
  else if (a === "close") closeSheet();
  else if (a === "detail") await run(() => openDetail(id));
  else if (a === "checkin") await run(() => api(`/api/gyms/${id}/checkin`, "POST"), "Check-in berhasil, +10 Muscle Points");
  else if (a === "checkout") await run(() => api(`/api/gyms/${id}/checkout`, "POST"), "Check-out berhasil");
  else if (a === "eq") await run(() => api(`/api/equipment/${id}/${el.dataset.act}`, "POST"), { clean: "Alat bersih. Status ikut berubah di aplikasi pengguna", report: "Terima kasih, +5 Muscle Points", confirm: "Terima kasih, +5 Muscle Points", use: "Selamat latihan", done: "Status alat: Needs Cleaning" }[el.dataset.act]);
  else if (a === "edit") { const g = await run(() => api("/api/gyms/" + id)); if (g) { S.sheet = { type: "form" }; $("#sheet").innerHTML = sheetForm(g); $("#overlay").hidden = false; return; } }
  else if (a === "del") { if (confirm("Hapus gym ini beserta data alatnya?")) await run(() => api("/api/gyms/" + id, "DELETE"), "Gym dihapus"); }
  else if (a === "redeem") await run(() => api(`/api/rewards/${id}/redeem`, "POST"), "Voucher berhasil ditukar");
  else if (a === "premium") await run(() => api("/api/premium", "POST"), "Status Premium diubah (simulasi)");
  await refresh();
});

document.addEventListener("change", async (e) => {
  if (e.target.id === "ownerSel") { S.ownerId = +e.target.value; S.detail = await api("/api/gyms/" + S.ownerId); render(); }
});

document.addEventListener("submit", async (e) => {
  if (e.target.id !== "gymForm") return;
  e.preventDefault();
  const id = e.target.dataset.id;
  const body = { name: $("#fName").value, area: $("#fArea").value, capacity: $("#fCap").value };
  const r = await run(() => (id ? api("/api/gyms/" + id, "PUT", body) : api("/api/gyms", "POST", body)), id ? "Perubahan disimpan" : "Gym ditambahkan");
  if (r) { S.sheet = null; await refresh(); }
});
document.addEventListener("keydown", (e) => { if (e.key === "Escape" && S.sheet) closeSheet(); });

/* simulasi data sensor: tiap 6 detik */
setInterval(async () => {
  if (document.hidden || (S.sheet && S.sheet.type === "form")) return;
  try { await api("/api/tick", "POST"); await loadAll(); render(); } catch (_) {}
}, 6000);

refresh();
