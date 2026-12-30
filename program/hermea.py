#!/usr/bin/env python3
"""HERMEA: обработка фото квартир.
Сайты: Otodom, OLX, Adresowo, Gratka, Morizon, Lento, Tabelaofert, Warsawhomes (+ попытка для любых других).

1. Вставь ссылки на объявления в «ссылки.txt» (по одной на строку).
2. Запусти «Запустить.command».

Для каждой квартиры в папке «Hermea Photo» появится отдельная папка:
    <Район, улица - N pok M m2>/
        hermea/     готовые фото (без знака Otodom, цветокоррекция, логотип)
        oryginal/   исходники
        opis.txt    черновик описания (на украинском или на языке из «Язык описания»)
Уже обработанные ссылки пропускаются (список в _program/готово.txt).
"""
import io, os, re, sys, time, traceback
from collections import OrderedDict

import app_store
try:
    sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

import cv2
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sites  # noqa: E402
import quality  # noqa: E402

# Части программы разнесены по модулям; здесь их имена доступны как раньше (hermea.tg_call, hermea.opis…)
from hermea_paths import (DONE, FONT, GOLD, LINKS_NAME, LOGO_PNG, MODEL, PROG, ROOT, SR_MODEL,  # noqa: E402,F401
                          _find, read_text)
from hermea_texts import NO_FEE_LINE, OPIS_T, TEXT_LANGS, opis, pln  # noqa: E402,F401
from hermea_fx import (CvFill, Lama, add_logo, clarity, enhance, is_floor_plan, lift_dark, tame_cast, tone,  # noqa: E402,F401
                       vibrance, watermark_mask, white_balance, _merge_boxes)
from hermea_tg import (PENDING, TG_CAPTION_MAX, TG_CONF, TG_MAX_PHOTOS, _save_chat, tg_busy, tg_call,  # noqa: E402,F401
                       tg_config, tg_find_chat, tg_pending, tg_pending_add, tg_pending_done, tg_pending_flush,
                       tg_send, tg_send_now, tg_setup)


# ======================================================================= сеть
def http():
    from curl_cffi import requests
    s = requests.Session(impersonate="chrome")
    s.headers.update({"Accept-Language": "pl-PL,pl;q=0.9"})
    return s


def folder_name(i):
    area = i["sub"] or i["district"]
    street = i["street"].replace("ul. ", "")
    place = ", ".join(x for x in [area, street if street != area else ""] if x)
    size = " ".join(x for x in [f"{i['rooms']} pok" if i.get("rooms") else "", f"{i['area']} m2" if i.get("area") else ""] if x)
    name = " - ".join(x for x in [place, size] if x) or f"{i['site']} {i['id']}"
    name = re.sub(r'[\\/:*?"<>|]', "", name).strip() or i["id"]
    path = os.path.join(ROOT, "Квартиры", name)
    if os.path.exists(path):              # квартиру обрабатывают повторно — новая папка, старую не трогаем
        base = path = f"{path} ({i['id']})"
        n = 2
        while os.path.exists(path):
            path = f"{base} {n}"
            n += 1
    return path


# ======================================================================= main
NET_WAITS = (3, 8, 20, 45)   # паузы между повторами, если пропал интернет


def hi_res(url):
    """Otodom/OLX по умолчанию отдают 1280px с сильным сжатием — просим 2560px, качество 92."""
    if "apollo.olxcdn.com" in url:
        return url.split(";")[0] + ";s=2560x1920;q=92"
    return url


def pause(sec, alive=None):
    """Подождать сеть. alive() спрашиваем несколько раз в секунду: отменили обработку — он прервёт ожидание."""
    end = time.time() + sec
    while time.time() < end:
        if alive:
            alive()
        time.sleep(max(0, min(.3, end - time.time())))


