"""色阶九宫格 · 叠加年份。

把所有照片按感知颜色从冷蓝排到暖红，均衡分成九组铺成一张横图；
最后复用拾光原有的数字材质把年份叠在上面。这里只读原片、裁切和排布，
不做调色，不改动原照片。
"""
from functools import lru_cache
import math, os

import numpy as np
from PIL import Image, ImageOps

REF_W, REF_H = 6938, 3800
BACKGROUND = '#0f1217'

# OKLCH 色相：蓝 → 青 → 绿 → 黄 → 橙 → 红。中间是 hue 的锚点和它在渐变里的进度。
_ANCHORS = ((265.0, 0.0), (200.0, 0.2), (150.0, 0.4), (105.0, 0.6), (60.0, 0.8), (25.0, 1.0))


def _aspect(state):
    return 16 / 9 if state.get('canvas') == 1 else 4 / 3


def _srgb_to_oklab(rgb):
    """rgb: (..., 3) float 0..1 -> OKLab L, a, b。"""
    lin = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
    r, g, b = lin[..., 0], lin[..., 1], lin[..., 2]
    l = 0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b
    m = 0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b
    s = 0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b
    l_, m_, s_ = np.cbrt(l), np.cbrt(m), np.cbrt(s)
    return (0.2104542553 * l_ + 0.7936177850 * m_ - 0.0040720468 * s_,
            1.9779984951 * l_ - 2.4285922050 * m_ + 0.4505937099 * s_,
            0.0259040371 * l_ + 0.7827717662 * m_ - 0.8086757660 * s_)


def _progress(h, chroma, b):
    """把色相投到冷→暖的曲线上，返回 0..1；近中性色放在黄橙交界附近。"""
    if chroma < 0.032:
        return max(0.45, min(0.78, 0.62 + 0.10 * math.tanh(b / 0.035)))
    # 紫到品红跨过色相环的 360° 接缝：偏蓝的紫罗兰归冷端，偏红的品红才靠暖端。
    if h >= 330:
        return 0.975 + 0.025 * (360 - h) / 60
    if h < 25:
        return 1.0
    if h > 265:
        return 0.0
    for (h0, t0), (h1, t1) in zip(_ANCHORS, _ANCHORS[1:]):
        if h1 <= h <= h0:
            return t0 + (h0 - h) / (h0 - h1) * (t1 - t0)
    return 1.0


@lru_cache(maxsize=512)
def signature(path, mtime):
    """一张照片的主色签名：(色相进度, 彩度, 明度, 色相)。缓存随原图修改时间失效。"""
    with Image.open(path) as source:
        im = ImageOps.exif_transpose(source)
        if 'A' in im.getbands() or 'transparency' in im.info:
            rgba = im.convert('RGBA')
            base = Image.new('RGB', rgba.size, BACKGROUND)
            base.paste(rgba, mask=rgba.getchannel('A'))
            im = base
        else:
            im = im.convert('RGB')
        im.thumbnail((64, 64), Image.Resampling.LANCZOS)
        arr = np.asarray(im, dtype=np.float32) / 255.0
    L, a, b = _srgb_to_oklab(arr)
    C = np.sqrt(a * a + b * b)
    h = np.degrees(np.arctan2(b, a)) % 360
    # 边缘一点权重更低，避免白边、黑框、拼图留白抢走主体色。
    hh, ww = L.shape
    yy = np.linspace(-1, 1, hh)[:, None]
    xx = np.linspace(-1, 1, ww)[None, :]
    edge = np.maximum(xx * xx, yy * yy)
    spatial = 1.0 - 0.45 * edge
    # 只用有颜色的可见像素；高明度白墙和近黑阴影不投票。
    usable = (C > 0.025) & (L > 0.16) & (L < 0.94)
    weights = C * C * spatial * usable
    total = float(weights.sum())
    if total < 1e-5:
        mean_l = float(np.sum(L * spatial) / max(1e-6, float(spatial.sum())))
        mean_b = float(np.sum(b * spatial) / max(1e-6, float(spatial.sum())))
        return float(_progress(0.0, 0.0, mean_b)), 0.0, mean_l, float('nan')

    # 彩度加权的色相直方图，取一小段平滑后的主峰，再在主峰附近求圆周平均。
    bins = 72
    hist, _ = np.histogram(h.ravel(), bins=bins, range=(0, 360), weights=weights.ravel())
    padded = np.concatenate([hist[-2:], hist, hist[:2]])
    smooth = sum(padded[i:i + bins] for i in range(5))
    peak = int(np.argmax(smooth)) * 360 / bins + 180 / bins
    diff = (h - peak + 180) % 360 - 180
    near = usable & (np.abs(diff) < 24)
    w2 = (C * C * spatial * near).ravel()
    if float(w2.sum()) < 1e-6:
        return float(_progress(peak, 0.1, 0.0)), 0.0, float(L.mean()), peak
    ang = np.radians(h.ravel())
    mean_h = (math.degrees(math.atan2(float((np.sin(ang) * w2).sum()), float((np.cos(ang) * w2).sum()))) + 360) % 360
    mean_c = float(np.sum(C * weights) / max(total, 1e-9))
    mean_l = float(np.sum(L * spatial) / max(1e-6, float(spatial.sum())))
    return float(_progress(mean_h, mean_c, float(b.mean()))), mean_c, mean_l, mean_h


