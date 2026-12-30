"""Папка «Квартиры»: готовые квартиры, их фото, описание (opis.txt) и пометки (.hermea.json),
плюс уменьшенные картинки для окна. Чистые операции с файлами, без сети. Совместимо с Python 3.9.
"""
import os
import re
import sys

import app_store
import threading
import time
from collections import OrderedDict

import cv2
import numpy as np

import hermea

ROOT = hermea.ROOT
KV = os.path.realpath(os.path.join(ROOT, "Квартиры"))
META = ".hermea.json"
ASIDE = "usuniete"          # убранные фото: лежат рядом с hermea/, в Telegram и на сайт не попадают, вернуть можно всегда
READY_RE = re.compile(r"[pq]\d+_hermea\.jpg", re.I)
IMG_EXT = (".jpg", ".jpeg", ".png", ".webp")
LOCK = threading.RLock()


def log(*a):
    try:
        sys.__stdout__.write(time.strftime("[%d.%m %H:%M:%S] ") + " ".join(str(x) for x in a) + "\n")
        sys.__stdout__.flush()
    except Exception:
        pass


def safe_join(base, rel):
    p = os.path.realpath(os.path.join(base, rel))
    if p != base and not p.startswith(base + os.sep):
        raise PermissionError("путь вне папки")
    return p


def natural_key(name):
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", name)]


def flat_photos(path):
    """Готовые фото квартиры: hermea/p1_hermea.jpg… или (ручная обработка) просто фото в папке."""
    ready = os.path.join(path, "hermea")
    if os.path.isdir(ready):
        names = [n for n in os.listdir(ready) if n.lower().endswith(IMG_EXT) and not n.startswith(".")]
        return ["hermea/" + n for n in sorted(names, key=natural_key)]
    names = [n for n in os.listdir(path) if n.lower().endswith(IMG_EXT) and not n.startswith(".")]
    return sorted(names, key=natural_key)


def read_meta(path):
    try:
        return app_store.load_json(os.path.join(path, META), dict, lambda d: isinstance(d, dict))
    except Exception:
        return {}


def write_meta(path, **upd):
    m = read_meta(path)
    m.update(upd)
    try:
        app_store.save_json(os.path.join(path, META), m, indent=1)
    except Exception as e:
        log("meta:", e)


def read_opis(path):
    p = os.path.join(path, "opis.txt")
    if not os.path.exists(p):
        return None, ""
    txt = hermea.read_text(p)
    if "\n---\n" in txt:
        body, tail = txt.split("\n---\n", 1)
    else:
        body, tail = txt, ""
    return body.strip("\n"), tail


def tail_value(tail, key):
    m = re.search(r"(?m)^" + re.escape(key) + r":\s*(.+)$", tail or "")
    return m.group(1).strip() if m else ""


# ---------------------------------------------------------------- порядок фото
def _v(path):
    """Метка содержимого для адреса картинки: сменили порядок — окно не покажет старую p1 из своей памяти."""
    try:
        return str(os.stat(path).st_mtime_ns)
    except OSError:
        return ""


def photo_state(path):
    """Готовые фото: (показанные по порядку, убранные). id — имя оригинала: по нему фото узнаём, когда имя файла сменилось.
    None — папку собирали руками: имена файлов там чужие, их не трогаем."""
    ready = os.path.join(path, "hermea")
    if not os.path.isdir(ready):
        return None
    names = [os.path.basename(p) for p in flat_photos(path)]
    if not names or not all(READY_RE.fullmatch(n) for n in names):
        return None
    meta = read_meta(path)
    mp, used, shown, aside = meta.get("photos") or {}, set(), [], []

    def uid(src, name):
        x = src if src and src not in used else name
        while x in used:
            x += "_"
        used.add(x)
        return x
    for n in names:
        shown.append({"id": uid(mp.get(n), n), "name": n, "path": os.path.join(ready, n)})
    box, marks = os.path.join(path, ASIDE), {r.get("name"): r for r in meta.get("removed") or [] if isinstance(r, dict)}
    try:
        there = [n for n in os.listdir(box) if n.lower().endswith(IMG_EXT) and not n.startswith(".")]
    except OSError:
        there = []
    for n in sorted(there, key=natural_key):      # смотрим саму папку: фото без пометки тоже можно вернуть
        r = marks.get(n) or {}
        aside.append({"id": uid(r.get("src"), n), "name": n, "path": os.path.join(box, n), "pos": r.get("pos") or 0})
    return shown, aside


def _rename(a, b):
    """Windows не переименует файл, пока его кто-то читает (окно, проводник, антивирус): пробуем ещё пару секунд."""
    for left in range(20, -1, -1):
        try:
            return os.replace(a, b)
        except PermissionError:
            if os.name != "nt" or not left:
                raise
            time.sleep(0.1)


