"""Слежение за поиском Otodom: новые квартиры по сохранённым фильтрам.

Пользователь вставляет ссылку на результаты поиска (с фильтрами). Программа
открывает первую страницу (сортировка «самые новые»), запоминает, какие квартиры
уже видела, и показывает только новые. Проверка: при запуске и каждые 20 минут,
пока окно открыто. Совместимо с Python 3.9.
"""
import json
import os
import re
import secrets
import threading
import time
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

import app_store

FILE = None            # задаётся из app_server (папка _program)
LOCK = threading.RLock()
DATA = {"searches": []}
CHECK_EVERY = 20 * 60
ROOMS = {"ONE": "1", "TWO": "2", "THREE": "3", "FOUR": "4", "FIVE": "5", "SIX": "6", "SEVEN": "7",
         "EIGHT": "8", "NINE": "9", "TEN": "10", "MORE": "10+"}
TAGS = {"PARKING_SPOT": "parking", "BALCONY": "balcony", "AIR_CONDITIONING": "ac", "GARDEN": "garden",
        "TERRACE": "terrace", "SEPARATE_KITCHEN": "kitchen", "LIFT": "lift"}
_SESS = {"s": None}
ON_DROP = {"fn": None}          # уведомление «подешевела» (задаёт app_server)
COMPARE = {"fn": None}          # сравнение с рынком (app_market.compare)


def init(prog_dir):
    global FILE
    FILE = os.path.join(prog_dir, "app_searches.json")
    DATA.update(app_store.load_json(FILE, dict, lambda d: isinstance(d, dict)))


def save():
    with LOCK:
        app_store.save_json(FILE, DATA)


def is_search_url(u):
    try:
        p = urlparse(u.strip())
    except Exception:
        return False
    return p.netloc.endswith("otodom.pl") and "/wyniki/" in p.path


def normalize(u):
    """Всегда «самые новые» сначала и первая страница."""
    p = urlparse(u.strip())
    q = [(k, v) for k, v in parse_qsl(p.query, keep_blank_values=True) if k not in ("by", "direction", "page")]
    q += [("by", "LATEST"), ("direction", "DESC")]
    return urlunparse(p._replace(query=urlencode(q), fragment=""))


def parse(html):
    m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', html, re.S)
    if not m:
        raise RuntimeError("no data")
    pp = json.loads(m.group(1))["props"]["pageProps"]
    sa = ((pp.get("data") or {}).get("searchAds") or {})
    items = []
    for x in sa.get("items") or []:
        try:
            items.append(item(x))
        except Exception as e:
            app_store.skipped("поиск: объявление", e)
    title = (pp.get("pageHeading") or pp.get("pageTitle") or "Otodom").split("|")[0].strip()
    total = ((sa.get("pagination") or {}).get("totalItems"))
    return title, items, total


def item(x):
    locs = {l.get("locationLevel"): l.get("name") for l in
            (((x.get("location") or {}).get("reverseGeocoding") or {}).get("locations") or [])}
    street = ((((x.get("location") or {}).get("address") or {}).get("street") or {}).get("name") or "")
    price = ((x.get("totalPrice") or {}).get("value"))
    rent = ((x.get("rentPrice") or {}).get("value"))
    imgs = x.get("images") or []
    img = imgs[0].get("url") if imgs and isinstance(imgs[0], dict) else None
    if img and "apollo.olxcdn.com" in img:
        img = img.split(";")[0] + ";s=640x480;q=80"
    slug = x.get("slug") or ""
    return {
        "id": str(x.get("id")),
        "title": x.get("title") or "",
        "url": f"https://www.otodom.pl/pl/oferta/{slug}" if slug else "",
        "img": img,
        "price": price,
        "rent": rent,
        "total": (price or 0) + (rent or 0) if price else None,
        "area": x.get("areaInSquareMeters"),
        "rooms": ROOMS.get(str(x.get("roomsNumber") or ""), ""),
        "district": locs.get("district") or "",
        "sub": locs.get("residential") or "",
        "street": street.replace("ul. ", ""),
        "owner": bool(x.get("isPrivateOwner")),
        "agency": ((x.get("agency") or {}).get("name") or "").strip(),
        "created": x.get("createdAtFirst") or x.get("dateCreated") or "",
        "tags": [TAGS[t["value"]] for t in (x.get("tags") or []) if isinstance(t, dict) and t.get("value") in TAGS],
    }


def _session(http_factory):
    if _SESS["s"] is None:
        _SESS["s"] = http_factory()
    return _SESS["s"]


def find(sid):
    return next((s for s in DATA["searches"] if s["id"] == sid), None)


def add(url):
    s = {"id": secrets.token_hex(4), "url": normalize(url), "title": "", "seen": [], "hidden": [],
         "items": [], "total": None, "last_check": 0, "error": "", "first": True, "created": time.time()}
    with LOCK:
        DATA["searches"].insert(0, s)
        save()
    return s


def remove(sid):
    """-> функция «вернуть» (поиск вместе с просмотренными и скрытыми) или None."""
    with LOCK:
        i = next((n for n, s in enumerate(DATA["searches"]) if s["id"] == sid), None)
        if i is None:
            return None
        gone = DATA["searches"][i]
        DATA["searches"] = [s for s in DATA["searches"] if s["id"] != sid]
        save()

    def back():
        with LOCK:
            if not find(sid):
                DATA["searches"].insert(i, gone)
                save()
    return back


def _fp(i):
    """Отпечаток квартиры: одинаковые объявления с разными номерами (дубль, перевыставление)."""
    title = re.sub(r"\W+", "", (i.get("title") or "").lower())[:60]
    try:
        area = round(float(i.get("area") or 0))
    except Exception:
        area = 0
    return f"{title}|{i.get('total') or i.get('price') or ''}|{area}|{(i.get('street') or '').lower()}"


