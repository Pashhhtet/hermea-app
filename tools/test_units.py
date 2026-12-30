"""Быстрые проверки отдельных частей (без сети и без окна, меньше секунды).

    python3 tools/test_units.py   -> «UNITS OK» или список ошибок, код выхода 1
"""
import datetime as dt
import json
import re
import os
import shutil
import sys
import tempfile
import threading
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "program"))

import app_calls  # noqa: E402
import app_clients  # noqa: E402
import app_copies  # noqa: E402
import app_flats  # noqa: E402
import app_i18n  # noqa: E402
import app_match  # noqa: E402
import app_owners  # noqa: E402
import app_store  # noqa: E402
import app_svk  # noqa: E402
import app_undo  # noqa: E402
import app_browser  # noqa: E402
import hermea_fx  # noqa: E402
import hermea_tg  # noqa: E402
import quality  # noqa: E402
import app_update  # noqa: E402
import app_searches  # noqa: E402
import logos  # noqa: E402
import otodom_text  # noqa: E402
import sites  # noqa: E402

# консоль Windows (cp1252) не печатает кириллицу и польские буквы
for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

FAILS = []


def eq(name, got, want):
    if got != want:
        FAILS.append(name)
        print(f"FAIL {name}: получили {got!r}, ждали {want!r}")


# ---------------------------------------------------------------- перезвоны: даты и телефоны
WED = dt.date(2026, 11, 25)                      # среда
eq("дата: завтра", app_calls.parse_date("перезвонить завтра", WED), dt.date(2026, 11, 26))
eq("дата: в пятницу", app_calls.parse_date("в пятницу", WED), dt.date(2026, 11, 27))
eq("дата: у пʼятницю", app_calls.parse_date("у п'ятницю", WED), dt.date(2026, 11, 27))
eq("дата: w poniedziałek", app_calls.parse_date("w poniedziałek", WED), dt.date(2026, 11, 30))
eq("дата: через 3 дня", app_calls.parse_date("через 3 дня", WED), dt.date(2026, 11, 28))
eq("дата: 2.12", app_calls.parse_date("2.12", WED), dt.date(2026, 12, 2))
eq("дата: нет", app_calls.parse_date("просто заметка", WED), None)
eq("телефон +48", app_calls.norm_phone("+48 535 016 721"), "535016721")
eq("телефон красиво", app_calls.pretty_phone("0048535016721"), "535 016 721")
url, phone, _, note = app_calls.split_text("https://www.otodom.pl/pl/oferta/x-ID4D1uR 535 016 721 хочет 50%")
eq("вставка: ссылка", url, "https://www.otodom.pl/pl/oferta/x-ID4D1uR")
eq("вставка: телефон", app_calls.norm_phone(phone), "535016721")
eq("дата: za tydzień", app_calls.parse_date("za tydzień", WED), dt.date(2026, 12, 2))
eq("дата: за месяц до конца договора", app_calls.parse_date("15.02.2027", WED), dt.date(2027, 2, 15))
# перезвон из карточки собственника: повторный «через неделю» обновляет дату и дописывает заметку
_tmp_calls = tempfile.mkdtemp()
app_calls.FILE = os.path.join(_tmp_calls, "app_calls.json")
_ad = {"url": "https://www.otodom.pl/pl/oferta/x-IDtest", "street": "Korkowa"}
_c1 = app_calls.add_from(_ad, "хочет подумать")
_c2 = app_calls.add_from(_ad, "спросить, сдали ли", WED + dt.timedelta(days=7))
eq("перезвон: одна запись на квартиру", _c1["id"], _c2["id"])
eq("перезвон: дата и заметка", (_c2["remind"], _c2["note"]), ("2026-12-02", "хочет подумать\nспросить, сдали ли"))
app_calls.DATA["items"] = [x for x in app_calls.DATA["items"] if x is not _c2]
shutil.rmtree(_tmp_calls, ignore_errors=True)

