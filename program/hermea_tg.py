"""Telegram: настройка бота (telegram.txt), отправка альбома квартиры, очередь неотправленного."""
import json
import os
import re
import threading
import time
from collections import OrderedDict

from hermea_paths import PROG, _find, read_text

# ======================================================================= Telegram
TG_CONF = _find("telegram.txt")


def tg_config():
    global TG_CONF
    TG_CONF = _find("telegram.txt")
    conf = {}
    if os.path.exists(TG_CONF):
        for line in read_text(TG_CONF).splitlines():
            line = line.strip().lstrip("\ufeff")
            if "=" in line and not line.startswith("#"):
                k, v = line.split("=", 1)
                conf[k.strip().upper()] = v.strip().strip('"').strip("'").strip("<>").replace(" ", "")
    return conf.get("TOKEN", ""), conf.get("CHAT_ID", "")


def _ssl_ctx():
    import ssl
    try:
        import certifi
        return ssl.create_default_context(cafile=certifi.where())
    except Exception:
        return ssl.create_default_context()


def tg_call(token, method, fields=None, files=None):
    import urllib.request, urllib.error, uuid
    url = f"https://api.telegram.org/bot{token}/{method}"
    for attempt in range(5):
        if files:
            b = uuid.uuid4().hex
            body = bytearray()
            for k, v in (fields or {}).items():
                body += f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
            for k, (name, data) in files.items():
                body += (f'--{b}\r\nContent-Disposition: form-data; name="{k}"; filename="{name}"\r\n'
                         f'Content-Type: image/jpeg\r\n\r\n').encode() + data + b"\r\n"
            body += f"--{b}--\r\n".encode()
            req = urllib.request.Request(url, data=bytes(body),
                                         headers={"Content-Type": f"multipart/form-data; boundary={b}"})
        else:
            req = urllib.request.Request(url, data=json.dumps(fields or {}).encode(),
                                         headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=120, context=_ssl_ctx()) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            res = json.loads(e.read() or b"{}")
            params = res.get("parameters") or {}
            if params.get("migrate_to_chat_id") and fields and "chat_id" in fields:
                fields["chat_id"] = str(params["migrate_to_chat_id"])
                _save_chat(fields["chat_id"])
                continue
            wait = params.get("retry_after")
            if wait:
                time.sleep(wait + 1)
                continue
            raise RuntimeError(res.get("description") or str(e))
        except (urllib.error.URLError, OSError) as e:
            if attempt >= 4:
                raise RuntimeError(f"нет связи с Telegram ({e})")
            wait = (3, 8, 20, 45)[attempt]
            print(f"    нет связи с Telegram, жду {wait} с...", flush=True)
            time.sleep(wait)
            continue
    raise RuntimeError("Telegram: слишком много попыток")


def tg_find_chat(token):
    """Если CHAT_ID пустой — ищем чаты, где бот видел сообщения."""
    res = tg_call(token, "getUpdates")
    chats = {}
    for u in res.get("result", []):
        m = u.get("message") or u.get("channel_post") or u.get("my_chat_member") or {}
        c = m.get("chat")
        if c:
            chats.pop(c["id"], None)          # последний чат, где писали боту, — в конце
            chats[c["id"]] = c.get("title") or c.get("first_name") or str(c["id"])
    return chats


def _save_chat(chat):
    txt = read_text(TG_CONF) if os.path.exists(TG_CONF) else "TOKEN=\nCHAT_ID=\n"
    if re.search(r"(?m)^CHAT_ID\s*=", txt):
        txt = re.sub(r"(?m)^CHAT_ID\s*=.*$", f"CHAT_ID={chat}", txt)
    else:
        txt = txt.rstrip("\n") + f"\nCHAT_ID={chat}\n"
    open(TG_CONF, "w", encoding="utf-8").write(txt)


def tg_setup():
    token, chat = tg_config()
    if not os.path.exists(TG_CONF):
        print("Telegram: выключен — не нашёл файл telegram.txt (искал рядом с программой).")
        return None, None
    if not token:
        print(f"Telegram: выключен — в telegram.txt пустая строка TOKEN= ({TG_CONF})")
        return None, None
    if not re.fullmatch(r"\d{5,}:[A-Za-z0-9_-]{20,}", token):
        print(f"Telegram: TOKEN выглядит неправильно ({token[:12]}...). Скопируй его из @BotFather целиком.")
        return None, None
    try:
        me = tg_call(token, "getMe")["result"]
    except Exception as e:
        msg = str(e)
        if any(x in msg for x in ("Unauthorized", "Not Found", "401", "404")):
            print("Telegram: токен не принят Telegram. Проверь TOKEN в telegram.txt (может, бота пересоздали).")
        else:
            print(f"Telegram: нет связи с Telegram ({msg}).")
            print("  Возможно, интернет или рабочая сеть блокирует Telegram. Продолжаю без отправки.")
        return None, None
    bot = "@" + me.get("username", "bot")
    if chat:
        return token, chat
    try:
        tg_call(token, "deleteWebhook")
    except Exception:
        pass
    chats = tg_find_chat(token)
    if not chats:
        print(f"Telegram: бот {bot} пока не знает, в какой чат слать.")
        print(f"  Сейчас напиши /start в нужном чате (бот {bot} должен быть в нём). Жду до 2 минут...")
        for _ in range(40):
            time.sleep(3)
            chats = tg_find_chat(token)
            if chats:
                break
    if not chats:
        print("  Не дождался сообщения. Продолжаю без отправки, в следующий раз попробуй снова.")
        return None, None
    items = list(chats.items())
    if len(items) == 1:
        cid, title = items[0]
    else:
        print("Telegram: бот видит несколько чатов:")
        for n, (cid, title) in enumerate(items, 1):
            print(f"  {n}. {title}")
        while True:
            a = input(f"  Введи номер чата (1-{len(items)}) и нажми Enter: ").strip()
            if a.isdigit() and 1 <= int(a) <= len(items):
                cid, title = items[int(a) - 1]
                break
    _save_chat(cid)
    print(f"Telegram: буду слать в «{title}». Сохранил в telegram.txt")
    try:
        tg_call(token, "sendMessage", {"chat_id": cid, "text": "✅ HERMEA подключена к этому чату"})
    except Exception as e:
        print(f"  ✗ не смог написать в чат: {e}")
        return None, None
    return token, tg_config()[1] or str(cid)


