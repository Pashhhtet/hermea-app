"""Длинное объявление для Otodom/OLX — для квартир «без комиссии». По умолчанию на польском;
lang="uk" | "ru" | "en" — тот же текст на другом языке (выбор «Язык описания» во вкладке фото).

Текст собирается из фактов объявления (комнаты, метраж, этаж, оснащение, цены). Формулировки
чередуются от квартиры к квартире, чтобы объявления не были одинаковыми и не повторяли текст
собственника. Ничего не придумываем: чего нет в данных — того нет и в тексте.
"""
import datetime as dt
import hashlib
import re

ROOMS = {"1": "kawalerka", "2": "2-pokojowe mieszkanie", "3": "3-pokojowe mieszkanie",
         "4": "4-pokojowe mieszkanie", "5": "5-pokojowe mieszkanie"}
ROOMS_SHORT = {"1": "Kawalerka", "2": "2 pokoje", "3": "3 pokoje", "4": "4 pokoje", "5": "5 pokoi"}


def _pick(seed, options, k=0):
    h = int(hashlib.md5(f"{seed}:{k}".encode()).hexdigest(), 16)
    return options[h % len(options)]


def _zl(v):
    return f"{int(v):,}".replace(",", " ") + " zł"


def _floor(f, n):
    if not f:
        return ""
    if f in ("ground_floor", "floor_0"):
        return "na parterze"
    m = re.search(r"(\d+)", str(f))
    if not m:
        return ""
    s = f"na {m.group(1)}. piętrze"
    if n and str(n).isdigit():
        s += f" (z {n})" if str(n) != m.group(1) else " (ostatnim)"
    return s


def _area(a):
    try:
        x = float(str(a).replace(",", "."))
        return (f"{x:.0f}" if x == int(x) else f"{x:.1f}".replace(".", ",")) + " m²"
    except Exception:
        return ""


def title(i):
    r = ROOMS_SHORT.get(str(i.get("rooms") or ""), "Mieszkanie")
    f = set(i.get("flags") or [])
    extra = "z balkonem" if "balcony" in f else "z tarasem" if "terrace" in f else "z ogródkiem" if "garden" in f \
        else "z garażem" if "garage" in f else "z klimatyzacją" if "air_conditioning" in f else ""
    place = i.get("sub") or i.get("district") or i.get("city") or ""
    parts = [r, _area(i.get("area")), extra]
    t = " ".join(p for p in parts if p)
    if place:
        t += f", {place}"
    full = f"{t}, bez prowizji"
    if len(full) > 70:
        full = f"{r} {_area(i.get('area'))}, {place}, bez prowizji".strip()
    return full[:70]


