"""Обработка одного фото: маска водяного знака, стирание (LaMa), цвет и свет, логотип Hermea."""
import os

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import quality
import torch_once
from hermea_paths import FONT, GOLD, LOGO_PNG

# ======================================================================= watermark
def watermark_mask(img):
    h, w = img.shape[:2]
    x0, x1 = 4, int(0.175 * w) + 6
    y0, y1 = int(h - 10 - 0.034 * w) - 6, h - 3
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32)
    roi = g[y0:y1, x0:x1]
    bg = cv2.medianBlur(roi.astype(np.uint8), 31).astype(np.float32)
    m = ((roi > 225) | (roi - bg > 35)).astype(np.uint8) * 255
    mask = np.zeros((h, w), np.uint8)
    mask[y0:y1, x0:x1] = m
    mask = cv2.dilate(mask, np.ones((3, 3), np.uint8), iterations=max(3, w // 400))
    if (m > 0).mean() > 0.6:
        mask[y0:y1, x0:x1] = 255
    return mask


class Lama:
    fallback = False

    def __init__(self, path):
        torch = torch_once.get()
        torch.set_num_threads(max(1, os.cpu_count() or 4))
        self.torch = torch
        self.model = torch_once.load_script(path).eval()

    def __call__(self, img, mask):
        """Стирает всё, что отмечено в маске. Каждое пятно — отдельным кусочком с запасом вокруг,
        чтобы не гонять нейросеть по всему фото (знак Otodom, логотипы агентств в любом месте)."""
        if not mask.any():
            return img
        n, lab, stats, _ = cv2.connectedComponentsWithStats((mask > 0).astype(np.uint8), 8)
        boxes = [stats[c][:4] for c in range(1, n)]
        res = img.copy()
        h, w = img.shape[:2]
        pad = 160
        for x, y, bw, bh in _merge_boxes(boxes, pad):
            x0, y0 = max(0, x - pad), max(0, y - pad)
            x1, y1 = min(w, x + bw + pad), min(h, y + bh + pad)
            res[y0:y1, x0:x1] = self._fill(res[y0:y1, x0:x1], mask[y0:y1, x0:x1])
        return res

    def _fill(self, crop, mcrop):
        """Большие куски дорисовываем на уменьшенной копии (до 1024 px): в 4–6 раз быстрее,
        а на фоне (стена, небо, пол) разница не видна. Резкость остального фото не трогаем."""
        ch, cw = crop.shape[:2]
        s = 1024 / max(ch, cw)
        if s < 1:
            small = cv2.resize(crop, (int(cw * s), int(ch * s)), interpolation=cv2.INTER_AREA)
            msmall = cv2.dilate(cv2.resize(mcrop, (small.shape[1], small.shape[0]), interpolation=cv2.INTER_AREA),
                                np.ones((3, 3), np.uint8))
            filled = cv2.resize(self._fill(small, msmall), (cw, ch), interpolation=cv2.INTER_CUBIC)
            soft = cv2.GaussianBlur(mcrop.astype(np.float32) / 255, (0, 0), 2.0)[..., None]
            return (filled * soft + crop * (1 - soft)).astype(np.uint8)
        torch = self.torch
        ph, pw = (8 - ch % 8) % 8, (8 - cw % 8) % 8
        c = cv2.copyMakeBorder(crop, 0, ph, 0, pw, cv2.BORDER_REFLECT)
        mm = cv2.copyMakeBorder(mcrop, 0, ph, 0, pw, cv2.BORDER_REFLECT)
        t = torch.from_numpy(cv2.cvtColor(c, cv2.COLOR_BGR2RGB)).permute(2, 0, 1)[None].float() / 255
        tm = torch.from_numpy((mm > 0).astype(np.float32))[None, None]
        with torch.no_grad():
            out = self.model(t, tm)[0].permute(1, 2, 0).numpy()
        out = cv2.cvtColor(np.clip(out * 255, 0, 255).astype(np.uint8), cv2.COLOR_RGB2BGR)[:ch, :cw]
        soft = cv2.GaussianBlur(mcrop.astype(np.float32) / 255, (0, 0), 1.5)[..., None]
        return (out * soft + crop * (1 - soft)).astype(np.uint8)


class CvFill:
    """Запасное стирание без нейросети (OpenCV), если torch или LaMa не загрузились:
    объявление всё равно обрабатывается, просто пятно закрашивается проще."""
    fallback = True

    def __init__(self, why=""):
        self.why = why

    def __call__(self, img, mask):
        if not mask.any():
            return img
        m = ((mask > 0).astype(np.uint8)) * 255
        return cv2.inpaint(img, m, 7, cv2.INPAINT_TELEA)


def _merge_boxes(boxes, pad):
    """Пятна ближе 2*pad друг к другу стираем одним кусочком (буквы одного логотипа)."""
    boxes = [list(b) for b in boxes]
    merged = True
    while merged and len(boxes) > 1:
        merged = False
        for i in range(len(boxes)):
            for j in range(i + 1, len(boxes)):
                a, b = boxes[i], boxes[j]
                if (a[0] - pad < b[0] + b[2] + pad and b[0] - pad < a[0] + a[2] + pad and
                        a[1] - pad < b[1] + b[3] + pad and b[1] - pad < a[1] + a[3] + pad):
                    x0, y0 = min(a[0], b[0]), min(a[1], b[1])
                    x1, y1 = max(a[0] + a[2], b[0] + b[2]), max(a[1] + a[3], b[1] + b[3])
                    boxes[i] = [x0, y0, x1 - x0, y1 - y0]
                    boxes.pop(j)
                    merged = True
                    break
            if merged:
                break
    return boxes

# ======================================================================= colour
# Белый чуть тёплый (b≈+4). Яркость поднимаем умеренно: раньше всё тянулось к одной
# яркости (~0.74) и белое выжигалось, а шум сжатия Otodom превращался в «зерно».
TARGET_A, TARGET_B = 0.2, 0.5      # светлые стены — чистый белый (раньше было 1.2/3.5: всё желтело)
# если стены уже в этих пределах — фото не трогаем: нейтральный или чуть холодный белый и есть «белый»
OK_A, OK_B = (-1.5, 1.2), (-3.0, 1.5)


def white_balance(lab):
    L, A, B = lab[..., 0], lab[..., 1] - 128, lab[..., 2] - 128
    ch = np.hypot(A, B)
    lo = np.percentile(L, 45)
    sel = (L > lo) & (L < 250) & (ch < max(np.percentile(ch, 40), 6))
    if sel.sum() < 500:
        sel = (L > lo) & (L < 250)
    ma, mb = float(np.median(A[sel])), float(np.median(B[sel]))
    # убираем только посторонний оттенок: тянем до границы «белого», а не к одной точке
    da = np.clip(np.clip(ma, *OK_A) - ma, -9, 9)
    db = np.clip(np.clip(mb, *OK_B) - mb, -14, 8)
    # сдвиг сильнее в светлом (там видна «грязь»), слабее в тенях — дерево остаётся живым
    wgt = np.clip((L - 40) / 120, 0.35, 1.0)
    lab[..., 1] += da * wgt
    lab[..., 2] += db * wgt
    return lab


def tame_cast(lab, k=0.9):
    """Жёлто-розовая подсветка ламп на светлых стенах/потолке -> к «чуть тёплому белому».
    Насыщенные вещи (дерево, подушки, картины) не трогаем."""
    L = lab[..., 0] / 255
    A, B = lab[..., 1] - 128, lab[..., 2] - 128
    dA, dB = A - TARGET_A, B - TARGET_B
    ch = np.hypot(dA, dB)
    ang = np.degrees(np.arctan2(B, A))
    warm = ((ang > -35) & (ang < 110)).astype(np.float32)
    wl = np.clip((L - 0.42) / 0.2, 0, 1)
    c0 = 12 + 22 * np.clip((L - 0.6) / 0.25, 0, 1)
    wc = np.clip(1 - (ch - c0) / 14, 0, 1)
    w = cv2.GaussianBlur(warm * wl * wc, (0, 0), 3) * k
    lab[..., 1] = 128 + TARGET_A + dA * (1 - w)
    lab[..., 2] = 128 + TARGET_B + dB * (1 - w)
    return lab


def tone(lab):
    """Мягко: тени чуть светлее, середина подтягивается не больше чем на ~7 пунктов,
    светлые стены и белая мебель сохраняют свой рисунок (без сжатия светов)."""
    L = lab[..., 0] / 255.0
    eps = 1e-3
    h, w = L.shape
    logL = np.log(L + eps)
    r = max(8, int(max(h, w) * 0.02))
    small = cv2.resize(logL.astype(np.float32), (w // 4, h // 4), interpolation=cv2.INTER_AREA)
    base = cv2.resize(cv2.bilateralFilter(small, 0, 0.35, r / 4), (w, h), interpolation=cv2.INTER_LINEAR)
    detail = logL - base
    mid = np.percentile(base, 60)
    # тени поднимаем только ниже середины, светлое не трогаем
    lift = np.where(base < mid, (mid - base) * 0.12, 0.0)
    L2 = np.clip(np.exp(base + lift + detail) - eps, 0, 1)
    m = float(np.median(L2))
    target = m + float(np.clip(0.70 - m, 0, 0.12)) * 0.6
    g = np.log(max(target, 1e-3)) / np.log(max(m, 1e-3)) if 0.02 < m < 0.98 else 1.0
    g = float(np.clip(g, 0.82, 1.0))
    L3 = L2 ** g
    gain = (L3 + 0.02) / (L + 0.02)
    lab[..., 0] = np.clip(L3 * 255, 0, 255)
    sat = np.clip(gain, 0.85, 1.4) ** 0.3
    lab[..., 1] = (lab[..., 1] - 128) * sat + 128
    lab[..., 2] = (lab[..., 2] - 128) * sat + 128
    return lab


# ----------------------------------------------------------------------- тёмные снимки
WHITE_OK = 80.0        # яркость потолка и стен (0..100), при которой комната считается светлой
MED_OK = 56.0          # и яркость середины снимка: светлое фото с одной тёмной стеной не трогаем


def white_level(lab):
    """Яркость самых светлых ровных поверхностей (потолок, стены), 0..100. По ней видно, что комната
    недосвечена, а не просто обставлена тёмной мебелью. None — таких мест почти нет (улица, вид из окна)."""
    h, w = lab.shape[:2]
    s = 700 / max(h, w)
    q = cv2.resize(lab, (max(1, int(w * s)), max(1, int(h * s))), interpolation=cv2.INTER_AREA) if s < 1 else lab
    L, a, b = q[..., 0] / 2.55, q[..., 1] - 128, q[..., 2] - 128
    g = cv2.GaussianBlur(L, (0, 0), 1.2)
    mag = cv2.GaussianBlur(np.hypot(cv2.Sobel(g, cv2.CV_32F, 1, 0), cv2.Sobel(g, cv2.CV_32F, 0, 1)), (0, 0), 2.4)
    sel = (mag < 3.6) & (np.hypot(a, b) < 26) & (b > -4) & (L < 97)       # ровное, бесцветное, не небо и не лампа
    return float(np.percentile(L[sel], 90)) if sel.mean() > 0.08 else None


def dark_need(lab):
    """Насколько снимок надо вытянуть: 0 — не трогаем, 1 — сильнее всего."""
    white = white_level(lab)
    if white is None:
        return 0.0
    med = float(np.median(lab[..., 0])) / 2.55
    k = float(min(np.clip((WHITE_OK - white) / 30, 0, 1), np.clip((MED_OK - med) / 22, 0, 1)))
    return k if k >= 0.08 else 0.0


def _light_gain(L, k):
    """Во сколько раз поднять свет в каждой точке. Считаем по крупным областям, поэтому края окон без ореолов;
    окна и лампы не выжигаются, настоящая чернота остаётся чёрной."""
    h, w = L.shape
    small = cv2.resize(np.log(L + 0.01).astype(np.float32), (max(1, w // 4), max(1, h // 4)), interpolation=cv2.INTER_AREA)
    base = cv2.resize(cv2.bilateralFilter(small, 0, 0.4, max(h, w) / 112.0), (w, h), interpolation=cv2.INTER_LINEAR)
    B = np.clip(np.exp(base) - 0.01, 0.015, 1)
    gain = 1 + (np.power(B, -0.6 * k) - 1) * np.clip((0.95 - B) / 0.35, 0, 1)
    return 1 + (np.minimum(gain, 2.8) - 1) * (0.45 + 0.55 * np.sqrt(np.clip(B / 0.10, 0, 1)))


def _clean_dark(img, lab, gain):
    """Шум в тенях чистим до подъёма света и только там, где он поднимется: рисунок дерева и ткани остаётся."""
    L = lab[..., 0]
    hp = np.abs(L - cv2.GaussianBlur(L, (0, 0), 1.2))
    g = cv2.GaussianBlur(L, (0, 0), 2.0)
    mag = np.hypot(cv2.Sobel(g, cv2.CV_32F, 1, 0), cv2.Sobel(g, cv2.CV_32F, 0, 1))
    v = hp[(gain > 1.25) & (L > 8) & (mag < np.percentile(mag[::3, ::3], 45))]
    noise = 2.0 * float(np.median(v)) if v.size > 4000 else 0.0
    h = float(np.clip(noise * 2.2, 2.0, 7.0))
    soft = cv2.fastNlMeansDenoisingColored(np.clip(img, 0, 255).astype(np.uint8), None, h, h * 1.6, 5, 13)
    w = np.clip((cv2.GaussianBlur(gain.astype(np.float32), (0, 0), 3) - 1.12) / 0.5, 0, 1)[..., None] * 0.85
    return img * (1 - w) + soft.astype(np.float32) * w


def lift_dark(img):
    """Недосвеченная комната -> светлая. Остальные снимки возвращаются как есть. -> (фото, сила 0..1)"""
    lab = quality.lab_f(img)
    k = dark_need(lab)
    if not k:
        return img, 0.0
    gain = _light_gain(lab[..., 0] / 255.0, k)
    lab = quality.lab_f(_clean_dark(img, lab, gain))
    L = lab[..., 0] / 255.0
    up, knee = L * gain, 0.88                 # у самого белого прибавка плавно сходит на нет: снег и занавески не выбеливаются
    up = np.where(up > knee, knee + (1 - knee) * (1 - np.exp(-(up - knee) / (1 - knee))), up)
    lab[..., 0] = np.maximum(up, L) * 255.0
    sat = np.where(gain > 1.001, np.clip(gain, 1, 2.2) ** 0.4 * 0.98, 1.0)       # вместе со светом возвращается и цвет
    lab[..., 1] = (lab[..., 1] - 128) * sat + 128
    lab[..., 2] = (lab[..., 2] - 128) * sat + 128
    return quality.bgr_f(lab), k


def vibrance(img, amt=0.12):
    """Мягкая насыщенность: бледные цвета чуть живее, яркие не трогаем. float BGR -> float BGR."""
    hsv = cv2.cvtColor(np.clip(img.astype(np.float32) / 255.0, 0, 1), cv2.COLOR_BGR2HSV)
    s = hsv[..., 1]
    hsv[..., 1] = np.clip(s + amt * s * (1 - s) * 2, 0, 1)
    return np.clip(cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR) * 255.0, 0, 255)


def clarity(img, amt=0.18):
    """Локальный контраст в средних тонах. float BGR -> float BGR."""
    lab = quality.lab_f(img)
    L = lab[..., 0]
    r = max(img.shape[:2]) / 80
    blur = cv2.GaussianBlur(L, (0, 0), r)
    mid = 1 - np.abs(L / 255 - 0.5) * 2          # меньше всего в самых светлых и тёмных
    lab[..., 0] = np.clip(L + (L - blur) * amt * np.clip(mid, 0.2, 1), 0, 255)
    return quality.bgr_f(lab)


def enhance(img):
    """Естественный светлый интерьер: чистый белый, чуть светлее тени, без пересвета и «зерна».
    Яркость поднимаем умеренно, светлые поверхности не выжигаем, мелкий шум сжатия не усиливаем."""
    lab = quality.lab_f(img)                             # всё в float — без «ступенек» на белом
    med = float(np.median(lab[..., 0])) / 2.55          # уже светлое фото трогаем ещё мягче
    soft = float(np.clip((med - 55) / 15, 0, 1))
    lab = white_balance(lab)
    lab = tame_cast(lab, 0.7)
    lab = tone(lab)
    out = quality.bgr_f(np.clip(lab, 0, 255))
    out = clarity(out, 0.10 - 0.06 * soft)
    out = vibrance(out, 0.08 - 0.05 * soft)
    return out


def is_floor_plan(img):
    small = cv2.resize(img, (200, 200), interpolation=cv2.INTER_AREA)
    _, counts = np.unique((small // 32).reshape(-1, 3), axis=0, return_counts=True)
    return counts.max() / counts.sum() > 0.7

# ======================================================================= logo
INK = (29, 42, 46)          # тёмный фирменный цвет: им заменяем белое в знаке, когда фон светлый
LOGO_WHITE_OK = 2.0         # белый знак с таким контрастом к фону ещё читается — оставляем белый
LOGO_DARK_OK = 3.0          # тёмный ставим, только если он хорошо виден целиком


def _lum(rgb):
    """Яркость 0..1, как её считают для контраста текста."""
    x = np.asarray(rgb, np.float32) / 255.0
    x = np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)
    return x[..., 0] * 0.2126 + x[..., 1] * 0.7152 + x[..., 2] * 0.0722


def dark_logo(lg):
    """Тот же знак для светлого фона: белое -> тёмное, золото остаётся."""
    a = np.array(lg.convert("RGBA")).astype(np.float32)
    rgb = a[..., :3]
    gold = np.clip((rgb.max(-1) - rgb.min(-1) - 20) / 40, 0, 1)[..., None]
    a[..., :3] = rgb * gold + np.array(INK, np.float32) * (1 - gold)
    return Image.fromarray(a.astype(np.uint8))


def _need_dark(spot, lg):
    """Белый знак сливается с этим местом фото, а тёмный виден весь? Смотрим только под буквами, по худшим местам:
    на пёстром фоне (подушка, ножка стула) часть тёмных букв пропала бы, там остаётся белый с тенью."""
    a = np.array(lg)
    on = a[..., 3] > 127
    if not on.any():
        return False
    ink = float(np.median(_lum(a[on][:, :3])))
    if ink < 0.5:                             # свой логотип, и он уже тёмный
        return False
    back = _lum(cv2.GaussianBlur(np.asarray(spot, np.uint8), (0, 0), 2.0))[on]
    light = float(np.percentile((ink + 0.05) / (back + 0.05), 25))
    dark = float(np.percentile((back + 0.05) / (float(_lum(INK)) + 0.05), 10))
    return light < LOGO_WHITE_OK and dark >= LOGO_DARK_OK


def add_logo(img_bgr):
    im = Image.fromarray(cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)).convert("RGBA")
    W, H = im.size
    s = min(W, H)
    margin = int(s * 0.035)
    layer, dark = Image.new("RGBA", (W, H), (0, 0, 0, 0)), False
    if os.path.exists(LOGO_PNG):
        lg = Image.open(LOGO_PNG).convert("RGBA")
        lh = int(s * 0.16)
        lg = lg.resize((int(lg.width * lh / lg.height), lh), Image.LANCZOS)
        blk_w, blk_h = lg.size
        bx, by = W - margin - blk_w, H - margin - blk_h
        dark = _need_dark(im.convert("RGB").crop((bx, by, bx + blk_w, by + blk_h)), lg)
        layer.paste(dark_logo(lg) if dark else lg, (bx, by), lg)
    else:
        fh = ImageFont.truetype(FONT, int(s * 0.085))
        ft = ImageFont.truetype(FONT, int(s * 0.034))
        word, spacing = "HERMEA", int(s * 0.034 * 0.32)
        widths = [ft.getbbox(c)[2] - ft.getbbox(c)[0] for c in word]
        tw = sum(widths) + spacing * (len(word) - 1)
        hb = fh.getbbox("H"); hw, hh = hb[2] - hb[0], hb[3] - hb[1]
        tb = ft.getbbox("H"); th = tb[3] - tb[1]
        gap = int(s * 0.022)
        blk_w, blk_h = max(tw, hw), hh + gap + th
        bx, by = W - margin - blk_w, H - margin - blk_h
        d = ImageDraw.Draw(layer)
        d.text((bx + (blk_w - hw) / 2 - hb[0], by - hb[1]), "H", font=fh, fill=GOLD + (255,))
        x = bx + (blk_w - tw) / 2
        for c, cw in zip(word, widths):
            d.text((x - ft.getbbox(c)[0], by + hh + gap - tb[1]), c, font=ft, fill=GOLD + (255,))
            x += cw + spacing
    # без пятна за знаком: только тонкая тень по контуру букв (у тёмного знака — светлая)
    glow = layer.split()[3].filter(ImageFilter.GaussianBlur(max(2, s // 500)))
    g = Image.new("RGBA", (W, H), (255, 255, 255, 255) if dark else (0, 0, 0, 255))
    g.putalpha(glow.point(lambda v: int(v * (0.35 if dark else 0.6))))
    im = Image.alpha_composite(Image.alpha_composite(im, g), layer)
    return cv2.cvtColor(np.array(im.convert("RGB")), cv2.COLOR_RGB2BGR)