# ---------------------------------------------------------------- данные: испорченный файл не теряется
_td = tempfile.mkdtemp()
_bad = os.path.join(_td, "app_clients.json")
open(_bad, "w", encoding="utf-8").write('{"clients": [{"name": "Саша"')        # оборванная запись
eq("битый файл: пустые данные вместо падения", app_store.load_json(_bad, lambda: {"clients": []}), {"clients": []})
_copies = [n for n in os.listdir(_td) if n.startswith("app_clients.broken-")]
eq("битый файл: копия отложена рядом", len(_copies), 1)
eq("битый файл: копия = оригинал", open(os.path.join(_td, _copies[0]), encoding="utf-8").read(), '{"clients": [{"name": "Саша"')
eq("битый файл: окно узнает", [b["file"] for b in app_store.BROKEN], ["app_clients.json"])
app_store.save_json(_bad, {"clients": [1]})
eq("запись атомарная, без хвостов .tmp", (app_store.load_json(_bad, dict), os.path.exists(_bad + ".tmp")), ({"clients": [1]}, False))
eq("нет файла — это не поломка", (app_store.load_json(os.path.join(_td, "nope.json"), dict), len(app_store.BROKEN)), ({}, 1))
eq("чужой формат — тоже отложен", app_store.load_json(_bad, dict, lambda d: isinstance(d.get("x"), int)), {})
# обновление оборвалось на записи: старые файлы возвращаются из _backup, новые — удаляются
_root = os.path.join(_td, "Hermea Photo")
os.makedirs(os.path.join(_root, "_program"))
app_update.init(os.path.join(_root, "_program"))
_old, _added = os.path.join(_root, "_program", "a.py"), os.path.join(_root, "_program", "b.py")
_bk = os.path.join(_td, "bk")
os.makedirs(os.path.join(_bk, "_program"))
open(os.path.join(_bk, "_program", "a.py"), "w").write("old")
open(_old, "w").write("new")
open(_added, "w").write("new")
app_update._rollback([(_old, True), (_added, False)], _bk, lambda *a: None)
eq("откат обновления", (open(_old).read(), os.path.exists(_added)), ("old", False))
app_store.BROKEN.clear()
shutil.rmtree(_td, ignore_errors=True)

# ---------------------------------------------------------------- клиенты: лента контактов
_tc = tempfile.mkdtemp()
app_clients.init(_tc)
_cl, _ = app_clients.create({"name": "Саша", "status": "search"})
_cid = _cl["id"]
_old = time.time() - 3 * 86400 - 60
_d = app_clients._load()
_d["clients"][0]["created"] = _old
app_clients._save(_d)
eq("клиент: не на связи 3 дня (с создания)", app_clients.silent_days(app_clients.get(_cid)), 3)
app_clients.contact(_cid, "note", "просто заметка")
eq("клиент: заметка — не контакт", app_clients.silent_days(app_clients.get(_cid)), 3)
app_clients.contact(_cid, "reply", "всё в силе")
eq("клиент: ответил — снова на связи", app_clients.silent_days(app_clients.get(_cid)), 0)
_c = app_clients.contact(_cid, "show", "Korkowa 35", "2099-01-15T14:30")
eq("клиент: показ — статус «Показы» и ближайший показ", (_c["status"], app_clients.next_show(_c)["when"]), ("shows", "2099-01-15T14:30"))
try:
    app_clients.contact(_cid, "show", "без даты", "")
    eq("клиент: показ без даты не записывается", False, True)
except ValueError:
    eq("клиент: показ без даты не записывается", True, True)
_was = json.dumps(app_clients.get(_cid), sort_keys=True)
_c, _back = app_clients.contact_remove(_cid, _c["log"][0]["id"])
eq("клиент: удалил показ — его больше нет", app_clients.next_show(_c), None)
_c = _back()
eq("клиент: вернул показ — карточка как была", json.dumps(app_clients.get(_cid), sort_keys=True), _was)
_c, _ = app_clients.contact_remove(_cid, _c["log"][0]["id"])
eq("клиент: второе удаление того же — возвращать нечего", app_clients.contact_remove(_cid, "нет")[1], None)
_two, _ = app_clients.create({"name": "Вторая", "status": "search"})
_back = app_clients.delete(_cid)
eq("клиент: удалён целиком", [c["id"] for c in app_clients.all_clients()], [_two["id"]])
_back()
eq("клиент: вернулся на своё место", [c["id"] for c in app_clients.all_clients()], [_cid, _two["id"]])
_c, _ = app_clients.update(_cid, {"status": "deal"})
eq("клиент: сделка — «молчит» не считается", app_clients.silent_days(_c), None)
shutil.rmtree(_tc, ignore_errors=True)

# ---------------------------------------------------------------- подбор квартир
eq("районы ru", app_match.districts_of("Мокотув, Вола"), {"mokotow", "wola"})
eq("районы центр", app_match.districts_of("центр"), {"srodmiescie"})
eq("районы Прага", app_match.districts_of("Praga"), {"praga-polnoc", "praga-poludnie"})
eq("районы без ложных", app_match.districts_of("волонтёр, любой"), set())
eq("комнаты 2-3", app_match.rooms_of("2-3 комнаты"), {"2", "3"})
eq("комнаты kawalerka", app_match.rooms_of("kawalerka"), {"1"})
eq("комнаты двушка", app_match.rooms_of("двушка"), {"2"})
eq("комнаты пусто", app_match.rooms_of(""), set())
pool = [{"id": "a", "url": "https://x/a", "total": 4300, "rooms": "2", "district": "Mokotów", "area": 45},
        {"id": "b", "url": "https://x/b", "total": 5200, "rooms": "2", "district": "Mokotów", "area": 45},
        {"id": "c", "url": "https://x/c", "total": 4300, "rooms": "2", "district": "Mokotów", "area": 45},
        {"id": "d", "url": "https://x/d", "total": 4000, "rooms": "3", "district": "Mokotów", "area": 60}]