TG_MAX_PHOTOS = 10      # в Telegram уходит не больше 10 фото (одним альбомом)
TG_CAPTION_MAX = 1024   # лимит подписи Telegram


def tg_send(token, chat, folder):
    chat = tg_config()[1] or chat
    ready = os.path.join(folder, "hermea")
    photos = sorted((p for p in os.listdir(ready) if p.lower().endswith(".jpg")),
                    key=lambda f: int(re.sub(r"\D", "", f) or 0))[:TG_MAX_PHOTOS]
    text = open(os.path.join(folder, "opis.txt"), encoding="utf-8").read().split("\n---\n")[0].strip()
    caption = text if len(text) <= TG_CAPTION_MAX else None
    if len(photos) == 1:
        fields = {"chat_id": chat}
        if caption:
            fields["caption"] = caption
        tg_call(token, "sendPhoto", fields, {"photo": (photos[0], open(os.path.join(ready, photos[0]), "rb").read())})
    elif photos:
        media = [{"type": "photo", "media": f"attach://f{i}"} for i in range(len(photos))]
        if caption:
            media[0]["caption"] = caption
        files = {f"f{i}": (p, open(os.path.join(ready, p), "rb").read()) for i, p in enumerate(photos)}
        tg_call(token, "sendMediaGroup", {"chat_id": chat, "media": json.dumps(media, ensure_ascii=False)}, files)
    if not caption:   # описание длиннее лимита подписи — отдельным сообщением
        tg_call(token, "sendMessage", {"chat_id": chat, "text": text})


# ---------------------------------------------------------------- очередь неотправленного
PENDING = os.path.join(PROG, "telegram_ne_otpravleno.txt")
_QUEUE = threading.RLock()        # файл очереди читаем и пишем по одному
_SEND = threading.Lock()          # отправка из очереди идёт одна: вторая ждёт, а не шлёт то же самое ещё раз


def tg_pending():
    """Папки квартир, которые ещё не ушли в Telegram."""
    with _QUEUE:
        if not os.path.exists(PENDING):
            return []
        return list(OrderedDict.fromkeys(l.strip() for l in read_text(PENDING).splitlines() if l.strip()))


def _pending_write(items):
    if items:
        tmp = PENDING + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            f.write("\n".join(items) + "\n")
        os.replace(tmp, PENDING)
    elif os.path.exists(PENDING):
        os.remove(PENDING)


def _same(a, b):
    return os.path.realpath(a) == os.path.realpath(b)


def tg_pending_add(folder):
    with _QUEUE:
        _pending_write([i for i in tg_pending() if not _same(i, folder)] + [folder])


def tg_pending_done(folder):
    """Квартира ушла в Telegram — убираем её из очереди сразу, не дожидаясь остальных."""
    with _QUEUE:
        _pending_write([i for i in tg_pending() if not _same(i, folder)])


def tg_pending_has(folder):
    return any(_same(i, folder) for i in tg_pending())


def tg_send_now(token, chat, folder):
    """Кнопка в карточке квартиры. Если эту же квартиру как раз дослала очередь — второй раз не шлём."""
    queued = tg_pending_has(folder)
    with _SEND:
        if queued and not tg_pending_has(folder):
            return
        tg_send(token, chat, folder)
        tg_pending_done(folder)


def tg_pending_flush(token, chat, on_sent=None):
    """Досылает квартиры, которые не ушли в Telegram из-за обрыва связи. on_sent(папка) — после каждой."""
    with _SEND:
        with _QUEUE:
            items = [i for i in tg_pending() if os.path.isdir(i)]      # папку удалили — слать нечего
            _pending_write(items)
        if not items:
            return
        print(f"Telegram: досылаю {len(items)} квартир(ы), которые не ушли в прошлый раз...")
        for folder in items:
            try:
                tg_send(token, chat, folder)
            except Exception as e:
                print(f"  ✗ {os.path.basename(folder)}: {e}")
                continue
            tg_pending_done(folder)
            print(f"  ✓ {os.path.basename(folder)}")
            if on_sent:
                on_sent(folder)
            time.sleep(2)
