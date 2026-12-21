"""Логотипы других агентств на фото объявления (кнопка «Другое агентство»).

Агентство ставит свой знак на все фото объявления в одно и то же место, а комнаты на фото разные.
Поэтому сравниваем фото между собой: перепады яркости (края), которые есть на всех снимках в одной
точке и в одну сторону, — это логотип; края мебели и стен от фото к фото меняются и гасят друг друга.
Найденное место потом стирает та же нейросеть LaMa, что убирает знак Otodom (hermea.Lama).

Нужно хотя бы 3 фото одного формата. Совместимо с Python 3.9.
"""
import cv2
import numpy as np

WORK = 720                 # ширина, на которой ищем (быстро и достаточно точно)
MIN_PHOTOS = 3
SEARCH = 900              # длинная сторона фото при поиске по образцу
MATCH_MIN = 0.55          # насколько похоже должно быть место на образец логотипа
FORGIVE = 0.2           # доля фото, на которых край логотипа может не найтись
MAX_AREA = 0.25         # пятно больше четверти фото — не логотип (рамка или меню на скриншотах)
SAME_MIN = 0.15         # насколько одинаков сам рисунок пятна на фото (логотип ~0.7, совпавшие окна/мебель ~0)


def _group_key(img):
    h, w = img.shape[:2]
    return round(w / h, 2)


def _grads(img, size):
    g = cv2.cvtColor(cv2.resize(img, size, interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY).astype(np.float32)
    g = cv2.GaussianBlur(g, (0, 0), 0.8)
    return cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3), cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3)


def _consensus(imgs):
    """Карта «одинаковых краёв» для фото одного формата (на рабочем размере) -> float32.
    Край засчитывается, только если он есть почти на всех фото в этой точке и в одну сторону."""
    h, w = imgs[0].shape[:2]
    size = (WORK, max(8, int(round(WORK * h / w))))
    gx, gy = [], []
    for im in imgs:
        x, y = _grads(im, size)
        n = float(np.percentile(np.hypot(x, y), 95)) + 1e-3     # фото разной контрастности -> к одной шкале
        gx.append(x * (40 / n))
        gy.append(y * (40 / n))
    gx, gy = np.stack(gx), np.stack(gy)
    sx, sy = gx.sum(0), gy.sum(0)
    norm = np.hypot(sx, sy) + 1e-3
    ux, uy = sx / norm, sy / norm                          # общее направление края в точке
    proj = gx * ux + gy * uy                               # сила края каждого фото вдоль общего направления
    # слабое из фото: прощаем часть снимков, где под логотипом фон того же цвета (тёмный круг на
    # тёмном диване) или знак не попал (планировка, крупный план)
    n = len(imgs)
    k = max(1 if n >= 6 else 0, int(n * FORGIVE))
    return np.sort(proj, axis=0)[k], size


def _mask_from_map(m, size):
    """Карта совпадений -> маска логотипа на рабочем размере (uint8 0/255) или None."""
    w, h = size
    # шкала: 40 — сильный край на обычном фото; случайные совпадения комнат редко выше 7 и одиночные
    seed = (m > 7).astype(np.uint8)
    if seed.sum() < 40:                           # ничего общего на всех фото нет
        return None
    # буквы и значок логотипа — много коротких краёв рядом: склеиваем в одно пятно
    k = max(3, w // 90)
    blob = cv2.morphologyEx(seed, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k * 3, k * 3)))
    n, lab, stats, _ = cv2.connectedComponentsWithStats(blob, 8)
    keep = np.zeros_like(blob)
    total = w * h
    for c in range(1, n):
        x, y, bw, bh, area = stats[c]
        edges = int(seed[lab == c].sum())
        # мелкий шум, редкие случайные точки, длинные линии (рамка, край кадра) и половина фото — не логотип
        if edges < 40 or edges < 0.06 * area or area < total * 0.0008 or area > total * 0.22:
            continue
        if (bw > 0.9 * w and bh < 0.04 * h) or (bh > 0.9 * h and bw < 0.04 * w):
            continue
        keep[lab == c] = 1
    if not keep.any():
        return None
    # всё пятно логотипа целиком (буквы вместе с промежутками, значок вместе с серединой) и с запасом:
    # у полупрозрачных букв края размыты, узкая маска оставляет светлые следы
    keep = _hulls(_fill_holes(keep))
    keep = cv2.dilate(keep, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k + 1, k + 1)))
    return _drop_big(keep * 255)


