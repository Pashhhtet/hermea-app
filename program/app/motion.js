"use strict";
// Hermea — отклики и движение: галочка после копирования, ход долгого действия в самой кнопке,
// мягкое удаление строк, перелистывание цифр, ровные полосы. Подключается сразу после core.js, стили — motion.css.
// Если на компьютере включено «Уменьшить движение», всё происходит сразу, без анимации.
const calm = () => !!(window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches);
const EASE = "cubic-bezier(.2, .8, .2, 1)";
const pause = (ms) => new Promise((ok) => setTimeout(ok, ms));
const ICON_OK = '<svg class="ok-ic" width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m5 12.5 4.5 4.5L19 7.5"/></svg>';
if (window.IPAD) document.addEventListener("touchstart", () => {}, { passive: true });      // без этого Safari не показывает нажатие

// ---------------------------------------------------------------- кнопка: ждём, готово
// кружок; при перерисовке экрана крутится дальше с того же места
const spin = () => `<i class="spin" style="animation-delay:-${Math.round(performance.now() % 800)}ms"></i>`;
// кнопка на время меняет вид: count — отсчёт, wait — кружок, done — галочка; back — как была. Ширина не прыгает
function btnState(b) {
  const html = b.innerHTML, width = b.style.minWidth, off = b.disabled;
  let tm = 0;
  b.style.minWidth = b.offsetWidth + "px";
  b.disabled = true;
  const put = (cls, inner) => {
    clearInterval(tm);
    b.classList.remove("counting", "waiting", "did");
    if (cls) b.classList.add(cls);
    b.innerHTML = inner;
  };
  return {
    count(key, ms) {
      const end = Date.now() + ms, left = () => esc(t(key, { n: Math.max(1, Math.ceil((end - Date.now()) / 1000)) }));
      put("counting", `<i class="fill"></i><span>${left()}</span>`);
      if (!calm()) b.firstElementChild.animate([{ transform: "scaleX(0)" }, { transform: "scaleX(1)" }], { duration: ms, fill: "forwards" });
      tm = setInterval(() => { const s = b.querySelector("span"); if (s) s.textContent = left(); }, 250);
    },
    wait(text) { put("waiting", `${spin()}<span>${esc(text)}</span>`); },
    async done(text) { put("did", `${ICON_OK}<span>${esc(text)}</span>`); await pause(1100); this.back(); },
    back() { put("", html); b.style.minWidth = width; b.disabled = off; },
  };
}
// долгое действие: пока work() идёт — кружок с подписью, потом галочка; ошибка уходит дальше, кнопка — как была
async function during(b, work, wait, done) {
  const st = btnState(b);
  st.wait(wait);
  try { const r = await work(); if (done && b.isConnected) await st.done(done); else st.back(); return r; }
  catch (e) { st.back(); throw e; }
}
// полоска хода внизу кнопки: экран перерисовали — продолжает с прежнего места (ms — как часто приходят новости)
const PBAR = {};
function pbar(id, k, ms) {
  const was = PBAR[id] > k || PBAR[id] == null ? 0 : PBAR[id];
  PBAR[id] = k;
  requestAnimationFrame(() => requestAnimationFrame(() => { const e = document.querySelector(`[data-pb="${id}"]`); if (e) glideBar(e, k, ms || 2400); }));
  return `<i class="pb" data-pb="${id}" style="transform:scaleX(${was})"></i>`;
}
// довести полосу до доли k за ms: ровно, без рывков
function glideBar(el, k, ms) {
  const v = Math.max(0, Math.min(1, k)).toFixed(3);
  if (el.dataset.k === v) return;
  el.dataset.k = v;
  el.style.transitionDuration = (calm() ? 0 : ms) + "ms";
  el.style.transform = `scaleX(${v})`;
}
const barNow = (el) => { const m = getComputedStyle(el).transform; return m && m !== "none" ? new DOMMatrix(m).a : 1; };

// ---------------------------------------------------------------- копирование: галочка там, где нажали
const COPIED = new WeakMap();
async function copyBtn(b, text) {
  await copyText(text);
  if (!b || !b.isConnected) return;
  const was = COPIED.get(b) || { html: b.innerHTML, width: b.style.minWidth };
  clearTimeout(was.tm);
  COPIED.set(b, was);
  const w = b.offsetWidth;
  b.style.minWidth = w + "px";
  b.classList.add("did");
  b.innerHTML = `${ICON_OK}<span aria-live="polite">${esc(t("copied_b"))}</span>`;
  if (b.offsetWidth > w + 1) b.querySelector("span").textContent = t("ready_b");       // узкая кнопка: короче, чтобы не раздвигала соседей
  was.tm = setTimeout(() => { COPIED.delete(b); b.classList.remove("did"); b.innerHTML = was.html; b.style.minWidth = was.width; }, 1500);
}

