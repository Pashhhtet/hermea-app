"use strict";
// Hermea — iPad. Две части:
//  1) на Маке: в настройках раздел «Hermea на iPad» — включить, QR-код и ссылка для iPad;
//  2) в окне на iPad (window.IPAD): ссылки открывает сам iPad, папок Мака нет, копирование без https,
//     свой масштаб, жесты в просмотре фото (два пальца — приблизить, смахнуть — следующее фото).
// Подключается сразу после core.js. Сервер: app_ipad.py и LanHandler в app_server.py.
Object.assign(L.ru, {
  ip_title: "Hermea на iPad", ip_switch: "Открывать на iPad по Wi‑Fi",
  ip_off: "iPad открывает это же окно: всё считает и хранит Мак. Мак и iPad должны быть в одной Wi‑Fi.",
  ip_steps: "Наведи камеру iPad на код и открой ссылку в Safari. Потом «Поделиться» → «На экран „Домой“» — появится значок Hermea.",
  ip_alt: "Не открывается? Запасной адрес по IP", ip_main: "Основной адрес", ip_wait: "Включаю…",
  ip_note: "Пока включено, Hermea на Маке работает и без окна, а Мак от сети не засыпает сам. Закрыта крышка или Мак выключен — iPad не подключится.",
  ip_seen: "iPad был на связи {w}", ip_newkey: "Сменить ключ", ip_newkey_ok: "Ключ сменён: старые ссылки и значки больше не откроются. Отсканируй код заново.",
  ip_newkey_confirm: "Сменить ключ? Hermea на всех iPad перестанет открываться, пока не отсканируешь код заново.",
  ip_mac_only: "Папки открываются только на Маке", ip_open_photo: "Открыть фото",
  gone_title_ip: "Нет связи с Маком", gone_text_ip: "Проверь, что Мак включён и не спит, Hermea на нём открыта, а iPad в той же Wi‑Fi. Окно подключится само.",
});
Object.assign(L.uk, {
  ip_title: "Hermea на iPad", ip_switch: "Відкривати на iPad через Wi‑Fi",
  ip_off: "iPad відкриває це саме вікно: усе рахує і зберігає Мак. Мак і iPad мають бути в одній Wi‑Fi.",
  ip_steps: "Наведи камеру iPad на код і відкрий посилання в Safari. Потім «Поділитися» → «На екран „Додому“» — з'явиться значок Hermea.",
  ip_alt: "Не відкривається? Запасна адреса за IP", ip_main: "Основна адреса", ip_wait: "Вмикаю…",
  ip_note: "Поки увімкнено, Hermea на Маку працює і без вікна, а Мак від мережі не засинає сам. Закрита кришка або Мак вимкнений — iPad не підключиться.",
  ip_seen: "iPad був на зв'язку {w}", ip_newkey: "Змінити ключ", ip_newkey_ok: "Ключ змінено: старі посилання і значки більше не відкриються. Відскануй код знову.",
  ip_newkey_confirm: "Змінити ключ? Hermea на всіх iPad перестане відкриватися, доки не відскануєш код знову.",
  ip_mac_only: "Папки відкриваються лише на Маку", ip_open_photo: "Відкрити фото",
  gone_title_ip: "Немає зв'язку з Маком", gone_text_ip: "Перевір, що Мак увімкнений і не спить, Hermea на ньому відкрита, а iPad у тій самій Wi‑Fi. Вікно підключиться саме.",
});
Object.assign(L.pl, {
  ip_title: "Hermea na iPadzie", ip_switch: "Otwieraj na iPadzie przez Wi‑Fi",
  ip_off: "iPad otwiera to samo okno: wszystko liczy i przechowuje Mac. Mac i iPad muszą być w tej samej sieci Wi‑Fi.",
  ip_steps: "Skieruj aparat iPada na kod i otwórz link w Safari. Potem „Udostępnij” → „Do ekranu początkowego” — pojawi się ikona Hermea.",
  ip_alt: "Nie otwiera się? Zapasowy adres IP", ip_main: "Główny adres", ip_wait: "Włączam…",
  ip_note: "Gdy włączone, Hermea na Macu działa też bez okna, a Mac podłączony do prądu sam nie usypia. Zamknięta klapa albo wyłączony Mac — iPad się nie połączy.",
  ip_seen: "iPad był połączony {w}", ip_newkey: "Zmień klucz", ip_newkey_ok: "Klucz zmieniony: stare linki i ikony już się nie otworzą. Zeskanuj kod ponownie.",
  ip_newkey_confirm: "Zmienić klucz? Hermea na wszystkich iPadach przestanie się otwierać, dopóki nie zeskanujesz kodu ponownie.",
  ip_mac_only: "Foldery otwierają się tylko na Macu", ip_open_photo: "Otwórz zdjęcie",
  gone_title_ip: "Brak połączenia z Makiem", gone_text_ip: "Sprawdź, czy Mac jest włączony i nie śpi, Hermea jest na nim otwarta, a iPad jest w tej samej sieci Wi‑Fi. Okno połączy się samo.",
});