def download(sess, url, alive=None):
    tries = [url]
    if hi_res(url) != url:
        tries.insert(0, hi_res(url))
    if "/adpics/original/" in url:
        tries.append(url.replace("/adpics/original/", "/adpics/large/"))
    last = None
    for u in tries:
        for n, wait in enumerate((0,) + NET_WAITS):
            if wait:
                print(f"      нет связи, жду {wait} с и пробую ещё раз...", flush=True)
                pause(wait, alive)
            try:
                r = sess.get(u, timeout=60)
                if r.status_code == 200 and len(r.content) > 2000:
                    return r.content
                last = f"код {r.status_code}"
                if r.status_code < 500 and r.status_code != 429:
                    break          # 404 и т.п. — повтор не поможет
            except Exception as e:
                last = e
    raise RuntimeError(f"не скачал фото ({last})")


def with_retries(fn, what, alive=None):
    last = None
    for wait in (0,) + NET_WAITS:
        if wait:
            print(f"    нет связи ({what}), жду {wait} с и пробую ещё раз...", flush=True)
            pause(wait, alive)
        try:
            return fn()
        except Exception as e:
            last = e
            msg = str(e)
            # ошибки сети — повторяем; остальные (нет данных, капча и т.п.) — сразу наверх
            if not any(x in msg for x in ("connect", "Connect", "resolve", "getaddrinfo", "timed out",
                                          "Timeout", "timeout", "Network", "network", "reset",
                                          "Errno", "SSL", "EOF", "curl: (")):
                raise
    raise last


_LAMA = None
_SR = False


def super_res():
    global _SR
    if _SR is False:
        _SR = None
        if os.path.exists(SR_MODEL):
            try:
                _SR = quality.SuperRes(SR_MODEL)
            except Exception as e:
                print(f"  (нейросеть чёткости не загрузилась: {e})")
        else:
            print("  (нет нейросети чёткости — запусти установку ещё раз)")
    return _SR


def lama():
    global _LAMA
    if _LAMA is None:
        try:
            _LAMA = Lama(MODEL)
        except Exception as e:
            # не пробуем снова в этом запуске: повторный import torch падает с непонятной ошибкой
            print(f"  (нейросеть стирания не загрузилась: {e}; стираю без неё)")
            _LAMA = CvFill(str(e))
    return _LAMA


def process_photo(img, plan=False, watermark=None, extra_mask=None):
    """Одно фото: водяной знак, выравнивание, цвет, резкость, логотип -> (jpg, пометки).
    extra_mask — логотип другого агентства (logos.find_masks), стирается вместе со знаком Otodom."""
    tags = []
    mask = watermark_mask(img) if watermark == "otodom" else None
    if extra_mask is not None and extra_mask.any():
        mask = extra_mask if mask is None else cv2.bitwise_or(mask, extra_mask)
        tags.append("логотип агентства убран")
    if mask is not None:
        eraser = lama()
        img = eraser(img, mask)
        if eraser.fallback:
            tags.append("стёрто без нейросети")
    if not plan:
        img, how = quality.straighten(img)
        if how == "ok":
            tags.append("выровнено")
    # без нейросетевого «увеличения»: оно делало фото мыльными и «нарисованными»
    side = max(img.shape[:2])
    if side < 1280:
        img, _ = quality.upscale_to(img, 1280, None)
    if not plan:
        # «квадратики» сжатия Otodom на стенах и потолке: чистим до и после цветокоррекции
        img, _ = quality.deblock(img)
        img, dark = lift_dark(img)               # до чистки цвета: тогда стены выходят белыми, а не бежевыми
        if dark:
            tags.append("осветлено")
        img = enhance(img)
        img, flat = quality.deblock(img)
        img = quality.sharpen(img, amount=0.3, radius=0.8, threshold=3)
        img = quality.dither(img, flat)
    img = add_logo(img)
    ok, buf = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 93])
    return buf.tobytes(), tags


