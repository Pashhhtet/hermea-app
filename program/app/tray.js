"use strict";
// Hermea — фото готовой квартиры: порядок перетаскиванием, обложка, «убрать» и «вернуть».
// Порядок хранит программа в именах файлов (p1, p2, p3…), поэтому он такой же в папке и в Telegram.
// Подключается перед photo.js. Сервер: /api/photos, app_flats.photos_set.
const TR = { drag: null, block: 0 };
const ICON_STAR = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linejoin="round"><path d="m12 3.8 2.6 5.3 5.8.8-4.2 4.1 1 5.8-5.2-2.7-5.2 2.7 1-5.8-4.2-4.1 5.8-.8z"/></svg>';
const ICON_X = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><path d="M6 6l12 12M18 6 6 18"/></svg>';
const calm = () => !!(window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches);
const flatKey = (d) => "flat:" + d.f + ":" + d.photos.length + ":" + JSON.stringify(d.telegram || null) + ":" + LANG;

function frameHtml(d, p, i) {
  return `<div class="frame has" data-id="${esc(p.id)}">
    <button class="fr-open" type="button" aria-label="${esc(t("photo_n", { n: i + 1 }))}"><img loading="lazy" draggable="false" src="${img(p.f, 520, p.v)}" alt=""></button>
    <span class="no">${i + 1}</span><span class="fr-cover">${t("ph_cover_tag")}</span>
    ${d.edit ? `<span class="fr-acts"><button type="button" data-tr="cover" title="${esc(t("ph_cover_btn"))}" aria-label="${esc(t("ph_cover_btn"))}">${ICON_STAR}</button>
      <button type="button" data-tr="out" title="${esc(t("ph_out_btn"))}" aria-label="${esc(t("ph_out_btn"))}">${ICON_X}</button></span>` : ""}</div>`;
}
function trayHtml(d) {
  const frames = d.photos.map((p, i) => frameHtml(d, p, i)).join("");
  return `<div class="tray-col"><div class="tray${d.edit ? " can" : ""}" id="fTray">${frames || `<div class="tray-empty"><b>${t("no_photos")}</b></div>`}</div>
    <div id="fTrayNote"></div></div>`;
}
// под фото: подсказка про перетаскивание и убранные фото
function trayNote(d) {
  const box = $("#fTrayNote"); if (!box) return;
  const open = !!(box.querySelector("details") || {}).open, gone = d.removed || [];
  box.innerHTML = (d.edit && d.photos.length > 1 ? `<p class="tray-hint">${t("ph_hint")}</p>` : "")
    + (gone.length ? `<details class="aside"${open ? " open" : ""}><summary>${t("ph_aside")} <small>${gone.length}</small></summary><div class="aside-row">${gone.map((p) =>
      `<button class="aside-ph" type="button" data-back="${esc(p.id)}"><img loading="lazy" draggable="false" src="${img(p.f, 320, p.v)}" alt=""><span>${t("ph_back_btn")}</span></button>`).join("")}</div></details>` : "");
  $("#fTray").classList.toggle("one", d.photos.length < 2);
  const n = $("#fCount"); if (n) n.textContent = t("photos_n", { n: d.photos.length });
}
function trayNumbers(box) {
  box.querySelectorAll(".frame").forEach((f, i) => {
    f.querySelector(".no").textContent = i + 1;
    f.querySelector(".fr-open").setAttribute("aria-label", t("photo_n", { n: i + 1 }));
  });
}
// поменять что-то в сетке так, чтобы остальные фото плавно переехали на новые места
function flip(box, change) {
  const Z = window.ZOOM || 1, was = new Map([...box.querySelectorAll(".frame")].map((f) => [f, f.getBoundingClientRect()]));
  change();
  if (calm()) return;
  box.querySelectorAll(".frame").forEach((f) => {
    const a = was.get(f), b = f.getBoundingClientRect(), ease = "cubic-bezier(.2, .8, .2, 1)";
    if (!a) return f.animate([{ opacity: 0, transform: "scale(.8)" }, { opacity: 1, transform: "none" }], { duration: 320, easing: ease });
    const dx = (a.left - b.left) / Z, dy = (a.top - b.top) / Z;
    if (Math.abs(dx) + Math.abs(dy) > 1) f.animate([{ transform: `translate(${dx}px, ${dy}px)` }, { transform: "none" }], { duration: 380, easing: ease });
  });
}
// сетка под новый список фото: те же кадры переезжают, вернувшиеся появляются, убранные исчезают
function traySync(nd) {
  const d = S.flat, box = $("#fTray");
  if (!d || d.f !== nd.f) return;                 // уже открыта другая квартира
  Object.assign(d, { photos: nd.photos, removed: nd.removed });
  if (!box || !S.view.startsWith("flat:")) return;
  S.view = flatKey(d);
  flip(box, () => {
    const have = new Map([...box.querySelectorAll(".frame")].map((f) => [f.dataset.id, f]));
    d.photos.forEach((p, i) => {
      let f = have.get(p.id);
      if (!f) { const x = document.createElement("div"); x.innerHTML = frameHtml(d, p, i); f = x.firstElementChild; }
      have.delete(p.id);
      box.appendChild(f);
    });
    have.forEach((f) => f.remove());
    trayNumbers(box);
  });
  trayNote(d);
  loadFlats().then(renderList, () => {});         // обложка и число фото в списке слева — сразу
  if (!$("#lb").hidden && LB.flat === d.f) { LB.list = d.photos; LB.i = Math.min(LB.i, d.photos.length - 1); lbTools(); }
}
async function trayOrder(d, order, msg, plain) {
  try {
    const r = await api("/api/photos", { f: d.f, order });
    traySync(r);
    if (plain) toast(msg); else toastUndo(msg, r.undo, (u) => traySync(u.flat));
    return true;
  } catch (e) {
    toast(e.message, true);
    if (S.flat && S.flat.f === d.f && !S.dirty) { S.view = ""; loadFlat(d.f); }
    return false;
  }
}
const trayIds = (d) => d.photos.map((p) => p.id);
function trayCover(d, id) { return trayOrder(d, [id, ...trayIds(d).filter((x) => x !== id)], t("ph_cover")); }
async function trayOut(d, id) {
  const f = [...document.querySelectorAll("#fTray .frame")].find((x) => x.dataset.id === id);
  if (f && !calm()) f.classList.add("going");
  const ok = await trayOrder(d, trayIds(d).filter((x) => x !== id), t("ph_out"));
  if (!ok && f) f.classList.remove("going");
  return ok;
}
function trayBack(d, id) {                        // убранное фото — туда, где стояло
  const p = (d.removed || []).find((x) => x.id === id); if (!p) return;
  const order = trayIds(d);
  order.splice(p.pos ? Math.min(p.pos - 1, order.length) : order.length, 0, id);
  return trayOrder(d, order, t("ph_back"), true);
}