def build(i, today=None, lang="pl"):
    today = today or dt.date.today().isoformat()
    if lang in _T:
        return _build_t(i, lang, today)
    seed = i.get("id") or i.get("title") or "x"
    f = set(i.get("flags") or [])
    eq = set(i.get("equipment") or [])
    rooms = str(i.get("rooms") or "")
    kind = ROOMS.get(rooms, "mieszkanie")
    area = _area(i.get("area"))
    district, sub, street = i.get("district") or "", i.get("sub") or "", i.get("street") or ""
    where = district + (f" ({sub})" if sub and sub != district else "")
    desc = (i.get("desc") or "").lower()

    adj = _pick(seed, ["przytulne", "zadbane", "jasne", "funkcjonalne", "komfortowe"])
    if rooms == "1":
        adj = {"przytulne": "przytulna", "zadbane": "zadbana", "jasne": "jasna",
               "funkcjonalne": "funkcjonalna", "komfortowe": "komfortowa"}[adj]
    lead = _pick(seed, ["Do wynajęcia", "Oferujemy do wynajęcia", "Na wynajem czeka"], 1)
    s1 = f"{lead} {adj} {kind}" + (f" o powierzchni {area}" if area else "")
    if where:
        s1 += f" w dzielnicy {where}"
    if street:
        s1 += f", przy {street if street.lower().startswith(('ul.', 'al.', 'pl.')) else 'ul. ' + street}"
    s1 += "."
    fl = _floor(i.get("floor"), i.get("floors"))
    by = str(i.get("build_year") or "")
    by = by if by.isdigit() and int(by) >= 1990 else ""
    lift = "lift" in f
    if fl:
        s2 = f"Mieszkanie znajduje się {fl}" + (f" w budynku z {by} roku" if by else "") + (" z windą" if lift else "") + "."
    elif by:
        s2 = f"Budynek z {by} roku" + (", z windą" if lift else "") + "."
    else:
        s2 = "W budynku jest winda." if lift else ""
    if "security" in f:
        s2 += (" " if s2 else "") + _pick(seed, ["Osiedle jest zamknięte i monitorowane.",
                                                  "Budynek jest monitorowany, a teren zamknięty."], 2)

    items = []
    if "furniture" in f:
        items.append("pełne umeblowanie")
    kit = [n for k, n in [("stove", "kuchenka"), ("oven", "piekarnik"), ("fridge", "lodówka"),
                          ("dishwasher", "zmywarka")] if k in eq or (k == "dishwasher" and "dishwasher" in f)]
    if kit:
        items.append("kuchnia wyposażona: " + ", ".join(kit))
    if "washing_machine" in f:
        items.append("pralka")
    if "tv" in eq:
        items.append("telewizor")
    if "air_conditioning" in f:
        items.append(_pick(seed, ["klimatyzacja, która daje komfort w upalne dni", "klimatyzacja"], 3))
    if "balcony" in f:
        items.append("balkon")
    if "terrace" in f:
        items.append("taras")
    if "garden" in f:
        items.append("ogródek")
    if "garage" in f:
        items.append("miejsce parkingowe w garażu")
    if {"internet", "cable-television"} & eq or "internet" in desc:
        items.append("internet")

    near = []
    if "metro" in desc:
        near.append("stacja metra")
    if re.search(r"tramwaj|autobus|przystan|komunikacj", desc):
        near.append("przystanki komunikacji miejskiej")
    if re.search(r"\bpark|las\b|lasu|zieleń|zielon", desc):
        near.append("tereny zielone")
    if re.search(r"sklep|biedronk|lidl|żabk|galeri|centrum handlow", desc):
        near.append("sklepy")
    if re.search(r"szkoł|przedszkol", desc):
        near.append("szkoły i przedszkola")
    loc = ""
    if near:
        loc = _pick(seed, ["W pobliżu: ", "W okolicy znajdziesz: ", "Blisko: "], 4) + ", ".join(near) + "."

    cond = []
    if i.get("price"):
        c = f"najem: {_zl(i['price'])}"
        if i.get("rent"):
            c += f" + czynsz administracyjny {_zl(i['rent'])}"
        cond.append(c)
    if i.get("deposit"):
        cond.append(f"kaucja: {_zl(i['deposit'])}")
    ff = i.get("free_from") or ""
    cond.append(f"dostępne od {dt.date.fromisoformat(ff).strftime('%d.%m.%Y')}" if ff and ff > today else "dostępne od zaraz")
    if "pets" in f:
        cond.append("zwierzęta akceptowane")
    cond.append("dla najemcy bez prowizji, wynagrodzenie agencji pokrywa właściciel")

    out = [title(i), "", s1]
    if s2:
        out.append(s2)
    if items:
        out += ["", _pick(seed, ["W mieszkaniu:", "Co oferuje mieszkanie:", "Wyposażenie i udogodnienia:"], 5)]
        out += [f"• {x}" for x in items]
    if loc:
        out += ["", loc]
    out += ["", "Warunki:"] + [f"• {x}" for x in cond]
    out += ["", _pick(seed, ["Zapraszam na prezentację! Chętnie odpowiem na pytania i umówię dogodny termin.",
                             "Zapraszam na oglądanie, termin dopasuję do Państwa.",
                             "Chętnie pokażę mieszkanie, zapraszam do kontaktu!"], 6)]
    return "\n".join(out) + "\n"