r = app_match.match({"budget": "4500", "location": "Мокотув", "type": "2 комнаты"}, [(pool[:2], "market"), (pool[2:], "owner")])
eq("подбор: дубль одной квартиры один раз, версия собственника", [i["id"] for i in r["items"]], ["c"])
eq("комнаты: кавалерка по-русски", app_match.rooms_of("Кавалерка"), {"1"})
eq("комнаты: поле «Комнаты» важнее типа", app_match.criteria({"rooms": "2–3 кімнати", "type": "kawalerka"})["rooms"], ["2", "3"])
eq("комнаты: без поля — из типа", app_match.criteria({"type": "двушка"})["rooms"], ["2"])
eq("подбор: без запроса", app_match.match({"name": "x"}, [(pool, "market")])["empty"], "need")
eq("подбор: просмотренное не показываем",
   app_match.match({"budget": "4500", "viewed": [{"link": "https://x/c"}], "match_skip": ["a"]}, [(pool, "owner")])["total"], 1)

# ---------------------------------------------------------------- OLX
P = lambda k, v: {"key": k, "value": v}  # noqa: E731
olx = {"data": [
    {"id": 1, "url": "u1", "title": "Kawalerka Ursynów", "created_time": "2026-10-10T10:00", "pushup_time": "2026-11-24T10:00",
     "description": "Bez pośredników<br/>proszę", "promotion": {"top_ad": True}, "business": False, "user": {"id": 7, "name": "M"},
     "params": [P("price", {"value": 2399}), P("m", {"key": "32"}), P("rooms", {"key": "one"}), P("rent", {"key": "790"})],
     "location": {"district": {"name": "Ursynów"}}, "photos": [{"link": "https://i.olxcdn.com:443/v1/x/image;s={width}x{height}"}]},
    {"id": 2, "title": "Apartament", "business": False, "external_url": "https://www.otodom.pl/pl/oferta/a-ID1", "params": []},
    {"id": 3, "title": "Lokal usługowy", "business": False, "params": []},
    {"id": 4, "title": "Mieszkanie", "business": True, "params": []}]}
items = app_owners.parse_olx(olx, "2026-11-25")
eq("OLX: только квартиры частников без копий Otodom", [i["id"] for i in items], ["olx-1"])
i = items[0]
eq("OLX: цена с czynsz", (i["price"], i["rent"], i["total"], i["rooms"]), (2399, 790, 3189, "1"))
eq("OLX: фото", i["img"], "https://i.olxcdn.com/v1/x/image;s=640x480")
eq("OLX: платное поднятие", (i["pushed"], i["promoted"]), ("2026-11-24", True))
eq("OLX: «без посредников» видно", app_owners._desc_detail(i["_desc"], "2026-11-25")["neg"], True)
eq("без улицы нет отпечатка", app_owners._print({"street": "", "area": 30, "rooms": "1"}), None)

# ---------------------------------------------------------------- тексты и поиски
info = {"title": "Mieszkanie", "rooms": "2", "area": "45", "district": "Mokotów", "street": "Puławska", "price": 4000,
        "rent": 500, "floor": "3", "floors": "5", "equipment": [], "desc": ""}
t = otodom_text.title(info)
eq("заголовок Otodom ≤ 70 и без провизии", (len(t) <= 70, t.endswith("bez prowizji")), (True, True))
eq("описание Otodom: без провизии", "bez prowizji" in otodom_text.build(info).lower(), True)
_l = {k: otodom_text.build(info, "2026-12-01", k) for k in ("pl", "uk", "ru", "en")}
eq("описание Otodom: по умолчанию польский", otodom_text.build(info, "2026-12-01"), _l["pl"])
eq("описание Otodom: языки", ["bez prowizji" in _l["pl"], "без комісії" in _l["uk"], "без комиссии" in _l["ru"], "no commission" in _l["en"]], [True] * 4)
eq("описание Otodom: этаж по-нашему (3 piętro из 5 = 4-й из 6)", "4-м этаже (из 6)" in _l["ru"], True)
eq("описание Otodom: этаж по-британски", "3rd floor (5 floors)" in _l["en"], True)
s = {"seen": ["2"]}
dup = [{"id": "1", "title": "Mieszkanie 2 pok", "price": 4000, "area": 45, "street": "Puławska"},
       {"id": "2", "title": "Mieszkanie 2 pok", "price": 4000, "area": 45, "street": "Puławska"}]
eq("поиск: дубль убран, остаётся просмотренный", [x["id"] for x in app_searches._dedupe(s, dup)], ["2"])

# ---------------------------------------------------------------- «Другое агентство»: поиск логотипа
import cv2  # noqa: E402
import numpy as np  # noqa: E402

rng = np.random.default_rng(7)


