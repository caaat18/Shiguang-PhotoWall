"""色阶九宫格自检：数量不定、色序、等距等大、两种横图比例、年份叠字、不调色。"""
from pathlib import Path
from tempfile import TemporaryDirectory
import os

from PIL import Image, ImageChops, ImageDraw

from colorwall import REF_H, REF_W, signature
from wall import arrange, info, render, default

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from studio import layouts, options

assert layouts[-1] == '色阶九宫格 · 叠加年份'

PALETTE = [(30, 78, 225), (24, 160, 205), (40, 155, 85), (222, 190, 48), (235, 125, 42), (214, 52, 62), (235, 235, 230), (43, 45, 46)]


def state_for(paths, canvas=1):
    s = dict(options, layout=8, canvas=canvas, year='2026', title='', titleFont=0, footer=False,
             colors=default[:], opacity=100, style=0, stroke=0, ink='#ffffff', solid='#94efcf')
    s['paths'] = list(paths)
    return s


with TemporaryDirectory() as td:
    root = Path(td)
    paths, meta = [], {}
    for i in range(200):
        w, h = [(480, 320), (320, 480), (480, 480), (640, 300)][i % 4]
        color = PALETTE[(i * 5 + 2) % len(PALETTE)]
        im = Image.new('RGB', (w, h), color)
        d = ImageDraw.Draw(im)
        # A darker lower strip gives each synthetic photo some internal variation.
        d.rectangle((0, int(h * .72), w, h), fill=tuple(round(v * .62) for v in color))
        p = str(root / f'{i:03}.png')
        im.save(p)
        paths.append(p)
        meta[p] = info(p)

    # Add one genuinely transparent image to prove alpha is composited, not tinted.
    alpha_path = str(root / 'alpha.png')
    rgba = Image.new('RGBA', (420, 300), (40, 150, 200, 0))
    ImageDraw.Draw(rgba).rectangle((100, 60, 320, 240), fill=(230, 150, 40, 255))
    rgba.save(alpha_path)
    meta[alpha_path] = info(alpha_path)

    for n in (1, 8, 9, 17, 100, 108, 120, 133, 200):
        ps = paths[:n]
        for canvas in (1, 2):
            state = state_for(ps, canvas)
            plan = arrange(state, {p: meta[p] for p in ps}, 123)
            assert len(plan) == n and {a['p'] for a in plan} == set(ps), n
            # All photos are in nondecreasing cool-to-warm order.
            ts = [signature(a['p'], meta[a['p']]['m'])[0] for a in plan]
            assert all(a <= b + 1e-12 for a, b in zip(ts, ts[1:])), (n, canvas, ts)
            # Every small cell has the same width and height and sits inside the canvas.
            widths = {round(a['box'][2] - a['box'][0], 6) for a in plan}
            heights = {round(a['box'][3] - a['box'][1], 6) for a in plan}
            assert len(widths) == len(heights) == 1 and min(widths) > 0 and min(heights) > 0
            for a in plan:
                x, y, r, b = a['box']
                assert 0 < x < r < REF_W and 0 < y < b < REF_H
        # Small preview should render at the exact chosen ratio without errors.
        state = state_for(ps, 1)
        plan = arrange(state, {p: meta[p] for p in ps}, 1)
        im = render(state, plan, meta, 480, False)
        assert im.size == (480, 270), im.size
        state2 = state_for(ps, 2)
        plan2 = arrange(state2, {p: meta[p] for p in ps}, 1)
        assert render(state2, plan2, meta, 480, False).size == (480, 360)
        print(f'{n:3} 张：16:9 / 4:3，格子 {next(iter(widths)):.2f} × {next(iter(heights)):.2f}（归一化）')

    # Small counts use one photo per group; nine is the first full 3×3 wall.
    assert [len(arrange(state_for(paths[:n]), {p: meta[p] for p in paths[:n]}, 0)) for n in (1, 8, 9)] == [1, 8, 9]

    # Year overlay: same photos, opacity 100 must visibly change pixels over opacity 0.
    many = paths[:120]
    s = state_for(many, 1)
    m = {p: meta[p] for p in many}
    plan = arrange(s, m, 0)
    clear_state = dict(s, opacity=0)
    clear = render(clear_state, plan, m, 960, False)
    overlay = render(s, plan, m, 960, False)
    diff = ImageChops.difference(clear, overlay)
    assert diff.getbbox() is not None, '年份没有画到照片上'
    r, g, b = diff.split()
    from PIL import ImageStat
    assert sum(ImageStat.Stat(diff).mean) > 3, '年份叠字几乎不可见'

    # No tone/filter: changing the old tone switch must not change a single output pixel.
    a = render(dict(s, tone=0, strength=0), plan, m, 640, False)
    b = render(dict(s, tone=4, strength=100), plan, m, 640, False)
    assert ImageChops.difference(a, b).getbbox() is None, '色阶九宫格不应调用统一调色'

    # Full export reads originals and an RGBA photo composites cleanly on dark background.
    p_all = paths[:9] + [alpha_path]
    s = state_for(p_all, 2)
    m_all = {p: meta[p] for p in p_all}
    plan = arrange(s, m_all, 7)
    out = render(s, plan, m_all, 1600, True)
    assert out.size == (1600, 1200), out.size
    # The transparent region must show the dark wall, never white.
    dark_count = sum(1 for c in out.get_flattened_data() if max(c) < 35)
    assert dark_count > 5000

    # Real export sizes used by the app's 4K presets.
    s1 = state_for(paths[:100], 1)
    s2 = state_for(paths[:100], 2)
    m100 = {p: meta[p] for p in paths[:100]}
    assert render(s1, arrange(s1, m100, 0), m100, 3840, False).size == (3840, 2160)
    assert render(s2, arrange(s2, m100, 0), m100, 3840, False).size == (3840, 2880)

print('色阶九宫格：数量 1/8/9/17/100/108/120/133/200、双比例、叠字与无调色检查通过。')
