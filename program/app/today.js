"use strict";
/* Экран «Сегодня»: всё, что надо сделать за день, из всех вкладок одним списком.
   Данные — GET /api/today (app_server.today_view). Клик по строке ведёт в нужную вкладку.
   Грузится перед owners.js: тот в конце вызывает applyStatic(), и подпись вкладки появится сразу. */

Object.assign(L.ru, {
  gl_svk: "те же цифры, что в СВК",
  m_today: "Сегодня", td_title: "Сегодня", td_shows: "Показы", td_tomorrow: "завтра", td_calls: "Перезвонить собственникам",
  td_silent: "Клиенты не на связи", td_days: "{n} дн.", td_write: "Написать", td_matches: "Новые квартиры для клиентов",
  td_more: "Ещё", td_svk: "СВК за сегодня ещё пустой", td_hot: "Горячих собственников ждут звонка: {n}",
  td_search: "Новых объявлений в твоих поисках: {n}", td_done_t: "На сегодня всё сделано",
  td_done: "Нет показов, перезвонов и клиентов без связи. Можно звонить новым собственникам или искать варианты.",
  td_no_phone: "без телефона", td_open: "Открыть",
  gl_title: "Мои цели на день", gl_pub: "Публикации", gl_own: "Квартира от собственника (umowa otwarta)",
  gl_leads: "Новые лиды", gl_shows: "Показы", gl_base: "Квартир внесено в базу", gl_done: "Норма на сегодня выполнена 💪",
});
Object.assign(L.uk, {
  gl_svk: "ті самі цифри, що в СВК",
  m_today: "Сьогодні", td_title: "Сьогодні", td_shows: "Покази", td_tomorrow: "завтра", td_calls: "Передзвонити власникам",
  td_silent: "Клієнти не на зв'язку", td_days: "{n} дн.", td_write: "Написати", td_matches: "Нові квартири для клієнтів",
  td_more: "Ще", td_svk: "СВК за сьогодні ще порожній", td_hot: "Гарячих власників чекають дзвінка: {n}",
  td_search: "Нових оголошень у твоїх пошуках: {n}", td_done_t: "На сьогодні все зроблено",
  td_done: "Немає показів, передзвонів і клієнтів без зв'язку. Можна дзвонити новим власникам або шукати варіанти.",
  td_no_phone: "без телефону", td_open: "Відкрити",
  gl_title: "Мої цілі на день", gl_pub: "Публікації", gl_own: "Квартира від власника (umowa otwarta)",
  gl_leads: "Нові ліди", gl_shows: "Покази", gl_base: "Квартир внесено в базу", gl_done: "Норму на сьогодні виконано 💪",
});
Object.assign(L.pl, {
  gl_svk: "te same liczby co w Raporcie",
  m_today: "Dziś", td_title: "Dziś", td_shows: "Oglądania", td_tomorrow: "jutro", td_calls: "Oddzwonić do właścicieli",
  td_silent: "Klienci bez kontaktu", td_days: "{n} dni", td_write: "Napisz", td_matches: "Nowe mieszkania dla klientów",
  td_more: "Więcej", td_svk: "SVK na dziś jest jeszcze puste", td_hot: "Gorący właściciele czekają na telefon: {n}",
  td_search: "Nowe ogłoszenia w Twoich wyszukiwaniach: {n}", td_done_t: "Na dziś wszystko zrobione",
  td_done: "Brak oglądań, oddzwonień i klientów bez kontaktu. Można dzwonić do nowych właścicieli lub szukać ofert.",
  td_no_phone: "bez telefonu", td_open: "Otwórz",
  gl_title: "Moje cele na dzień", gl_pub: "Publikacje", gl_own: "Mieszkanie od właściciela (umowa otwarta)",
  gl_leads: "Nowe leady", gl_shows: "Prezentacje", gl_base: "Mieszkań dodanych do bazy", gl_done: "Norma na dziś wykonana 💪",
});

const TD = { data: null };

async function todayOpen() {
  try { TD.data = await api("/api/today"); drawToday(true); }
  catch (e) { toast(e.message, true); }
}