def room(seed):
    """Разные «комнаты»: случайные стены, мебель, линии — у каждого фото свои."""
    r = np.random.default_rng(seed)
    im = np.full((960, 1280, 3), r.integers(150, 235, 3), np.uint8)
    for _ in range(14):
        x, y = int(r.integers(0, 1200)), int(r.integers(0, 900))
        cv2.rectangle(im, (x, y), (x + int(r.integers(60, 400)), y + int(r.integers(40, 300))),
                      tuple(int(v) for v in r.integers(30, 255, 3)), -1)
    for _ in range(10):
        cv2.line(im, tuple(int(v) for v in r.integers(0, 1280, 2)), tuple(int(v) for v in r.integers(0, 960, 2)),
                 tuple(int(v) for v in r.integers(0, 255, 3)), int(r.integers(2, 8)))
    return cv2.GaussianBlur(im, (0, 0), 1.2)


def stamp(im):
    ov = im.copy()
    cv2.circle(ov, (1040, 90), 34, (255, 255, 255), -1)
    cv2.putText(ov, "AGENCJA", (1085, 105), cv2.FONT_HERSHEY_DUPLEX, 1.1, (255, 255, 255), 3, cv2.LINE_AA)
    return cv2.addWeighted(ov, 0.6, im, 0.4, 0)


clean = [room(s) for s in range(5)]
eq("логотип: на разных фото без логотипа ничего не находим", [m is None for m in logos.find_masks(clean)], [True] * 5)
ms = logos.find_masks([stamp(i) for i in clean])
logo = np.zeros((960, 1280), np.uint8)
cv2.circle(logo, (1040, 90), 34, 255, -1)
cv2.putText(logo, "AGENCJA", (1085, 105), cv2.FONT_HERSHEY_DUPLEX, 1.1, 255, 3, cv2.LINE_AA)
m = ms[0] if ms[0] is not None else np.zeros_like(logo)
cover = float((m[logo > 0] > 0).mean())
extra = float(((m > 0) & (cv2.dilate(logo, np.ones((61, 61), np.uint8)) == 0)).mean())
eq("логотип: найден почти весь (≥ 90%)", cover >= 0.9, True)
eq("логотип: лишнего почти нет (< 0.5% фото)", extra < 0.005, True)
eq("логотип: 2 фото мало — не ищем", logos.find_masks([stamp(i) for i in clean[:2]]), [None, None])



