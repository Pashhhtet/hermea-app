"""Ссылки из программы (объявления Otodom/OLX) — в нужном профиле Chrome.

Без настройки Mac/Windows отдают ссылку Chrome, а тот открывает её в профиле, который
выберет сам (часто не тот Google-аккаунт). В настройках можно выбрать профиль — тогда
ссылка всегда идёт в него (--profile-directory). Список профилей Chrome хранит в «Local State».
"""
import json
import os
import subprocess
import sys


def local_state_path():
    if sys.platform == "darwin":
        return os.path.expanduser("~/Library/Application Support/Google/Chrome/Local State")
    if os.name == "nt":
        return os.path.join(os.environ.get("LOCALAPPDATA", ""), "Google", "Chrome", "User Data", "Local State")
    return os.path.expanduser("~/.config/google-chrome/Local State")


def profiles(path=None):
    """-> [{"dir": "Profile 2", "name": "Pavel", "email": "..."}] по алфавиту; [] если Chrome нет."""
    try:
        with open(path or local_state_path(), encoding="utf-8") as f:
            cache = json.load(f).get("profile", {}).get("info_cache", {})
    except Exception:
        return []
    out = []
    for d, p in cache.items():
        if isinstance(p, dict):
            out.append({"dir": d, "name": str(p.get("name") or d), "email": str(p.get("user_name") or "")})
    return sorted(out, key=lambda x: (x["name"].lower(), x["dir"]))


MAC_CHROME = ("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
              os.path.expanduser("~/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"))


def chrome_exe():
    if sys.platform == "darwin":
        # сам файл Chrome, а не «open -na»: -n каждый раз запускал новый Chrome и новое окно,
        # а так уже открытый Chrome просто добавляет вкладку в своё окно
        for exe in MAC_CHROME:
            if os.path.exists(exe):
                return exe
        return ""
    if os.name != "nt":
        return ""
    local = os.environ.get("LOCALAPPDATA", "")
    for exe in (r"C:\Program Files\Google\Chrome\Application\chrome.exe",
                r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
                os.path.join(local, r"Google\Chrome\Application\chrome.exe")):
        if os.path.exists(exe):
            return exe
    return ""


def command(url, profile=""):
    """Команда, которой открываем ссылку; None — обычным способом системы."""
    if profile:
        exe = chrome_exe()
        if exe:
            return [exe, "--profile-directory=" + profile, url]
        if sys.platform == "darwin":
            return ["open", "-na", "Google Chrome", "--args", "--profile-directory=" + profile, url]
    if sys.platform == "darwin":
        return ["open", url]
    return None


# Mac: добавить вкладку в последнее обычное окно Chrome (не в окно самой Hermea).
# Запуск файла Chrome с --profile-directory каждый раз открывал новое окно.
MAC_TAB_SCRIPT = """
on run argv
  set theUrl to item 1 of argv
  tell application "System Events" to set isRunning to (exists process "Google Chrome")
  if not isRunning then return "none"
  tell application "Google Chrome"
    repeat with w in windows
      try
        if mode of w is "normal" then
          set u to URL of active tab of w
          if u does not start with "http://127.0.0.1" and u does not start with "http://localhost" then
            tell w to make new tab with properties {URL:theUrl}
            set index of w to 1
            activate
            return "ok"
          end if
        end if
      end try
    end repeat
  end tell
  return "none"
end run
"""


def mac_new_tab(url):
    try:
        r = subprocess.run(["osascript", "-e", MAC_TAB_SCRIPT, url], capture_output=True, text=True, timeout=8)
        return r.returncode == 0 and r.stdout.strip() == "ok"
    except Exception:
        return False


def open_url(url, profile=""):
    if sys.platform == "darwin" and mac_new_tab(url):
        return
    if profile and profile not in {p["dir"] for p in profiles()}:
        profile = ""                         # профиль удалили — не теряем ссылку
    cmd = command(url, profile)
    if cmd:
        kw = {"start_new_session": True} if os.name != "nt" else {}   # Chrome живёт сам, не как часть Hermea
        subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **kw)
    else:
        import webbrowser
        webbrowser.open(url)