def _same_look(imgs, mask, size):
    """Оставляем только пятна, где сам рисунок (мелкие детали без фона) одинаковый на всех фото.
    Несколько снимков одной комнаты с одной точки дают общие края (окно, стол, балкон) —
    это не логотип, и стирать их нельзя: пропадали стулья, раковина, плита."""
    n, lab, st, _ = cv2.connectedComponentsWithStats((mask > 0).astype(np.uint8), 8)
    if n <= 1:
        return None
    hps = []
    for im in imgs:
        g = cv2.cvtColor(cv2.resize(im, size, interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY).astype(np.float32)
        hps.append(g - cv2.GaussianBlur(g, (0, 0), 6))
    keep = np.zeros_like(mask)
    for c in range(1, n):
        x, y, bw, bh, _ = st[c]
        m = lab[y:y + bh, x:x + bw] == c
        a = np.stack([h[y:y + bh, x:x + bw][m] for h in hps])
        a = a - a.mean(1, keepdims=True)
        a /= np.linalg.norm(a, axis=1, keepdims=True) + 1e-6
        k = len(imgs)
        cc = a @ a.T
        per = (cc.sum(1) - 1) / (k - 1)                # с каждым фото — среднее сходство с остальными
        if float(np.median(per)) >= SAME_MIN:
            keep[lab == c] = 255
    return keep if keep.any() else None


def _hulls(m):
    """Каждое пятно — по выпуклому контуру. Там, где фон под логотипом такой же, как сам логотип
    (тёмный круг на тёмном диване), край не находится, круг остаётся «надкусанным» и кусок чужого
    логотипа проступает из-под нашего. Логотипы компактные, контур их закрывает целиком."""
    n, lab, stats, _ = cv2.connectedComponentsWithStats(m, 8)
    out = m.copy()
    for c in range(1, n):
        pts = cv2.findNonZero((lab == c).astype(np.uint8))
        hull = cv2.convexHull(pts)
        if cv2.contourArea(hull) <= 2.5 * stats[c][4]:     # длинные кривые полосы не раздуваем
            cv2.fillConvexPoly(out, hull, 1)
            # край логотипа сглажен: без запаса остаётся тонкий тёмный ободок
            pad = max(3, int(0.08 * max(stats[c][2], stats[c][3])))
            ring = cv2.dilate((lab == c).astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (pad, pad)))
            hull2 = cv2.convexHull(cv2.findNonZero(ring))
            cv2.fillConvexPoly(out, hull2, 1)
    return out


def _fill_holes(m):
    """Замкнутые фигуры (круг, рамка значка) заливаем целиком: края нашлись, середина — тоже логотип."""
    h, w = m.shape
    # поле в 1 px вокруг: если пятно стоит в самом углу, заливка «снаружи» всё равно начинается с фона
    # (без него всё фото считалось серединой логотипа и стиралось в серый прямоугольник)
    inv = cv2.copyMakeBorder((1 - m).astype(np.uint8), 1, 1, 1, 1, cv2.BORDER_CONSTANT, value=1)
    cv2.floodFill(inv, np.zeros((h + 4, w + 4), np.uint8), (0, 0), 2)
    return np.where(inv[1:-1, 1:-1] == 1, 1, m).astype(np.uint8)