# ---------------------------------------------------------------- другие языки (выбор «Язык описания» во вкладке фото)
LANGS = ("pl", "uk", "ru", "en")
_T = {
    "uk": {"rooms": {"1": "квартира-студія", "2": "2-кімнатна квартира", "3": "3-кімнатна квартира", "4": "4-кімнатна квартира", "5": "5-кімнатна квартира"},
           "rooms_short": {"1": "Студія", "2": "2 кімнати", "3": "3 кімнати", "4": "4 кімнати", "5": "5 кімнат"}, "flat": "Квартира",
           "adj": ["затишна", "доглянута", "світла", "функціональна", "комфортна"],
           "lead": ["В оренду", "Пропонуємо в оренду", "Чекає на орендаря"], "area": " площею {a}", "where": " у районі {w}", "street": ", вул. {s}",
           "ground": "на першому поверсі", "floor": "на {n} поверсі", "of": " (з {n})", "top": " (останньому)",
           "s2": "Квартира розташована {fl}", "by": " у будинку {y} року", "lift": " з ліфтом", "by_only": "Будинок {y} року", "lift_only": "У будинку є ліфт.",
           "sec": ["Комплекс закритий і під відеоспостереженням.", "Будинок під відеоспостереженням, територія закрита."],
           "furn": "повністю мебльована", "kit": "обладнана кухня: ", "k": {"stove": "плита", "oven": "духовка", "fridge": "холодильник", "dishwasher": "посудомийна машина"},
           "wash": "пральна машина", "tv": "телевізор", "ac": ["кондиціонер, з яким комфортно в спеку", "кондиціонер"], "balcony": "балкон", "terrace": "тераса",
           "garden": "садок", "garage": "паркомісце в гаражі", "internet": "інтернет",
           "near": {"metro": "станція метро", "tram": "зупинки громадського транспорту", "green": "зелені зони", "shops": "магазини", "school": "школи й садочки"},
           "near_lead": ["Поруч: ", "Неподалік: ", "Близько: "], "price": "оренда: {p}", "rent": " + адміністративний платіж {r}", "deposit": "застава: {d}",
           "from": "вільна з {d}", "now": "вільна одразу", "pets": "можна з тваринами", "fee": "для орендаря без комісії, винагороду агентства сплачує власник",
           "items": ["У квартирі:", "Що пропонує квартира:", "Оснащення та зручності:"], "terms": "Умови:",
           "end": ["Запрошую на перегляд! Охоче відповім на питання і підберу зручний час.", "Запрошую на перегляд, час підлаштую під вас.", "Охоче покажу квартиру, пишіть!"],
           "no_fee": "без комісії", "extra": {"balcony": "з балконом", "terrace": "з терасою", "garden": "із садком", "garage": "з гаражем", "air_conditioning": "з кондиціонером"}},
    "ru": {"rooms": {"1": "квартира-студия", "2": "2-комнатная квартира", "3": "3-комнатная квартира", "4": "4-комнатная квартира", "5": "5-комнатная квартира"},
           "rooms_short": {"1": "Студия", "2": "2 комнаты", "3": "3 комнаты", "4": "4 комнаты", "5": "5 комнат"}, "flat": "Квартира",
           "adj": ["уютная", "ухоженная", "светлая", "функциональная", "комфортная"],
           "lead": ["Сдаётся", "Предлагаем в аренду", "Ждёт арендатора"], "area": " площадью {a}", "where": " в районе {w}", "street": ", ул. {s}",
           "ground": "на первом этаже", "floor": "на {n} этаже", "of": " (из {n})", "top": " (последнем)",
           "s2": "Квартира находится {fl}", "by": " в доме {y} года", "lift": " с лифтом", "by_only": "Дом {y} года", "lift_only": "В доме есть лифт.",
           "sec": ["Комплекс закрытый, с видеонаблюдением.", "Дом под видеонаблюдением, территория закрыта."],
           "furn": "полностью меблирована", "kit": "оборудованная кухня: ", "k": {"stove": "плита", "oven": "духовка", "fridge": "холодильник", "dishwasher": "посудомоечная машина"},
           "wash": "стиральная машина", "tv": "телевизор", "ac": ["кондиционер, с которым комфортно в жару", "кондиционер"], "balcony": "балкон", "terrace": "терраса",
           "garden": "садик", "garage": "паркоместо в гараже", "internet": "интернет",
           "near": {"metro": "станция метро", "tram": "остановки общественного транспорта", "green": "зелёные зоны", "shops": "магазины", "school": "школы и детские сады"},
           "near_lead": ["Рядом: ", "Неподалёку: ", "Близко: "], "price": "аренда: {p}", "rent": " + административный платёж {r}", "deposit": "залог: {d}",
           "from": "свободна с {d}", "now": "свободна сразу", "pets": "можно с животными", "fee": "для арендатора без комиссии, вознаграждение агентства платит собственник",
           "items": ["В квартире:", "Что предлагает квартира:", "Оснащение и удобства:"], "terms": "Условия:",
           "end": ["Приглашаю на просмотр! С радостью отвечу на вопросы и подберу удобное время.", "Приглашаю на просмотр, время подстрою под вас.", "С радостью покажу квартиру, пишите!"],
           "no_fee": "без комиссии", "extra": {"balcony": "с балконом", "terrace": "с террасой", "garden": "с садиком", "garage": "с гаражом", "air_conditioning": "с кондиционером"}},
    "en": {"rooms": {"1": "studio flat", "2": "2-room flat", "3": "3-room flat", "4": "4-room flat", "5": "5-room flat"},
           "rooms_short": {"1": "Studio", "2": "2 rooms", "3": "3 rooms", "4": "4 rooms", "5": "5 rooms"}, "flat": "Flat",
           "adj": ["cosy", "well-kept", "bright", "functional", "comfortable"],
           "lead": ["For rent:", "We offer for rent a", "Available for rent:"], "area": " of {a}", "where": " in {w}", "street": ", ul. {s}",
           "ground": "on the ground floor", "floor": "on the {n} floor", "of": " ({n} floors)", "top": " (top floor)",
           "s2": "The flat is {fl}", "by": " in a building from {y}", "lift": " with a lift", "by_only": "Building from {y}", "lift_only": "The building has a lift.",
           "sec": ["The estate is gated and monitored.", "The building is monitored and the grounds are gated."],
           "furn": "fully furnished", "kit": "equipped kitchen: ", "k": {"stove": "hob", "oven": "oven", "fridge": "fridge", "dishwasher": "dishwasher"},
           "wash": "washing machine", "tv": "TV", "ac": ["air conditioning for hot summer days", "air conditioning"], "balcony": "balcony", "terrace": "terrace",
           "garden": "garden", "garage": "parking space in the garage", "internet": "internet",
           "near": {"metro": "metro station", "tram": "public transport stops", "green": "green areas", "shops": "shops", "school": "schools and kindergartens"},
           "near_lead": ["Nearby: ", "In the area: ", "Close by: "], "price": "rent: {p}", "rent": " + building fee {r}", "deposit": "deposit: {d}",
           "from": "available from {d}", "now": "available now", "pets": "pets welcome", "fee": "no commission for the tenant, the agency fee is paid by the owner",
           "items": ["In the flat:", "What the flat offers:", "Equipment and amenities:"], "terms": "Terms:",
           "end": ["Welcome to a viewing! Happy to answer questions and arrange a convenient time.", "Come and see it, I'll fit the viewing to your schedule.", "Happy to show you the flat, get in touch!"],
           "no_fee": "no commission", "extra": {"balcony": "with balcony", "terrace": "with terrace", "garden": "with garden", "garage": "with garage", "air_conditioning": "with air conditioning"}},
}