def _agency_masks(imgs, plans):
    """Логотип другого агентства (общий для всех фото объявления) ищем всегда: галочку забывали,
    и наш логотип ложился поверх чужого. Нет логотипа или меньше 3 фото -> маски None."""
    import logos
    masks = logos.find_masks(imgs, skip=[i for i, p in enumerate(plans) if p])
    if any(m is not None for m in masks):
        print("    нашёл логотип агентства — стираю")
    return masks


def process_listing(sess, url, progress=None, no_fee=False, lang=""):
    """progress(событие, **данные) — для окна приложения (Hermea.app); в консоли не нужен.
    Логотип другого агентства ищется по всем фото сразу, поэтому сначала скачиваем все."""
    def emit(ev, **kw):
        if progress:
            progress(ev, **kw)

    def alive():                  # обработку отменили — progress прервёт её исключением
        emit("wait")
    info = with_retries(lambda: sites.get_listing(sess, url), "страница объявления", alive)
    alive()                       # отменили, пока открывалось объявление: папку не заводим
    out = folder_name(info)
    existed = os.path.exists(out)
    orig, ready = os.path.join(out, "oryginal"), os.path.join(out, "hermea")
    os.makedirs(orig, exist_ok=True); os.makedirs(ready, exist_ok=True)
    seen, total, done = set(), len(info["images"]), []
    emit("listing", info=info, out=out, total=total, existed=existed)

    def fetch(k, im):
        """Скачать одно фото -> (k, im, img, plan) или None."""
        emit("download", k=k, total=total)
        try:
            data = download(sess, im["url"], alive)
        except Exception as e:
            alive()
            print(f"    ✗ фото {k}: {e}")
            return None
        if data in seen:          # одинаковые фото в объявлении
            return None
        seen.add(data)
        img = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
        if img is None or min(img.shape[:2]) < 200:
            return None
        ext = (re.search(r"\.(webp|jpe?g|png)", im["url"].lower()) or [None, "jpg"])[1]
        open(os.path.join(orig, f"{k:02d}.{ext}"), "wb").write(data)
        emit("downloaded", img=img)
        return k, im, img, bool(im.get("plan")) or is_floor_plan(img), f"{k:02d}.{ext}"

    got = [g for g in (fetch(k, im) for k, im in enumerate(info["images"], 1)) if g]
    total = len(got)
    emit("photos", total=total)
    masks = _agency_masks([g[2] for g in got], [g[3] for g in got])
    for k, ((_, im, img, plan, src), extra) in enumerate(zip(got, masks), 1):
        emit("photo_start", k=k, total=total)
        jpg, tags = process_photo(img, plan, info.get("watermark"), extra)
        done.append({"jpg": jpg, "src": src})
        emit("photo", k=k, n=len(done), total=total, jpg=done[-1]["jpg"])
        print(f"    фото {len(done)}/{total}" + (f" ({', '.join(tags)})" if tags else ""), flush=True)
    if not done:
        raise RuntimeError("ни одно фото не обработалось")
    # порядок фото — как в объявлении (кухню первой больше не ставим: агент сам решает, что показать первым)
    # пишем с конца, и p1 получает самое новое время: в окне выбора файлов (сортировка «Сегодня»,
    # новые сверху) фото идут p1, p2, p3… а не с последнего (обычно туалета)
    now = time.time()
    for n in range(len(done), 0, -1):
        fp = os.path.join(ready, f"p{n}_hermea.jpg")
        open(fp, "wb").write(done[n - 1]["jpg"])
        try:
            os.utime(fp, (now - n, now - n))
        except Exception:
            pass
    n = len(done)
    try:   # какое готовое фото из какого оригинала — для сравнения «до/после» в приложении
        meta = {"url": url, "site": info["site"], "id": info["id"], "created": time.strftime("%Y-%m-%d %H:%M"),
                "photos": {f"p{i}_hermea.jpg": d["src"] for i, d in enumerate(done, 1)}}
        app_store.save_json(os.path.join(out, ".hermea.json"), meta, indent=1)
    except Exception as e:                    # без пометок пропадёт только сравнение «до/после»
        print("  ✗ пометки квартиры:", e, flush=True)
    if no_fee:                     # длинный текст для Otodom/OLX — отдельным файлом (по умолчанию на польском)
        try:
            import otodom_text
            with open(os.path.join(out, "opis_otodom.txt"), "w", encoding="utf-8") as f:
                f.write(otodom_text.build(info, lang=lang or "pl"))
        except Exception as e:
            print("  ✗ текст для Otodom:", e)
    with open(os.path.join(out, "opis.txt"), "w", encoding="utf-8") as f:
        f.write(opis(info, no_fee, lang))
        f.write(f"\n---\nЧерновик, проверь перед публикацией.\nСайт: {info['site']}\nОригинал: {url}\nЗаголовок: {info['title']}\n")
    with open(DONE, "a", encoding="utf-8") as f:
        f.write(info["id"] + "\t" + url + "\n")
    return out, n


