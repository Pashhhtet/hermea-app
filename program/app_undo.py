"""«Вернуть»: всё, что убрали в окне, можно поставить на место ещё несколько минут.

Удаление кладёт сюда функцию, которая возвращает запись, и получает номер. Окно показывает кнопку «Вернуть»
и присылает этот номер на /api/undo. Живёт в памяти, пока программа открыта. Совместимо с Python 3.9.
"""
import secrets
import threading
import time
from collections import OrderedDict

KEEP = 900                  # сколько секунд можно вернуть (кнопка в окне видна меньше)
MAX = 60
LOCK = threading.RLock()
_ITEMS = OrderedDict()      # номер -> (когда убрали, вернуть(), забыть())


def add(back, forget=None):
    """back() вернёт убранное. forget() — если так и не вернули: удалить то, что держали ради этого."""
    uid = secrets.token_hex(6)
    with LOCK:
        _ITEMS[uid] = (time.time(), back, forget)
    sweep()
    return uid


def run(uid):
    """Вернуть убранное. -> что ответила back(). KeyError — уже вернули или время вышло."""
    sweep()
    with LOCK:
        _, back, _ = _ITEMS.pop(uid)
    return back()


def sweep(everything=False):
    """Забыть старое (everything — всё: программа закрывается)."""
    old = []
    with LOCK:
        for uid in list(_ITEMS):
            if everything or len(_ITEMS) > MAX or time.time() - _ITEMS[uid][0] > KEEP:
                old.append(_ITEMS.pop(uid)[2])
            else:
                break
    for forget in old:
        if forget:
            try:
                forget()
            except Exception:
                pass
