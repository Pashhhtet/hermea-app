"""Hermea на iPad: то же окно по Wi‑Fi с Мака (Настройки → «Hermea на iPad»).

Всё считает и обрабатывает Мак; iPad открывает окно в Safari (или значком на экране «Домой»).
Второй сервер слушает сеть на постоянном порту LAN_PORT и пускает только со своим ключом
(файл .ipad_key рядом с программой; «Сменить ключ» отключает старые ссылки).
Здесь — ключ, адреса Мака в сети, QR-код (SVG через reportlab, новых библиотек не нужно),
проверка заголовка Host и «не засыпать, пока Мак от сети». Совместимо с Python 3.9.
"""
import ipaddress
import os
import secrets
import socket
import subprocess
import sys

LAN_PORT = int(os.environ.get("HERMEA_LAN_PORT") or 47616)
STATE = {"key": "", "awake": None}
KEY_FILE = None


def init(prog):
    global KEY_FILE
    KEY_FILE = os.path.join(prog, ".ipad_key")


# ======================================================================= ключ
def key(new=False):
    """Постоянный ключ iPad (переживает перезапуск и обновления, в отличие от ключа окна Мака)."""
    if STATE["key"] and not new:
        return STATE["key"]
    k = ""
    if not new:
        try:
            k = open(KEY_FILE, encoding="utf-8").read().strip()
        except Exception:
            k = ""
    if len(k) < 16:
        k = secrets.token_urlsafe(18)
        with open(KEY_FILE, "w", encoding="utf-8") as f:
            f.write(k + "\n")
        try:
            os.chmod(KEY_FILE, 0o600)
        except Exception:
            pass
    STATE["key"] = k
    return k


# ======================================================================= адреса Мака в сети
def host_name():
    """Имя Мака в сети (Bonjour): «pavels-macbook-air.local» — не меняется, когда роутер выдаёт другой IP."""
    name = ""
    if sys.platform == "darwin":
        try:
            name = subprocess.run(["scutil", "--get", "LocalHostName"], capture_output=True, text=True,
                                  timeout=5).stdout.strip()
        except Exception:
            name = ""
    if not name:
        name = socket.gethostname().split(".")[0]
    name = "".join(ch for ch in name if ch.isalnum() or ch == "-")
    return (name + ".local") if name else ""


def lan_ip():
    """IP Мака в Wi‑Fi (пакет никуда не уходит: UDP-сокет только выбирает сетевую карту)."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("192.168.255.255", 1))
        ip = s.getsockname()[0]
    except Exception:
        ip = ""
    finally:
        s.close()
    return "" if ip.startswith("127.") else ip


def links():
    k = key()
    out = []
    name, ip = host_name(), lan_ip()
    if name:
        out.append({"kind": "name", "url": f"http://{name}:{LAN_PORT}/?t={k}", "host": f"{name}:{LAN_PORT}"})
    if ip:
        out.append({"kind": "ip", "url": f"http://{ip}:{LAN_PORT}/?t={k}", "host": f"{ip}:{LAN_PORT}"})
    for x in out:
        x["qr"] = qr_svg(x["url"])
    return out


_CGNAT = ipaddress.ip_network("100.64.0.0/10")     # Tailscale и похожие сети «из дома в офис»


def host_ok(host):
    """Заголовок Host: только адреса этой сети, а не чужой домен (защита от DNS rebinding)."""
    h = (host or "").strip().lower()
    if h.startswith("["):
        name, _, port = h[1:].partition("]")
        port = port.lstrip(":")
    else:
        name, _, port = h.rpartition(":") if h.count(":") == 1 else (h, "", "")
    if port and port != str(LAN_PORT):
        return False
    if not name:
        return False
    if name.endswith(".local") or name.endswith(".ts.net") or name == "localhost":
        return True
    try:
        ip = ipaddress.ip_address(name)
    except ValueError:
        return False
    return ip.is_private or ip.is_loopback or ip.is_link_local or (ip.version == 4 and ip in _CGNAT)


# ======================================================================= QR-код
def qr_svg(text):
    """QR-код ссылки картинкой SVG; без reportlab — пустая строка (тогда в окне только ссылка)."""
    try:
        from reportlab.graphics.barcode import qrencoder as qe
    except Exception:
        return ""
    q = None
    for v in range(1, 41):
        try:
            q = qe.QRCode(v, qe.QRErrorCorrectLevel.M)
            q.addData(text)
            q.make()
            break
        except Exception:
            q = None
    if q is None:
        return ""
    n, b = q.getModuleCount(), 3
    d = "".join(f"M{c + b} {r + b}h1v1h-1z" for r in range(n) for c in range(n) if q.isDark(r, c))
    s = n + 2 * b
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {s} {s}" shape-rendering="crispEdges">'
            f'<rect width="{s}" height="{s}" fill="#fff"/><path d="{d}" fill="#1D2A2E"/></svg>')


# ======================================================================= не засыпать
def keep_awake(on):
    """macOS: пока включено и Мак от сети — не засыпает сам (caffeinate -s). От батареи — как обычно."""
    p = STATE.get("awake")
    if on and sys.platform == "darwin" and (p is None or p.poll() is not None):
        try:
            STATE["awake"] = subprocess.Popen(["caffeinate", "-s", "-w", str(os.getpid())],
                                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except Exception:
            STATE["awake"] = None
    elif not on and p is not None:
        try:
            p.terminate()
        except Exception:
            pass
        STATE["awake"] = None