def _ord_en(n):
    n = int(n)
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def _floor_t(T, lang, f, n):
    if not f:
        return ""
    if f in ("ground_floor", "floor_0"):
        return T["ground"]
    m = re.search(r"(\d+)", str(f))
    if not m:
        return ""
    num, top = int(m.group(1)), str(n) == m.group(1)
    if lang in ("uk", "ru"):        # польское «2 piętro» = 3-й этаж по-нашему, «3-piętrowy» = 4 этажа
        s = T["floor"].format(n=f"{num + 1}-{'му' if lang == 'uk' else 'м'}")
        if n and str(n).isdigit():
            s += T["of"].format(n=int(n) + 1) if not top else T["top"]
        return s
    s = T["floor"].format(n=_ord_en(num))       # британский счёт совпадает с польским
    if n and str(n).isdigit():
        s += T["of"].format(n=n) if not top else T["top"]
    return s


def _title_t(T, i):
    r = T["rooms_short"].get(str(i.get("rooms") or ""), T["flat"])
    f = set(i.get("flags") or [])
    extra = next((T["extra"][k] for k in ("balcony", "terrace", "garden", "garage", "air_conditioning") if k in f), "")
    place = i.get("sub") or i.get("district") or i.get("city") or ""
    t = " ".join(p for p in [r, _area(i.get("area")), extra] if p)
    if place:
        t += f", {place}"
    full = f"{t}, {T['no_fee']}"
    if len(full) > 70:
        full = f"{r} {_area(i.get('area'))}, {place}, {T['no_fee']}".strip()
    return full[:70]


