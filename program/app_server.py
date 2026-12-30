"""Сервер окна Hermea (запускается из hermea_app.py).

Только для этого компьютера: слушает 127.0.0.1, каждый запрос проверяется секретным ключом.
С настройкой «Hermea на iPad» — ещё второй сервер в Wi‑Fi со своим постоянным ключом (app_ipad.py, LanHandler).
Совместимо с Python 3.9. Карта всего кода: КАРТА_КОДА.md рядом с этим файлом.

Разделы этого файла (ищи по «# =====»):
    вывод программы · настройки · Telegram · задания (обработка фото по ссылке и своих фото)
    поиски · клиенты и договор · утро и фоновые проверки · HTTP (все адреса окна) · подбор · запуск

Адреса окна (класс Handler):
    GET  /                      страница окна (index.html с ключом и настройками)
    GET  /app/<файл>            скрипты, стили, шрифты интерфейса
    GET  /api/state             очередь заданий, Telegram, обновления, перезвоны на сегодня (окно спрашивает раз в 1–2 с)
    GET  /api/flats, /api/flat  список готовых квартир и одна квартира;  /img — фото и превью;  /live — кадры в работе
    GET  /api/search            один «Слежу за поиском»
    GET  /api/svk               СВК за период
    GET  /api/clients, /api/client, /api/match   клиенты, один клиент, подбор квартир клиенту
    GET  /api/market, /api/owners, /api/calls    рынок, собственники (+ статистика звонков), перезвоны
    POST /api/create, /api/create_local, /api/upload, /api/dismiss     задания на обработку фото
    POST /api/settings, /api/opis, /api/telegram, /api/flush, /api/tgcheck, /api/open
    POST /api/search_add | _check | _seen | _hide | _remove
    POST /api/svk, /api/client, /api/contract_template, /api/match, /api/calls, /api/owners, /api/market_refresh
         (/api/owners op: scan | status | copies — та же квартира у агентств)
    POST /api/update_check, /api/update_apply, /api/ping, /api/bye, /api/quit
    GET/POST /api/ipad          «Hermea на iPad»: ссылки и QR-код, сменить ключ (только окно на Маке)
"""
import datetime as dt
import io
import json
import os
import queue
import re
import secrets
import shutil
import subprocess
import sys
import threading
import time
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse


import hermea
import app_i18n
import app_searches
import app_svk
import app_clients
import app_contract
import app_market
import app_owners
import app_calls
import app_match
import app_update
import app_flats
import app_browser
import app_store
import app_undo
import app_ipad
from app_flats import (safe_join, natural_key, flat_photos, read_meta, write_meta, read_opis, tail_value,  # noqa: F401
                       parse_facts, list_flats, flat_detail, find_flat_by_url, today_stats, thumb_bytes, small_jpg)
from app_i18n import tr

PROG = hermea.PROG
ROOT = hermea.ROOT
KV = app_flats.KV
UI_DIR = os.path.join(PROG, "app")
PORT_FILE = os.path.join(PROG, ".app_port")
SETTINGS_FILE = os.path.join(PROG, "app_settings.json")
IDLE_EXIT = 180
IMG_EXT = app_flats.IMG_EXT

TOKEN = os.environ.get("HERMEA_TOKEN") or secrets.token_urlsafe(18)   # после обновления ключ тот же
SRV = None
PORT = 0
LOCK = threading.RLock()
JOBS = []                 # все задания этого запуска (новые в конце)
Q = queue.Queue()
CURRENT = None            # задание, которое обрабатывается сейчас
LAST_SEEN = time.time()
START_AT = time.time()
CLOSED_AT = 0.0           # окно закрыли (страница прислала «пока»)
TG = {"state": "checking", "key": "tg_checking", "hint_key": "", "bot": "", "detail": ""}
SETTINGS = {"telegram": True, "theme": "auto", "lang": "ru", "scale": 100, "agent_name": "", "agent_level": 30,
            "tg_all": False, "tg_files": False}      # в Telegram: все фото или первые 10; файлами без сжатия
UPLOAD_ROOT = os.path.join(__import__("tempfile").gettempdir(), "hermea_uploads")
WARM = {"state": "idle"}
LAN = {"srv": None, "seen": 0.0, "error": "", "busy": False}   # сервер для iPad в Wi‑Fi


def log(*a):
    try:
        sys.__stdout__.write(time.strftime("[%d.%m %H:%M:%S] ") + " ".join(str(x) for x in a) + "\n")
        sys.__stdout__.flush()
    except Exception:
        pass


# ======================================================================= вывод программы
class Tee(io.TextIOBase):
    """Всё, что печатает hermea.py, идёт в журнал файла и в журнал текущего задания."""

    def __init__(self, base):
        self.base = base
        self.buf = ""

    def writable(self):
        return True

    def write(self, s):
        try:
            self.base.write(s)
            self.base.flush()
        except Exception:
            pass
        job = CURRENT
        if job is not None and threading.current_thread() is WORKER:
            self.buf += s
            while "\n" in self.buf:
                line, self.buf = self.buf.split("\n", 1)
                if line.strip():
                    job.log.append(line.strip())
                    del job.log[:-200]
        return len(s)

    def flush(self):
        try:
            self.base.flush()
        except Exception:
            pass


# ======================================================================= настройки
def load_settings():
    SETTINGS.update(app_store.load_json(SETTINGS_FILE, dict, lambda d: isinstance(d, dict)))
    apply_lang()


def apply_lang():
    if SETTINGS.get("lang") not in app_i18n.LANGS:
        SETTINGS["lang"] = "ru"
    app_i18n.CURRENT["lang"] = SETTINGS["lang"]


def save_settings():
    try:
        app_store.save_json(SETTINGS_FILE, SETTINGS)
    except Exception as e:
        log("settings:", e)


# ======================================================================= Telegram
def tg_check():
    token, chat = hermea.tg_config()
    if not token:
        TG.update(state="off", key="tg_off", hint_key="tg_off_hint", detail="")
        return
    TG.update(state="checking", key="tg_checking", hint_key="", detail="")
    try:
        me = hermea.tg_call(token, "getMe")["result"]
    except Exception as e:
        msg = str(e)
        if any(x in msg for x in ("Unauthorized", "Not Found", "401", "404")):
            TG.update(state="error", key="tg_bad_token", hint_key="tg_bad_token_hint", detail="")
        else:
            TG.update(state="error", key="tg_no_net", hint_key="", detail=msg[:200])
        return
    bot = "@" + me.get("username", "bot")
    if not chat:
        chat = tg_pick_chat(token)
    if not chat:
        TG.update(state="nochat", key="tg_nochat", hint_key="tg_nochat_hint", bot=bot, detail="")
        _tg_wait_chat()
        return
    TG.update(state="ok", key="tg_ok", hint_key="tg_ok_hint", bot=bot, detail="")


def tg_pick_chat(token):
    """CHAT_ID пустой: берём чат, где боту последним написали /start, сохраняем и здороваемся."""
    try:
        hermea.tg_call(token, "deleteWebhook")
    except Exception:
        pass
    try:
        chats = hermea.tg_find_chat(token)
    except Exception as e:
        log("telegram:", e)
        return ""
    if not chats:
        return ""
    cid, title = list(chats.items())[-1]
    hermea._save_chat(cid)
    log(f"telegram: выбран чат «{title}» ({cid})")
    try:
        hermea.tg_call(token, "sendMessage", {"chat_id": cid, "text": "✅ HERMEA подключена к этому чату"})
    except Exception as e:
        log("telegram:", e)
    return str(cid)


_TG_WAIT = {"on": False}


def _tg_wait_chat():
    """Пока чат не выбран — каждые 10 секунд (до 15 минут) смотрим, не написали ли боту /start."""
    if _TG_WAIT["on"]:
        return
    _TG_WAIT["on"] = True

    def run():
        try:
            for _ in range(90):
                time.sleep(10)
                token, chat = hermea.tg_config()
                if not token:
                    return
                if chat or tg_pick_chat(token):
                    tg_check()
                    return
        finally:
            _TG_WAIT["on"] = False
    threading.Thread(target=run, daemon=True).start()


def tg_public():
    return {"state": TG["state"], "text": tr(TG["key"]),
            "hint": tr(TG["hint_key"], bot=TG.get("bot", "")) if TG.get("hint_key") else TG.get("detail", "")}