def disc(im):
    """Тёмный круглый знак в правом нижнем углу (как Estate Place), размер — от ширины фото."""
    h, w = im.shape[:2]
    ov, r, c = im.copy(), int(0.07 * w), (int(0.9 * w), int(h - 0.11 * w))
    cv2.circle(ov, c, r, (82, 63, 58), -1, cv2.LINE_AA)
    for k in range(-r, r, max(3, r // 6)):
        cv2.line(ov, (c[0] - r // 2 + k, c[1] - r // 2), (c[0] + k, c[1]), (120, 170, 200), max(2, r // 12))
    return cv2.addWeighted(ov, 0.92, im, 0.08, 0), (c, r)


def covered(m, cr):
    if m is None:
        return 0.0
    ring = np.zeros(m.shape, np.uint8)
    cv2.circle(ring, cr[0], cr[1] + 2, 255, -1)
    return float((m[ring > 0] > 0).mean())


# основные фото горизонтальные, одно вертикальное и одно с пропорциями чуть другими (0.75 и 0.76):
# раньше на них логотип не искался, и наш знак ложился поверх чужого
mixed = [room(s) for s in range(10, 16)] + [cv2.rotate(room(30), cv2.ROTATE_90_CLOCKWISE), room(31)[:, :1262]]
st = [disc(i) for i in mixed]
ms = logos.find_masks([s[0] for s in st])
eq("логотип: круг закрыт на всех фото, и вертикальных тоже",
   [covered(m, s[1]) >= 0.97 for m, s in zip(ms, st)], [True] * len(st))
ms = logos.find_masks(mixed[:6] + [cv2.rotate(room(30), cv2.ROTATE_90_CLOCKWISE)])
eq("логотип: без логотипа и на фото другого формата ничего не стираем", [m is None for m in ms], [True] * 7)


# скриншоты с одинаковой рамкой у края: раньше маска занимала всё фото, и оно становилось серым
framed = [cv2.rectangle(cv2.copyMakeBorder(room(s)[40:-40, 40:-40], 40, 40, 40, 40, cv2.BORDER_CONSTANT, value=(20, 20, 20)),
                        (0, 0), (300, 90), (240, 240, 240), 3) for s in range(40, 44)]
eq("логотип: рамка скриншота не стирает всё фото",
   [m is None or float((m > 0).mean()) <= 0.5 for m in logos.find_masks(framed)], [True] * 4)
corner = np.zeros((100, 100), np.uint8)
corner[:20, :20] = 1
eq("логотип: пятно в углу не заливает фото", int(logos._fill_holes(corner).sum()), 400)


# ---------------------------------------------------------------- та же квартира у агентств
yy, xx = np.mgrid[0:240, 0:320]
pic = np.zeros((240, 320, 3))
pic[..., 2], pic[..., 1], pic[..., 0] = (xx * 7 + yy * 3) % 256, (xx * yy) % 256, ((xx ^ yy) * 5) % 256
# то же значение считает окно браузера, на котором подбирали порог (проверено вручную)
eq("копии: хеш фото как при подборе порога", app_copies.dhash_array(pic),
   "552c0aaaaaaaaa355555555550caaaaaaaaaaa55555555551aaaaaaaaaa9e555")
room = np.zeros((480, 640, 3), np.uint8)
rng = np.random.default_rng(1)
for _ in range(30):
    c = tuple(int(v) for v in rng.integers(0, 255, 3))
    cv2.rectangle(room, tuple(int(v) for v in rng.integers(0, 640, 2)), tuple(int(v) for v in rng.integers(0, 640, 2)), c, -1)
room = cv2.GaussianBlur(room, (9, 9), 0)
h0 = app_copies.dhash(cv2.imencode(".jpg", cv2.resize(room, (320, 240)), [cv2.IMWRITE_JPEG_QUALITY, 85])[1].tobytes())
copy = room.copy()
cv2.putText(copy, "AGENCJA", (420, 460), cv2.FONT_HERSHEY_DUPLEX, 1.2, (255, 255, 255), 2)     # копия с логотипом
h1 = app_copies.dhash(cv2.imencode(".jpg", cv2.resize(copy, (320, 240)), [cv2.IMWRITE_JPEG_QUALITY, 60])[1].tobytes())
h2 = app_copies.dhash(cv2.imencode(".jpg", cv2.resize(cv2.flip(room, 0), (320, 240)))[1].tobytes())
eq("копии: то же фото с логотипом агентства — близко", app_copies.distance(h0, h1) <= app_copies.PHOTO_MAX, True)
eq("копии: другое фото — далеко", app_copies.distance(h0, h2) > app_copies.PHOTO_MAX + 20, True)
eq("копии: улица без «ul.», номера и диакритики", app_copies.street_key("ul. Bukowińskiej 22"), "bukowinskiej")
eq("копии: та же улица в другом падеже и без имени", (app_copies.same_street("ul. Bukowińska", "Bukowińskiej 22"),
   app_copies.same_street("ul. Jana Pawła Woronicza", "Woronicza 15"), app_copies.same_street("Kolska", "Kolejowa"),
   app_copies.same_street("", "Kolska")), (True, True, False, None))
eq("копии: ссылка на маленькое фото", app_copies.small("https://x.olxcdn.com/v1/f/image;s=640x480"), "https://x.olxcdn.com/v1/f/image;s=320x240")
own = {"id": "1", "district": "Mokotów", "rooms": "3", "area": 80, "price": 6000, "street": "ul. Bukowińska", "floor": "SEVENTH"}
eq("копии: поиск Otodom с фильтрами", app_copies.otodom_url(dict(own, district="Praga-Południe")),
   "https://www.otodom.pl/pl/wyniki/wynajem/mieszkanie/mazowieckie/warszawa/warszawa/warszawa/praga--poludnie"
   "?limit=72&roomsNumber=%5BTHREE%5D&areaMin=79&areaMax=81&priceMin=5100&priceMax=6900")
eq("копии: поиск OLX среди бизнеса", "owner_type=business" in app_copies.olx_url(own) and "filter_enum_rooms%5B0%5D=three" in app_copies.olx_url(own), True)
cands = [dict(id="a", src="otodom", url="ua", agency="A", price=6200, area=80, rooms="3", street="Bukowińska 22", floor="SEVENTH", district="Mokotów"),
         dict(id="b", src="otodom", url="ub", agency="B", price=5900, area=80, rooms="3", street="Bukowińska", floor="SECOND", district="Mokotów"),
         dict(id="c", src="otodom", url="uc", agency="C", price=6000, area=80, rooms="3", street="Puławska", floor="SEVENTH", district="Mokotów"),
         dict(id="d", src="olx", url="ud", agency="Hermea Real Estate", price=6000, area=80, rooms="3", street="", floor="", district="Mokotów"),
         dict(id="e", src="olx", url="ue", agency="E", price=6000, area=80, rooms="3", street="", floor="", district="Wola")]
ph = {"a": [h2], "b": [h2], "c": [h0], "d": [h1], "e": [h0]}
got = app_copies.compare(own, cands, [h0], lambda c: ph[c["id"]])
eq("копии: улица+этаж+площадь или фото; чужая улица, другой этаж и другой район — нет",
   sorted((c["url"], c["how"], c["ours"]) for c in got), [("ua", "place", False), ("ud", "photo", True)])
a = {"why": [], "copies": {"items": got}}
eq("копии: «уже у нас» не агентство; только улица и этаж — «похоже»",
   [w for w in app_owners.score(a, "2026-11-25")[1] if w[0].startswith("agency")], [["agency_maybe", 1]])
a = {"why": [], "copies": {"items": [dict(next(c for c in got if not c["ours"]), how="photo")]}}
today = dt.date.today().isoformat()
eq("копии: проверка без фото и этажа повторяется, когда они появились",
   [app_owners._stale(x, 3) for x in ({"copies": {"checked": today, "full": True, "sites": ["otodom", "olx"]}, "imgs": ["u"]},
                                      {"copies": {"checked": today, "sites": ["otodom", "olx"]}, "imgs": ["u"]},
                                      {"copies": {"checked": today, "sites": ["otodom", "olx"]}}, {})],
   [False, True, False, True])
eq("копии: отказ сайта и старые записи без ответа сайтов — «не проверено», ищем снова",
   [app_owners._stale({"copies": c}, 3) for c in ({"checked": today}, {"checked": today, "sites": ["olx"], "error": "HTTP Error 405: "})],
   [True, True])
eq("копии: отказ отличаем от «нет связи»", [app_copies.refused(x) for x in ("HTTP Error 405: ", "HTTP 403", "timed out", "", None)],
   [True, True, False, False, False])
eq("копии: те же фото — с агентствами работает", [w for w in app_owners.score(a, "2026-11-25")[1] if w[0].startswith("agency")], [["agency", 1]])
otod = {"data": {"searchAds": {"items": [
    {"id": 5, "slug": "x-ID5", "isPrivateOwner": False, "areaInSquareMeters": 80, "roomsNumber": "THREE", "totalPrice": {"value": 6100},
     "floorNumber": "SEVENTH", "agency": {"name": "Two Steps"}, "images": [{"url": "https://i/1;s=184x138"}],
     "location": {"address": {"street": {"name": "ul. Bukowińska"}}}},
    {"id": 6, "slug": "y-ID6", "isPrivateOwner": True}]}}}
po = app_copies.parse_otodom(otod)
eq("копии: из поиска Otodom только агентства", [(c["id"], c["agency"], c["floor"], c["street"]) for c in po], [("5", "Two Steps", "SEVENTH", "Bukowińska")])
ol = app_copies.parse_olx({"data": [
    {"id": 9, "url": "u9", "params": [P("price", {"value": 6000}), P("m", {"key": "80"}), P("rooms", {"key": "three"})],
     "location": {"district": {"name": "Mokotów"}}, "user": {"name": "Biuro"}, "photos": [{"link": "https://i/{width}x{height}"}]},
    {"id": 10, "external_url": "https://www.otodom.pl/pl/oferta/z-ID1"}]})
eq("копии: из OLX без копий Otodom", [(c["id"], c["price"], c["area"], c["rooms"]) for c in ol], [("olx-9", 6000, 80, "3")])

# ---------------------------------------------------------------- adresowo.pl (сокращённая копия живой страницы)
ADR = "https://adresowo.pl/o/mieszkanie-wynajem-warszawa-marysin-wawerski-ul-korkowa-2-pokojowe-u6q5g0"
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures", "adresowo_korkowa.html"), encoding="utf-8") as f:
    ad = sites.parser_for(ADR)(f.read(), ADR)
eq("adresowo: поля", {k: ad[k] for k in ("site", "id", "rooms", "area", "district", "sub", "street", "price", "rent",
                                         "deposit", "floor", "floors", "free_from", "watermark")},
   {"site": "adresowo", "id": "u6q5g0", "rooms": "2", "area": "38", "district": "Wawer", "sub": "Marysin Wawerski",
    "street": "ul. Korkowa", "price": 2800, "rent": 830, "deposit": 3000, "floor": "2", "floors": "3",
    "free_from": "2026-12-01", "watermark": None})
eq("adresowo: фото из галереи", [im["url"].split("/")[-1][:13] for im in ad["images"]],
   ["425e84_8372_x", "425e84_8362_x", "425e84_f59b_x", "425e84_45b8_x"])
eq("adresowo: удобства", sorted(ad["flags"]),
   ["balcony", "dishwasher", "furniture", "pets", "security", "washing_machine"])
eq("adresowo: оснащение для текста Otodom", ad["equipment"], ["dishwasher", "fridge", "oven", "stove", "tv", "washing_machine"])
eq("adresowo: район из польских escape-кодов", sites._js_str('re.geo.district = "\\u015ar\\u00f3dmie\\u015bcie";', "re.geo.district"),
   "Śródmieście")

# ---------------------------------------------------------------- переводы сервера
for k, v in app_i18n.MSG.items():
    if set(v) != {"ru", "uk", "pl"} or not all(v.values()):
        FAILS.append("перевод " + k)
        print("FAIL перевод", k, sorted(v))

# ---- профиль Chrome для ссылок: список из «Local State» и команда открытия
_ls = os.path.join(tempfile.mkdtemp(), "Local State")
with open(_ls, "w", encoding="utf-8") as _f:
    json.dump({"profile": {"info_cache": {"Default": {"name": "Павел", "user_name": "one@example.com"},
                                          "Profile 2": {"name": "Pavel", "user_name": "two@example.com"}}}}, _f)
eq("chrome: профили читаются", [p["dir"] for p in app_browser.profiles(_ls)], ["Profile 2", "Default"])
eq("chrome: битый файл — пустой список", app_browser.profiles(_ls + "-нет"), [])
if sys.platform == "darwin":
    _exe = app_browser.chrome_exe()
    if _exe:   # без «open -na»: тот уже открытый Chrome не плодит новые окна
        eq("chrome: ссылка в нужный профиль", app_browser.command("https://x.pl", "Profile 2"),
           [_exe, "--profile-directory=Profile 2", "https://x.pl"])
    else:
        eq("chrome: ссылка в нужный профиль", app_browser.command("https://x.pl", "Profile 2"),
           ["open", "-na", "Google Chrome", "--args", "--profile-directory=Profile 2", "https://x.pl"])

# ---- баланс белого: белые стены не желтеют, жёлтый оттенок от ламп убирается
def _wall_b(img):
    lab = quality.lab_f(np.clip(img, 0, 255).astype(np.float32))
    L = lab[..., 0]
    m = (L >= np.percentile(L, 70)) & (L < 250)
    return float(np.median(lab[..., 2][m] - 128))


_rng = np.random.default_rng(7)
_room = np.full((600, 900, 3), 120, np.float32)
for _ in range(12):                                             # «мебель» разных цветов на левой половине
    x, y = int(_rng.integers(0, 380)), int(_rng.integers(0, 540))
    _room[y:y + 60, x:x + 70] = _rng.integers(30, 220, 3)
_wall = np.zeros_like(_room); _wall[:] = (226, 226, 226)        # нейтральная белая стена на полкадра
_room[:, 450:] = _wall[:, 450:]
eq("баланс: белое фото не желтеет", abs(_wall_b(hermea_fx.enhance(_room)) - _wall_b(_room)) < 1.5, True)
_lab = quality.lab_f(_room); _lab[..., 2] += 9
_yel = np.clip(quality.bgr_f(_lab), 0, 255)
eq("баланс: жёлтое фото становится белее", _wall_b(hermea_fx.enhance(_yel)) < _wall_b(_yel) - 4, True)

# ---- горизонт: наклон 2.5° исправляется полностью, а не на треть (раньше мешал лимит обрезки)
_g = np.full((900, 1200, 3), 200, np.uint8)
for _x in range(120, 1200, 140):
    cv2.line(_g, (_x, 0), (_x, 899), (60, 60, 60), 5)
cv2.rectangle(_g, (300, 300), (700, 650), (120, 90, 60), -1)
_t = cv2.warpAffine(_g, cv2.getRotationMatrix2D((600, 450), 2.5, 1.0), (1200, 900), borderMode=cv2.BORDER_REPLICATE)
_how = quality.straighten(_t, verbose=True)[1]
_m = re.search(r"поворот ([+-][\d.]+)°", _how)
eq("горизонт: наклон 2.5° выровнен полностью", bool(_m) and abs(abs(float(_m.group(1))) - 2.5) < 0.4, True)

# ---- недосвеченная комната: стены становятся светлее, нормальное фото не меняется вовсе
def _dim(k):
    room = np.full((600, 900, 3), 225 * k, np.float32)          # нейтральные стены и потолок
    room[380:, :420] = (60 * k, 80 * k, 110 * k)                # мебель
    room[430:560, 500:760] = (120 * k, 100 * k, 90 * k)
    return np.clip(room, 0, 255).astype(np.uint8)


_dark, _k = hermea_fx.lift_dark(_dim(.42))
eq("свет: тёмная комната осветлена", _k > 0 and _dark[:200].mean() > _dim(.42)[:200].mean() * 1.3, True)
_norm, _k = hermea_fx.lift_dark(_dim(1.0))
eq("свет: нормальное фото не тронуто", (_k, bool(np.array_equal(_norm, _dim(1.0)))), (0, True))

# ---- Telegram: альбомы по 10, последний не остаётся из одного фото; оборвалось — продолжаем с того же места
eq("альбомы", [[len(a) for a in hermea_tg._albums(list(range(n)))] for n in (1, 6, 10, 11, 18, 21)],
   [[1], [6], [10], [9, 2], [10, 8], [10, 9, 2]])
_fl = os.path.join(tempfile.mkdtemp(), "Kvartira")
os.makedirs(os.path.join(_fl, "hermea"))
for _i in range(12):
    open(os.path.join(_fl, "hermea", f"p{_i + 1}_hermea.jpg"), "wb").write(b"%d" % (_i + 1))
open(os.path.join(_fl, "opis.txt"), "w", encoding="utf-8").write("Описание\n---\nхвост\n")
_sent, _fail, _call = [], [2], hermea_tg.tg_call


def _tg(token, method, fields=None, files=None):
    if len(_sent) + 1 == _fail[0]:
        _fail[0] = 0
        raise RuntimeError("нет связи")
    _sent.append([b.decode() for _, b in (files or {}).values()])


hermea_tg.tg_call = _tg
try:
    hermea_tg.tg_send("t", "1", _fl, every=True)
    eq("Telegram: обрыв виден", False, True)
except RuntimeError:
    pass
hermea_tg.tg_send("t", "1", _fl, every=True)
eq("Telegram: после обрыва фото не повторяются", _sent, [[str(i) for i in range(1, 11)], ["11", "12"]])
_sent.clear()
hermea_tg.tg_send("t", "1", _fl)
eq("Telegram: по умолчанию первые 10", _sent, [[str(i) for i in range(1, 11)]])
hermea_tg.tg_call = _call

# ---- порядок фото: имена файлов под порядок, убранные рядом, всё можно вернуть
app_flats.KV = os.path.realpath(tempfile.mkdtemp())
_fl = os.path.join(app_flats.KV, "Flat")
for _d in ("hermea", "oryginal"):
    os.makedirs(os.path.join(_fl, _d))
for _i in range(1, 5):
    open(os.path.join(_fl, "hermea", f"p{_i}_hermea.jpg"), "wb").write(b"foto%d" % _i)
    open(os.path.join(_fl, "oryginal", f"0{_i}.webp"), "wb").write(b"o")
app_flats.write_meta(_fl, photos={f"p{i}_hermea.jpg": f"0{i}.webp" for i in range(1, 5)})


def _files():
    return [open(os.path.join(_fl, p), "rb").read().decode()[-1] for p in app_flats.flat_photos(_fl)]


_was = app_flats.photos_set("Flat", ["03.webp", "01.webp", "02.webp", "04.webp"])
eq("фото: обложка и порядок", (_files(), _was[0]), (["3", "1", "2", "4"], "01.webp"))
app_flats.photos_set("Flat", ["03.webp", "02.webp", "04.webp"])
_det = app_flats.flat_detail("Flat")
eq("фото: убранное лежит отдельно", (_files(), [p["id"] for p in _det["removed"]]), (["3", "2", "4"], ["01.webp"]))
eq("фото: «до/после» идёт за своим оригиналом", [p["orig"] for p in _det["photos"]],
   ["Flat/oryginal/03.webp", "Flat/oryginal/02.webp", "Flat/oryginal/04.webp"])
app_flats.photos_set("Flat", _was)
eq("фото: вернули всё", (_files(), os.path.exists(os.path.join(_fl, app_flats.ASIDE))), (["1", "2", "3", "4"], False))
for _bad in ([], ["01.webp", "01.webp"], ["чужое"]):
    try:
        app_flats.photos_set("Flat", _bad)
        eq(f"фото: неверный порядок {_bad} отклонён", False, True)
    except ValueError:
        pass
eq("фото: после отказов всё на месте", _files(), ["1", "2", "3", "4"])
_held = open(os.path.join(_fl, "hermea", "p2_hermea.jpg"), "rb")       # на Windows занятый файл не переименовать
threading.Timer(0.4, _held.close).start()
app_flats.photos_set("Flat", _was[::-1])
eq("фото: файл ненадолго занят — порядок всё равно меняется", _files(), ["4", "3", "2", "1"])

# ---- «Вернуть», перезвоны, СВК и цели
_log = []
_id = app_undo.add(lambda: "вернул", lambda: _log.append("забыл"))
eq("вернуть: один раз", app_undo.run(_id), "вернул")
try:
    app_undo.run(_id)
    eq("вернуть: второй раз нельзя", False, True)
except KeyError:
    pass
app_undo.add(lambda: None, lambda: _log.append("забыл"))
app_undo.sweep(everything=True)
eq("вернуть: при закрытии отложенное стирается", _log, ["забыл"])
_tc = tempfile.mkdtemp()
app_calls.init(_tc)
app_calls.DATA["items"] = [{"id": "a", "img": {"url": "https://x/1.jpg", "plan": False}, "status": "open"}, {"id": "b", "status": "open"}]
eq("перезвон: фото старых записей", [x["img"] for x in app_calls.public()["items"]], ["https://x/1.jpg", ""])
_back = app_calls.delete("a")
eq("перезвон: удалён", [x["id"] for x in app_calls.DATA["items"]], ["b"])
_back()
eq("перезвон: вернулся на место", [x["id"] for x in app_calls.DATA["items"]], ["a", "b"])
app_svk.init(_tc)
_day = dt.date.today().isoformat()
for _m in ("duty", "leads", "ads", "base"):
    app_svk.apply({"op": "add", "date": _day, "m": _m, "d": 1})
eq("цели: те же цифры, что в СВК", app_svk.goals(_day), {"pub": 1, "own": 0, "leads": 2, "shows": 0, "base": 1})
_v, _back = app_svk.undo_event(_day, app_svk.get(_day, _day)["days"][0]["log"][0]["id"])
eq("СВК: запись удалена", _v["v"]["duty"], 0)
eq("СВК: запись вернулась первой", _back()["log"][0]["m"], "duty")
app_svk.apply({"op": "add", "date": _day, "m": "leads", "d": -1})
eq("цели: «−» убирает последний лид", app_svk.goals(_day)["leads"], 1)
shutil.rmtree(_tc, ignore_errors=True)

print("UNITS OK" if not FAILS else f"UNITS: ошибок {len(FAILS)}")
sys.exit(1 if FAILS else 0)