def _build_t(i, lang, today):
    T = _T[lang]
    seed = i.get("id") or i.get("title") or "x"
    f = set(i.get("flags") or [])
    eq = set(i.get("equipment") or [])
    rooms = str(i.get("rooms") or "")
    area = _area(i.get("area"))
    district, sub, street = i.get("district") or "", i.get("sub") or "", i.get("street") or ""
    where = district + (f" ({sub})" if sub and sub != district else "")
    desc = (i.get("desc") or "").lower()
    kind = T["rooms"].get(rooms, T["flat"].lower())
    adj = _pick(seed, T["adj"])
    lead = _pick(seed, T["lead"], 1)
    s1 = f"{lead} {adj} {kind}" + (T["area"].format(a=area) if area else "")
    if where:
        s1 += T["where"].format(w=where)
    if street:
        s1 += T["street"].format(s=re.sub(r"^(ul\.|al\.|pl\.)\s*", "", street, flags=re.I))
    s1 = s1[0].upper() + s1[1:] + "."
    fl = _floor_t(T, lang, i.get("floor"), i.get("floors"))
    by = str(i.get("build_year") or "")
    by = by if by.isdigit() and int(by) >= 1990 else ""
    lift = "lift" in f
    if fl:
        s2 = T["s2"].format(fl=fl) + (T["by"].format(y=by) if by else "") + (T["lift"] if lift else "") + "."
    elif by:
        s2 = T["by_only"].format(y=by) + ("," + T["lift"] if lift else "") + "."
    else:
        s2 = T["lift_only"] if lift else ""
    if "security" in f:
        s2 += (" " if s2 else "") + _pick(seed, T["sec"], 2)
    items = []
    if "furniture" in f:
        items.append(T["furn"])
    kit = [T["k"][k] for k in ("stove", "oven", "fridge", "dishwasher") if k in eq or (k == "dishwasher" and "dishwasher" in f)]
    if kit:
        items.append(T["kit"] + ", ".join(kit))
    if "washing_machine" in f:
        items.append(T["wash"])
    if "tv" in eq:
        items.append(T["tv"])
    if "air_conditioning" in f:
        items.append(_pick(seed, T["ac"], 3))
    for k in ("balcony", "terrace", "garden", "garage"):
        if k in f:
            items.append(T[k])
    if {"internet", "cable-television"} & eq or "internet" in desc:
        items.append(T["internet"])
    near = []
    if "metro" in desc:
        near.append(T["near"]["metro"])
    if re.search(r"tramwaj|autobus|przystan|komunikacj", desc):
        near.append(T["near"]["tram"])
    if re.search(r"\bpark|las\b|lasu|zieleń|zielon", desc):
        near.append(T["near"]["green"])
    if re.search(r"sklep|biedronk|lidl|żabk|galeri|centrum handlow", desc):
        near.append(T["near"]["shops"])
    if re.search(r"szkoł|przedszkol", desc):
        near.append(T["near"]["school"])
    loc = _pick(seed, T["near_lead"], 4) + ", ".join(near) + "." if near else ""
    cond = []
    if i.get("price"):
        c = T["price"].format(p=_zl(i["price"]))
        if i.get("rent"):
            c += T["rent"].format(r=_zl(i["rent"]))
        cond.append(c)
    if i.get("deposit"):
        cond.append(T["deposit"].format(d=_zl(i["deposit"])))
    ff = i.get("free_from") or ""
    cond.append(T["from"].format(d=dt.date.fromisoformat(ff).strftime("%d.%m.%Y")) if ff and ff > today else T["now"])
    if "pets" in f:
        cond.append(T["pets"])
    cond.append(T["fee"])
    out = [_title_t(T, i), "", s1]
    if s2:
        out.append(s2)
    if items:
        out += ["", _pick(seed, T["items"], 5)] + [f"• {x}" for x in items]
    if loc:
        out += ["", loc]
    out += ["", T["terms"]] + [f"• {x}" for x in cond]
    out += ["", _pick(seed, T["end"], 6)]
    return "\n".join(out) + "\n"