// ---------------------------------------------------------------- перетаскивание
function dragBegin(g) {
  const box = $("#fTray"); if (!box || !box.contains(g.fr)) return;
  g.on = true; g.box = box; g.main = $("#main");
  g.frames = [...box.querySelectorAll(".frame")];
  g.from = g.to = g.frames.indexOf(g.fr);
  g.top0 = g.main.scrollTop;
  g.slots = g.frames.map((f) => f.getBoundingClientRect());
  const b = box.getBoundingClientRect(), Z = window.ZOOM || 1;
  g.hole = document.createElement("div");
  g.hole.className = "tray-hole";
  g.place = (i) => {
    const r = g.slots[i];
    g.hole.style.cssText = `left:${(r.left - b.left) / Z}px;top:${(r.top - b.top) / Z}px;width:${r.width / Z}px;height:${r.height / Z}px`;
  };
  g.place(g.from);
  box.appendChild(g.hole);
  box.classList.add("sorting");
  g.fr.classList.add("lift");
  document.body.classList.add("dragging");
  const loop = () => {                            // у края окна список сам прокручивается
    if (TR.drag !== g || !g.on) return;
    const r = g.main.getBoundingClientRect(), edge = 70;
    const v = g.cy > r.bottom - edge ? g.cy - (r.bottom - edge) : g.cy < r.top + edge ? g.cy - (r.top + edge) : 0;
    if (v) { g.main.scrollBy({ top: Math.max(-22, Math.min(22, v / 3)), behavior: "instant" }); dragMove(g); }
    requestAnimationFrame(loop);
  };
  requestAnimationFrame(loop);
  dragMove(g);
}
function dragMove(g) {
  const Z = window.ZOOM || 1, sc = (g.main.scrollTop - g.top0) * Z;
  const dx = g.cx - g.x, dy = g.cy - g.y + sc, a = g.slots[g.from];
  g.fr.style.transform = `translate(${dx / Z}px, ${dy / Z}px) scale(1.06)`;
  const mx = a.left + a.width / 2 + dx, my = a.top + a.height / 2 + dy;
  let best = g.to, bd = Infinity;
  g.slots.forEach((r, i) => {
    const q = Math.hypot(mx - r.left - r.width / 2, my - r.top - r.height / 2);
    if (q < bd) { bd = q; best = i; }
  });
  if (best === g.to) return;
  g.to = best;
  g.place(best);
  g.frames.forEach((f, i) => {
    if (f === g.fr) return;
    const k = i > g.from && i <= best ? i - 1 : i < g.from && i >= best ? i + 1 : i;
    f.style.transform = k === i ? "" : `translate(${(g.slots[k].left - g.slots[i].left) / Z}px, ${(g.slots[k].top - g.slots[i].top) / Z}px)`;
  });
}
function dragEnd(g, keep) {
  const Z = window.ZOOM || 1, d = S.flat;
  if (!keep) { g.to = g.from; g.frames.forEach((f) => { if (f !== g.fr) f.style.transform = ""; }); g.place(g.from); }
  g.on = false;
  TR.block = Date.now();
  document.body.classList.remove("dragging");
  g.fr.classList.add("drop");
  const a = g.slots[g.from], b = g.slots[g.to];
  g.fr.style.transform = `translate(${(b.left - a.left) / Z}px, ${(b.top - a.top) / Z}px)`;
  setTimeout(() => {
    g.box.classList.remove("sorting");
    g.hole.remove();
    g.frames.forEach((f) => { f.style.transform = ""; f.classList.remove("lift", "drop"); });
    if (g.to === g.from || !d || !g.box.isConnected) return;
    const ids = g.frames.map((f) => f.dataset.id);
    ids.splice(g.to, 0, ids.splice(g.from, 1)[0]);
    const by = new Map(g.frames.map((f) => [f.dataset.id, f]));
    ids.forEach((x) => g.box.appendChild(by.get(x)));
    trayNumbers(g.box);
    trayOrder(d, ids, g.to === 0 ? t("ph_cover") : t("ph_order"));
  }, calm() ? 0 : 230);
}
function trayBind(d) {
  const box = $("#fTray");
  trayNote(d);
  box.addEventListener("dragstart", (e) => e.preventDefault());
  box.addEventListener("click", (e) => {
    if (Date.now() - TR.block < 350) return;      // это конец перетаскивания, а не нажатие
    const f = e.target.closest(".frame"), a = e.target.closest("[data-tr]");
    if (!f) return;
    if (a) return a.dataset.tr === "cover" ? trayCover(d, f.dataset.id) : trayOut(d, f.dataset.id);
    openLb(d.photos, Math.max(0, d.photos.findIndex((p) => p.id === f.dataset.id)), f.querySelector("img"), d.edit ? d.f : "");
  });
  $("#fTrayNote").addEventListener("click", (e) => {
    const b = e.target.closest("[data-back]");
    if (b) trayBack(d, b.dataset.back);
  });
  if (!d.edit) return;
  box.addEventListener("pointerdown", (e) => {
    const fr = e.target.closest(".frame");
    if (e.button || !e.isPrimary || TR.drag || !fr || e.target.closest(".fr-acts") || d.photos.length < 2) return;
    const g = { fr, x: e.clientX, y: e.clientY, cx: e.clientX, cy: e.clientY, touch: e.pointerType === "touch", on: false };
    TR.drag = g;
    const stop = () => {
      clearTimeout(g.hold);
      TR.drag = null;
      document.removeEventListener("pointermove", move);
      document.removeEventListener("pointerup", up);
      document.removeEventListener("pointercancel", cancel);
      document.removeEventListener("keydown", key, true);
    };
    const move = (m) => {
      g.cx = m.clientX; g.cy = m.clientY;
      if (g.on) { m.preventDefault(); return dragMove(g); }
      const far = Math.hypot(g.cx - g.x, g.cy - g.y);
      if (g.touch) { if (far > 9) stop(); }       // пальцем листают страницу
      else if (far > 6) dragBegin(g);
    };
    const up = () => { stop(); if (g.on) dragEnd(g, true); };
    const cancel = () => { stop(); if (g.on) dragEnd(g, false); };
    const key = (k) => { if (k.key === "Escape" && g.on) { k.stopPropagation(); cancel(); } };
    if (g.touch) g.hold = setTimeout(() => dragBegin(g), 320);     // пальцем: подержать и тянуть
    document.addEventListener("pointermove", move);
    document.addEventListener("pointerup", up);
    document.addEventListener("pointercancel", cancel);
    document.addEventListener("keydown", key, true);
  });
  box.addEventListener("touchmove", (e) => { if (TR.drag && TR.drag.on) e.preventDefault(); }, { passive: false });
  box.addEventListener("contextmenu", (e) => { if (TR.drag && TR.drag.touch) e.preventDefault(); });
}