// ================================================================ на Маке: раздел настроек
const IP = { d: null, alt: false };
async function ipadLoad(body) {
  try { IP.d = await api("/api/ipad", body); } catch (e) { IP.d = null; }
  ipadDraw();
}
function ipadDraw() {
  const box = $("#ipadBody"), d = IP.d;
  $("#ipadOn").checked = !!(d && d.on);
  box.hidden = false;
  if (!d || !d.on) { box.innerHTML = `<p class="ip-p">${esc(t("ip_off"))}</p>`; return; }
  if (d.error) { box.innerHTML = `<p class="ip-p ip-bad">${esc(d.error)}</p>`; return; }
  if (!d.running || !(d.links || []).length) { box.innerHTML = `<p class="ip-p">${esc(t("ip_wait"))}</p>`; return; }
  const main = d.links[0], alt = d.links[1];
  const show = IP.alt && alt ? alt : main;
  box.innerHTML = `
    <p class="ip-p">${esc(t("ip_steps"))}</p>
    <div class="ip-qr">${show.qr || ""}</div>
    <p class="ip-host"><span>${esc(show === main ? t("ip_main") : "IP")}</span><b>${esc(show.host)}</b></p>
    ${alt ? `<button class="link ip-alt" type="button" id="ipAlt">${esc(IP.alt ? t("ip_main") : t("ip_alt"))}</button>` : ""}
    <p class="ip-p ip-small">${esc(t("ip_note"))}</p>
    ${d.seen ? `<p class="ip-p ip-small">${esc(t("ip_seen", { w: agoText(d.seen) }))}</p>` : ""}
    <button class="text-btn" type="button" id="ipNewKey">${esc(t("ip_newkey"))}</button>`;
  const a = $("#ipAlt");
  if (a) a.onclick = (e) => { e.stopPropagation(); IP.alt = !IP.alt; ipadDraw(); };
  $("#ipNewKey").onclick = (e) => {
    e.stopPropagation();
    if (!confirm(t("ip_newkey_confirm"))) return;
    ipadLoad({ op: "newkey" }).then(() => toast(t("ip_newkey_ok")));
  };
}
if (!window.IPAD) {
  // раздел обновляется при каждом открытии настроек (а не каждые 3 секунды вместе с остальным)
  new MutationObserver(() => { if (!$("#pop").hidden) ipadLoad(); }).observe($("#pop"), { attributes: true, attributeFilter: ["hidden"] });
  $("#ipadOn").addEventListener("change", async (e) => {
    const on = e.target.checked;
    IP.alt = false;
    IP.d = Object.assign({}, IP.d || {}, { on, running: false, links: [], error: "" });
    ipadDraw();
    try { await api("/api/settings", { ipad: on }); } catch (err) { toast(err.message, true); }
    for (let i = 0; i < 8; i++) {                      // сервер для iPad поднимается за секунду-две
      await new Promise((r) => setTimeout(r, i ? 700 : 300));
      await ipadLoad();
      if (!on || (IP.d && (IP.d.running || IP.d.error))) break;
    }
  });
}