// куда ведёт строка: клиент (карточка или сообщения), перезвоны, СВК, собственники, фото
function tdGo(kind, id) {
  if (kind === "client" || kind === "write") {
    if (typeof CLS === "undefined") return;
    CLS.id = id; CLS.c = null; CLS.calcOnly = false;
    CLS.tab = kind === "write" ? "msg" : "card";
    if (kind === "write") CLS.tpl = "s11";
    return setMode("clients");
  }
  if (kind === "calls") { if (typeof OW !== "undefined") { OW.filter = "calls"; OW.callOpen = id || ""; } return setMode("owners"); }
  if (kind === "owners") { if (typeof OW !== "undefined") OW.filter = "new"; return setMode("owners"); }
  setMode(kind);
}

function tdSection(title, n, rows) {
  return `<section class="cl-card td-sec"><h3>${esc(title)}${n ? ` <small>${n}</small>` : ""}</h3><ul class="td-list">${rows}</ul></section>`;
}

// личные цели на день: включаются галочкой в настройках. Цифры те же, что в СВК: записал лид там — он виден здесь, и наоборот
const GOALS = [["pub", 15, "ads"], ["own", 1, "open"], ["leads", 3, "leads"], ["shows", 2, "shows"], ["base", 5, "base"]];
function goalsOn() { try { return localStorage.getItem("hermea_goals_on") === "1"; } catch (e) { return false; } }
function goalsHtml(g) {
  const all = GOALS.every(([k, n]) => (g[k] || 0) >= n);
  return `<section class="cl-card td-sec gl-card${all ? " gl-all" : ""}"><h3>${t("gl_title")} <button class="link gl-svk" type="button" data-go="svk">${t("gl_svk")}</button></h3><ul class="gl-list">${GOALS.map(([k, n]) => {
    const v = g[k] || 0;
    return `<li class="${v >= n ? "gl-ok" : ""}" data-goal="${k}"><span class="gl-name">${t("gl_" + k)}</span>
      <button class="btn sm" type="button" data-gl="${k}" data-d="-1" aria-label="−">−</button>
      <b class="gl-v"><span>${v}</span><small> / ${n}</small></b>
      <button class="btn sm" type="button" data-gl="${k}" data-d="1" aria-label="+">+</button>
      <i class="gl-bar"><i style="width:${Math.min(100, Math.round(v / n * 100))}%"></i></i></li>`;
  }).join("")}</ul>${all ? `<p class="gl-done">${t("gl_done")}</p>` : ""}</section>`;
}
function drawToday(first) {
  const d = TD.data, box = $("#todayTab");
  if (!d || !box) return;
  const head = new Date(d.date + "T12:00").toLocaleDateString(LOCALE[LANG], { weekday: "long", day: "numeric", month: "long" });
  const secs = [];
  if (d.shows.length) secs.push(tdSection(t("td_shows"), d.shows.length, d.shows.map((s) => `
    <li><button class="td-row" type="button" data-go="client" data-id="${esc(s.id)}">
      <b class="td-when">${esc(s.when.slice(11, 16) || "—")}${s.day !== d.date ? ` <small>${t("td_tomorrow")}</small>` : ""}</b>
      <span class="td-main">${esc(s.name || "—")}</span><span class="td-sub">${esc(s.text || "")}</span></button></li>`).join("")));
  if (d.calls.length) secs.push(tdSection(t("td_calls"), d.calls.length, d.calls.map((c) => `
    <li><button class="td-row" type="button" data-go="calls" data-id="${esc(c.id)}">
      <b class="td-when">${c.phone_pretty ? esc(c.phone_pretty) : `<small>${t("td_no_phone")}</small>`}</b>
      <span class="td-main">${esc([c.district, c.street].filter(Boolean).join(", ") || c.title || "—")}</span>
      <span class="td-sub">${esc(c.note || "")}</span></button></li>`).join("")));
  if (d.silent.length) secs.push(tdSection(t("td_silent"), d.silent.length, d.silent.map((c) => `
    <li class="td-two"><button class="td-row" type="button" data-go="client" data-id="${esc(c.id)}">
      <b class="td-when td-bad">${t("td_days", { n: c.days })}</b><span class="td-main">${esc(c.name || "—")}</span>
      <span class="td-sub">${esc(t("st_" + (c.status || "new")))}</span></button>
      <button class="btn sm" type="button" data-go="write" data-id="${esc(c.id)}">${t("td_write")}</button></li>`).join("")));
  if (d.matches.length) secs.push(tdSection(t("td_matches"), "", d.matches.map((m) => `
    <li><button class="td-row" type="button" data-go="client" data-id="${esc(m.id)}">
      <b class="td-when"><i class="mt-badge">+${m.n}</i></b><span class="td-main">${esc(m.name || "—")}</span><span class="td-sub"></span></button></li>`).join("")));
  const extra = [];
  if (!d.svk_done) extra.push(`<li><button class="td-row" type="button" data-go="svk"><b class="td-when">${t("m_svk")}</b><span class="td-main">${t("td_svk")}</span><span class="td-sub"></span></button></li>`);
  if (d.owners_hot) extra.push(`<li><button class="td-row" type="button" data-go="owners"><b class="td-when">${d.owners_hot}</b><span class="td-main">${t("td_hot", { n: d.owners_hot })}</span><span class="td-sub"></span></button></li>`);
  if (d.searches_new) extra.push(`<li><button class="td-row" type="button" data-go="photo"><b class="td-when">${d.searches_new}</b><span class="td-main">${t("td_search", { n: d.searches_new })}</span><span class="td-sub"></span></button></li>`);
  if (extra.length) secs.push(tdSection(t("td_more"), "", extra.join("")));
  if (goalsOn()) secs.unshift(goalsHtml(d.goals || {}));
  const empty = !d.shows.length && !d.calls.length && !d.silent.length;
  box.innerHTML = `<div class="sv-wrap td-wrap"><div class="cl-head"><div><h1 class="display">${t("td_title")}</h1><p class="sv-sub">${esc(head)}</p></div></div>
    ${empty ? `<section class="cl-card td-done"><h3>${t("td_done_t")}</h3><p>${t("td_done")}</p></section>` : ""}
    <div class="td-grid">${secs.join("")}</div></div>`;
  box.onclick = (e) => {
    const gb = e.target.closest("[data-gl]");
    if (gb) return goalStep(gb.dataset.gl, Number(gb.dataset.d));
    const b = e.target.closest("[data-go]"); if (b) tdGo(b.dataset.go, b.dataset.id);
  };
  if (first) { enter(box, ".td-sec, .td-done"); countAll(box, ".td-sec h3 small"); }
}