def _drop_big(m):
    """Убираем пятна больше MAX_AREA: заливка и контур могли раздуть рамку на всё фото. -> маска или None."""
    if m is None:
        return None
    n, lab, stats, _ = cv2.connectedComponentsWithStats((m > 0).astype(np.uint8), 8)
    out = m.copy()
    for c in range(1, n):
        if stats[c][4] > MAX_AREA * m.size:
            out[lab == c] = 0
    # всё вместе тоже не может занимать полфото
    return out if out.any() and (out > 0).mean() <= 2 * MAX_AREA else None


def _groups(imgs, skip):
    """Фото одного формата вместе. Близкие пропорции (0.75 и 0.76: телефон обрезал на пару
    пикселей) — тоже одна группа, иначе фото остаётся одно и логотип на нём не ищется."""
    keys = sorted({_group_key(im) for i, im in enumerate(imgs) if im is not None and i not in skip})
    merged = []
    for k in keys:
        if merged and k <= merged[-1][0] * 1.03:
            merged[-1][1].append(k)
        else:
            merged.append([k, [k]])
    of = {k: g[0] for g in merged for k in g[1]}
    groups = {}
    for i, im in enumerate(imgs):
        if im is not None and i not in skip:
            groups.setdefault(of[_group_key(im)], []).append(i)
    return groups, of


def _gray(img, side=SEARCH):
    h, w = img.shape[:2]
    s = side / max(h, w)
    g = cv2.cvtColor(cv2.resize(img, (max(8, int(w * s)), max(8, int(h * s))), interpolation=cv2.INTER_AREA),
                     cv2.COLOR_BGR2GRAY)
    return g, s


def _templates(imgs, idx, mask):
    """Образцы логотипа из группы, где он найден: по каждому пятну маски — медиана этого места
    на всех фото группы (логотип одинаковый, комнаты разные) и где он стоит (угол, край, центр)."""
    ref = imgs[idx[0]]
    h, w = ref.shape[:2]
    full = cv2.resize(mask, (w, h), interpolation=cv2.INTER_NEAREST)
    n, lab, stats, _ = cv2.connectedComponentsWithStats((full > 0).astype(np.uint8), 8)
    s = _gray(ref)[1]
    out = []
    for c in range(1, n):
        x, y, bw, bh, _ = stats[c]
        x0, y0, x1, y1 = int(x * s), int(y * s), int((x + bw) * s), int((y + bh) * s)
        if x1 - x0 < 12 or y1 - y0 < 12:
            continue
        crops = [cv2.resize(_gray(imgs[i])[0], (int(w * s), int(h * s)))[y0:y1, x0:x1] for i in idx]
        tpl = np.median(np.stack(crops), axis=0).astype(np.uint8)
        m = cv2.resize((lab[y:y + bh, x:x + bw] == c).astype(np.uint8), (x1 - x0, y1 - y0),
                       interpolation=cv2.INTER_NEAREST)
        if m.sum() < 60 or float(tpl[m > 0].std()) < 8:      # ровное пятно — сравнивать не с чем
            continue
        # к какому краю привязан знак: агентства ставят его в угол или по центру
        ax = 0 if x + bw / 2 < w / 3 else (2 if x + bw / 2 > 2 * w / 3 else 1)
        ay = 0 if y + bh / 2 < h / 3 else (2 if y + bh / 2 > 2 * h / 3 else 1)
        out.append(dict(tpl=tpl, m=m, s=s, w=w, h=h, x=x, y=y, bw=bw, bh=bh, ax=ax, ay=ay,
                        full=(lab[y:y + bh, x:x + bw] == c).astype(np.uint8)))
    return out


def _anchor(v, size, a, src_size, k):
    """Координата на новом фото: тот же отступ от того же края (центра), в масштабе k."""
    if a == 0:
        return v * k
    if a == 2:
        return size - (src_size - v) * k
    return size / 2 + (v - src_size / 2) * k


