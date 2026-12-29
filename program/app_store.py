"""Чтение и запись файлов данных программы (app_*.json, пометки квартир).

Два правила, чтобы не терять данные:
1. Запись всегда через временный файл и подмену (os.replace): если программа упадёт
   посреди записи, старый файл останется целым.
2. Если файл есть, но не читается (испорчен, конфликт синхронизации iCloud и т. п.),
   его НЕ перезаписываем молча: копия уходит в «имя.broken-ДАТА.json», имя файла
   попадает в BROKEN, и окно показывает предупреждение. Программа продолжает работу
   с пустыми данными, а старые данные лежат рядом и их можно вернуть.
"""
import json
import os
import shutil
import sys
import threading
import time

BROKEN = []                  # [{"file": "app_clients.json", "copy": "app_clients.broken-…json", "error": "…"}]
_ASIDE = {}                  # путь -> (время, размер) испорченного файла, копию которого уже сделали
_LOCK = threading.Lock()


def _log(*a):
    print("[store]", *a, file=sys.stderr, flush=True)


def load_json(path, default, valid=None):
    """Содержимое JSON-файла или default (вызывается без аргументов), если файла нет.

    valid(data) -> bool: проверка формата; не прошёл — файл считается испорченным.
    """
    if not path or not os.path.exists(path):
        return default()
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        if valid is not None and not valid(data):
            raise ValueError("неожиданный формат")
        return data
    except Exception as e:
        _set_aside(path, e)
        return default()


def _set_aside(path, err):
    # окно спрашивает данные каждые 3 секунды: у того же испорченного файла вторая копия не нужна
    try:
        st = os.stat(path)
        mark = (st.st_mtime_ns, st.st_size)
    except OSError:
        mark = None
    if mark and _ASIDE.get(path) == mark:
        return
    base, ext = os.path.splitext(path)
    stamp, n = time.strftime("%Y%m%d-%H%M%S"), 1
    copy = f"{base}.broken-{stamp}{ext or '.json'}"
    while os.path.exists(copy):                  # две поломки за секунду не затирают друг друга
        n += 1
        copy = f"{base}.broken-{stamp}-{n}{ext or '.json'}"
    try:
        shutil.copy2(path, copy)
        _ASIDE[path] = mark
    except Exception as e:
        _log("не смог отложить испорченный файл", path, e)
        copy = ""
    _log("файл не читается, отложен:", path, "->", copy, "|", err)
    with _LOCK:
        if not any(b["file"] == os.path.basename(path) for b in BROKEN):
            BROKEN.append({"file": os.path.basename(path), "copy": os.path.basename(copy), "error": str(err)[:200]})


def save_json(path, data, indent=None):
    """Атомарная запись: временный файл, сброс на диск, подмена."""
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=indent)
        f.flush()
        try:
            os.fsync(f.fileno())
        except OSError:
            pass
    os.replace(tmp, path)


_SKIPS = {}


def skipped(where, err, limit=5):
    """Пропущенная запись (объявление не разобралось и т. п.): в журнал, но не больше limit раз на место.

    Если сайт поменял формат, это видно в журнале, а не только по пустому списку.
    """
    n = _SKIPS.get(where, 0) + 1
    _SKIPS[where] = n
    if n <= limit:
        _log(f"пропущено ({where}):", repr(err)[:200] + (" — дальше не пишу" if n == limit else ""))