async function goalStep(k, by) {
  const d = TD.data, g = d.goals || (d.goals = {});
  if (by < 0 && !(g[k] > 0)) return;
  const was = g[k] || 0, bar = () => $(`[data-goal="${k}"] .gl-bar i`), wide = bar().style.width;
  g[k] = Math.max(0, was + by);                  // цифра меняется сразу, запись в СВК идёт следом
  if (k !== "base" && by > 0) d.svk_done = true;
  drawToday();
  roll($(`[data-goal="${k}"] .gl-v span`), g[k], was);
  const b = bar(), to = b.style.width;            // полоса едет от прежнего места, а не встаёт сразу
  b.style.width = wide; void b.offsetWidth; b.style.width = to;
  const turn = d.turn = (d.turn || 0) + 1;       // нажали несколько раз подряд — верим последнему ответу
  try {
    const v = (await api("/api/svk", { date: d.date, op: "add", m: GOALS.find((x) => x[0] === k)[2], d: by })).v;
    if (S.st) S.st.svk_touched = S.st.svk_touched || k !== "base";
    if (turn !== d.turn || GOALS.every(([name, , m]) => (v[m] || 0) === (g[name] || 0))) return;      // то же, что на экране
    for (const [name, , m] of GOALS) g[name] = v[m] || 0;
  } catch (e) { toast(e.message, true); g[k] = Math.max(0, g[k] - by); }
  if (TD.data === d) drawToday();
}

// счётчик на вкладке: показы сегодня + перезвоны + клиенты без связи
setInterval(async () => {
  const b = document.querySelector('[data-mode="today"]'); if (!b || !S.st) return;
  const n = S.st.today_n || 0;
  const v = n ? String(n) : "";
  if (b.dataset.due !== v && b.dataset.due !== undefined && !RM) { b.classList.remove("bump"); void b.offsetWidth; b.classList.add("bump"); }
  b.dataset.due = v;
}, 2000);

MODE_OPEN.today = () => todayOpen();
