"""Проверка перед релизом: один и тот же CSS-класс не должен задаваться
в разных файлах (вкладки ломают друг другу вёрстку).

python3 tools/css_check.py  -> печатает совпадения, код выхода 1 если есть новые.
Разрешённые общие классы перечислены в SHARED (они общие намеренно).
"""
import re
import sys
from pathlib import Path

APP = Path(__file__).resolve().parent.parent / "program" / "app"

# классы, которые намеренно стилизуются в нескольких файлах (контекстные правки)
SHARED = {"seg", "tag", "pop"}
# общий слой: motion.css подключается последним и добавляет кнопкам и строкам всех вкладок отклик на нажатие
LAYERS = {"motion.css"}


def blocks(text):
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    for m in re.finditer(r"([^{}]+)\{", text):
        sel = m.group(1).strip()
        if sel.startswith("@") or not sel:
            continue
        yield sel


def first_classes(sel):
    """Классы, стоящие в начале каждого селектора (не уточнённые родителем)."""
    out = set()
    for part in sel.split(","):
        part = part.strip()
        part = re.sub(r"^html\[[^\]]*\]\s*", "", part)
        m = re.match(r"\.([A-Za-z0-9_-]+)", part)
        if m and " " not in part.split(":")[0].strip() and ">" not in part:
            out.add(m.group(1))
        elif m:
            out.add(m.group(1))
    return out


def sources():
    for p in sorted(APP.glob("*.css")):
        if p.name not in LAYERS:
            yield p.name, p.read_text(encoding="utf-8")
    html = (APP / "index.html").read_text(encoding="utf-8")
    for i, m in enumerate(re.finditer(r"<style[^>]*>(.*?)</style>", html, flags=re.S)):
        yield "index.html", m.group(1)


def class_words(text):
    """Все слова из class="…" в шаблонах, вместе с тем, что подставляется в ${…}."""
    for m in re.finditer(r'(?:class|className)\s*=\s*"', text):
        i, depth, out = m.end(), 0, ""
        while i < len(text) and (depth or text[i] != '"'):
            if text[i:i + 2] == "${":
                depth, i = depth + 1, i + 2
                continue
            if text[i] == "}" and depth:
                depth, i, out = depth - 1, i + 1, out + " "
                continue
            out, i = out + text[i], i + 1
        yield set(re.findall(r"[a-z][\w-]*", out))


def window_clashes():
    """Класс слоя на всё окно (position: fixed) на чужом элементе: строка списка раскроется на весь экран и закроет кнопки.
    Так было с .gone («нет связи») и строкой собственника «снято с сайта»."""
    fixed, bare = {}, set()
    for name, text in [(p.name, p.read_text(encoding="utf-8")) for p in sorted(APP.glob("*.css"))]:
        for sel, body in re.findall(r"([^{}]+)\{([^{}]*)\}", re.sub(r"/\*.*?\*/", "", text, flags=re.S)):
            for part in sel.split(","):
                m = re.fullmatch(r"(?:html\[[^\]]*\]\s*)?\.([\w-]+)", part.strip())
                if m:
                    bare.add(m.group(1))
                    if re.search(r"position:\s*fixed", body):
                        fixed[m.group(1)] = name
    out = set()
    for p in sorted(APP.glob("*.js")) + [APP / "index.html"]:
        text = p.read_text(encoding="utf-8")
        for words in class_words(text):
            for c in words & set(fixed):
                if words & bare - {c}:
                    out.add(f"{p.name}: .{c} ({fixed[c]}) вместе с .{sorted(words & bare - {c})[0]}")
        for m in re.finditer(r"classList\.(?:add|toggle)\(([^)]*)\)", text):
            out.update(f"{p.name}: classList .{c} ({fixed[c]})" for c in re.findall(r'"([\w-]+)"', m.group(1)) if c in fixed)
    return sorted(out)


def main():
    seen = {}
    for name, text in sources():
        for sel in blocks(text):
            # только «голые» правила вида .cls{...} или .cls:hover / .cls.mod — именно они текут в другие вкладки
            for part in sel.split(","):
                part = re.sub(r"^html\[[^\]]*\]\s*", "", part.strip())
                m = re.match(r"\.([A-Za-z0-9_-]+)(?=[:.\[]|$)", part)
                if m:
                    seen.setdefault(m.group(1), set()).add(name)
    bad = {k: v for k, v in seen.items() if len(v) > 1 and k not in SHARED}
    for k, v in sorted(bad.items()):
        print(f".{k}: {', '.join(sorted(v))}")
    clashes = window_clashes()
    for x in clashes:
        print("слой на всё окно попадёт на чужой элемент (задайте его по id):", x)
    return 1 if bad or clashes else 0


if __name__ == "__main__":
    sys.exit(main())
