"""Короткое описание квартиры для Telegram (opis.txt): по умолчанию на украинском, по выбору — pl / ru / en.

Длинный текст для Otodom — в otodom_text.py.
"""

def pln(v):
    return f"{v:,}".replace(",", " ") + " zł" if v is not None else "—"


NO_FEE_LINE = "🔥 БЕЗ КОМІСІЇ ДЛЯ ОРЕНДАРЯ 🔥"

# короткое описание для Telegram: по умолчанию на украинском, по выбору «Язык описания» — pl / ru / en
OPIS_T = {
    "uk": {"nofee": NO_FEE_LINE, "rooms": "{n} кімн.", "m2": "м²", "balcony": "балкон", "terrace": "тераса", "garden": "сад",
           "garage": "паркомісце в гаражі", "lift": "ліфт", "furn": "мебльована", "dishwasher": "посудомийка",
           "washing_machine": "пральна машина", "air_conditioning": "кондиціонер", "security": "Охорона / закритий комплекс",
           "new": "Новобудова {y}", "pets": "Можна з тваринами", "price": "Оренда", "rent": "Адмін. платіж", "total": "Разом",
           "deposit": "Застава", "invite": "Запрошую на перегляд!"},
    "pl": {"nofee": "🔥 BEZ PROWIZJI DLA NAJEMCY 🔥", "rooms": "{n} pok.", "m2": "m²", "balcony": "balkon", "terrace": "taras", "garden": "ogródek",
           "garage": "miejsce w garażu", "lift": "winda", "furn": "umeblowane", "dishwasher": "zmywarka",
           "washing_machine": "pralka", "air_conditioning": "klimatyzacja", "security": "Ochrona / osiedle zamknięte",
           "new": "Nowe budownictwo {y}", "pets": "Zwierzęta akceptowane", "price": "Najem", "rent": "Czynsz adm.", "total": "Razem",
           "deposit": "Kaucja", "invite": "Zapraszam na oglądanie!"},
    "ru": {"nofee": "🔥 БЕЗ КОМИССИИ ДЛЯ АРЕНДАТОРА 🔥", "rooms": "{n} комн.", "m2": "м²", "balcony": "балкон", "terrace": "терраса", "garden": "сад",
           "garage": "паркоместо в гараже", "lift": "лифт", "furn": "меблирована", "dishwasher": "посудомойка",
           "washing_machine": "стиральная машина", "air_conditioning": "кондиционер", "security": "Охрана / закрытый комплекс",
           "new": "Новостройка {y}", "pets": "Можно с животными", "price": "Аренда", "rent": "Адм. платёж", "total": "Итого",
           "deposit": "Залог", "invite": "Приглашаю на просмотр!"},
    "en": {"nofee": "🔥 NO COMMISSION FOR THE TENANT 🔥", "rooms": "{n} rooms", "m2": "m²", "balcony": "balcony", "terrace": "terrace", "garden": "garden",
           "garage": "garage parking", "lift": "lift", "furn": "furnished", "dishwasher": "dishwasher",
           "washing_machine": "washing machine", "air_conditioning": "air conditioning", "security": "Security / gated estate",
           "new": "New build {y}", "pets": "Pets welcome", "price": "Rent", "rent": "Building fee", "total": "Total",
           "deposit": "Deposit", "invite": "Welcome to a viewing!"},
}
TEXT_LANGS = ("", "uk", "pl", "ru", "en")    # "" — как обычно: Telegram на украинском, Otodom на польском


def opis(i, no_fee=False, lang=""):
    T = OPIS_T.get(lang) or OPIS_T["uk"]
    place = ", ".join(x for x in [i["district"], i["sub"]] if x)
    lines = ([T["nofee"], ""] if no_fee else []) + [" | ".join(x for x in [f"🏡 {T['rooms'].format(n=i['rooms'])}" if i.get("rooms") else "🏡",
                                     f"{i['area']} {T['m2']}" if i.get("area") else "", place] if x),
             f"📍 {i['street'] + ', ' if i['street'] else ''}{i['city']}"]
    feats = []
    f = set(i.get("flags") or [])
    b = [T[k] for k in ("balcony", "terrace", "garden", "garage", "lift") if k in f]
    if b: feats.append("✨ " + ", ".join(b).capitalize())
    a = ([T["furn"]] if "furniture" in f else []) + [T[k] for k in ("dishwasher", "washing_machine", "air_conditioning") if k in f]
    if a: feats.append("🛋 " + ", ".join(a).capitalize())
    if "security" in f:
        feats.append("🛡 " + T["security"])
    elif i.get("build_year") and str(i["build_year"]).isdigit() and int(i["build_year"]) >= 2018:
        feats.append("🏗 " + T["new"].format(y=i["build_year"]))
    if "pets" in f and len(feats) < 3:
        feats.append("🐾 " + T["pets"])
    lines += feats[:3]
    total = (i["price"] or 0) + (i["rent"] or 0) if i["price"] else None
    lines += ["", f"💰 {T['price']}: {pln(i['price'])}", f"🏢 {T['rent']}: {pln(i['rent'])}",
              f"📌 {T['total']}: {pln(total)}", f"🔐 {T['deposit']}: {pln(i['deposit'])}", "", f"📩 {T['invite']}"]
    return "\n".join(lines) + "\n"
