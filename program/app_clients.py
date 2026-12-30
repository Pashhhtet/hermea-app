"""Клиенты-наниматели: карточки, просмотренные объекты, связь со СВК.

Хранится только на этом компьютере: _program/app_clients.json (личные данные — паспорт, PESEL —
никогда не уходят в репозиторий обновлений). Совместимо с Python 3.9.
"""
import datetime as dt
import os
import secrets
import threading
import time

import app_store

FILE = None
LOCK = threading.RLock()
TEXT = ("name", "phone", "email", "address", "id_doc", "pesel", "lang", "source", "package", "status",
        "type", "rooms", "location", "area", "parking", "budget", "residents", "children", "pets", "move_in", "term",
        "income", "okazjonalny", "must", "not_considered", "extra", "notes", "lost_reason", "commission")
LONG = ("must", "not_considered", "extra", "notes", "lost_reason")    # свободный текст
MAX, MAX_LONG = 400, 5000      # те же числа в окне (clients.js, F_MAX): лишнее видно сразу, а не пропадает при записи
STATUSES = ("new", "search", "shows", "contract", "deal", "lost")
ACTIVE = ("new", "search", "shows", "contract")          # с ними надо быть на связи
# лента контактов: sent — написал/отправил варианты, reply — клиент ответил, call — созвонились,
# show — показ назначен (when = «ГГГГ-ММ-ДДTЧЧ:ММ»), note — просто заметка (не считается контактом)
LOG_KINDS = ("sent", "reply", "call", "show", "note")
LOG_MAX = 300


def init(prog_dir):
    global FILE
    FILE = os.path.join(prog_dir, "app_clients.json")


def _load():
    return app_store.load_json(FILE, lambda: {"clients": []},
                               lambda d: isinstance(d, dict) and isinstance(d.get("clients"), list))


def _save(d):
    app_store.save_json(FILE, d, indent=1)


def _clean(body):
    out = {}
    for k in TEXT:
        if k in body:
            v = body[k]
            out[k] = (str(v).strip()[:MAX_LONG if k in LONG else MAX] if v is not None else "")
    if out.get("status") and out["status"] not in STATUSES:
        out.pop("status")
    if "package" in out and out["package"] not in ("", "SMART", "COMFORT"):
        out["package"] = ""
    return out