// ================================================================ в окне на iPad
if (window.IPAD) {
  // без https у Safari нет navigator.clipboard — копируем по-старому (работает внутри нажатия)
  if (!navigator.clipboard || !window.isSecureContext) {
    const copyOld = (text) => new Promise((ok, bad) => {
      const ta = document.createElement("textarea");
      ta.value = String(text == null ? "" : text);
      ta.setAttribute("readonly", "");
      ta.style.cssText = "position:fixed;top:0;left:0;opacity:0;font-size:16px";
      document.body.appendChild(ta);
      ta.select(); ta.setSelectionRange(0, ta.value.length);
      let done = false;
      try { done = document.execCommand("copy"); } catch (e) {}
      ta.remove();
      done ? ok() : bad(new Error("Copy failed"));
    });
    try { Object.defineProperty(navigator, "clipboard", { configurable: true, value: { writeText: copyOld } }); } catch (e) {}
  }
  // «Открыть ссылку» / «Показать в Finder»: ссылку открывает сам iPad, папки Мака — нет
  const apiMac = api;
  api = function (path, body) {                      // eslint-disable-line no-global-assign
    if (path !== "/api/open" || !body) return apiMac(path, body);
    const what = body.what || "folder";
    if (what === "photo" && body.f) { window.open(img(body.f, 0), "_blank"); return Promise.resolve({ ok: true }); }
    if (what !== "url") return Promise.reject(new Error(t("ip_mac_only")));
    const known = body.url || (body.f && S.flat && S.flat.f === body.f ? S.flat.url : "");
    if (known) { window.open(known, "_blank"); return Promise.resolve({ ok: true }); }
    const w = window.open("about:blank", "_blank");  // окно — сразу, пока длится нажатие; адрес спросим у Мака
    return apiMac(path, body).then((r) => { if (w && r.url) w.location = r.url; else if (w) w.close(); return r; },
      (e) => { if (w) w.close(); throw e; });
  };
  // свой масштаб на iPad (на Маке остаётся свой)
  $("#segScale").addEventListener("click", (e) => {
    const b = e.target.closest("[data-scale-v]");
    if (!b) return;
    e.stopImmediatePropagation();
    const v = +b.dataset.scaleV;
    window.ZOOM = v / 100;
    document.documentElement.style.zoom = v === 100 ? "" : window.ZOOM;
    document.documentElement.style.setProperty("--z", window.ZOOM);
    try { localStorage.setItem("hermea_ipad_scale", String(v)); } catch (err) {}
    renderPop();
    setTimeout(() => window.dispatchEvent(new Event("resize")), 60);
  }, true);
  $("#ipadSec").hidden = true;
  $("#openRoot").hidden = true;
  const gt = $("#gone b"), gp = $("#gone p");
  if (gt) gt.dataset.i18n = "gone_title_ip";
  if (gp) gp.dataset.i18n = "gone_text_ip";
  const rv = $("#lbReveal");
  if (rv) rv.dataset.i18n = "ip_open_photo";

  // просмотр фото: два пальца — приблизить, смахнуть в сторону — соседнее фото
  const st = $("#lbStage"), pts = new Map();
  let pinch = null, swipe = null;
  const dist = () => { const [a, b] = [...pts.values()]; return Math.hypot(a.x - b.x, a.y - b.y); };
  const mid = () => { const [a, b] = [...pts.values()]; return [(a.x + b.x) / 2, (a.y + b.y) / 2]; };
  st.addEventListener("pointerdown", (e) => {
    if (e.pointerType !== "touch") return;
    pts.set(e.pointerId, { x: e.clientX, y: e.clientY });
    if (pts.size === 1) swipe = { x: e.clientX, y: e.clientY, at: Date.now() };
    if (pts.size === 2) {
      swipe = null;
      LB.drag = false; LB.pan = null;
      pinch = { d: dist(), z: LB.z };
    }
  }, true);
  st.addEventListener("pointermove", (e) => {
    if (!pts.has(e.pointerId)) return;
    pts.set(e.pointerId, { x: e.clientX, y: e.clientY });
    if (pinch && pts.size === 2) {
      e.stopImmediatePropagation();
      const [cx, cy] = mid();
      zoomAt(cx, cy, Math.max(1, Math.min(6, pinch.z * dist() / (pinch.d || 1))), false);
    }
  }, true);
  const up = (e) => {
    if (!pts.has(e.pointerId)) return;
    pts.delete(e.pointerId);
    if (pinch) { if (!pts.size) pinch = null; if (LB.z < 1.05) setZoom(1, 0, 0, true); return; }
    if (swipe && e.type === "pointerup" && LB.z === 1 && !st.classList.contains("compare")) {
      const dx = e.clientX - swipe.x, dy = e.clientY - swipe.y;
      if (Math.abs(dx) > 60 && Math.abs(dx) > 1.5 * Math.abs(dy) && Date.now() - swipe.at < 700) $(dx < 0 ? "#lbNext" : "#lbPrev").click();
    }
    swipe = null;
  };
  st.addEventListener("pointerup", up, true);
  st.addEventListener("pointercancel", up, true);
}