def tg_ready():
    token, chat = hermea.tg_config()
    return (token, chat) if (token and chat and TG.get("state") in ("ok", "checking", "error")) else (None, None)


def pending_list():
    try:
        return [os.path.basename(i) for i in hermea.tg_pending() if os.path.isdir(i)]
    except Exception:
        return []


def tg_how():
    """Как слать квартиру: все фото или первые 10, альбомом или файлами (настройки)."""
    return {"every": bool(SETTINGS.get("tg_all")), "files": bool(SETTINGS.get("tg_files"))}


def tg_mark_sent(folder):
    """Пометка «отправлено» в карточке квартиры."""
    write_meta(folder, telegram={"ok": True, "at": time.strftime("%Y-%m-%d %H:%M")})


# ======================================================================= задания
class Cancelled(Exception):
    pass


class Job:
    def __init__(self, url, telegram, kind="url", files=None, title="", upload_dir=None, no_fee=False, lang=""):
        self.id = secrets.token_hex(4)
        self.lang = lang if lang in hermea.TEXT_LANGS else ""   # язык описания; "" — как обычно
        self.no_fee = bool(no_fee)    # «без комиссии» — строка сверху в описании
        self.kind = kind             # url — объявление с сайта; local — свои фото
        self.files = files or []
        self.title = title
        self.upload_dir = upload_dir
        self.url = url
        self.telegram = telegram
        self.status = "queued"       # queued → running → done / error / cancelled
        self.step = "queued"         # listing → photos → saving → telegram → done
        self.total = 0
        self.k = 0
        self.n = 0
        self.name = ""
        self.out = None
        self.existed = True
        self.raw = []                # скачанные, ещё не обработанные (их видно, пока идёт работа)
        self.thumbs = []
        self.facts = []
        self.log = []
        self.error = ""
        self.tg = ""
        self.tg_error = ""
        self.cancel = False
        self.created = time.time()
        self.started = None
        self.finished = None
        self.hidden = False

    def public(self):
        return {"id": self.id, "kind": self.kind, "title": self.title, "url": self.url, "status": self.status, "step": self.step,
                "total": self.total, "k": self.k, "n": self.n, "name": self.name,
                "f": os.path.basename(self.out) if self.out else None,
                "facts": self.facts, "error": self.error, "tg": self.tg, "tg_error": self.tg_error,
                "telegram": self.telegram, "log": self.log[-6:], "started": self.started,
                "finished": self.finished, "raw": len(self.raw), "thumbs": len(self.thumbs), "no_fee": self.no_fee}


def facts_from_info(i):
    f = []
    pr, rent = i.get("price"), i.get("rent")
    if pr:
        f.append({"label": "Аренда", "value": hermea.pln(pr), "main": False})
    if rent:
        f.append({"label": "Czynsz", "value": hermea.pln(rent), "main": False})
    if pr:
        f.append({"label": "Всего", "value": hermea.pln(pr + (rent or 0)), "main": True})
    if i.get("deposit"):
        f.append({"label": "Залог", "value": hermea.pln(i["deposit"]), "main": False})
    return f


_SESS = {"s": None}


def session():
    if _SESS["s"] is None:
        _SESS["s"] = hermea.http()
    return _SESS["s"]


def add_to_links(url):
    """Ссылку дописываем и в «ссылки.txt» (с датой дня) — как раньше, чтобы был общий список."""
    url = hermea.clean_url(url)
    try:
        path = hermea._find(hermea.LINKS_NAME)
        txt = hermea.read_text(path) if os.path.exists(path) else ""
        if hermea.clean_url(url) in txt or url in txt:
            return
        today = time.strftime("%d.%m.%Y")
        dates = re.findall(r"(?m)^\s*=+\s*(\d{2}\.\d{2}\.\d{4})\s*=+\s*$", txt)
        add = ""
        if txt and not txt.endswith("\n"):
            add += "\n"
        if not dates or dates[-1] != today:
            add += f"\n===== {today} =====\n"
        add += url + "\n"
        with open(path, "a", encoding="utf-8") as f:
            f.write(add)
    except Exception as e:
        log("links:", e)


NOTES = []                 # уведомления для окна: показываются как уведомления браузера, клик открывает нужное место
NOTES_SEQ = [0]
WEB_NOTIFY = {"at": 0.0}   # окно сообщает, что ему разрешены уведомления — тогда системные не дублируем


