"""torch загружается один раз за запуск программы.

Если первая загрузка упала (на Windows чаще всего не хватает Microsoft Visual C++ Redistributable),
повторный `import torch` в том же процессе падает уже с непонятной ошибкой
«torch can only be initialized once per process». Поэтому запоминаем первую, настоящую ошибку
и дальше сразу отдаём её, не трогая torch ещё раз.
"""
import io
import os
import threading

_LOCK = threading.Lock()
_TORCH = None
_ERR = None

VC_REDIST = "https://aka.ms/vs/17/release/vc_redist.x64.exe"


def _hint(e):
    msg = f"{type(e).__name__}: {e}".strip()
    if os.name == "nt" and any(s in msg for s in ("DLL", "WinError", ".dll", "c10")):
        msg += (" — на этом компьютере не хватает Microsoft Visual C++ Redistributable."
                f" Установи его ({VC_REDIST}) и перезапусти Hermea")
    return msg


def get():
    """-> модуль torch или RuntimeError с первой настоящей причиной."""
    global _TORCH, _ERR
    with _LOCK:
        if _TORCH is not None:
            return _TORCH
        if _ERR is None:
            try:
                import torch
                _TORCH = torch
                return torch
            except Exception as e:
                _ERR = _hint(e)
        raise RuntimeError("torch не загрузился: " + _ERR)


def error():
    """Почему torch не загрузился (или None)."""
    return _ERR


def load_script(path):
    """Модель TorchScript (big-lama.pt) -> модуль на процессоре.
    Читаем файл сами и отдаём байты: на Windows torch не открывает пути с кириллицей («Рабочий стол»).
    В torch 2.16 torch.jit.load убрали из открытых функций, сама загрузка пока лежит в _serialization."""
    torch = get()
    with open(path, "rb") as f:
        data = io.BytesIO(f.read())
    load = getattr(torch.jit, "load", None)
    if load is None:
        try:
            from torch.jit._serialization import load
        except ImportError:
            raise RuntimeError(f"torch {torch.__version__} больше не читает эту модель, нужен torch<2.16")
    return load(data, map_location="cpu")