def silent_days(c, now=None):
    """Сколько полных дней не было связи с клиентом (написал, ответил, созвонились, показ). None — не активный."""
    if c.get("status", "new") not in ACTIVE:
        return None
    base = c.get("last_contact") or c.get("created") or 0
    return max(0, int(((now or time.time()) - base) // 86400)) if base else None


def next_show(c, now_iso=None):
    """Ближайший будущий показ из ленты: {"when", "text"} или None."""
    now_iso = now_iso or dt.datetime.now().strftime("%Y-%m-%dT%H:%M")
    shows = [e for e in c.get("log") or [] if e.get("kind") == "show" and (e.get("when") or "") >= now_iso[:10]]
    shows.sort(key=lambda e: e["when"])
    return {"when": shows[0]["when"], "text": shows[0].get("text", "")} if shows else None


def summary():
    with LOCK:
        d = _load()
    out = []
    now = time.time()
    for c in d["clients"]:
        out.append({k: c.get(k, "") for k in ("id", "name", "phone", "status", "package", "budget", "location",
                                               "source", "created", "updated", "lang")}
                   | {"viewed": len(c.get("viewed") or []), "contract_at": c.get("contract_at"),
                      "silent": silent_days(c, now), "next_show": next_show(c)})
    out.sort(key=lambda c: (c["status"] in ("deal", "lost"), -(c.get("updated") or 0)))
    return out


def get(cid):
    with LOCK:
        for c in _load()["clients"]:
            if c.get("id") == cid:
                return c
    return None


def create(body):
    """-> (клиент, события для СВК)"""
    with LOCK:
        d = _load()
        c = {"id": secrets.token_hex(5), "created": time.time(), "updated": time.time(), "status": "new",
             "lang": "ua", "source": "direct", "viewed": []}
        c.update(_clean(body))
        d["clients"].append(c)
        _save(d)
    ev = [{"op": "add", "m": c["source"] if c.get("source") in ("direct", "agents", "duty") else "direct", "d": 1,
           "note": c.get("name") or ""}]
    return c, ev


def update(cid, body):
    with LOCK:
        d = _load()
        for c in d["clients"]:
            if c.get("id") == cid:
                before = c.get("status")
                c.update(_clean(body))
                c["updated"] = time.time()
                _save(d)
                ev = []
                if c.get("status") == "lost" and before != "lost":
                    ev.append({"op": "add", "m": "lost", "d": 1,
                               "note": ", ".join(x for x in (c.get("name"), c.get("lost_reason")) if x)})
                if c.get("status") == "deal" and before != "deal":
                    ev.append({"op": "add", "m": "main", "d": 1, "note": c.get("name") or ""})
                return c, ev
    raise KeyError(cid)


def _put_back(cid, key, i, item, **was):
    """Вернуть запись item в список key карточки клиента на место i; was — поля карточки, какими они были."""
    with LOCK:
        d = _load()
        for c in d["clients"]:
            if c.get("id") == cid:
                lst = c.setdefault(key, [])
                if not any(x.get("id") == item.get("id") for x in lst):
                    lst.insert(i, item)
                    c.update(was)
                    _save(d)
                return c
    raise KeyError(cid)


def delete(cid):
    """-> функция «вернуть» (карточка целиком, на то же место) или None."""
    with LOCK:
        d = _load()
        i = next((n for n, c in enumerate(d["clients"]) if c.get("id") == cid), None)
        if i is None:
            return None
        gone = d["clients"].pop(i)
        _save(d)

    def back():
        with LOCK:
            d = _load()
            if not any(c.get("id") == cid for c in d["clients"]):
                d["clients"].insert(i, gone)
                _save(d)
            return gone
    return back


def viewed_remove(cid, oid):
    """-> (клиент, функция «вернуть»)"""
    with LOCK:
        d = _load()
        for c in d["clients"]:
            if c.get("id") == cid:
                lst = c.get("viewed") or []
                i = next((n for n, o in enumerate(lst) if o.get("id") == oid), None)
                if i is None:
                    return c, None
                o = lst.pop(i)
                c["updated"] = time.time()
                _save(d)
                return c, lambda: _put_back(cid, "viewed", i, o)
    raise KeyError(cid)


def viewed(cid, body):
    """Добавить просмотренный объект. Новый просмотр = «показ проведён» в СВК."""
    with LOCK:
        d = _load()
        for c in d["clients"]:
            if c.get("id") != cid:
                continue
            o = {"id": secrets.token_hex(4),
                 "date": str(body.get("date") or dt.date.today().strftime("%d.%m.%Y"))[:20],
                 "address": str(body.get("address") or "")[:160], "rooms": str(body.get("rooms") or "")[:4],
                 "rent": str(body.get("rent") or "")[:10], "admin": str(body.get("admin") or "")[:10],
                 "link": str(body.get("link") or "")[:1000]}
            c.setdefault("viewed", []).append(o)
            if c.get("status") in ("new", "search"):
                c["status"] = "shows"
            c["updated"] = time.time()
            _save(d)
            return c, [{"op": "add", "m": "shows", "d": 1, "note": f"{c.get('name', '')}: {o['address']}".strip(": ")}]
    raise KeyError(cid)


def mark_contract(cid):
    """Договор сформирован. Первый раз — «договор клиент–агентство» в СВК."""
    with LOCK:
        d = _load()
        for c in d["clients"]:
            if c.get("id") == cid:
                first = not c.get("contract_at")
                c["contract_at"] = c.get("contract_at") or time.time()
                if c.get("status") in ("new", "search", "shows"):
                    c["status"] = "contract"
                c["updated"] = time.time()
                _save(d)
                return c, ([{"op": "add", "m": "coop", "d": 1, "note": c.get("name") or ""}] if first else [])
    raise KeyError(cid)


def contact(cid, kind, text="", when=""):
    """Запись в ленту контактов клиента. Всё, кроме заметки, обновляет «последний контакт»."""
    if kind not in LOG_KINDS:
        raise ValueError("kind")
    with LOCK:
        d = _load()
        for c in d["clients"]:
            if c.get("id") != cid:
                continue
            e = {"id": secrets.token_hex(4), "at": time.time(), "kind": kind, "text": str(text or "").strip()[:300]}
            if kind == "show":
                w = str(when or "").strip()[:16]
                try:
                    dt.datetime.strptime(w[:10], "%Y-%m-%d")
                except ValueError:
                    raise ValueError("when") from None
                e["when"] = w
            c["log"] = ([e] + (c.get("log") or []))[:LOG_MAX]
            if kind != "note":
                c["last_contact"] = e["at"]
            if kind == "show" and c.get("status") in ("new", "search"):
                c["status"] = "shows"
            c["updated"] = time.time()
            _save(d)
            return c
    raise KeyError(cid)


def contact_remove(cid, eid):
    """-> (клиент, функция «вернуть»)"""
    with LOCK:
        d = _load()
        for c in d["clients"]:
            if c.get("id") == cid:
                lst, was = c.get("log") or [], c.get("last_contact")
                i = next((n for n, e in enumerate(lst) if e.get("id") == eid), None)
                if i is None:
                    return c, None
                e = lst.pop(i)
                kept = [x["at"] for x in lst if x.get("kind") != "note"]
                c["last_contact"] = max(kept) if kept else None
                _save(d)
                return c, lambda: _put_back(cid, "log", i, e, last_contact=was)
    raise KeyError(cid)


def today_counts(day_iso=None):
    """Для счётчика на вкладке «Сегодня»: (показы сегодня, клиенты без связи 2+ дня)."""
    day_iso = day_iso or dt.date.today().isoformat()
    now = time.time()
    with LOCK:
        cl = _load()["clients"]
    shows = sum(1 for c in cl if c.get("status") not in ("deal", "lost")
                for e in c.get("log") or [] if e.get("kind") == "show" and (e.get("when") or "")[:10] == day_iso)
    silent = sum(1 for c in cl if (silent_days(c, now) or 0) >= 2)
    return shows, silent


def all_clients():
    with LOCK:
        return list(_load()["clients"])


def match_mark(cid, seen=None, skip=None):
    """Подбор: отметить показанные варианты (seen) или убрать неподходящий (skip)."""
    with LOCK:
        d = _load()
        for c in d["clients"]:
            if c.get("id") != cid:
                continue
            if seen:
                c["match_seen"] = list(dict.fromkeys((c.get("match_seen") or []) + [str(x) for x in seen]))[-1500:]
            if skip:
                c["match_skip"] = list(dict.fromkeys((c.get("match_skip") or []) + [str(skip)]))[-1500:]
            _save(d)
            return c
    raise KeyError(cid)


def match_unskip(cid, ad):
    with LOCK:
        d = _load()
        for c in d["clients"]:
            if c.get("id") == cid:
                c["match_skip"] = [x for x in c.get("match_skip") or [] if x != str(ad)]
                _save(d)