def notify(title, text, target=None):
    with LOCK:
        NOTES_SEQ[0] += 1
        NOTES.append({"id": NOTES_SEQ[0], "title": title, "text": text, "target": target or {}})
        del NOTES[:-20]
    if time.time() - WEB_NOTIFY["at"] < 20:
        return
    if os.name == "nt":                      # Windows: всплывающее уведомление у часов
        ps = ("Add-Type -AssemblyName System.Windows.Forms; Add-Type -AssemblyName System.Drawing; "
              "$n = New-Object System.Windows.Forms.NotifyIcon; $n.Icon = [System.Drawing.SystemIcons]::Information; "
              "$n.Visible = $true; $n.ShowBalloonTip(8000, $env:HN_T, $env:HN_X, 'Info'); Start-Sleep -Seconds 9; $n.Dispose()")
        try:
            subprocess.Popen(["powershell", "-NoProfile", "-WindowStyle", "Hidden", "-Command", ps],
                             env=dict(os.environ, HN_T=title, HN_X=text), creationflags=0x08000000,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except Exception:
            pass
        return
    if sys.platform != "darwin":
        return
    def esc(s):
        return s.replace("\\", "\\\\").replace('"', '\\"')
    try:
        subprocess.Popen(["osascript", "-e",
                          f'display notification "{esc(text)}" with title "{esc(title)}" sound name "Glass"'],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        pass


def friendly(e):
    msg = str(e) or e.__class__.__name__
    low = msg.lower()
    if "curl_cffi" in msg:
        return tr("err_lib")
    if hermea.sites.GONE in msg:
        return tr("err_gone")
    if "не нашёл данные" in msg or "капч" in msg:
        return tr("err_no_data")
    if "не пускает" in msg or " 403" in msg or " 429" in msg:
        return tr("err_blocked")
    if "не нашёл фото" in msg:
        return tr("err_no_photos")
    if "ни одно фото" in msg:
        return tr("err_none_processed")
    if any(x in low for x in ("connect", "resolve", "timed out", "timeout", "network", "curl: (", "ssl")):
        return tr("err_net")
    return msg[0].upper() + msg[1:]


def run_job(job):
    global CURRENT
    job.status, job.step, job.started = "running", "listing", time.time()
    CURRENT = job
    log("▶", job.url or job.title)

    def progress(ev, **kw):
        if ev == "listing":
            job.out, job.existed = kw["out"], kw.get("existed", True)
            job.name = os.path.basename(job.out)
            job.total = kw["total"]
            job.facts = facts_from_info(kw["info"])
            job.step = "download"
        elif ev == "download":
            job.k = kw["k"]
        elif ev == "downloaded":
            job.raw.append(app_flats.small_img(kw["img"]))
        elif ev == "photos":                  # всё скачано: теперь точно известно, сколько фото
            job.step, job.k, job.total = "photos", 0, kw["total"]
        elif ev == "photo_start":
            job.k = kw["k"]
        elif ev == "photo":
            job.k, job.n = kw["k"], kw["n"]
            try:
                job.thumbs.append(small_jpg(kw["jpg"]))
            except Exception:
                job.thumbs.append(kw["jpg"])
            if job.k >= job.total:
                job.step = "saving"
        alive()

    def alive():
        if job.cancel:
            raise Cancelled()

    try:
        token, chat = tg_ready()
        if token and job.telegram and pending_list():
            try:
                hermea.tg_pending_flush(token, chat, tg_mark_sent, **tg_how())
            except Exception as e:
                log("pending:", e)
        if job.kind == "local":
            out, n = hermea.process_local(job.title, job.files, progress=progress, no_fee=job.no_fee,
                                         lang=job.lang)
        else:
            out, n = hermea.process_listing(session(), hermea.clean_url(job.url), progress=progress,
                                           no_fee=job.no_fee, lang=job.lang)
        with LOCK:                            # с этой минуты квартира готова: отменять уже нечего
            alive()
            job.step = "telegram" if job.telegram else "done"
        job.out, job.n, job.name = out, n, os.path.basename(out)
        if job.kind == "url":
            add_to_links(job.url)
        write_meta(out, created=time.strftime("%Y-%m-%d %H:%M"))
        if job.telegram:
            token, chat = tg_ready()
            if token:
                try:
                    hermea.tg_send(token, chat, out, **tg_how())
                    job.tg = "sent"
                    tg_mark_sent(out)
                except Exception as e:
                    job.tg, job.tg_error = "pending", str(e)
                    hermea.tg_pending_add(out)
                    write_meta(out, telegram={"ok": False, "error": str(e)[:300]})
            elif hermea.tg_config()[0]:
                job.tg, job.tg_error = "pending", tg_public()["text"]
                hermea.tg_pending_add(out)
            else:
                job.tg = "off"
        else:
            job.tg = "skipped"
        job.status, job.step = "done", "done"
        log("✓", job.name, n, "фото", "telegram:", job.tg)
        notify(tr("done_title"), tr("done_text", name=job.name, n=n) + (tr("done_tg") if job.tg == "sent" else ""),
               {"kind": "flat", "f": os.path.basename(job.out) if job.out else ""})
    except Exception as e:
        if job.cancel:                        # отменили: ошибку, на которой прервались, не показываем
            job.status, job.step = "cancelled", "cancelled"
            remove_partial(job, always=True)
            log("✗ отменено", job.url or job.title)
            return
        job.status, job.error = "error", friendly(e)
        log("✗", job.url or job.title, e)
        traceback.print_exc()
        remove_partial(job)
        notify(tr("fail_title"), job.error[:120], {"kind": "job", "id": job.id})
    finally:
        if job.upload_dir and job.status != "cancelled":      # отменённое можно вернуть: фото сотрём, когда вернуть уже нельзя
            shutil.rmtree(job.upload_dir, ignore_errors=True)
        job.raw = []
        job.finished = time.time()
        CURRENT = None
        with LOCK:
            app_flats.STATE["version"] += 1


def remove_partial(job, always=False):
    """Убираем недоделанную папку — только если её создало это задание."""
    out = job.out
    if not out or job.existed or not os.path.isdir(out):
        return
    if not out.startswith(KV + os.sep) and not os.path.realpath(out).startswith(KV + os.sep):
        return
    ready = os.path.join(out, "hermea")
    empty = not os.path.isdir(ready) or not [n for n in os.listdir(ready) if not n.startswith(".")]
    if always or empty:
        shutil.rmtree(out, ignore_errors=True)


def warm_up():
    """Заранее загружаем нейросети, чтобы первая квартира шла быстрее."""
    WARM["state"] = "loading"
    try:
        hermea.lama()
    except Exception as e:
        log("lama:", e)
    WARM["state"] = "ready"


def worker_loop():
    time.sleep(1.5)
    try:
        warm_up()
    except Exception:
        traceback.print_exc()
    while True:
        job = Q.get()
        if job.status != "queued":
            continue
        try:
            run_job(job)
        except Exception:
            traceback.print_exc()
        time.sleep(1)


WORKER = threading.Thread(target=worker_loop, name="worker", daemon=True)


def busy():
    return CURRENT is not None or any(j.status == "queued" for j in JOBS)


def requeue(job, first):
    """Вернуть отменённую квартиру в очередь: ту, что уже шла, — следующей, остальные — в конец."""
    j = Job(job.url, job.telegram, kind=job.kind, files=job.files, title=job.title, upload_dir=job.upload_dir,
            no_fee=job.no_fee, lang=job.lang)
    j.name = job.name
    with LOCK:
        i = next((n for n, x in enumerate(JOBS) if x.status == "queued"), len(JOBS)) if first else len(JOBS)
        JOBS.insert(i, j)
        with Q.mutex:                         # у очереди нет «поставить первым» — кладём в начало сами
            (Q.queue.appendleft if first else Q.queue.append)(j)
            Q.unfinished_tasks += 1
            Q.not_empty.notify()
    return {"job": j.public()}


def extract_links(text):
    urls = []
    for u in re.findall(r"https?://[^\s<>\"']+", text or ""):
        u = u.rstrip(".,;)»”'\"")
        if u not in urls:
            urls.append(u)
    return urls


def create_jobs(text, force, telegram, no_fee=False, lang=""):
    urls = extract_links(text)
    if not urls:
        return {"error": tr("no_links")}
    searches = [u for u in urls if app_searches.is_search_url(u)]
    if searches and len(searches) == len(urls):         # вставили ссылку на поиск, а не на объявление
        return {"search": searches[0]}
    done = open(hermea.DONE, encoding="utf-8").read() if os.path.exists(hermea.DONE) else ""
    added, dups = [], []
    for u in urls:
        cu = hermea.clean_url(u)
        if not force and cu in done:
            dups.append({"url": u, "f": find_flat_by_url(u), "active": False})
            continue
        with LOCK:              # проверка «уже в работе» и добавление — одним шагом, иначе два клика = два задания
            if any(j.kind == "url" and hermea.clean_url(j.url) == cu and j.status in ("queued", "running") for j in JOBS):
                dups.append({"url": u, "f": None, "active": True})
                continue
            j = Job(u, telegram, no_fee=no_fee, lang=lang)
            JOBS.append(j)
        Q.put(j)
        added.append(j.public())
    return {"added": added, "dups": dups}


UPLOAD_RE = re.compile(r"^[a-z0-9]{8,40}$")


def save_upload(uid, name, data):
    if not UPLOAD_RE.match(uid or ""):
        raise PermissionError("upload id")
    d = os.path.join(UPLOAD_ROOT, uid)
    os.makedirs(d, exist_ok=True)
    base = re.sub(r"[^\w.\- ]", "_", os.path.basename(name or "photo.jpg"))[-80:] or "photo.jpg"
    n = len(os.listdir(d)) + 1
    with open(os.path.join(d, f"{n:03d}_{base}"), "wb") as f:
        f.write(data)
    return n


def create_local(uid, title, telegram, no_fee=False, lang=""):
    if not UPLOAD_RE.match(uid or ""):
        raise PermissionError("upload id")
    d = os.path.join(UPLOAD_ROOT, uid)
    files = sorted(os.path.join(d, n) for n in os.listdir(d)) if os.path.isdir(d) else []
    if not files:
        return {"error": tr("upload_none")}
    j = Job("", telegram, kind="local", files=files, title=(title or "").strip()[:120], upload_dir=d, no_fee=no_fee, lang=lang)
    with LOCK:
        JOBS.append(j)
    Q.put(j)
    return {"added": [j.public()], "dups": []}


# ======================================================================= поиски и обновления
def search_session():
    return hermea.http()


def on_search_drop(s, items):
    i = items[0]
    d = (s.get("drops") or {}).get(i["id"]) or {}
    notify(tr("drop_title"), tr("drop_text", n=len(items), name=i.get("title") or "", was=d.get("from", ""), now=d.get("to", "")),
           {"kind": "search", "id": s.get("id")})


# ======================================================================= клиенты и договор
CLIENTS_DIR = os.path.join(ROOT, "Клиенты")


def svk_events(evs):
    """События из карточки клиента -> СВК за сегодня. Возвращает, что добавили (для подсказки в окне)."""
    added = []
    day = time.strftime("%Y-%m-%d")
    for ev in evs or []:
        try:
            app_svk.apply(dict(ev, date=day))
            added.append(ev["m"])
        except Exception as e:
            log("svk:", e)
    return added


def safe_name(s):
    s = re.sub(r'[\\/:*?"<>|\n\r\t]+', " ", s or "").strip()
    return re.sub(r"\s+", " ", s)[:80] or "Клиент"


def undo_id(back, forget=None):
    """Номер для кнопки «Вернуть» (None — возвращать нечего)."""
    return app_undo.add(back, forget) if back else None


def client_op(body):
    op, cid = body.get("op"), body.get("id")
    undo = None
    if op == "create":
        c, ev = app_clients.create(body.get("data") or {})
    elif op == "update":
        c, ev = app_clients.update(cid, body.get("data") or {})
    elif op == "delete":
        back = app_clients.delete(cid)
        return {"ok": True, "undo": undo_id(back and (lambda: {"client": back()}))}
    elif op == "viewed" and (body.get("data") or {}).get("remove"):
        (c, back), ev = app_clients.viewed_remove(cid, body["data"]["remove"]), []
        undo = undo_id(back and (lambda: {"client": back()}))
    elif op == "viewed":
        c, ev = app_clients.viewed(cid, body.get("data") or {})
    elif op == "contact":                     # лента контактов: написал, ответил, созвонились, показ, заметка
        dd = body.get("data") or {}
        c, ev = app_clients.contact(cid, dd.get("kind"), dd.get("text", ""), dd.get("when", "")), []
    elif op == "contact_del":
        (c, back), ev = app_clients.contact_remove(cid, (body.get("data") or {}).get("eid")), []
        undo = undo_id(back and (lambda: {"client": back()}))
    elif op == "contract":
        c = app_clients.get(cid)
        if not c:
            raise KeyError(cid)
        folder = os.path.join(CLIENTS_DIR, safe_name(c.get("name")))
        os.makedirs(folder, exist_ok=True)
        out = os.path.join(folder, f"Umowa {safe_name(c.get('name'))} {time.strftime('%d.%m.%Y')}.pdf")
        try:
            app_contract.build(c, out)
        except app_contract.ContractError as e:
            return {"error": tr("contract_" + str(e))}
        c, ev = app_clients.mark_contract(cid)
        open_path(out)
        return {"client": c, "svk": svk_events(ev), "file": os.path.relpath(out, ROOT)}
    else:
        raise ValueError("bad op")
    return dict({"client": c, "svk": svk_events(ev)}, **({"undo": undo} if undo else {}))


# ======================================================================= утро и фоновые проверки
def calls_notify(n, names):
    notify(tr("calls_title", n=n), ", ".join(names), {"mode": "owners", "calls": 1})


def morning_digest():
    """Одно утреннее сообщение: перезвоны, новые квартиры в поисках, сильные собственники, подбор клиентам."""
    parts, target = [], None
    due = app_calls.due()
    if due:
        parts.append(tr("dg_calls", n=len(due)))
        target = {"mode": "owners", "calls": 1}
    try:
        n = sum(app_searches.new_count(s) for s in app_searches.DATA.get("searches") or [])
        if n:
            parts.append(tr("dg_search", n=n))
            target = target or {"mode": "photo"}
    except Exception as e:
        app_store.skipped("сводка: поиски", e)
    try:
        strong = app_owners.new_strong()
        if strong:
            parts.append(tr("dg_owners", n=strong))
            target = target or {"mode": "owners"}
    except Exception as e:
        app_store.skipped("сводка: собственники", e)
    try:
        m = match_new_counts()
        if m:
            names = {c["id"]: ((c.get("name") or "").split() or [tr("no_name")])[0] for c in app_clients.all_clients()}
            lst = ", ".join(f"{names.get(cid) or '?'} {n}" for cid, n in sorted(m.items(), key=lambda kv: -kv[1])[:4])
            parts.append(tr("dg_clients", list=lst))
            target = target or {"mode": "clients"}
    except Exception as e:
        app_store.skipped("сводка: клиенты", e)
    if parts:
        txt = " · ".join(parts)
        notify(tr("dg_title"), txt[:1].upper() + txt[1:], target)


def digest_loop():
    """В 9:30 (или при первом открытии позже) — один раз в день."""
    import datetime as _dt
    time.sleep(30)
    while True:
        try:
            now = _dt.datetime.now()
            d = now.date().isoformat()
            if (now.hour, now.minute) >= app_calls.REMIND_AT and app_calls.DATA.get("notified") != d:
                # ждём утренние проверки собственников и рынка, но не дольше 20 минут после открытия
                busy = app_owners.STATE.get("state") == "running" or app_market.STATE.get("state") == "running"
                if not busy or time.time() - START_AT > 1200:
                    app_calls.DATA["notified"] = d
                    app_calls._save()
                    morning_digest()
        except Exception as e:
            log("утро:", e)
        time.sleep(60)


def calls_fetch(url):
    info = hermea.sites.get_listing(session(), hermea.clean_url(url))
    info = dict(info)
    info["flags"] = sorted(info.get("flags") or [])
    return info


def on_search_new(s, n):
    notify(tr("search_new_title"), tr("search_new_text", n=n, name=s.get("title") or "Otodom"),
           {"kind": "search", "id": s.get("id")})


def search_check_now(sid):
    s = app_searches.find(sid)
    if not s:
        return
    try:
        app_searches.check(s, search_session, on_search_new)
    except Exception as e:
        log("search:", e)


def update_loop():
    time.sleep(8)
    while True:
        try:
            app_update.check()
        except Exception as e:
            log("update:", e)
        time.sleep(6 * 3600)


def svk_reminder_loop():
    """В будни в 18:00 напоминаем закрыть день в СВК (если окно открыто)."""
    sent = ""
    while True:
        time.sleep(60)
        try:
            now = time.localtime()
            day = time.strftime("%Y-%m-%d", now)
            if now.tm_wday < 5 and now.tm_hour == 18 and sent != day:
                sent = day
                notify(tr("svk_remind_title"), tr("svk_remind_text"), {"mode": "svk"})
        except Exception as e:
            log("svk:", e)


def update_public():
    st = dict(app_update.STATE)
    notes = st.get("notes") or {}
    st["notes"] = notes.get(SETTINGS.get("lang")) or notes.get("ru") or "" if isinstance(notes, dict) else str(notes)
    if str(st.get("error") or "").startswith("sha256"):
        st["error"] = tr("upd_bad_file")
    st["current"] = app_update.local_version()
    st["configured"] = bool(app_update.conf())
    return st


def do_update():
    try:
        app_update.apply(log)
    except Exception as e:
        log("update failed:", e)
        traceback.print_exc()
        return
    threading.Timer(1.0, restart).start()


def restart():
    """Перезапуск после обновления: тот же порт и ключ — окно просто перезагрузится."""
    log("перезапуск после обновления")
    env = dict(os.environ, HERMEA_PORT=str(PORT), HERMEA_TOKEN=TOKEN, HERMEA_RESTART="1")
    try:
        SRV.server_close()
    except Exception:
        pass
    sys.stdout.flush()
    if os.name == "nt":                      # на Windows exec не заменяет процесс — запускаем новый и выходим
        subprocess.Popen([sys.executable, "-W", "ignore", os.path.join(PROG, "hermea_app.py")], env=env,
                         creationflags=0x08000000, close_fds=True)
        os._exit(0)
    os.execve(sys.executable, [sys.executable, "-W", "ignore", os.path.join(PROG, "hermea_app.py")], env)


# ======================================================================= HTTP
def state():
    flats = list_flats()
    with LOCK:
        key = lambda j: hermea.clean_url(j.url) if j.kind == "url" else "local:" + j.id
        ok_urls = {key(j) for j in JOBS if j.status in ("done", "queued", "running")}
        jobs = [j.public() for j in JOBS
                if not j.hidden and (j.status in ("queued", "running")
                                     or (j.finished and time.time() - j.finished < 3600))
                and not (j.status == "error" and key(j) in ok_urls)][-12:]
    return {"busy": busy(), "jobs": jobs, "tg": tg_public(), "settings": SETTINGS, "pending": pending_list(),
            "today": today_stats(flats), "flats_version": app_flats.STATE["version"], "warm": WARM["state"],
            "searches": app_searches.summary(), "update": update_public(), "version": app_update.local_version(),
            "svk_touched": app_svk.today_touched(), "notes": NOTES[-10:], "calls_due": app_calls.due_count(),
            "broken": list(app_store.BROKEN), "today_n": app_calls.due_count() + sum(app_clients.today_counts())}


def open_path(path, reveal=False):
    if sys.platform == "darwin":
        subprocess.Popen(["open", "-R", path] if reveal else ["open", path])
    elif os.name == "nt":
        if reveal:
            subprocess.Popen(["explorer", "/select,", path])
        else:
            os.startfile(path)  # noqa
    else:
        subprocess.Popen(["xdg-open", os.path.dirname(path) if reveal else path])


# ======================================================================= адреса окна (API)
# Каждый адрес — маленькая функция: принимает запрос r и возвращает (код, тело[, тип, кэш]).
# GET_ROUTES / POST_ROUTES ниже — оглавление: какой адрес какая функция обслуживает.
# Ключ доступа и Host проверяет Handler до вызова; /api/hello, /api/window, /app/*, /logo.png — без ключа.

def _arg(r, name, default=""):
    return (r.q.get(name) or [default])[0]


def _ok():
    return 200, {"ok": True}


def _err(code, key, **kw):
    return code, {"error": tr(key, **kw) if kw else tr(key)}


class Req:
    """Запрос от окна: адрес, параметры строки (q), JSON-тело (body), сырое тело — через read()."""

    def __init__(self, handler, path, q, body=None):
        self.h, self.path, self.q, self.body = handler, path, q, body or {}
        self.n = int(handler.headers.get("Content-Length") or 0)

    def read(self):
        return self.h.rfile.read(self.n)


# --- GET: экраны окна
def _js(data):
    """JSON внутри <script>: текст с «</script>» (например, в имени агента) не закроет скрипт раньше времени."""
    return json.dumps(data, ensure_ascii=False).replace("<", "\\u003c").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")


def get_index(r):
    html = open(os.path.join(UI_DIR, "index.html"), encoding="utf-8").read().replace("__TOKEN__", r.h._key())
    boot = dict(SETTINGS, ipad=bool(SETTINGS.get("ipad")), ipad_client=r.h.lan)
    html = html.replace("__BOOT__", _js(boot))
    return 200, html, "text/html; charset=utf-8"


def get_state(r):
    if _arg(r, "wn") == "1":
        WEB_NOTIFY["at"] = time.time()
    return 200, state()


def get_flats(r):
    flats = list_flats()
    return 200, {"flats": flats, "version": app_flats.STATE["version"], "today": today_stats(flats)}


def get_search(r):
    d = app_searches.detail(_arg(r, "id"))
    return (200, d) if d else _err(404, "search_not_found")


def get_svk(r):
    return 200, app_svk.get(_arg(r, "from"), _arg(r, "to"))


def get_clients(r):
    return 200, {"clients": app_clients.summary(), "template": app_contract.available(), "match_new": match_new_counts()}


def get_owners(r):
    """Вкладка «Собственники»: group (new, called, agreed, refused, hidden) + фильтры и поиск по всей базе."""
    lo, _, hi = _arg(r, "price").partition("-")
    return 200, app_owners.public(min(max(int(_arg(r, "limit", "200")), 0), 3000), _arg(r, "group"), _arg(r, "district"),
                                  _arg(r, "src"), int(lo or 0), int(hi or 0), _arg(r, "q"))


def get_match(r):
    c = app_clients.get(_arg(r, "id"))
    return (200, app_match.match(c, match_pools())) if c else _err(404, "client_not_found")


def get_client(r):
    c = app_clients.get(_arg(r, "id"))
    return (200, {"client": c}) if c else _err(404, "client_not_found")


def get_flat(r):
    return 200, flat_detail(_arg(r, "f"))


def get_img(r):
    fp = safe_join(KV, _arg(r, "f"))
    w = int(_arg(r, "w", "0") or 0)
    if not os.path.isfile(fp):
        return 404, {"error": "нет фото"}
    if w <= 0:
        ctype = {".png": "image/png", ".webp": "image/webp"}.get(os.path.splitext(fp)[1].lower(), "image/jpeg")
        return 200, open(fp, "rb").read(), ctype, "max-age=600"
    return 200, thumb_bytes(fp, min(max(w, 64), 2400)), "image/jpeg", "max-age=600"


def get_live(r):
    """Миниатюра фото, которое прямо сейчас обрабатывается; raw=1 — как скачалось, до обработки."""
    jid, i = _arg(r, "j"), int(_arg(r, "i", "0"))
    job = next((j for j in JOBS if j.id == jid), None)
    pics = (job.raw if _arg(r, "raw") == "1" else job.thumbs) if job else []
    if 0 <= i < len(pics) and pics[i]:
        return 200, pics[i], "image/jpeg", "max-age=3600"
    return 404, {"error": "нет"}


def ipad_public():
    on = bool(SETTINGS.get("ipad"))
    return {"on": on, "running": LAN["srv"] is not None, "error": LAN["error"], "port": app_ipad.LAN_PORT,
            "seen": LAN["seen"], "links": app_ipad.links() if on else []}


def get_ipad(r):
    return 200, ipad_public()


GET_ROUTES = {
    "/api/ipad": get_ipad,
    "/": get_index,
    "/api/state": get_state,
    "/api/flats": get_flats,
    "/api/flat": get_flat,
    "/api/search": get_search,
    "/api/svk": get_svk,
    "/api/clients": get_clients,
    "/api/client": get_client,
    "/api/match": get_match,
    "/api/market": lambda r: (200, app_market.summary()),
    "/api/owners": get_owners,
    "/api/calls": lambda r: (200, app_calls.public()),
    "/api/today": lambda r: (200, today_view()),
    "/api/chrome_profiles": lambda r: (200, {"items": app_browser.profiles()}),
    "/img": get_img,
    "/live": get_live,
}


# --- POST: сырое тело (файлы)
def post_upload(r):
    """Своё фото: тело запроса — сам файл."""
    if r.n > 150 * 1024 * 1024:
        return _err(413, "upload_big")
    k = save_upload(_arg(r, "u"), _arg(r, "n", "photo.jpg"), r.read())
    return 200, {"ok": True, "n": k}


def post_contract_template(r):
    """Тело запроса — PDF шаблона договора."""
    if r.n > 30 * 1024 * 1024:
        return _err(413, "upload_big")
    try:
        app_contract.save_template(r.read())
    except app_contract.ContractError as e:
        return _err(400, "contract_" + str(e))
    return _ok()


# --- POST: обработка фото
def post_create(r):
    b = r.body
    tg = bool(b.get("telegram", SETTINGS.get("telegram", True)))
    return 200, create_jobs(b.get("text", ""), bool(b.get("force")), tg, bool(b.get("no_fee")),
                            str(b.get("lang") or ""))


def post_create_local(r):
    b = r.body
    tg = bool(b.get("telegram", SETTINGS.get("telegram", True)))
    return 200, create_local(b.get("u", ""), b.get("name", ""), tg, bool(b.get("no_fee")),
                             str(b.get("lang") or ""))


def post_cancel(r):
    """И /api/cancel, и /api/remove: остановить задание. В окне оно пропадает сразу; если уже шло,
    работа над ним прервётся на ближайшем шаге. «Вернуть» ставит квартиру в очередь заново."""
    job = next((j for j in JOBS if j.id == r.body.get("id")), None)
    if not job:
        return _err(404, "job_not_found")
    with LOCK:
        first = job.status == "running"
        if job.status not in ("queued", "running"):
            return _ok()
        if first and job.step in ("saving", "telegram", "done"):
            return _err(409, "cancel_late")
        job.cancel = True
        job.status, job.finished = "cancelled", time.time()
    keep = job.upload_dir
    return 200, {"ok": True, "undo": undo_id(lambda: requeue(job, first),
                                             (lambda: shutil.rmtree(keep, ignore_errors=True)) if keep else None)}


def post_dismiss(r):
    job = next((j for j in JOBS if j.id == r.body.get("id")), None)
    if job and job.status not in ("queued", "running"):
        job.hidden = True
    return _ok()


def post_undo(r):
    """Кнопка «Вернуть»: поставить на место то, что убрали последним. Ответ — то, что изменилось."""
    try:
        res = app_undo.run(str(r.body.get("id") or ""))
    except KeyError:
        return _err(410, "undo_late")
    except ValueError as e:                   # фото с тех пор менялись ещё раз
        return _err(409, str(e))
    except OSError as e:
        log("вернуть:", e)
        return _err(409, "photos_locked")
    return 200, dict({"ok": True}, **(res if isinstance(res, dict) else {}))


def post_photos(r):
    """Порядок фото квартиры: order — id показанных по порядку. Чего в списке нет, то убрано (вернуть можно всегда)."""
    name = r.body.get("f", "")
    p = safe_join(KV, name)
    if hermea.tg_busy() or (CURRENT and CURRENT.out and os.path.realpath(CURRENT.out) == p):
        return _err(409, "photos_busy")
    try:
        was = app_flats.photos_set(name, r.body.get("order") or [])
    except ValueError as e:
        return _err(409, str(e))
    except OSError as e:
        log("фото:", e)
        return _err(409, "photos_locked")

    def back():
        app_flats.photos_set(name, was)
        return {"flat": flat_detail(name)}
    return 200, dict(flat_detail(name), undo=undo_id(back))


def post_opis(r):
    """Сохранить отредактированное описание квартиры (служебный хвост после --- остаётся)."""
    p = safe_join(KV, r.body.get("f", ""))
    _, tail = read_opis(p)
    text = (r.body.get("text") or "").replace("\r\n", "\n").strip("\n") + "\n"
    with open(os.path.join(p, "opis.txt"), "w", encoding="utf-8") as f:
        f.write(text + ("\n---\n" + tail if tail else ""))
    return _ok()


def post_open(r):
    """Открыть в Finder/Проводнике папку квартир, папку квартиры, фото — или ссылку в браузере."""
    what = r.body.get("what", "folder")
    if r.h.lan:                       # iPad: ссылку открывает сам iPad, папки Мака ему не нужны
        url = ""
        if what == "url":
            url = r.body.get("url") or flat_detail(r.body.get("f", "")).get("url") or ""
        return (200, {"url": url}) if url and url.startswith("http") else _err(400, "mac_only")
    if what == "root":
        open_path(KV if os.path.isdir(KV) else ROOT)
        return _ok()
    if what == "url":
        url = r.body.get("url") or flat_detail(r.body.get("f", "")).get("url")
        if url and url.startswith("http"):
            app_browser.open_url(url, SETTINGS.get("chrome_profile", ""))
            return _ok()
        return _err(404, "no_url")
    fp = safe_join(KV, r.body.get("f", ""))
    if not os.path.exists(fp):
        return _err(404, "folder_gone")
    open_path(fp, reveal=(what == "photo"))
    return _ok()


# --- POST: Telegram
def post_telegram(r):
    p = safe_join(KV, r.body.get("f", ""))
    token, chat = hermea.tg_config()
    if not (token and chat):
        return 400, {"error": tg_public()["hint"] or tr("tg_not_set")}
    if not os.path.exists(os.path.join(p, "opis.txt")) or not os.path.isdir(os.path.join(p, "hermea")):
        return _err(400, "no_opis")
    try:
        hermea.tg_send_now(token, chat, p, **tg_how())
    except Exception as e:
        return 502, {"error": "Telegram: " + str(e)}
    tg_mark_sent(p)
    return _ok()


def post_flush(r):
    """Отправить в Telegram то, что не ушло раньше (не было сети)."""
    token, chat = hermea.tg_config()
    if not (token and chat):
        return _err(400, "tg_not_set")
    hermea.tg_pending_flush(token, chat, tg_mark_sent, **tg_how())
    return 200, {"ok": True, "left": pending_list()}


def post_tgcheck(r):
    threading.Thread(target=tg_check, daemon=True).start()
    return _ok()


# --- POST: слежка за поисками Otodom
def post_search_add(r):
    url = (r.body.get("url") or "").strip()
    if not app_searches.is_search_url(url):
        return _err(400, "search_bad")
    s = app_searches.add(url)
    threading.Thread(target=search_check_now, args=(s["id"],), daemon=True).start()
    return 200, {"id": s["id"]}


def post_search_check(r):
    s = app_searches.find(r.body.get("id"))
    if not s:
        return _err(404, "search_not_found")
    try:
        app_searches.check(s, search_session, on_search_new)
    except Exception as e:
        return _err(502, "search_fail", e=friendly(e))
    return 200, app_searches.detail(s["id"])


def post_search_seen(r):
    app_searches.mark_seen(r.body.get("id"), r.body.get("ad"))
    return _ok()


def post_search_hide(r):
    return 200, {"ok": True, "undo": undo_id(app_searches.hide(r.body.get("id"), r.body.get("ad")))}


def post_search_remove(r):
    return 200, {"ok": True, "undo": undo_id(app_searches.remove(r.body.get("id")))}


# --- POST: клиенты, СВК, рынок
def post_svk(r):
    if r.body.get("op") != "undo":
        return 200, app_svk.apply(r.body)
    day, back = app_svk.undo_event(str(r.body.get("date") or ""), r.body.get("id"))
    return 200, dict(day, undo=undo_id(back and (lambda: {"day": back()})))


def post_match(r):
    cid, skip = r.body.get("id"), r.body.get("skip")
    try:
        app_clients.match_mark(cid, seen=r.body.get("seen"), skip=skip)
    except KeyError:
        return _err(404, "client_not_found")
    return 200, {"ok": True, "undo": undo_id(skip and (lambda: app_clients.match_unskip(cid, skip)))}


def post_market_refresh(r):
    if app_market.STATE.get("state") != "running":
        threading.Thread(target=app_market.snapshot, args=(search_session, log), daemon=True).start()
    return _ok()


# --- POST: собственники и перезвоны
def post_calls(r):
    b, op = r.body, r.body.get("op")
    try:
        if op == "add":
            app_calls.add(b.get("text", ""), calls_fetch)
        elif op == "from_owner":
            a = app_owners.DATA["ads"].get(str(b.get("id")))
            if not a:
                return _err(404, "owner_not_found")
            app_calls.add_from(a, b.get("note", ""), app_calls.parse_date(b.get("when", "")))
        elif op == "update":
            app_calls.update(b.get("id"), **{k: b[k] for k in ("phone", "note", "remind", "status") if k in b})
        elif op == "delete":
            back = app_calls.delete(b.get("id"))
            return 200, dict(app_calls.public(), undo=undo_id(back and (lambda: back() or app_calls.public())))
        else:
            return 400, {"error": "op"}
    except ValueError:
        return _err(400, "calls_need_link")
    except KeyError:
        return _err(404, "owner_not_found")
    return 200, app_calls.public()


def post_owners(r):
    op, oid = r.body.get("op"), r.body.get("id")
    if op == "scan":
        if app_owners.STATE.get("state") != "running":
            threading.Thread(target=app_owners.scan, args=(search_session, log), daemon=True).start()
        return _ok()
    if op == "status":
        back = None
        try:
            if r.body.get("status"):
                back = app_owners.set_status_undo(oid, r.body.get("status"))
            if r.body.get("note") is not None:
                app_owners.set_status(oid, None, r.body.get("note"))
        except (KeyError, ValueError):
            return _err(404, "owner_not_found")
        return 200, {"ok": True, "undo": undo_id(back)}
    if op == "copies":                   # та же квартира у агентств (по кнопке)
        if os.environ.get("HERMEA_OFFLINE"):
            return 503, {"error": "offline"}
        try:
            res = app_owners.check_copies(oid, search_session, log)
        except KeyError:
            return _err(404, "owner_not_found")
        a = app_owners.DATA["ads"].get(str(oid)) or {}
        return 200, {"copies": a.get("copies"), "error": res.get("error") or "", "score": a.get("score"), "why": a.get("why")}
    return 400, {"error": "op"}


# --- POST: настройки, обновление, выход
def post_settings(r):
    b = r.body
    if "telegram" in b:
        SETTINGS["telegram"] = bool(b["telegram"])
    for k in ("tg_all", "tg_files"):
        if k in b:
            SETTINGS[k] = bool(b[k])
    if b.get("theme") in ("auto", "light", "dark"):
        SETTINGS["theme"] = b["theme"]
    if b.get("lang") in app_i18n.LANGS:
        SETTINGS["lang"] = b["lang"]
        apply_lang()
    if b.get("scale") in (80, 90, 100, 110):
        SETTINGS["scale"] = b["scale"]
    if "agent_name" in b:
        SETTINGS["agent_name"] = str(b["agent_name"] or "")[:60]
    if b.get("agent_level") in (30, 40, 45, 50):
        SETTINGS["agent_level"] = b["agent_level"]
    if "ipad" in b and not r.h.lan:
        SETTINGS["ipad"] = bool(b["ipad"])
        threading.Thread(target=lan_apply, daemon=True).start()
    if "chrome_profile" in b:
        v = str(b["chrome_profile"] or "")
        if v == "" or v in {p["dir"] for p in app_browser.profiles()}:
            SETTINGS["chrome_profile"] = v
    save_settings()
    return 200, SETTINGS


def post_update_check(r):
    app_update.check()
    return 200, update_public()


UPDATE_LOCK = threading.Lock()


def post_update_apply(r):
    if busy():
        return _err(409, "wait_busy")
    with UPDATE_LOCK:                        # двойной щелчок по «Обновить» не запускает установку второй раз
        if app_update.STATE.get("state") in ("installing", "restarting"):
            return _ok()
        if app_update.STATE.get("state") != "available":
            app_update.check()
        if app_update.STATE.get("state") != "available":
            return 400, {"error": tr("upd_off") if not app_update.conf() else (update_public().get("error") or "—")}
        app_update.STATE.update(state="installing", error="")
    threading.Thread(target=do_update, daemon=True).start()
    return _ok()


def post_ipad(r):
    if r.body.get("op") == "newkey":           # старые ссылки и значки на iPad перестают открываться
        app_ipad.key(new=True)
    return 200, ipad_public()


def post_quit(r):
    if busy():
        return _err(409, "wait_busy")
    threading.Timer(0.5, shutdown).start()       # ответ окну уйдёт раньше, чем сервер закроется
    return _ok()


RAW_POST = {"/api/upload": post_upload, "/api/contract_template": post_contract_template}   # тело — файл, не JSON
POST_ROUTES = {
    "/api/create": post_create,
    "/api/create_local": post_create_local,
    "/api/cancel": post_cancel,
    "/api/remove": post_cancel,
    "/api/dismiss": post_dismiss,
    "/api/opis": post_opis,
    "/api/photos": post_photos,
    "/api/undo": post_undo,
    "/api/open": post_open,
    "/api/telegram": post_telegram,
    "/api/flush": post_flush,
    "/api/tgcheck": post_tgcheck,
    "/api/search_add": post_search_add,
    "/api/search_check": post_search_check,
    "/api/search_seen": post_search_seen,
    "/api/search_hide": post_search_hide,
    "/api/search_remove": post_search_remove,
    "/api/client": lambda r: (200, client_op(r.body)),
    "/api/svk": post_svk,
    "/api/match": post_match,
    "/api/market_refresh": post_market_refresh,
    "/api/calls": post_calls,
    "/api/owners": post_owners,
    "/api/settings": post_settings,
    "/api/update_check": post_update_check,
    "/api/update_apply": post_update_apply,
    "/api/ping": lambda r: _ok(),
    "/api/quit": post_quit,
    "/api/ipad": post_ipad,
}
LOCAL_ONLY = {"/api/quit", "/api/ipad"}      # с iPad нельзя: закрыть программу на Маке и раздавать ключ

STATIC_TYPES = {".woff2": "font/woff2", ".png": "image/png", ".svg": "image/svg+xml", ".ico": "image/x-icon",
                ".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8"}


class Handler(BaseHTTPRequestHandler):
    """HTTP-обработчик: проверки доступа, разбор запроса и вызов функции из GET_ROUTES / POST_ROUTES."""
    server_version = "Hermea"
    protocol_version = "HTTP/1.1"
    lan = False                       # True — запрос с iPad (LanHandler)

    def log_message(self, *a):
        pass

    # --- helpers
    def _send(self, code, body, ctype="application/json; charset=utf-8", cache=None):
        if isinstance(body, (dict, list)):
            body = json.dumps(body, ensure_ascii=False).encode("utf-8")
        elif isinstance(body, str):
            body = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", cache or "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def _host_ok(self):
        return self.headers.get("Host", "") in (f"127.0.0.1:{PORT}", f"localhost:{PORT}")

    def _key(self):
        return TOKEN

    def _token_ok(self, q):
        t = self.headers.get("X-Hermea") or (q.get("t") or [""])[0] or ""
        k = self._key()
        return bool(k) and secrets.compare_digest(t.encode(), k.encode())

    def _seen(self):
        global LAST_SEEN
        LAST_SEEN = time.time()

    def _run(self, fn, r):
        """Вызвать функцию адреса и отправить ответ; ошибки — понятным текстом для окна."""
        try:
            return self._send(*fn(r))
        except PermissionError:
            return self._send(403, {"error": tr("no_access")})
        except FileNotFoundError as e:
            return self._send(404, {"error": str(e)})
        except (BrokenPipeError, ConnectionResetError):
            pass
        except (ValueError, KeyError) as e:           # неверный запрос от окна: ответ 400, программа в порядке
            self._safe_send(400, {"error": friendly(e)})
        except Exception as e:
            traceback.print_exc()
            self._safe_send(500, {"error": friendly(e)})

    def _safe_send(self, code, body):
        try:
            self._send(code, body)
        except Exception:
            pass                                       # окно уже закрыло соединение — отвечать некому

    # --- GET
    def do_GET(self):
        try:
            return self._get()
        except (BrokenPipeError, ConnectionResetError):
            pass
        except Exception as e:
            traceback.print_exc()
            self._safe_send(500, {"error": friendly(e)})

    def _get(self):
        u = urlparse(self.path)
        q, path = parse_qs(u.query), u.path
        if not self._host_ok():
            return self._safe_send(403, {"error": "host"})
        if path == "/api/hello":
            return self._send(200, b"hermea" if self._token_ok(q) else b"no", "text/plain")
        if path == "/api/window":           # открыто ли окно (для повторного клика по значку); окно не «трогаем»
            if not self._token_ok(q):
                return self._safe_send(403, {"error": "token"})
            closed = CLOSED_AT and LAST_SEEN < CLOSED_AT
            return self._send(200, {"open": bool(not closed and time.time() - LAST_SEEN < 150)})
        if path.startswith("/app/"):        # файлы окна; скрипты и стили не кэшируем — после обновления окно берёт новые
            name = os.path.basename(path)
            fp, ext = os.path.join(UI_DIR, name), os.path.splitext(name)[1]
            if ext in STATIC_TYPES and os.path.isfile(fp):
                return self._send(200, open(fp, "rb").read(), STATIC_TYPES[ext], "no-cache" if ext in (".js", ".css") else "max-age=3600")
            return self._send(404, {"error": "нет файла"})
        if path == "/logo.png":
            return self._send(200, open(hermea.LOGO_PNG, "rb").read(), "image/png", "max-age=3600")
        if not self._token_ok(q):
            if path.startswith("/api"):
                return self._safe_send(403, {"error": tr("open_via_app")})
            return self._send(403, "<h3 style='font-family:sans-serif'>" + tr("open_via_app") + "</h3>", "text/html; charset=utf-8")
        if self.lan and path in LOCAL_ONLY:
            return self._safe_send(403, {"error": tr("mac_only")})
        self._seen()
        fn = GET_ROUTES.get(path)
        if not fn:
            return self._safe_send(404, {"error": "не найдено"})
        return self._run(fn, Req(self, path, q))

    # --- POST
    def do_POST(self):
        try:
            return self._post()
        except (BrokenPipeError, ConnectionResetError):
            pass
        except Exception as e:
            traceback.print_exc()
            self._safe_send(500, {"error": friendly(e)})

    def _post(self):
        global CLOSED_AT
        u = urlparse(self.path)
        q, path = parse_qs(u.query), u.path
        if not self._host_ok() or not self._token_ok(q):
            return self._safe_send(403, {"error": tr("no_access")})
        if path == "/api/bye":                 # окно закрывают (iPad убрал Safari — программа на Маке остаётся)
            if not self.lan:
                CLOSED_AT = time.time()
            return self._send(200, {"ok": True})
        if self.lan and path in LOCAL_ONLY:
            return self._safe_send(403, {"error": tr("mac_only")})
        self._seen()
        r = Req(self, path, q)
        if path in RAW_POST:
            return self._run(RAW_POST[path], r)
        fn = POST_ROUTES.get(path)
        if not fn:
            return self._safe_send(404, {"error": "не найдено"})
        try:
            r.body = json.loads(r.read() or b"{}") if r.n else {}
        except ValueError as e:
            return self._safe_send(400, {"error": friendly(e)})
        return self._run(fn, r)


class LanHandler(Handler):
    """Тот же сервер для iPad в Wi‑Fi: свой постоянный ключ, адреса только этой сети.
    iPad не считается «открытым окном» Мака: значок Hermea на Маке по-прежнему открывает окно."""
    lan = True

    def _host_ok(self):
        return app_ipad.host_ok(self.headers.get("Host", ""))

    def _key(self):
        return app_ipad.key()

    def _seen(self):
        LAN["seen"] = time.time()


def lan_apply():
    """Включить или выключить сервер для iPad по настройке (порт держит прошлый запуск — пробуем ещё)."""
    with LOCK:
        if LAN["busy"]:
            return
        LAN["busy"] = True
    try:
        if SETTINGS.get("ipad"):
            app_ipad.key()
            for i in range(20):
                if LAN["srv"] or not SETTINGS.get("ipad"):
                    break
                try:
                    srv = ThreadingHTTPServer(("0.0.0.0", app_ipad.LAN_PORT), LanHandler)
                except OSError as e:
                    LAN["error"] = tr("ipad_port", port=app_ipad.LAN_PORT) if i >= 5 else ""
                    log("iPad: порт занят", e)
                    time.sleep(1.5)
                    continue
                srv.daemon_threads = True
                LAN.update(srv=srv, error="")
                threading.Thread(target=srv.serve_forever, kwargs={"poll_interval": 0.5}, daemon=True).start()
                log(f"iPad: окно в Wi‑Fi на порту {app_ipad.LAN_PORT}")
            app_ipad.keep_awake(LAN["srv"] is not None)
        elif LAN["srv"]:
            srv = LAN["srv"]
            LAN.update(srv=None, error="")
            srv.shutdown()
            srv.server_close()
            app_ipad.keep_awake(False)
            log("iPad: выключено")
    finally:
        LAN["busy"] = False


# ======================================================================= закрытие, подбор, запуск
def shutdown():
    log("выход")
    app_undo.sweep(everything=True)
    try:
        if open(PORT_FILE, encoding="utf-8").read().split()[0] == str(PORT):
            os.remove(PORT_FILE)
    except Exception:
        pass
    os._exit(0)


def match_pools():
    """Все объявления, которые программа уже собрала, — для подбора клиентам."""
    with app_owners.LOCK:
        live = [a for a in app_owners.DATA["ads"].values() if app_owners.is_live(a) or a.get("status") == "agreed"]
    with app_searches.LOCK:
        srch = [i for s in app_searches.DATA.get("searches") or [] for i in (s.get("items") or [])]
    return [([a for a in live if a.get("src") != "olx"], "owner"), ([a for a in live if a.get("src") == "olx"], "olx"),
            (srch, "search"), (app_market.latest(), "market")]


def today_view():
    """Экран «Сегодня»: всё, что надо сделать за день, из разных вкладок — одним списком."""
    day = dt.date.today()
    d0, d1 = day.isoformat(), (day + dt.timedelta(days=1)).isoformat()
    now = time.time()
    clients = app_clients.all_clients()
    names = {c["id"]: (c.get("name") or "").strip() for c in clients}
    calls = [dict(x, phone_pretty=app_calls.pretty_phone(x.get("phone", ""))) for x in app_calls.due()]
    calls.sort(key=lambda x: x.get("remind") or "")
    silent = []
    for c in clients:
        n = app_clients.silent_days(c, now)
        if n is not None and n >= 2:
            silent.append({"id": c["id"], "name": names[c["id"]], "days": n, "status": c.get("status"),
                           "phone": c.get("phone", ""), "lang": c.get("lang", "ua")})
    silent.sort(key=lambda x: -x["days"])
    shows = [{"id": c["id"], "name": names[c["id"]], "when": e["when"], "text": e.get("text", ""), "day": e["when"][:10]}
             for c in clients if c.get("status") not in ("deal", "lost")
             for e in c.get("log") or [] if e.get("kind") == "show" and (e.get("when") or "")[:10] in (d0, d1)]
    shows.sort(key=lambda x: x["when"])
    mnew = match_new_counts()
    matches = sorted(({"id": cid, "name": names.get(cid, ""), "n": n} for cid, n in mnew.items()), key=lambda x: -x["n"])
    return {"date": d0, "tomorrow": d1, "calls": calls, "silent": silent, "shows": shows, "matches": matches,
            "svk_done": app_svk.today_touched(), "goals": app_svk.goals(d0), "owners_hot": app_owners.hot_to_call(),
            "searches_new": sum(app_searches.new_count(s) for s in app_searches.DATA.get("searches") or [])}


def match_new_counts():
    """Сколько новых подходящих квартир у каждого клиента в работе."""
    out = {}
    try:
        pools = match_pools()
        for c in app_clients.all_clients():
            if c.get("status") in ("deal", "lost"):
                continue
            r = app_match.match(c, pools)
            n = sum(1 for i in r["items"] if i["new"])
            if n:
                out[c["id"]] = n
    except Exception as e:
        log("подбор:", e)
    return out


def watchdog():
    """Закрываемся, когда окна нет и работы нет: сразу после закрытия окна или через 3 минуты тишины.
    Сон компьютера тишиной не считается: после пробуждения окну даём время снова отозваться."""
    global LAST_SEEN
    prev = time.time()
    while True:
        time.sleep(2)
        now = time.time()
        if now - prev > 30:              # часы прыгнули: компьютер спал, а не окно молчало
            log(f"компьютер спал {int(now - prev)} с — жду окно")
            LAST_SEEN = now
        prev = now
        app_undo.sweep()
        # включён iPad — программа ждёт его и без окна на Маке; уходят фото в Telegram — тоже не обрываем
        if busy() or LAN["srv"] is not None or hermea.tg_busy():
            continue
        closed = CLOSED_AT and LAST_SEEN < CLOSED_AT and now - CLOSED_AT > 4
        if closed or now - LAST_SEEN > IDLE_EXIT:
            shutdown()


def serve(open_window_fn=None, preferred_port=47615, running_instance=None):
    global PORT, SRV
    load_settings()
    app_searches.init(PROG)
    app_update.init(PROG)
    app_svk.init(PROG)
    app_clients.init(PROG)
    app_market.init(PROG)
    app_owners.init(PROG)
    app_calls.init(PROG)
    app_ipad.init(PROG)
    app_searches.ON_DROP["fn"] = on_search_drop
    app_searches.COMPARE["fn"] = app_market.compare
    if os.environ.get("HERMEA_PORT"):
        preferred_port = int(os.environ["HERMEA_PORT"])
    srv = None
    try:
        srv = ThreadingHTTPServer(("127.0.0.1", preferred_port), Handler)
    except OSError:
        url = running_instance() if running_instance else None
        if url:                       # второй запуск успел раньше — просто показываем его окно
            if open_window_fn:
                open_window_fn(url)
            return
        srv = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    srv.daemon_threads = True
    SRV = srv
    PORT = srv.server_address[1]
    with open(PORT_FILE, "w", encoding="utf-8") as f:
        f.write(f"{PORT} {TOKEN}\n")
    sys.stdout = Tee(sys.__stdout__)
    log(f"Hermea: окно на порту {PORT}")
    WORKER.start()
    threading.Thread(target=watchdog, daemon=True).start()
    if SETTINGS.get("ipad"):
        threading.Thread(target=lan_apply, daemon=True).start()
    if not os.environ.get("HERMEA_OFFLINE"):          # автотесты: без сети и фоновых проверок
        threading.Thread(target=tg_check, daemon=True).start()
        threading.Thread(target=app_searches.loop, args=(search_session, on_search_new, log), daemon=True).start()
        threading.Thread(target=update_loop, daemon=True).start()
        threading.Thread(target=svk_reminder_loop, daemon=True).start()
        threading.Thread(target=app_market.loop, args=(search_session, log), daemon=True).start()
        threading.Thread(target=app_owners.loop, args=(search_session, log), daemon=True).start()
        threading.Thread(target=digest_loop, daemon=True).start()
    url = f"http://127.0.0.1:{PORT}/?t={TOKEN}"
    if open_window_fn:
        threading.Thread(target=open_window_fn, args=(url,), daemon=True).start()
    else:
        print(url, flush=True)
    try:
        srv.serve_forever(poll_interval=0.5)
    finally:
        shutdown()