def _dedupe(s, items):
    """Убирает дубли в выдаче: остаётся уже просмотренное объявление (или первое), фото берём у любого."""
    seen = set(s.get("seen") or [])
    keep, order = {}, []
    for i in items:
        k = _fp(i)
        j = keep.get(k)
        if j is None:
            keep[k] = i
            order.append(k)
            continue
        if i["id"] in seen and j["id"] not in seen:
            i = dict(i, img=i.get("img") or j.get("img"))
            keep[k] = i
        elif not j.get("img") and i.get("img"):
            keep[k] = dict(j, img=i["img"])
    return [keep[k] for k in order]


def check(s, http_factory, on_new=None):
    """Открывает поиск и обновляет список. Новые = которых ещё не было в «seen»."""
    s["checking"] = True
    try:
        r = _session(http_factory).get(s["url"], timeout=40)
        if r.status_code in (403, 429):
            raise RuntimeError(f"HTTP {r.status_code}")
        r.raise_for_status()
        title, items, total = parse(r.text)
        with LOCK:
            items = _dedupe(s, items)
            if not s.get("title"):
                s["title"] = title
            s["items"], s["total"], s["error"] = items, total, ""
            # снижение цены: помним цену каждого объявления
            prices, drops = s.setdefault("prices", {}), s.setdefault("drops", {})
            dropped = []
            for i in items:
                now = i.get("total") or i.get("price")
                was = prices.get(i["id"])
                if now and was and now < was - 49:
                    drops[i["id"]] = {"from": was, "to": now, "at": time.time()}
                    dropped.append(i)
                if now:
                    prices[i["id"]] = now
            if len(prices) > 3000:
                keep = {i["id"] for i in items}
                s["prices"] = {k: v for k, v in prices.items() if k in keep}
            s["drops"] = {k: v for k, v in drops.items() if time.time() - v["at"] < 14 * 86400}
            s["last_check"] = time.time()
            ids = [i["id"] for i in items]
            if s.get("first"):                      # первый раз: всё, что есть сейчас, считаем просмотренным
                s["seen"] = ids
                s["first"] = False
                fresh = []
            else:
                fresh = [i for i in ids if i not in s["seen"] and i not in s["hidden"]]
                # та же квартира, выставленная заново под новым номером, — не «новая»
                known = set(s.get("fps") or [])
                byid = {i["id"]: i for i in items}
                re_listed = [x for x in fresh if _fp(byid[x]) in known]
                if re_listed:
                    s["seen"] = (s["seen"] + re_listed)[-3000:]
                    fresh = [x for x in fresh if x not in re_listed]
            s["fps"] = list(dict.fromkeys((s.get("fps") or []) + [_fp(i) for i in items]))[-3000:]
            s["notified"] = list(set(s.get("notified") or []) | set(fresh))[-500:]
            save()
        if fresh and on_new:
            on_new(s, len(fresh))
        if dropped and ON_DROP["fn"]:
            ON_DROP["fn"](s, dropped)
        return s
    except Exception as e:
        s["error"] = str(e)[:200]
        s["last_check"] = time.time()
        raise
    finally:
        s["checking"] = False


def new_count(s):
    seen, hidden = set(s.get("seen") or []), set(s.get("hidden") or [])
    return sum(1 for i in _dedupe(s, s.get("items") or []) if i["id"] not in seen and i["id"] not in hidden)


def mark_seen(sid, ad=None):
    with LOCK:
        s = find(sid)
        if not s:
            return
        ids = [ad] if ad else [i["id"] for i in s.get("items") or []]
        s["seen"] = (list(dict.fromkeys((s.get("seen") or []) + ids)))[-3000:]
        save()


def hide(sid, ad):
    """-> функция «вернуть» или None."""
    with LOCK:
        s = find(sid)
        if not s or ad in s["hidden"]:
            return None
        s["hidden"] = (s["hidden"] + [ad])[-3000:]
        save()

    def back():
        with LOCK:
            s = find(sid)
            if s:
                s["hidden"] = [x for x in s["hidden"] if x != ad]
                save()
    return back


def summary():
    with LOCK:
        return [{"id": s["id"], "title": s.get("title") or "Otodom", "new": new_count(s), "error": s.get("error", ""),
                 "checking": bool(s.get("checking")), "last_check": s.get("last_check", 0)} for s in DATA["searches"]]


def detail(sid):
    with LOCK:
        s = find(sid)
        if not s:
            return None
        seen, hidden = set(s.get("seen") or []), set(s.get("hidden") or [])
        drops = s.get("drops") or {}
        cmp_ = COMPARE["fn"]
        items = [dict(i, new=i["id"] not in seen, drop=drops.get(i["id"]),
                      market=cmp_(i) if cmp_ else None)
                 for i in _dedupe(s, s.get("items") or []) if i["id"] not in hidden]
        return {"id": s["id"], "title": s.get("title") or "Otodom", "url": s["url"], "items": items,
                "total": s.get("total"), "last_check": s.get("last_check", 0), "error": s.get("error", ""),
                "checking": bool(s.get("checking")), "new": new_count(s)}


def loop(http_factory, on_new, log):
    time.sleep(15)
    while True:
        for s in list(DATA["searches"]):
            if time.time() - (s.get("last_check") or 0) < CHECK_EVERY - 30:
                continue
            try:
                check(s, http_factory, on_new)
            except Exception as e:
                log("search:", s.get("title"), e)
            time.sleep(3)
        time.sleep(60)