def _move_all(steps, then):
    """Переименовать и записать пометки (then) — всё или ничего: не вышло — возвращаем имена, как были."""
    done = []
    try:
        for a, b in steps:
            _rename(a, b)
            done.append((a, b))
        then()
    except OSError:
        for a, b in reversed(done):
            try:
                _rename(b, a)
            except OSError:
                pass
        raise


def photos_set(name, order):
    """Порядок фото квартиры: order — id тех, что показываем. Остальные уходят в «usuniete».
    Имена файлов меняются под порядок (p1 — обложка), поэтому он такой же в папке и в Telegram. -> прежний порядок."""
    path = safe_join(KV, name)
    with LOCK:
        st = photo_state(path)
        if st is None:
            raise ValueError("photos_no_order")
        shown, aside = st
        known = {p["id"]: p for p in shown + aside}
        order, was = [str(x) for x in order], [p["id"] for p in shown]
        if not order or len(set(order)) != len(order) or any(x not in known for x in order):
            raise ValueError("photos_changed")
        if order == was:
            return was
        ready, box = os.path.join(path, "hermea"), os.path.join(path, ASIDE)
        gone = [dict(p, pos=i) for i, p in enumerate(shown, 1) if p["id"] not in order]
        first, last, removed = [], [], [p for p in aside if p["id"] not in order]
        taken = {p["name"].lower() for p in removed}
        for p in gone:                        # убранные получают имя оригинала: 07_hermea.jpg
            stem = re.sub(r"[^\w-]", "_", os.path.splitext(p["id"])[0]) or "foto"
            n = f"{stem}_hermea.jpg"
            while n.lower() in taken or os.path.exists(os.path.join(box, n)):
                stem += "_"
                n = f"{stem}_hermea.jpg"
            taken.add(n.lower())
            first.append((p["path"], os.path.join(box, n)))
            removed.append(dict(p, name=n))
        far = max([int(re.sub(r"\D", "", p["name"])) for p in shown] + [len(order)]) + 1
        for i, x in enumerate(order, 1):      # через запасные имена q…: p1 и p2 меняются местами и не затирают друг друга
            to = os.path.join(ready, f"p{i}_hermea.jpg")
            if known[x]["path"] != to:
                tmp = os.path.join(ready, f"q{far + i}_hermea.jpg")
                first.append((known[x]["path"], tmp))
                last.append((tmp, to))
        if gone:
            os.makedirs(box, exist_ok=True)
        meta = read_meta(path)
        meta.update(photos={f"p{i}_hermea.jpg": x for i, x in enumerate(order, 1)}, telegram_part=None,
                    removed=[{"name": p["name"], "src": p["id"], "pos": p.get("pos") or 0} for p in removed])
        _move_all(first + last, lambda: app_store.save_json(os.path.join(path, META), meta, indent=1))
        now = time.time()
        for i in range(1, len(order) + 1):    # p1 — самое новое время: в окне выбора файлов фото идут p1, p2, p3…
            try:
                os.utime(os.path.join(ready, f"p{i}_hermea.jpg"), (now - i, now - i))
            except OSError:
                pass
        try:
            os.rmdir(box)                     # пустая папка «usuniete» не нужна
        except OSError:
            pass
        STATE["version"] += 1
        return was


def parse_facts(body):
    """Цены из описания квартиры. Подписи берём из hermea_texts.OPIS_T: описание бывает на uk, pl, ru и en."""
    facts = []
    if not body:
        return facts
    for key, label in (("price", "Аренда"), ("rent", "Czynsz"), ("total", "Всего"), ("deposit", "Залог")):
        words = "|".join(re.escape(tx[key]) for tx in hermea.OPIS_T.values())
        m = re.search(r"(?<!\w)(?:" + words + r"):\s*([^\n]+)", body)
        if m and m.group(1).strip() not in ("—", "-", ""):
            facts.append({"label": label, "value": m.group(1).strip(), "main": key == "total"})
    return facts


_FLATS_CACHE = {"key": None, "data": None}
STATE = {"version": 1}      # растёт, когда готова новая квартира: окно перечитывает список