def _match(img, t):
    """Ищем образец на фото другого формата там, где агентство ставит знак (тот же угол).
    Масштаб знака бывает по ширине, высоте или короткой стороне фото — пробуем все.
    Сравниваем только сам логотип (по его маске), фон вокруг не мешает. -> маска или None."""
    h, w = img.shape[:2]
    g, s = _gray(img)
    best = (MATCH_MIN, None)
    for k in {w / t["w"], h / t["h"], min(w, h) / min(t["w"], t["h"])}:
        f = k * s / t["s"]
        tw, th = int(t["tpl"].shape[1] * f), int(t["tpl"].shape[0] * f)
        if tw < 12 or th < 12 or tw >= g.shape[1] or th >= g.shape[0]:
            continue
        ex = _anchor(t["x"], w, t["ax"], t["w"], k)
        ey = _anchor(t["y"], h, t["ay"], t["h"], k)
        ex, ey = int(ex * s), int(ey * s)
        r = max(tw, th)                            # окно поиска вокруг ожидаемого места
        X0, Y0 = max(0, ex - r), max(0, ey - r)
        X1, Y1 = min(g.shape[1], ex + tw + r), min(g.shape[0], ey + th + r)
        if X1 - X0 <= tw or Y1 - Y0 <= th:
            continue
        tpl = cv2.resize(t["tpl"], (tw, th), interpolation=cv2.INTER_AREA)
        tm = cv2.resize(t["m"] * 255, (tw, th), interpolation=cv2.INTER_NEAREST)
        res = cv2.matchTemplate(g[Y0:Y1, X0:X1], tpl, cv2.TM_CCOEFF_NORMED, mask=tm)
        res = np.nan_to_num(res, nan=-1, posinf=-1, neginf=-1)
        _, v, _, at = cv2.minMaxLoc(res)
        if v > best[0]:
            best = (v, ((X0 + at[0]) / s, (Y0 + at[1]) / s, k))
    if best[1] is None:
        return None
    x, y, k = best[1]
    x, y = int(x), int(y)
    bw, bh = max(1, int(t["bw"] * k)), max(1, int(t["bh"] * k))
    out = np.zeros((h, w), np.uint8)
    piece = cv2.resize(t["full"] * 255, (bw, bh), interpolation=cv2.INTER_NEAREST)
    x1, y1 = min(w, x + bw), min(h, y + bh)
    out[y:y1, x:x1] = piece[:y1 - y, :x1 - x]
    pad = max(5, int(0.12 * max(bw, bh)))          # образец чуть сдвинут/другой масштаб: запас по краю
    return cv2.dilate(out, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (pad, pad)))


def find_masks(imgs, skip=None):
    """imgs: список BGR одного объявления. skip: индексы фото, по которым не искать (планировки).
    -> список масок (uint8 0/255 размера своего фото) или None там, где логотип не найден."""
    skip = set(skip or [])
    groups, of = _groups(imgs, skip)
    found, tpls = {}, []
    for key, idx in groups.items():
        if len(idx) < MIN_PHOTOS:
            continue
        m, size = _consensus([imgs[i] for i in idx])
        mask = _mask_from_map(m, size)
        if mask is not None:
            mask = _same_look([imgs[i] for i in idx], mask, size)
        if mask is not None:
            found[key] = mask
            tpls += _templates(imgs, idx, mask)
    out = []
    for im in imgs:
        if im is None:
            out.append(None)
            continue
        h, w = im.shape[:2]
        mask = found.get(of.get(_group_key(im)))
        if mask is not None:
            out.append(cv2.resize(mask, (w, h), interpolation=cv2.INTER_NEAREST))
            continue
        # фото другого формата (вертикальное среди горизонтальных): ищем по образцу
        parts = [p for p in (_match(im, t) for t in tpls) if p is not None]
        out.append(_drop_big(np.maximum.reduce(parts)) if parts else None)
    return out