def _ordered_paths(state, meta):
    items = []
    for p in state.get('paths', []):
        m = meta.get(p) or {}
        sig = signature(p, m.get('m', 0))
        items.append((sig[0], -sig[1], sig[2], p))
    items.sort(key=lambda item: (item[0], item[1], item[2], item[3]))
    return [item[3] for item in items]


def _grid_shape(aspect, groups, counts):
    """为所有组挑同一套行列，保证整张照片墙上的小图一样大。

    评分同时看两件事：用了多少格子、单个格子是不是横向照片的舒适比例。
    """
    if groups == 9:
        mc, mr = 3, 3
    else:
        mc = math.ceil(math.sqrt(groups))
        mr = math.ceil(groups / mc)
    vw = 10000.0
    vh = vw / aspect
    margin = .022 * vw
    gg = .016 * vw
    cg = .006 * vw
    zw = (vw - 2 * margin - (mc - 1) * gg) / mc
    zh = (vh - 2 * margin - (mr - 1) * gg) / mr
    zone_aspect = zw / zh
    maxk = max(counts)
    if maxk == 1:
        return mc, mr, 1, 1, .022, .016, .006
    best = None
    total = sum(counts)
    for c in range(1, min(maxk, 12) + 1):
        r = math.ceil(maxk / c)
        cap = c * r
        util = total / (groups * cap)
        # 实际去掉格缝后格子宽高比会因 c/r 略有变化，但方向一致。
        cell_aspect = zone_aspect * r / c
        # 少留空格也要兼顾横图比例；过宽的全景窄条和过竖的格子都要避开。
        cost = (1 - util) + .25 * abs(math.log(cell_aspect / 1.6))
        cost += .6 * max(0.0, cell_aspect - 1.88) + .4 * max(0.0, .88 - cell_aspect)
        if c == 1 and maxk > 1:
            cost += .12
        key = (round(cost, 9), abs(r - c) / max(r, c), c)
        if best is None or key < best[0]:
            best = (key, c, r)
    return mc, mr, best[1], best[2], .022, .016, .006