def list_flats():
    if not os.path.isdir(KV):
        return []
    try:
        names = [n for n in os.listdir(KV) if not n.startswith((".", "_")) and os.path.isdir(os.path.join(KV, n))]
    except OSError:
        return []
    key = (STATE["version"], tuple(sorted((n, os.stat(os.path.join(KV, n)).st_mtime) for n in names)))
    if _FLATS_CACHE["key"] == key:
        return _FLATS_CACHE["data"]
    out = []
    for n in names:
        p = os.path.join(KV, n)
        try:
            photos = flat_photos(p)
            meta = read_meta(p)
            when = os.stat(p).st_mtime
            if meta.get("created"):
                try:
                    when = time.mktime(time.strptime(meta["created"], "%Y-%m-%d %H:%M"))
                except Exception:
                    pass
            body, tail = read_opis(p)
            url = meta.get("url") or tail_value(tail, "Оригинал")
            out.append({"f": n, "name": n, "count": len(photos),
                        "cover": f"{n}/{photos[0]}" if photos else None,
                        "cv": _v(os.path.join(p, photos[0])) if photos else "",
                        "when": when, "url": url,
                        "manual": "ручная обработка" in n})
        except Exception as e:
            log("flat", n, e)
    out.sort(key=lambda x: -x["when"])
    _FLATS_CACHE.update(key=key, data=out)
    return out


def flat_detail(name):
    p = safe_join(KV, name)
    if not os.path.isdir(p):
        raise FileNotFoundError("папки уже нет")
    meta = read_meta(p)
    mp = meta.get("photos") or {}
    st = photo_state(p)
    ids = {x["name"]: x["id"] for x in st[0]} if st else {}

    def item(rel, src, pid, **kw):
        orig = f"{name}/oryginal/{src}" if src and os.path.exists(os.path.join(p, "oryginal", src)) else None
        return dict({"f": f"{name}/{rel}", "orig": orig, "name": os.path.basename(rel), "id": pid,
                     "v": _v(os.path.join(p, rel))}, **kw)
    items = []
    for rel in flat_photos(p):
        base = os.path.basename(rel)
        items.append(item(rel, mp.get(base), ids.get(base, base)))
    removed = [item(f"{ASIDE}/{x['name']}", x["id"], x["id"], pos=x["pos"]) for x in st[1]] if st else []
    body, tail = read_opis(p)
    url = meta.get("url") or tail_value(tail, "Оригинал")
    oto = None
    try:
        oto = open(os.path.join(p, "opis_otodom.txt"), encoding="utf-8").read()
    except Exception:
        pass
    return {"f": name, "name": name, "photos": items, "removed": removed, "edit": st is not None,
            "opis": body, "has_opis": body is not None, "otodom": oto,
            "facts": parse_facts(body), "url": url, "site": meta.get("site") or tail_value(tail, "Сайт"),
            "telegram": meta.get("telegram"), "created": meta.get("created"), "kind": meta.get("kind")}


def find_flat_by_url(url):
    cu = hermea.clean_url(url)
    for f in list_flats():
        if f.get("url") and hermea.clean_url(f["url"]) == cu:
            return f["f"]
    return None


def today_stats(flats):
    t0 = time.mktime(time.strptime(time.strftime("%Y-%m-%d"), "%Y-%m-%d"))
    today = [f for f in flats if f["when"] >= t0]
    return {"flats": len(today), "photos": sum(f["count"] for f in today)}


# ---------------------------------------------------------------- картинки для окна
_THUMBS = OrderedDict()


def thumb_bytes(path, w):
    st = os.stat(path)
    key = (path, st.st_mtime, w)
    with LOCK:
        if key in _THUMBS:
            _THUMBS.move_to_end(key)
            return _THUMBS[key]
    data = np.fromfile(path, np.uint8)
    flag = cv2.IMREAD_COLOR
    try:
        from PIL import Image
        side = max(Image.open(path).size)
        for f, fl in ((8, cv2.IMREAD_REDUCED_COLOR_8), (4, cv2.IMREAD_REDUCED_COLOR_4), (2, cv2.IMREAD_REDUCED_COLOR_2)):
            if side / f >= w * 1.05:
                flag = fl
                break
    except Exception:
        pass
    img = cv2.imdecode(data, flag)
    if img is None:
        raise ValueError("не картинка")
    h, wd = img.shape[:2]
    if max(h, wd) > w:
        k = w / max(h, wd)
        img = cv2.resize(img, (max(1, int(wd * k)), max(1, int(h * k))), interpolation=cv2.INTER_AREA)
    ok, buf = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 86])
    b = buf.tobytes()
    with LOCK:
        _THUMBS[key] = b
        while len(_THUMBS) > 500:
            _THUMBS.popitem(last=False)
    return b


def small_jpg(jpg, w=560):
    img = cv2.imdecode(np.frombuffer(jpg, np.uint8), cv2.IMREAD_REDUCED_COLOR_2)
    return jpg if img is None else small_img(img, w)


def small_img(img, w=560):
    h, wd = img.shape[:2]
    if max(h, wd) > w:
        k = w / max(h, wd)
        img = cv2.resize(img, (int(wd * k), int(h * k)), interpolation=cv2.INTER_AREA)
    return cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 84])[1].tobytes()