def _srgb(im):
    """Картинка PIL -> обычные цвета sRGB. iPhone снимает в более широком Display P3 и кладёт профиль в файл:
    без пересчёта цвета выходят блёклыми."""
    icc = im.info.get("icc_profile")
    if im.mode not in ("RGB", "CMYK", "L"):
        im = im.convert("RGB")
    if icc:
        try:
            from PIL import ImageCms
            src = ImageCms.ImageCmsProfile(io.BytesIO(icc))
            if "srgb" not in ImageCms.getProfileDescription(src).lower():
                return ImageCms.profileToProfile(im, src, ImageCms.createProfile("sRGB"), outputMode="RGB")
        except Exception as e:              # профиль испорчен или не от этой картинки — читаем как раньше
            print("  (цветовой профиль фото не прочитался:", e, ")", flush=True)
    return im.convert("RGB")


def _open_photo(path):
    from PIL import ImageOps
    with Image.open(path) as src:
        im = ImageOps.exif_transpose(src)
        return cv2.cvtColor(np.array(_srgb(im)), cv2.COLOR_RGB2BGR)


def read_photo_file(path):
    """Фото с телефона: JPG/PNG/HEIC, с учётом поворота из EXIF и цветового профиля. -> BGR или None."""
    try:                                    # HEIC на Windows: библиотека pillow-heif (ставит установщик)
        import pillow_heif
        pillow_heif.register_heif_opener()
    except Exception:
        pass
    try:
        return _open_photo(path)
    except Exception:
        pass
    if sys.platform == "darwin":            # HEIC с iPhone: переводим встроенной утилитой macOS (в TIFF — без сжатия)
        import subprocess, tempfile
        tmp = os.path.join(tempfile.gettempdir(), f"hermea_{os.getpid()}_{time.time_ns()}.tiff")
        try:
            subprocess.run(["sips", "-s", "format", "tiff", path, "--out", tmp],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60)
            if os.path.exists(tmp):
                return _open_photo(tmp)
        except Exception:
            pass
        finally:
            if os.path.exists(tmp):
                os.remove(tmp)
    return cv2.imdecode(np.fromfile(path, np.uint8), cv2.IMREAD_COLOR)


def local_folder(name):
    name = re.sub(r'[\\/:*?"<>|]', "", name or "").strip() or time.strftime("Свои фото %d.%m %H-%M")
    path = os.path.join(ROOT, "Квартиры", name)
    base, n = path, 2
    while os.path.exists(path):
        path = f"{base} ({n})"
        n += 1
    return path


