"""Папки и файлы программы Hermea: где лежат _program, «Hermea Photo», логотип, модели, telegram.txt."""
import os

PROG = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(PROG)                    # папка «Hermea Photo»
LINKS_NAME = "ссылки.txt"
DONE = os.path.join(PROG, "готово.txt")
FONT = os.path.join(PROG, "CormorantGaramond-600.woff2")
LOGO_PNG = os.path.join(PROG, "logo.png")        # если положить свой логотип — будет использован он
MODEL = os.path.join(PROG, "big-lama.pt")
SR_MODEL = os.path.join(PROG, "realesr-general-x4v3.pth")
GOLD = (205, 168, 96)


def _find(name):
    """Файл может лежать и в _program, и уровнем выше — берём тот, что есть."""
    for d in (PROG, ROOT):
        for n in (name, name + ".txt"):   # Windows прячет расширения: бывает «telegram.txt.txt»
            p = os.path.join(d, n)
            if os.path.exists(p):
                return p
    return os.path.join(ROOT, name)


def read_text(path):
    """Читает текстовый файл в любой кодировке, которую мог выбрать Блокнот."""
    raw = open(path, "rb").read()
    if raw.startswith(b"\xff\xfe") or raw.startswith(b"\xfe\xff"):
        return raw.decode("utf-16")
    if len(raw) > 4 and raw[1:2] == b"\x00" and raw[3:4] == b"\x00":
        return raw.decode("utf-16-le")
    for enc in ("utf-8-sig", "cp1251", "cp1250"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            pass
    return raw.decode("utf-8", "ignore")