def arrange(state, meta, seed=0, old=None):
    """生成可交给 wall.render 的计划；照片按色序放入行列，最后一行居中收齐。"""
    paths = _ordered_paths(state, meta)
    n = len(paths)
    if not n:
        return []
    groups = 9 if n >= 9 else n
    base, extra = divmod(n, groups)
    counts = [base + (1 if i < extra else 0) for i in range(groups)]
    aspect = _aspect(state)
    mc, mr, cols, rows, fm, fg, fc = _grid_shape(aspect, groups, counts)
    vw = 10000.0
    vh = vw / aspect
    margin, gg, cg = fm * vw, fg * vw, fc * vw
    zw = (vw - 2 * margin - (mc - 1) * gg) / mc
    zh = (vh - 2 * margin - (mr - 1) * gg) / mr
    cw = (zw - (cols - 1) * cg) / cols
    ch = (zh - (rows - 1) * cg) / rows

    def ref(x, y, r, b):
        return [x / vw * REF_W, y / vh * REF_H, r / vw * REF_W, b / vh * REF_H]

    plan, cursor = [], 0
    for gi, k in enumerate(counts):
        mr_i, mc_i = divmod(gi, mc)
        in_row = min(mc, groups - mr_i * mc)
        offset = (mc - in_row) * (zw + gg) / 2
        gx = margin + offset + mc_i * (zw + gg)
        gy = margin + mr_i * (zh + gg)
        used = math.ceil(k / cols)
        block_h = used * ch + (used - 1) * cg
        y0 = gy + (zh - block_h) / 2
        for row in range(used):
            in_this = cols if row < used - 1 else k - row * cols
            block_w = in_this * cw + (in_this - 1) * cg
            x0 = gx + (zw - block_w) / 2
            y = y0 + row * (ch + cg)
            for col in range(in_this):
                x = x0 + col * (cw + cg)
                plan.append(dict(p=paths[cursor], box=ref(x, y, x + cw, y + ch), edit=[1, .5, .5], lock=False))
                cursor += 1
    return plan


def _to_rgb(im):
    if 'A' in im.getbands() or 'transparency' in im.info:
        rgba = im.convert('RGBA')
        base = Image.new('RGB', rgba.size, BACKGROUND)
        base.paste(rgba, mask=rgba.getchannel('A'))
        return base
    return im.convert('RGB')


@lru_cache(maxsize=384)
def _preview_source(path, mtime, limit):
    with Image.open(path) as source:
        source.draft('RGB', (limit, limit))
        im = ImageOps.exif_transpose(source)
        im.thumbnail((limit, limit), Image.Resampling.LANCZOS)
        return _to_rgb(im)


def _cover(im, w, h):
    # 横向小格，人物头部略靠上；不拉伸、不补边、不调色。
    return ImageOps.fit(_to_rgb(im), (w, h), method=Image.Resampling.LANCZOS, centering=(.5, .45))


def render(state, plan, meta, width=1650, full=False):
    """画一张已成形的横图：深底、等距小格、上面叠原来的年份数字。"""
    from studio import apply_layers, text_layers
    from wall import shape

    aspect = _aspect(state)
    width = max(1, int(width))
    height = max(1, round(width / aspect))
    out = Image.new('RGB', (width, height), BACKGROUND)
    for item in plan:
        x, y, r, b = item['box']
        x, y = round(x / REF_W * width), round(y / REF_H * height)
        r, b = round(r / REF_W * width), round(b / REF_H * height)
        if r <= x or b <= y:
            continue
        p = item['p']
        w, h = r - x, b - y
        if full:
            if os.stat(p).st_mtime_ns != meta[p]['m']:
                raise ValueError('原图已更改，请重新导入 ' + p)
            with Image.open(p) as source:
                im = ImageOps.exif_transpose(source)
                cell = _cover(im, w, h)
        else:
            cell = _cover(_preview_source(p, meta[p]['m'], max(96, min(800, max(w, h) * 2))), w, h)
        out.paste(cell, (x, y))

    # 沿用原版年份的轮廓、渐变/材质、阴影、描边和署名，只把它叠在照片上面。
    digit_rects = []
    for rect in shape(state)[1]:
        digit_rects.append(tuple(round(v * (height / REF_H if i % 2 else width / REF_W)) for i, v in enumerate(rect)))
    if digit_rects:
        apply_layers(out, text_layers(out, state, digit_rects, height))
    return out