// ---------------------------------------------------------------- строка уходит и возвращается
// складывается по высоте, остальные подъезжают; back — разворачивается обратно
function fold(el, back) {
  if (!el || calm()) return Promise.resolve();
  const css = (e, keys) => { const c = getComputedStyle(e); return Object.fromEntries(keys.map((k) => [k, c[k]])); };
  const zero = (o) => Object.fromEntries(Object.keys(o).map((k) => [k, "0px"]));
  const opt = { duration: back ? 300 : 240, easing: EASE, fill: back ? "none" : "forwards" }, runs = [];
  const run = (e, full, none) => { runs.push(e.animate(back ? [none, full] : [full, none], opt)); };
  if (el.tagName === "TR") {                      // у строки таблицы складывается содержимое ячеек
    for (const c of el.cells) {
      const box = document.createElement("div"), pad = css(c, ["paddingTop", "paddingBottom"]);
      box.append(...c.childNodes); c.append(box); box.style.overflow = "hidden";
      run(box, { height: box.offsetHeight + "px", opacity: 1 }, { height: "0px", opacity: 0 });
      run(c, pad, zero(pad));
    }
  } else {
    const p = getComputedStyle(el.parentElement), gap = /flex|grid/.test(p.display) ? parseFloat(p.rowGap) || 0 : 0;
    const box = css(el, ["paddingTop", "paddingBottom", "borderTopWidth", "borderBottomWidth"]), mb = parseFloat(getComputedStyle(el).marginBottom) || 0;
    if (!back) el.style.pointerEvents = "none";
    el.style.overflow = "hidden";
    run(el, Object.assign({ height: el.offsetHeight + "px", opacity: 1, marginBottom: mb + "px" }, box), Object.assign({ height: "0px", opacity: 0, marginBottom: -gap + "px" }, zero(box)));
    if (back) pause(320).then(() => { el.style.overflow = ""; });
  }
  return Promise.race([Promise.all(runs.map((a) => a.finished.catch(() => {}))), pause(opt.duration + 80)]);
}
// убрать строку: пока она складывается, программа делает своё (ask). Не вышло — строка встаёт обратно.
// first — сначала сложить, потом делать: экран перерисуется сразу после ответа
async function foldAway(el, ask, first) {
  const gone = fold(el);
  try { if (first) await gone; const r = await ask(); await gone; return r; }
  catch (e) { await gone; if (el) { el.getAnimations({ subtree: true }).forEach((a) => a.cancel()); el.style.pointerEvents = el.style.overflow = ""; fold(el, true); } throw e; }
}

// вернули запись, экран уже нарисован: её строка разворачивается, остальные раздвигаются
function foldBack(sel, up) {
  const el = document.querySelector(sel);
  if (el) fold(up ? el.closest(up) : el, true);
}

// ---------------------------------------------------------------- цифры перелистываются
// меняются только те, что стали другими: больше — снизу вверх, меньше — сверху вниз
const ROLL = new WeakMap();
function roll(el, text, from) {
  if (!el) return;
  text = String(text);
  const was = from != null ? String(from) : ROLL.has(el) ? ROLL.get(el).text : el.textContent;
  if (ROLL.has(el)) clearTimeout(ROLL.get(el).tm);
  if (calm() || was === text || text.length > 14 || !el.isConnected) { ROLL.delete(el); el.textContent = text; return; }
  const num = (s) => +s.replace(/\D/g, ""), up = num(text) >= num(was), a = was.padStart(text.length);
  const off = a.length - text.length;
  el.innerHTML = [...text].map((c, i) => c === a[i + off] || c === " " ? esc(c)
    : `<span class="dg ${up ? "up" : "dn"}"><b>${esc(c)}</b><i aria-hidden="true">${esc(a[i + off])}</i></span>`).join("");
  ROLL.set(el, { text, tm: setTimeout(() => { ROLL.delete(el); el.textContent = text; }, 360) });
}