def process_local(name, files, progress=None, no_fee=False, lang=""):
    """Свои фото (с телефона после показа или от другого агентства): та же обработка,
    без водяного знака и без описания с сайта. Логотип агентства на всех фото стирается."""
    def emit(ev, **kw):
        if progress:
            progress(ev, **kw)
    import shutil
    out = local_folder(name)
    orig, ready = os.path.join(out, "oryginal"), os.path.join(out, "hermea")
    os.makedirs(orig, exist_ok=True); os.makedirs(ready, exist_ok=True)
    total, done = len(files), []
    emit("listing", info={"price": None, "rent": None, "deposit": None}, out=out, total=total, existed=False)

    def load(k, path):
        emit("download", k=k, total=total)
        img = read_photo_file(path)
        if img is None or min(img.shape[:2]) < 200:
            print(f"    ✗ фото {k}: не открывается")
            return None
        h, w = img.shape[:2]
        if max(h, w) > 2560:                # фото с телефона огромные — уменьшаем до 2560
            s = 2560 / max(h, w)
            img = cv2.resize(img, (int(w * s), int(h * s)), interpolation=cv2.INTER_AREA)
        emit("downloaded", img=img)
        return img

    imgs = [load(k, p) for k, p in enumerate(files, 1)]
    total = sum(im is not None for im in imgs)
    emit("photos", total=total)
    masks = _agency_masks(imgs, [im is not None and is_floor_plan(im) for im in imgs])
    for k, path in enumerate(files, 1):
        img = imgs[k - 1]
        if img is None:
            continue
        emit("photo_start", k=len(done) + 1, total=total)
        ext = os.path.splitext(path)[1].lower() or ".jpg"
        src = f"{k:02d}{ext}"
        shutil.copyfile(path, os.path.join(orig, src))
        plan = is_floor_plan(img)
        jpg, tags = process_photo(img, plan, None, masks[k - 1])
        done.append({"jpg": jpg, "src": src})
        emit("photo", k=len(done), n=len(done), total=total, jpg=jpg)
        print(f"    фото {len(done)}/{total}", flush=True)
    if not done:
        shutil.rmtree(out, ignore_errors=True)
        raise RuntimeError("ни одно фото не обработалось")
    # пишем с конца, и p1 получает самое новое время: в окне выбора файлов (сортировка «Сегодня»,
    # новые сверху) фото идут p1, p2, p3… а не с последнего (обычно туалета)
    now = time.time()
    for n in range(len(done), 0, -1):
        fp = os.path.join(ready, f"p{n}_hermea.jpg")
        open(fp, "wb").write(done[n - 1]["jpg"])
        try:
            os.utime(fp, (now - n, now - n))
        except Exception:
            pass
    title = os.path.basename(out)
    with open(os.path.join(out, "opis.txt"), "w", encoding="utf-8") as f:
        T = OPIS_T.get(lang) or OPIS_T["uk"]
        f.write((T["nofee"] + "\n\n" if no_fee else "") + f"🏡 {title}\n\n📩 {T['invite']}\n\n---\nСвои фото, описание впиши сам.\n")
    try:
        meta = {"kind": "local", "created": time.strftime("%Y-%m-%d %H:%M"),
                "photos": {f"p{i}_hermea.jpg": d["src"] for i, d in enumerate(done, 1)}}
        app_store.save_json(os.path.join(out, ".hermea.json"), meta, indent=1)
    except Exception as e:                    # без пометок пропадёт только сравнение «до/после»
        print("  ✗ пометки квартиры:", e, flush=True)
    return out, len(done)


def clean_url(u):
    u = u.strip()
    # у OLX и Otodom хвост «?search_reason=...» не нужен, у остальных сайтов параметры оставляем
    if any(d in u for d in ("otodom.pl", "olx.pl", "gratka.pl", "morizon.pl", "tabelaofert.pl", "lento.pl", "adresowo.pl")):
        u = u.split("?")[0].split("#")[0]
    return u



DATE_RE = re.compile(r"^\s*=+\s*(\d{2}\.\d{2}\.\d{4})\s*=+\s*$")


