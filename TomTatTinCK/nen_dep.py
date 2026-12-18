# -*- coding: utf-8 -*-
"""Nen tu ve chu de chung khoan (khong can anh): nen, duong gia, luoi, anh sang. Chi dung Pillow."""
import math, random
from PIL import Image, ImageDraw, ImageFilter, ImageChops

KIEU = ['Nến', 'Đường giá', 'Sóng', 'Ánh sáng']
XANH, DO = (38, 214, 132), (255, 82, 82)

def _sang(c, k): return tuple(min(255, int(v * k)) for v in c)

def _goc(W, H, n1, n2, nhan, seed):
    """Nen chuyen mau + quang sang mo + vien toi."""
    r = random.Random(seed)
    im = Image.new('RGB', (W, H), n1); d = ImageDraw.Draw(im)
    for y in range(0, H, 3):
        k = y / H; d.rectangle([0, y, W, y + 3], fill=tuple(int(n2[i] + (n1[i] - n2[i]) * k) for i in range(3)))
    for _ in range(2):   # 2 dom sang lon
        g = Image.radial_gradient('L').resize((int(W * 1.4), int(W * 1.4)))
        g = g.point(lambda v: int(max(0, 170 - v) / 170 * 255 * 0.55))
        mau = r.choice([nhan, _sang(n2, 2.2), (60, 140, 255)])
        lop = Image.new('RGB', g.size, mau)
        x, y = int(r.uniform(-0.5, 0.5) * W), int(r.uniform(-0.4, 0.5) * H)
        tmp = Image.new('RGB', (W, H), (0, 0, 0)); tmp.paste(lop, (x - W // 5, y - W // 5), g)
        im = ImageChops.add(im, Image.blend(Image.new('RGB', (W, H), (0, 0, 0)), tmp, 0.35))
    return im

def _vien_toi(im, manh=0.55):
    W, H = im.size
    g = Image.radial_gradient('L').resize((W, H)).point(lambda v: int(min(255, v * 1.15) * manh))
    return Image.composite(Image.new('RGB', (W, H), (0, 0, 0)), im, g)

def _phat_sang(nen, lop, ban_kinh=18, manh=1.0):
    glow = lop.filter(ImageFilter.GaussianBlur(ban_kinh))
    if manh != 1: glow = Image.blend(Image.new('RGB', lop.size, (0, 0, 0)), glow, manh)
    return ImageChops.add(ImageChops.add(nen, glow), lop)

def _duong_gia(r, n, dau=100.0):
    v, out = dau, []
    xu = r.choice([1, 1, -1]) * r.uniform(0.15, 0.45)
    for _ in range(n):
        v = max(10, v + xu + r.gauss(0, 2.2)); out.append(v)
    return out

def nen_tu_ve(W, H, n1, n2, nhan, kieu=None, seed=None):
    r = random.Random(seed); kieu = kieu or r.choice(KIEU)
    im = _goc(W, H, n1, n2, nhan, r.random())
    lop = Image.new('RGB', (W, H), (0, 0, 0)); d = ImageDraw.Draw(lop)
    if kieu == 'Nến':
        n = 34; cw = W / n; gia = _duong_gia(r, n * 4)
        nen = [(gia[i * 4], max(gia[i * 4:i * 4 + 4]) + r.uniform(0, 2), min(gia[i * 4:i * 4 + 4]) - r.uniform(0, 2), gia[i * 4 + 3]) for i in range(n)]
        lo, hi = min(c[2] for c in nen), max(c[1] for c in nen)
        y0, y1 = H * 0.42, H * 0.92
        yy = lambda v: y1 - (y1 - y0) * (v - lo) / (hi - lo)
        for i, (o, h, l, c) in enumerate(nen):
            x = i * cw + cw / 2; m = _sang(XANH if c >= o else DO, 0.55)
            d.line([x, yy(h), x, yy(l)], fill=m, width=3)
            d.rectangle([x - cw * 0.32, min(yy(o), yy(c)), x + cw * 0.32, max(yy(o), yy(c)) + 2], fill=m)
        ma = [sum(c[3] for c in nen[max(0, i - 5):i + 1]) / len(nen[max(0, i - 5):i + 1]) for i in range(n)]
        d.line([(i * cw + cw / 2, yy(v)) for i, v in enumerate(ma)], fill=_sang(nhan, 0.9), width=5, joint='curve')
        im = _phat_sang(im, lop, 14, 0.9)
    elif kieu == 'Đường giá':
        for y in range(0, H, 90): d.line([0, y, W, y], fill=(28, 34, 48), width=1)
        for x in range(0, W, 90): d.line([x, 0, x, H], fill=(28, 34, 48), width=1)
        gia = _duong_gia(r, 80); lo, hi = min(gia), max(gia)
        pts = [(W * i / 79, H * 0.88 - H * 0.42 * (v - lo) / (hi - lo)) for i, v in enumerate(gia)]
        vung = Image.new('L', (W, H), 0); ImageDraw.Draw(vung).polygon(pts + [(W, H), (0, H)], fill=70)
        vung = Image.composite(vung, Image.new('L', (W, H), 0), Image.linear_gradient('L').resize((W, H)).point(lambda v: 255 - v))
        im = Image.composite(Image.new('RGB', (W, H), nhan), im, vung)
        d.line(pts, fill=nhan, width=6, joint='curve')
        ex, ey = pts[-12]; d.ellipse([ex - 14, ey - 14, ex + 14, ey + 14], fill=_sang(nhan, 1.2))
        im = _phat_sang(im, lop, 22, 1.0)
    elif kieu == 'Sóng':
        for k in range(7):
            pha, bien, tan = r.uniform(0, 6.3), r.uniform(60, 160), r.uniform(1.2, 2.6)
            yc = H * r.uniform(0.35, 0.85); m = [nhan, (70, 160, 255), (120, 230, 210)][k % 3]
            pts = [(x, yc + bien * math.sin(tan * x / W * 6.28 + pha) + 40 * math.sin(x / W * 17 + k)) for x in range(-10, W + 20, 12)]
            d.line(pts, fill=_sang(m, r.uniform(0.35, 0.8)), width=r.choice([2, 3, 4]), joint='curve')
        im = _phat_sang(im, lop, 20, 1.1)
    else:   # Anh sang (bokeh)
        for _ in range(32):
            rr = r.choice([r.uniform(8, 30)] * 3 + [r.uniform(40, 110)])
            x, y = r.uniform(0, W), r.uniform(0, H)
            m = _sang(r.choice([nhan, (70, 160, 255), (255, 255, 255), _sang(n2, 3)]), r.uniform(0.18, 0.45))
            d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=m)
        lop = lop.filter(ImageFilter.GaussianBlur(6))
        im = _phat_sang(im, lop, 25, 0.8)
    return _vien_toi(im)