def mark_new_day(links, done):
    """Перед первой новой ссылкой дня вставляет строку с сегодняшней датой."""
    today = time.strftime("%d.%m.%Y")
    lines = read_text(links).splitlines()
    first_new = None
    for k, l in enumerate(lines):
        u = l.strip().lstrip("\ufeff")
        if u.startswith("http") and clean_url(u) not in done:
            first_new = k
            break
    if first_new is None:
        return
    last_date = None
    for l in lines[:first_new]:
        m = DATE_RE.match(l)
        if m:
            last_date = m.group(1)
    if last_date == today:
        return
    head = ([""] if first_new > 0 and lines[first_new - 1].strip() else [])
    lines[first_new:first_new] = head + [f"===== {today} ====="]
    with open(links, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def main():
    links = _find(LINKS_NAME)
    if not os.path.exists(links):
        open(links, "w").close()
    urls = [u.strip().lstrip("\ufeff") for u in read_text(links).splitlines() if u.strip().lstrip("\ufeff").startswith("http")]
    done = open(DONE, encoding="utf-8").read() if os.path.exists(DONE) else ""
    try:
        mark_new_day(links, done)
    except Exception as e:
        print(f"  (не смог поставить дату в ссылках: {e})")
    todo = list(OrderedDict.fromkeys(u for u in urls if clean_url(u) not in done))
    if not todo and not os.path.exists(PENDING):
        print("Новых ссылок нет. Вставь ссылки в «ссылки.txt» и запусти снова.")
        return
    tg_wanted = bool(tg_config()[0])
    tg_token, tg_chat = tg_setup()
    if tg_token:
        print("Telegram: отправка включена.")
        tg_pending_flush(tg_token, tg_chat)
    if not todo:
        print("Новых ссылок нет. Вставь ссылки в «ссылки.txt» и запусти снова.")
        return
    print(f"Квартир к обработке: {len(todo)}.", flush=True)
    sess = http()
    ok, fail = 0, []
    for i, u in enumerate(todo, 1):
        print(f"\n[{i}/{len(todo)}] {u}", flush=True)
        try:
            out, n = process_listing(sess, clean_url(u))
            print(f"  ✓ {n} фото → {os.path.basename(out)}")
            if tg_wanted and not tg_token:
                tg_pending_add(out)
                print("    Telegram сейчас недоступен — дошлю при следующем запуске")
            if tg_token:
                try:
                    tg_send(tg_token, tg_chat, out)
                    print("  ✓ отправлено в Telegram")
                except Exception as e:
                    print(f"  ✗ Telegram: {e}")
                    print("    дошлю эту квартиру в Telegram при следующем запуске программы")
                    tg_pending_add(out)
            ok += 1
        except Exception as e:
            print(f"  ✗ ошибка: {e}")
            traceback.print_exc(limit=1)
            fail.append(u)
        time.sleep(2)
    print(f"\nГотово: {ok} из {len(todo)}.")
    if fail:
        print("Не получилось (попробуй ещё раз позже):\n  " + "\n  ".join(fail))


def test_telegram():
    print("=== Проверка Telegram ===")
    token, chat = tg_config()
    print("Файл настроек:", TG_CONF, "— есть" if os.path.exists(TG_CONF) else "— НЕ НАЙДЕН")
    print("TOKEN:", (token[:10] + "..." + token[-4:]) if token else "ПУСТО")
    print("CHAT_ID:", chat or "пусто (программа найдёт сама)")
    t, c = tg_setup()
    if not t:
        print("\n✗ Отправка не работает — причина написана выше.")
        return
    tg_call(t, "sendMessage", {"chat_id": c, "text": "✅ HERMEA: проверка связи — всё работает"})
    print(f"\n✓ Всё работает: тестовое сообщение отправлено в чат {c}.")


if __name__ == "__main__":
    if "--test-telegram" in sys.argv:
        try:
            test_telegram()
        except Exception as e:
            print(f"\n✗ Ошибка: {e}")
    else:
        main()
